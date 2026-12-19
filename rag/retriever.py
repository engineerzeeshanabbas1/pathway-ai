"""Lazy semantic retrieval with a TF-IDF fallback."""
from __future__ import annotations
import json
from pathlib import Path
from core import config
from core.models import Citation

_CACHE: list[dict] | None = None
_VECTOR = None
_MODEL = None


def invalidate_cache() -> None:
    """Invalidate in-memory retrieval data after a curator source capture is saved."""
    global _CACHE, _VECTOR, _MODEL
    _CACHE = None
    _VECTOR = None
    _MODEL = None


def _load():
    global _CACHE, _VECTOR, _MODEL
    if _CACHE is not None:
        return _CACHE
    path = Path(config.INDEX_DIR) / "chunks.json"
    if not path.exists():
        from rag.ingest import build_index
        build_index()
    try:
        _CACHE = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    except (OSError, ValueError):
        _CACHE = []
    try:
        from core import store
        captures = store.list_source_captures()
    except Exception:
        captures = []
    for capture in captures:
        words = capture["text"].split()
        chunk_size = 180
        for chunk_no, start in enumerate(range(0, len(words), chunk_size)):
            _CACHE.append({
                "source_id": capture["id"],
                "opportunity_id": capture["opportunity_id"],
                "title": "Curator source capture",
                "chunk_no": chunk_no,
                "text": " ".join(words[start:start + chunk_size]),
                "url": capture["source_url"],
            })
    try:
        # Dynamic curator captures are included in TF-IDF retrieval until a matching vector index is rebuilt.
        if not captures:
            import faiss
            from sentence_transformers import SentenceTransformer
            idx = Path(config.INDEX_DIR) / "index.faiss"
            if idx.exists():
                _VECTOR = faiss.read_index(str(idx))
                _MODEL = SentenceTransformer("all-MiniLM-L6-v2")
        else:
            _VECTOR = _MODEL = None
    except Exception:
        _VECTOR = _MODEL = None
    return _CACHE


def _scores(query: str, docs: list[dict]) -> list[float]:
    if not docs:
        return []
    if _MODEL is not None and _VECTOR is not None:
        try:
            import numpy as np
            vector = _MODEL.encode([query], normalize_embeddings=True, convert_to_numpy=True).astype("float32")
            distances, indices = _VECTOR.search(vector, len(_CACHE))
            by_key = {}
            for score, idx in zip(distances[0], indices[0]):
                if 0 <= idx < len(_CACHE):
                    item = _CACHE[idx]
                    by_key[(item.get("source_id"), item.get("chunk_no"))] = float(score)
            return [by_key.get((item.get("source_id"), item.get("chunk_no")), 0.0) for item in docs]
        except Exception:
            pass
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        matrix = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit_transform([query] + [d["text"] for d in docs])
        return cosine_similarity(matrix[0:1], matrix[1:]).ravel().tolist()
    except Exception:
        terms = set(query.lower().split())
        return [len(terms & set(d["text"].lower().split())) / max(1, len(terms)) for d in docs]


def retrieve(query: str, opportunity_id: str | None = None, k: int = 4) -> list[Citation]:
    """Return the most relevant source chunks, each linked to its official page."""
    docs = _load()
    candidates = [d for d in docs if d.get("opportunity_id") == opportunity_id] if opportunity_id else list(docs)
    if opportunity_id and not candidates:
        return []
    scores = _scores(query, candidates)
    ranked = sorted(zip(scores, candidates), key=lambda item: item[0], reverse=True)
    citations = []
    for score, chunk in ranked:
        if score < 0.2:
            continue
        url = None
        try:
            from core import store
            opp = store.get_opportunity(chunk.get("opportunity_id", ""))
            url = chunk.get("url") or (opp.official_url if opp else None)
        except Exception:
            pass
        citations.append(Citation(source_id=chunk["source_id"], opportunity_id=chunk.get("opportunity_id"),
                                  title=chunk.get("title", "Official source"), snippet=chunk["text"], url=url))
        if len(citations) >= max(1, k):
            break
    return citations
