import json
import os

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from core.chunker import chunk_pages, extract_pages
from core.generator import engine_name, generate
from core.retriever import index
from database import db

router = APIRouter(prefix="/api")
ALLOWED = {".pdf", ".docx", ".txt", ".md"}
MAX_BYTES = 20 * 1024 * 1024


def refresh_index():
    index.rebuild(db.all_chunks())


@router.get("/health")
def health():
    return {"status": "ok", "engine": engine_name(), "chunks": len(index.chunks)}


@router.post("/documents/upload")
async def upload(file: UploadFile = File(...)):
    name = os.path.basename(file.filename or "")
    if os.path.splitext(name)[1].lower() not in ALLOWED:
        raise HTTPException(415, "Chỉ hỗ trợ .pdf, .docx, .txt, .md")
    data = await file.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Tệp vượt quá 20MB")
    try:
        pages = extract_pages(name, data)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(422, f"Không đọc được tệp: {e}")
    if not pages:
        raise HTTPException(422, "Tệp không có văn bản trích xuất được (PDF scan cần OCR).")
    doc_id = db.add_document(name, len(data), len(pages))
    chunks = chunk_pages(pages, doc_id, name)
    db.add_chunks(chunks)
    refresh_index()
    return {"id": doc_id, "file_name": name, "pages": len(pages), "chunks": len(chunks)}


@router.get("/documents")
def list_documents():
    return db.list_documents()


@router.delete("/documents/{doc_id}")
def delete_document(doc_id: int):
    if not db.delete_document(doc_id):
        raise HTTPException(404, "Không tìm thấy tài liệu")
    refresh_index()
    return {"deleted": doc_id}


@router.get("/chunks/{chunk_id}")
def get_chunk(chunk_id: int):
    c = db.get_chunk(chunk_id)
    if not c:
        raise HTTPException(404, "Không tìm thấy đoạn văn bản")
    return c


@router.get("/history/{session_id}")
def history(session_id: str):
    return db.get_history(session_id)


class ChatReq(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    session_id: str = "default"
    document_ids: list[int] = []


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/chat/stream")
def chat_stream(req: ChatReq):
    hits = index.search(req.question, top_k=4, doc_ids=set(req.document_ids) or None)
    cites = [{"chunk_id": h["id"], "document_id": h["document_id"], "file_name": h["file_name"],
              "page_number": h["page_number"], "section_title": h["section_title"], "score": h["score"],
              "snippet": h["content"][:220]} for h in hits]
    past = [{"role": m["role"], "content": m["content"]} for m in db.get_history(req.session_id, 6)]
    db.save_message(req.session_id, "user", req.question)

    def gen():
        yield _sse("meta", {"citations": cites, "engine": engine_name()})
        parts = []
        for t in generate(req.question, hits, past):
            parts.append(t)
            yield _sse("token", {"t": t})
        db.save_message(req.session_id, "assistant", "".join(parts), cites)
        yield _sse("done", {})

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
