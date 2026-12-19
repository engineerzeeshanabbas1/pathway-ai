import json
from pathlib import Path
import pytest
from core import config, store
from rag import retriever


def test_curator_source_capture_persists_and_is_retrievable(monkeypatch, tmp_path):
    db_path = tmp_path / "curator.sqlite"
    index_dir = tmp_path / "index"
    index_dir.mkdir()
    (index_dir / "chunks.json").write_text("[]", encoding="utf-8")
    monkeypatch.setattr(config, "DB_PATH", str(db_path))
    monkeypatch.setattr(config, "INDEX_DIR", str(index_dir))
    retriever.invalidate_cache()
    capture_id = store.save_source_capture(
        "m1-gsoc", "https://provider.example/official-rules",
        "Applicants must be enrolled in a degree programme. The official eligibility condition requires a current student.",
        "curator-user-1",
    )
    captures = store.list_source_captures("m1-gsoc")
    assert captures[0]["id"] == capture_id
    citations = retriever.retrieve("official eligibility condition for current students", "m1-gsoc", k=2)
    assert citations
    assert citations[0].url == "https://provider.example/official-rules"
    retriever.invalidate_cache()


def test_source_capture_rejects_non_https_and_oversized_text(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "curator.sqlite"))
    with pytest.raises(ValueError):
        store.save_source_capture("m1-gsoc", "http://provider.example/rules", "Official text", "curator")
    with pytest.raises(ValueError):
        store.save_source_capture("m1-gsoc", "https://provider.example/rules", "x" * 6001, "curator")
