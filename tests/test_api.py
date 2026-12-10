import json
import os
import tempfile

os.environ["DOCUMIND_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
os.environ["STREAM_DELAY"] = "0"
for k in ("OPENAI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY"):
    os.environ.pop(k, None)

from fastapi.testclient import TestClient  # noqa: E402
from main import app  # noqa: E402


def parse_sse(text):
    out = []
    for ev in text.strip().split("\n\n"):
        lines = ev.split("\n")
        out.append((lines[0][7:], json.loads(lines[1][6:])))
    return out


def test_full_flow():
    with TestClient(app) as c:
        docs = c.get("/api/documents").json()
        assert len(docs) == 3 and all(d["chunk_count"] > 0 for d in docs)

        r = c.post("/api/documents/upload", files={"file": ("note.txt", "Mã hiệu ZX-9981 có bảo hành 36 tháng chính hãng.".encode(), "text/plain")})
        assert r.status_code == 200
        new_id = r.json()["id"]
        assert c.post("/api/documents/upload", files={"file": ("x.exe", b"1", "application/octet-stream")}).status_code == 415

        r = c.post("/api/chat/stream", json={"question": "Access token hết hạn sau bao lâu?", "session_id": "t"})
        ev = parse_sse(r.text)
        assert ev[0][0] == "meta" and ev[0][1]["citations"] and ev[-1][0] == "done"
        answer = "".join(d["t"] for n, d in ev if n == "token")
        assert "15 phút" in answer

        r = c.post("/api/chat/stream", json={"question": "bảo hành ZX-9981", "document_ids": [new_id]})
        cites = parse_sse(r.text)[0][1]["citations"]
        assert cites and all(x["document_id"] == new_id for x in cites)
        chunk = c.get(f"/api/chunks/{cites[0]['chunk_id']}").json()
        assert "ZX-9981" in chunk["content"]
        assert len(c.get("/api/history/t").json()) == 2

        assert c.delete(f"/api/documents/{new_id}").status_code == 200
        assert c.delete(f"/api/documents/{new_id}").status_code == 404
