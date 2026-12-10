"""Document ingestion + Recursive chunking (500 ký tự, overlap 80) kèm metadata."""
import io
import os
import re

CHUNK_SIZE = 500
OVERLAP = 80
SEPARATORS = ["\n\n", "\n", ". ", "; ", ", ", " "]
HEAD_RE = re.compile(
    r"^(#{1,6}\s+.+|(chương|điều|phần|mục)\s+([0-9]+|[ivxlc]+)\b.*|\d+(\.\d+)*[.)]\s+\S.*)$", re.I)


def is_heading(line: str) -> bool:
    s = line.strip()
    if not s or len(s) > 100:
        return False
    if s.startswith("#"):
        return True
    if s.endswith((".", ";", ",", ":")):
        return False
    return bool(HEAD_RE.match(s)) or (s.isupper() and len(s) >= 6)


def paginate(text: str, limit: int = 3000) -> list[str]:
    """Chia 'trang ảo' cho file không có khái niệm trang (txt/md/docx)."""
    pages, cur, n = [], [], 0
    for line in text.splitlines():
        if n + len(line) > limit and cur:
            pages.append("\n".join(cur)); cur, n = [], 0
        cur.append(line); n += len(line) + 1
    if cur:
        pages.append("\n".join(cur))
    return pages or [""]


def _decode(data: bytes) -> str:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("utf-8", errors="replace")


def extract_pages(filename: str, data: bytes) -> list[tuple[int, str]]:
    """Trả về [(số_trang, văn_bản)] — PDF giữ đúng số trang thật."""
    ext = os.path.splitext(filename)[1].lower()
    if ext == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        pages = [(i + 1, p.extract_text() or "") for i, p in enumerate(reader.pages)]
    elif ext == ".docx":
        from docx import Document
        d = Document(io.BytesIO(data))
        lines = [("# " + p.text) if p.style is not None and p.style.name.lower().startswith("heading") else p.text
                 for p in d.paragraphs if p.text.strip()]
        for t in d.tables:
            for row in t.rows:
                lines.append(" | ".join(c.text.strip() for c in row.cells))
        pages = list(enumerate(paginate("\n".join(lines)), 1))
    elif ext in (".txt", ".md"):
        text = _decode(data)
        parts = text.split("\f") if "\f" in text else paginate(text)
        pages = list(enumerate(parts, 1))
    else:
        raise ValueError(f"Định dạng không hỗ trợ: {ext}")
    return [(n, t) for n, t in pages if t.strip()]


def recursive_split(text: str, size: int = CHUNK_SIZE, seps: list[str] | None = None) -> list[str]:
    seps = SEPARATORS if seps is None else seps
    if len(text) <= size:
        return [text]
    if not seps:
        return [text[i:i + size] for i in range(0, len(text), size)]
    sep, out, cur = seps[0], [], ""
    for part in text.split(sep):
        if len(part) > size:
            if cur:
                out.append(cur); cur = ""
            out.extend(recursive_split(part, size, seps[1:]))
            continue
        cand = cur + sep + part if cur else part
        if len(cand) <= size:
            cur = cand
        else:
            out.append(cur); cur = part
    if cur:
        out.append(cur)
    return out


def split_with_overlap(text: str, size: int = CHUNK_SIZE, overlap: int = OVERLAP) -> list[str]:
    text = re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", text)).strip()
    if not text:
        return []
    pieces = [p.strip() for p in recursive_split(text, size) if p.strip()]
    out = [pieces[0]] if pieces else []
    for i in range(1, len(pieces)):
        tail = pieces[i - 1][-overlap:]
        j = tail.find(" ")
        tail = tail[j + 1:] if j >= 0 else tail
        out.append((tail + " " + pieces[i]).strip())
    return out


def chunk_pages(pages: list[tuple[int, str]], document_id: int, file_name: str) -> list[dict]:
    chunks, title = [], ""
    for page_no, text in pages:
        segs, buf, seg_title = [], [], title
        for line in text.splitlines():
            if is_heading(line):
                if buf:
                    segs.append((seg_title, "\n".join(buf)))
                buf, seg_title = [], re.sub(r"^#+\s*", "", line).strip()
            else:
                buf.append(line)
        if buf:
            segs.append((seg_title, "\n".join(buf)))
        title = seg_title
        for t, body in segs:
            for piece in split_with_overlap(body):
                if len(piece) >= 10:
                    chunks.append({"document_id": document_id, "file_name": file_name, "page_number": page_no,
                                   "section_title": t, "content": piece, "chunk_index": len(chunks)})
    return chunks
