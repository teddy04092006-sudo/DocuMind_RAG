"""SQLite: tài liệu, chunks, lịch sử hội thoại."""
import json
import os
import sqlite3
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents(id INTEGER PRIMARY KEY AUTOINCREMENT, file_name TEXT NOT NULL,
  size_bytes INTEGER, page_count INTEGER, is_demo INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS chunks(id INTEGER PRIMARY KEY AUTOINCREMENT,
  document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  chunk_index INTEGER, page_number INTEGER, section_title TEXT, content TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_chunks_doc ON chunks(document_id);
CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, role TEXT,
  content TEXT, citations TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
"""


def db_path() -> str:
    return os.getenv("DOCUMIND_DB", "data/documind.db")


@contextmanager
def conn():
    p = db_path()
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    c = sqlite3.connect(p, timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    try:
        yield c
        c.commit()
    finally:
        c.close()


def init_db():
    with conn() as c:
        c.executescript(SCHEMA)


def add_document(file_name, size, pages, is_demo=False) -> int:
    with conn() as c:
        return c.execute("INSERT INTO documents(file_name,size_bytes,page_count,is_demo) VALUES(?,?,?,?)",
                         (file_name, size, pages, int(is_demo))).lastrowid


def add_chunks(chunks: list[dict]):
    with conn() as c:
        c.executemany("INSERT INTO chunks(document_id,chunk_index,page_number,section_title,content) VALUES(?,?,?,?,?)",
                      [(k["document_id"], k["chunk_index"], k["page_number"], k["section_title"], k["content"])
                       for k in chunks])


def list_documents() -> list[dict]:
    with conn() as c:
        rows = c.execute("SELECT d.*, (SELECT COUNT(*) FROM chunks k WHERE k.document_id=d.id) AS chunk_count "
                         "FROM documents d ORDER BY d.id").fetchall()
    return [dict(r) for r in rows]


def delete_document(doc_id: int) -> bool:
    with conn() as c:
        return c.execute("DELETE FROM documents WHERE id=?", (doc_id,)).rowcount > 0


def all_chunks() -> list[dict]:
    with conn() as c:
        rows = c.execute("SELECT k.*, d.file_name FROM chunks k JOIN documents d ON d.id=k.document_id ORDER BY k.id")
        return [dict(r) for r in rows.fetchall()]


def get_chunk(chunk_id: int):
    with conn() as c:
        row = c.execute("SELECT k.*, d.file_name FROM chunks k JOIN documents d ON d.id=k.document_id WHERE k.id=?",
                        (chunk_id,)).fetchone()
        if not row:
            return None
        res = dict(row)
        for key, delta in (("before", -1), ("after", 1)):
            n = c.execute("SELECT content FROM chunks WHERE document_id=? AND chunk_index=?",
                          (row["document_id"], row["chunk_index"] + delta)).fetchone()
            res[key] = n["content"] if n else ""
        return res


def save_message(session_id, role, content, citations=None):
    with conn() as c:
        c.execute("INSERT INTO messages(session_id,role,content,citations) VALUES(?,?,?,?)",
                  (session_id, role, content, json.dumps(citations or [], ensure_ascii=False)))


def get_history(session_id, limit=20) -> list[dict]:
    with conn() as c:
        rows = c.execute("SELECT role,content,citations,created_at FROM messages WHERE session_id=? "
                         "ORDER BY id DESC LIMIT ?", (session_id, limit)).fetchall()
    return [dict(r, citations=json.loads(r["citations"] or "[]")) for r in reversed(rows)]


def get_meta(key):
    with conn() as c:
        r = c.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return r["value"] if r else None


def set_meta(key, value):
    with conn() as c:
        c.execute("INSERT INTO meta(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                  (key, value))
