"""Dual-Engine: OpenAI / Gemini (nếu có API key) hoặc Local Extractive & Synthesis Engine (offline)."""
import json
import os
import re
import time

import httpx

from .text import fold, tokens

SYSTEM = ("Bạn là DocuMind, trợ lý tra cứu tài liệu doanh nghiệp. Chỉ trả lời dựa trên các ĐOẠN TRÍCH được cung cấp; "
          "nếu không đủ thông tin, hãy nói rõ tài liệu không đề cập. Trích dẫn nguồn bằng [1], [2]... theo số thứ tự "
          "đoạn trích. Trả lời bằng ngôn ngữ của câu hỏi, định dạng Markdown, ngắn gọn và chính xác.")


def engine_name() -> str:
    if os.getenv("OPENAI_API_KEY"):
        return "openai"
    if os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"):
        return "gemini"
    return "local"


def _context(hits: list[dict]) -> str:
    return "\n\n".join(f"[{n}] ({h['file_name']}, Trang {h['page_number']}, {h['section_title'] or '-'})\n{h['content']}"
                       for n, h in enumerate(hits, 1))


def _openai(q, hits, history):
    msgs = [{"role": "system", "content": SYSTEM}] + history[-6:]
    msgs.append({"role": "user", "content": f"ĐOẠN TRÍCH:\n{_context(hits)}\n\nCÂU HỎI: {q}"})
    body = {"model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"), "stream": True, "messages": msgs, "temperature": 0.2}
    headers = {"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"}
    base = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    with httpx.stream("POST", f"{base}/chat/completions", json=body, headers=headers, timeout=60) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if line.startswith("data: ") and line != "data: [DONE]":
                delta = json.loads(line[6:])["choices"][0]["delta"].get("content")
                if delta:
                    yield delta


def _gemini(q, hits, history):
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    body = {"systemInstruction": {"parts": [{"text": SYSTEM}]},
            "contents": [{"role": "user", "parts": [{"text": f"ĐOẠN TRÍCH:\n{_context(hits)}\n\nCÂU HỎI: {q}"}]}]}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:streamGenerateContent?alt=sse"
    with httpx.stream("POST", url, json=body, headers={"x-goog-api-key": key}, timeout=60) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if line.startswith("data: "):
                for part in json.loads(line[6:]).get("candidates", [{}])[0].get("content", {}).get("parts", []):
                    if part.get("text"):
                        yield part["text"]


def local_answer(question: str, hits: list[dict]) -> str:
    """Trích chọn các câu liên quan nhất từ top chunks, gắn số nguồn [n]."""
    if not hits:
        return ("Mình không tìm thấy thông tin phù hợp trong các tài liệu đã nạp. "
                "Hãy thử diễn đạt khác, bỏ lọc tài liệu hoặc tải thêm tài liệu liên quan.")
    qt = set(tokens(question, bigrams=False))
    cands, seen = [], []
    for n, h in enumerate(hits, 1):
        pos = 0
        for s in re.split(r"(?<=[.!?;])\s+|\n+", h["content"]):
            s = s.strip(" -•*#\t")
            pos += 1
            if len(s) < 25:
                continue
            f = fold(s)
            if any(f in o or o in f for o in seen):
                continue
            ov = len(qt & set(tokens(s, bigrams=False)))
            if ov:
                seen.append(f)
                cands.append((ov + h["score"] / 100, n, pos, s))
    if not cands:
        top = hits[0]
        return f"Đoạn liên quan nhất (chưa có câu khớp trực tiếp):\n\n> {top['content'][:400]} **[1]**"
    best = sorted(cands, key=lambda c: -c[0])[:4]
    best.sort(key=lambda c: (c[1], c[2]))
    lines = "\n".join(f"- {s} **[{n}]**" for _, n, _, s in best)
    return (f"**Theo tài liệu:**\n\n{lines}\n\n"
            f"> *Local Extractive Engine (offline): câu trả lời được trích nguyên văn từ tài liệu. "
            f"Bấm vào thẻ nguồn bên dưới để kiểm chứng.*")


def _stream_text(text: str):
    delay = float(os.getenv("STREAM_DELAY", "0.012"))
    for tok in re.findall(r"\S+\s*|\s+", text):
        yield tok
        if delay:
            time.sleep(delay)


def generate(question: str, hits: list[dict], history: list[dict] | None = None):
    eng = engine_name()
    if eng != "local" and hits:
        try:
            yield from (_openai if eng == "openai" else _gemini)(question, hits, history or [])
            return
        except Exception as e:  # noqa: BLE001 - fallback an toàn
            yield f"> ⚠️ Không gọi được {eng} ({type(e).__name__}); chuyển sang Local Engine.\n\n"
    yield from _stream_text(local_answer(question, hits))
