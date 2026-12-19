"""Tests for source ingestion, TF-IDF retrieval and abstention."""
from __future__ import annotations
import json, sys
from datetime import date
from pathlib import Path
from core import config
from core.models import Profile
from rag import retriever
from rag.ingest import build_index
from rag.copilot import answer


def test_tfidf_retrieval_returns_expected_opportunity(tmp_path, monkeypatch):
    source_dir, index_dir = tmp_path / "sources", tmp_path / "index"
    source_dir.mkdir()
    text = ("MEXT research scholarship eligibility applicants must have nationality from a country with diplomatic relations with Japan. "
            "Applicants must satisfy age and academic background conditions. The research field should match the university major. " * 8)
    (source_dir / "m3-mext.txt").write_text("MEXT Japanese Government Scholarship\n\n" + text, encoding="utf-8")
    monkeypatch.setattr(config, "SOURCE_DIR", source_dir)
    monkeypatch.setattr(config, "INDEX_DIR", index_dir)
    monkeypatch.setitem(sys.modules, "sentence_transformers", None)
    monkeypatch.setitem(sys.modules, "faiss", None)
    retriever._CACHE = None
    retriever._MODEL = retriever._VECTOR = None
    assert build_index() > 0
    citations = retriever.retrieve("MEXT research scholarship age and nationality eligibility", "m3-mext", k=2)
    assert citations
    assert citations[0].opportunity_id == "m3-mext"


def test_unanswerable_question_abstains_without_ai_key(tmp_path, monkeypatch):
    source_dir, index_dir = tmp_path / "sources", tmp_path / "index"
    source_dir.mkdir()
    (source_dir / "m3-sample.txt").write_text("Sample official scholarship page\n\nEligibility requires a completed degree and official application.", encoding="utf-8")
    monkeypatch.setattr(config, "SOURCE_DIR", source_dir)
    monkeypatch.setattr(config, "INDEX_DIR", index_dir)
    monkeypatch.setitem(sys.modules, "sentence_transformers", None)
    monkeypatch.setitem(sys.modules, "faiss", None)
    retriever._CACHE = None
    retriever._MODEL = retriever._VECTOR = None
    build_index()
    p = Profile(id="p1", display_name="Test", nationality="Pakistan", country_of_residence="Pakistan",
                degree_level="Bachelor", field="Computer Science")
    result = answer("What is the private mobile number of the programme director?", p)
    assert result.grounded is False
    assert "official sources" in result.text.lower()


def test_scoped_retrieval_never_falls_back_to_an_unrelated_opportunity(tmp_path, monkeypatch):
    source_dir, index_dir = tmp_path / "sources", tmp_path / "index"
    source_dir.mkdir()
    (source_dir / "m3-sample.txt").write_text(
        "Sample official source\n\nThis programme requires a completed degree and an official application.",
        encoding="utf-8",
    )
    monkeypatch.setattr(config, "SOURCE_DIR", source_dir)
    monkeypatch.setattr(config, "INDEX_DIR", index_dir)
    monkeypatch.setitem(sys.modules, "sentence_transformers", None)
    monkeypatch.setitem(sys.modules, "faiss", None)
    retriever._CACHE = None
    retriever._MODEL = retriever._VECTOR = None
    build_index()
    assert retriever.retrieve("degree requirements", "m2-unrelated") == []


def test_copilot_rejects_invalid_ai_citation_indices(monkeypatch):
    from core.models import Citation
    monkeypatch.setattr("rag.copilot.retrieve", lambda *args, **kwargs: [
        Citation(source_id="m3-sample", opportunity_id="m3-sample", title="Official sample",
                 snippet="The official page says applicants need a completed degree.",
                 url="https://provider.example/official")
    ])
    monkeypatch.setattr("core.ai_client.chat", lambda **kwargs: "Applicants need a degree [9].")
    p = Profile(id="p1", display_name="Test", nationality="Pakistan", country_of_residence="Pakistan",
                degree_level="Bachelor", field="Computer Science")
    result = answer("What degree is required?", p, opportunity_id="m3-sample")
    assert result.fallback_used is True
    assert "Applicants need a degree [9]" not in result.text
    assert "completed degree" in result.text


def test_eligibility_citation_uses_requirement_specific_official_source(monkeypatch):
    from core.models import Opportunity, Requirement
    from datetime import date
    opportunity = Opportunity(
        id="source-specific", title="Source Specific", provider="Provider", category="Scholarship",
        deadline=date(2027, 2, 1), official_url="https://provider.example/main",
        last_checked=date(2026, 12, 19),
        requirements=[Requirement(
            id="source-specific-r1", opportunity_id="source-specific", field="nationality",
            operator="in", value=["Pakistan"], classification="mandatory",
            description="Applicant must hold Pakistani nationality.",
            source_quote="Applicants must be citizens of Pakistan.",
            source_ref="https://partner.example/eligibility", last_verified=date(2026, 12, 19),
        )],
    )
    monkeypatch.setattr("rag.copilot._opportunities", lambda opportunity_id=None: [opportunity])
    profile = Profile(id="p1", display_name="Test", nationality="Pakistan", country_of_residence="Pakistan",
                      degree_level="Bachelor", field="Computer Science")
    result = answer("Am I eligible for this opportunity?", profile, opportunity_id="source-specific")
    assert any(c.url == "https://partner.example/eligibility" for c in result.citations)
