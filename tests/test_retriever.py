from core.chunker import chunk_pages
from core.retriever import HybridRetriever
from core.seed import SEED_DOCS


def build():
    chunks = []
    for i, d in enumerate(SEED_DOCS, 1):
        chunks += chunk_pages(list(enumerate(d["pages"], 1)), i, d["file_name"])
    r = HybridRetriever()
    r.rebuild(chunks)
    return r


def test_keyword_and_filters():
    r = build()
    top = r.search("Thời hạn đổi trả hàng điện tử bao nhiêu ngày", 4)
    assert top and "15 ngày" in top[0]["content"] and top[0]["file_name"].startswith("chinh-sach")
    assert 0 < top[0]["score"] <= 100 and len(top) <= 4
    assert all(h["document_id"] == 3 for h in r.search("circuit breaker", 4, {3}))


def test_accentless_query():
    top = build().search("access token het han sau bao lau", 4)
    assert top and top[0]["file_name"].startswith("kien-truc")


def test_empty_index():
    r = HybridRetriever(); r.rebuild([])
    assert r.search("abc") == []
