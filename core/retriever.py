"""Hybrid Search: BM25 (từ khoá) + TF-IDF cosine (ngữ nghĩa nhẹ, offline) -> Reciprocal Rank Fusion."""
import math
import threading
from collections import Counter

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

from .text import fold, tokens

RRF_K = 60


class BM25:
    def __init__(self, docs: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.tf = [Counter(d) for d in docs]
        self.len = [len(d) for d in docs]
        self.avg = (sum(self.len) / len(docs)) if docs else 1.0
        df = Counter()
        for t in self.tf:
            df.update(t.keys())
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: list[str]) -> list[float]:
        out = [0.0] * len(self.tf)
        for term in set(query):
            idf = self.idf.get(term)
            if not idf:
                continue
            for i, tf in enumerate(self.tf):
                f = tf.get(term)
                if f:
                    out[i] += idf * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
        return out


class HybridRetriever:
    def __init__(self):
        self.chunks: list[dict] = []
        self.bm25 = None
        self.vec = None
        self.mat = None
        self._lock = threading.Lock()

    def rebuild(self, chunks: list[dict]) -> None:
        chunks = [dict(c, id=c.get("id", i)) for i, c in enumerate(chunks)]
        texts = [f"{c.get('section_title') or ''} {c['content']}" for c in chunks]
        with self._lock:
            self.chunks = chunks
            if not chunks:
                self.bm25 = self.vec = self.mat = None
                return
            self.bm25 = BM25([tokens(t) for t in texts])
            self.vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, preprocessor=fold)
            self.mat = self.vec.fit_transform(texts)

    def search(self, query: str, top_k: int = 4, doc_ids: set[int] | None = None) -> list[dict]:
        with self._lock:
            chunks, bm25, vec, mat = self.chunks, self.bm25, self.vec, self.mat
        if not chunks or not query.strip():
            return []
        idx = [i for i, c in enumerate(chunks) if not doc_ids or c["document_id"] in doc_ids]
        if not idx:
            return []
        b = bm25.scores(tokens(query))
        cos = linear_kernel(vec.transform([query]), mat).ravel()
        kw = sorted((i for i in idx if b[i] > 0), key=lambda i: -b[i])
        sm = sorted((i for i in idx if cos[i] > 0.05), key=lambda i: -cos[i])
        rrf: dict[int, float] = {}
        for ranking in (kw, sm):
            for rank, i in enumerate(ranking):
                rrf[i] = rrf.get(i, 0.0) + 1.0 / (RRF_K + rank + 1)
        max_b = max((b[i] for i in idx), default=0) or 1.0
        results = []
        for i in sorted(rrf, key=lambda i: -rrf[i])[:top_k * 2]:
            if b[i] == 0 and cos[i] < 0.12:
                continue
            rrf_norm = min(1.0, rrf[i] / (2.0 / (RRF_K + 1)))
            rel = 100 * (0.4 * rrf_norm + 0.3 * (b[i] / max_b) + 0.3 * min(1.0, cos[i] * 2.5))
            results.append({**chunks[i], "score": round(min(rel, 100.0), 1), "bm25": round(b[i], 3),
                            "cosine": round(float(cos[i]), 3), "rrf": round(rrf[i], 5)})
        return results[:top_k]


index = HybridRetriever()
