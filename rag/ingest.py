"""Build a local, source-grounded retrieval index."""
from __future__ import annotations
import json
from pathlib import Path
from core import config


def _chunks(text: str, limit: int = 800, overlap: int = 100) -> list[str]:
    paragraphs = [p.strip() for p in text.replace("\r", "").split("\n\n") if p.strip()]
    if not paragraphs:
        paragraphs = [text.strip()] if text.strip() else []
    result, current = [], ""
    for para in paragraphs:
        pieces = [para[i:i + limit] for i in range(0, len(para), limit)] if len(para) > limit else [para]
        for piece in pieces:
            candidate = f"{current}\n\n{piece}" if current else piece
            if len(candidate) <= limit:
                current = candidate
            else:
                if current:
                    result.append(current)
                prefix = current[-overlap:] if current else ""
                current = (prefix + "\n" if prefix else "") + piece
                if len(current) > limit:
                    result.append(current[:limit])
                    current = current[max(0, limit - overlap):]
    if current:
        result.append(current)
    return result


def build_index() -> int:
    """Chunk all official source files and optionally create a FAISS index."""
    source_dir = Path(config.SOURCE_DIR)
    index_dir = Path(config.INDEX_DIR)
    index_dir.mkdir(parents=True, exist_ok=True)
    chunks = []
    for path in sorted(source_dir.glob("*.txt")):
        try:
            text = path.read_text(encoding="utf-8")[:6000]
        except (OSError, UnicodeError):
            continue
        title = text.splitlines()[0].strip() if text.splitlines() else path.stem
        for number, chunk in enumerate(_chunks(text)):
            chunks.append({"source_id": path.stem, "opportunity_id": path.stem,
                           "title": title, "chunk_no": number, "text": chunk})
    (index_dir / "chunks.json").write_text(json.dumps(chunks, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        from sentence_transformers import SentenceTransformer
        import faiss
        import numpy as np
        if chunks:
            model = SentenceTransformer("all-MiniLM-L6-v2")
            vectors = model.encode([c["text"] for c in chunks], normalize_embeddings=True, convert_to_numpy=True)
            vectors = np.asarray(vectors, dtype="float32")
            index = faiss.IndexFlatIP(vectors.shape[1])
            index.add(vectors)
            faiss.write_index(index, str(index_dir / "index.faiss"))
    except Exception:
        # TF-IDF retrieval uses chunks.json when optional vector packages are unavailable.
        pass
    return len(chunks)
