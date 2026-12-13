# 📚 DocuMind RAG

**EN** — Enterprise hybrid-search RAG assistant: upload PDF/DOCX/TXT/MD, ask questions, get streamed answers with page-accurate, verifiable citations. Runs **100% offline** (local extractive engine) or with an OpenAI / Gemini key.
**VI** — Trợ lý tra cứu tài liệu & hỏi đáp tri thức doanh nghiệp bằng Hybrid Search. Tải tài liệu lên, đặt câu hỏi, nhận câu trả lời streaming kèm trích dẫn đúng số trang để kiểm chứng. Chạy **hoàn toàn offline** hoặc kết nối OpenAI / Gemini.

## ✨ Features / Tính năng
- Ingestion `.pdf` (true page numbers), `.docx`, `.txt`, `.md` · Recursive chunking (~500 chars, 80 overlap) + metadata `document_id, file_name, page_number, section_title`
- **Hybrid Search = BM25 + TF-IDF cosine + Reciprocal Rank Fusion**, top-4 with relevance score %
- SSE streaming chat, Markdown rendering, clickable citation cards with highlighted source passage
- Dual-engine: OpenAI / Gemini if key is set, otherwise automatic **Local Extractive Engine**
- 3 demo documents auto-seeded on first run (e-commerce policy, credit-system regulations, microservices architecture)
- SQLite for documents, chunks and chat history · Docker one-liner · pytest suite

## 🚀 Quick start / Chạy nhanh
```bash
# Docker
docker-compose up -d --build        # http://localhost:8000

# Local
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload           # http://localhost:8000
```
Optional online engine / Tuỳ chọn dùng LLM: `export OPENAI_API_KEY=...` or `export GEMINI_API_KEY=...` (see `.env.example`).

## 🏗️ Architecture / Kiến trúc
```mermaid
flowchart LR
  U[Upload PDF/DOCX/TXT/MD] --> E[extract_pages<br/>keep page numbers]
  E --> C[Recursive Chunker<br/>500 chars / 80 overlap]
  C --> DB[(SQLite<br/>documents · chunks · messages)]
  DB --> IDX[Index rebuild<br/>BM25 + TF-IDF matrix]
  Q[User question] --> BM[BM25 keyword rank]
  Q --> VS[Cosine similarity rank]
  IDX --> BM & VS
  BM --> RRF[Reciprocal Rank Fusion<br/>Top-4 + relevance %]
  VS --> RRF
  RRF --> G{API key?}
  G -- yes --> LLM[OpenAI / Gemini<br/>grounded prompt]
  G -- no --> LOC[Local Extractive Engine]
  LLM --> SSE[SSE stream + citations]
  LOC --> SSE
  SSE --> UI[Chat UI · citation viewer]
```

### Hybrid Search
1. **BM25** (keyword): exact codes, numbers, clause names. Tokens are accent-folded (`đổi trả` ≈ `doi tra`), unigrams + bigrams.
2. **Vector search**: TF-IDF over character n-grams (3–5) + cosine similarity — light, offline, tolerant to typos/morphology.
3. **RRF**: `score(d) = Σ 1 / (60 + rank_i(d))` over both rankings; the final **relevance %** blends the normalised RRF score, BM25 and cosine.

> ⚠️ **Note / Lưu ý:** the offline "vector" side is a lexical TF-IDF model, **not** neural embeddings — it will not match true synonyms. To upgrade, replace the vectorizer in `core/retriever.py` with `sentence-transformers` (e.g. `paraphrase-multilingual-MiniLM-L12-v2`); the RRF layer stays unchanged.
> Scanned PDFs need OCR (not included).

## 🔌 API
| Method | Path | Description |
|---|---|---|
| POST | `/api/documents/upload` | Upload & index a file (≤ 20 MB) |
| GET | `/api/documents` | List documents (chunks, size) |
| DELETE | `/api/documents/{id}` | Delete a document |
| POST | `/api/chat/stream` | `{question, session_id, document_ids[]}` → SSE events `meta` (citations) · `token` · `done` |
| GET | `/api/chunks/{id}` | Source passage + neighbouring context (citation viewer) |
| GET | `/api/history/{session_id}` | Conversation history |
| GET | `/api/health` | Status & active engine |

## 🗂️ Structure
```
core/{chunker,retriever,generator,text,seed}.py   api/routes.py   database/db.py
static/index.html   tests/   main.py   Dockerfile   docker-compose.yml
```

## 🧪 Tests
```bash
pip install -r requirements-dev.txt && pytest -q
```

## ⚙️ Config
| Env | Default | Purpose |
|---|---|---|
| `OPENAI_API_KEY` / `OPENAI_MODEL` | – / `gpt-4o-mini` | OpenAI engine (`OPENAI_BASE_URL` for compatible servers) |
| `GEMINI_API_KEY` / `GEMINI_MODEL` | – / `gemini-2.0-flash` | Gemini engine |
| `DOCUMIND_DB` | `data/documind.db` | SQLite path |
| `STREAM_DELAY` | `0.012` | Typing effect delay of local engine (s) |

## Architecture Overview

DocuMind RAG is a Python FastAPI hybrid-search Retrieval-Augmented Generation system:
- **Ingestion (`core/`, `api/`)**: Parses PDF, DOCX, TXT, and MD files into overlapping ~500-character chunks with page/section metadata.
- **Hybrid Retrieval**: Combines BM25, TF-IDF cosine similarity, and Reciprocal Rank Fusion (RRF) stored in SQLite (`database/`).
- **Generation**: Streams SSE responses via OpenAI/Gemini when configured, or falls back to a 100% offline Local Extractive Engine.

## Local Setup & Verification

```bash
# 1. Create virtual environment & install dependencies
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt

# 2. Run tests
pytest

# 3. Start the server
uvicorn main:app --reload
```

[![CI](https://github.com/teddy04092006-sudo/DocuMind_RAG/actions/workflows/ci.yml/badge.svg)](https://github.com/teddy04092006-sudo/DocuMind_RAG/actions/workflows/ci.yml)
