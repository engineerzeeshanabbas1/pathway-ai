import json
from datetime import date
from pathlib import Path
import pytest
from core.models import Opportunity
import core.config as config
import core.store as store


def own_item(profile_id, suffix="one"):
    return Opportunity(
        id=f"own-{profile_id}-{suffix}", title="Private research call", provider="Example Provider",
        category="Research", host_countries=["Pakistan"], deadline=date(2099, 12, 31),
        official_url="https://chevening.org/private", official_domain_note="Student supplied source",
        requirements=[], last_checked=date.today(),
    )


def setup_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "private-test.db")
    monkeypatch.setattr(config, "DATA_DIR", tmp_path / "data")
    monkeypatch.setattr(config, "DEMO_PROFILES", tmp_path / "no-demo-profiles.json")
    store.init_db()


def test_own_opportunities_are_scoped_to_profile(tmp_path, monkeypatch):
    setup_db(tmp_path, monkeypatch)
    store.save_own_opportunity("user-a", own_item("user-a"))
    assert [x.id for x in store.list_own_opportunities("user-a")] == ["own-user-a-one"]
    assert store.list_own_opportunities("user-b") == []
    with pytest.raises(PermissionError):
        store.save_own_opportunity("user-b", own_item("user-a", "stolen"))


def test_three_distinct_reports_hide_imported_item(tmp_path, monkeypatch):
    setup_db(tmp_path, monkeypatch)
    imported = config.DATA_DIR / "imported"
    imported.mkdir(parents=True)
    record = own_item("feed", "reported").model_dump(mode="json")
    record["id"] = "feed-reported"
    record["feed_metadata"] = {"trust_label": "Auto-verified", "last_checked_utc": "2099-01-01T00:00:00+00:00"}
    (imported / "feed-reported.json").write_text(json.dumps([record]), encoding="utf-8")
    assert store.report_imported_opportunity("user-a", "feed-reported", "Deadline is incorrect") == 1
    assert store.report_imported_opportunity("user-a", "feed-reported", "Duplicate account report") == 1
    assert store.report_imported_opportunity("user-b", "feed-reported", "Official page unavailable") == 2
    assert store.report_imported_opportunity("user-c", "feed-reported", "Requirement quote mismatch") == 3
    with store._connect() as con:
        assert con.execute("SELECT 1 FROM hidden_feed WHERE opportunity_id=?", ("feed-reported",)).fetchone()
    monkeypatch.setenv("LIVE_FEED_ENABLED", "true")
    monkeypatch.setenv("GROQ_API_KEY", "test-only-placeholder")
    assert "feed-reported" not in {item.id for item in store.load_opportunities()}


def test_own_opportunity_model_roundtrip():
    item = own_item("user-x")
    assert Opportunity.model_validate_json(item.model_dump_json()).id == item.id


def test_pdf_upload_size_is_limited():
    from pipeline.own import pdf_text
    with pytest.raises(ValueError, match="5 MB"):
        pdf_text(b"x" * (5 * 1024 * 1024 + 1))


def test_last_refreshed_reads_pipeline_marker(tmp_path, monkeypatch):
    import core.config as config
    data = tmp_path / "data"
    imported = data / "imported"
    imported.mkdir(parents=True)
    marker = imported / ".last_refreshed"
    marker.write_text("2099-01-01T00:00:00+00:00", encoding="utf-8")
    monkeypatch.setattr(config, "DATA_DIR", data)
    assert store.feed_last_refreshed() == "2099-01-01T00:00:00+00:00"


def test_pdf_text_is_extracted_in_memory():
    import fitz
    from pipeline.own import pdf_text
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "Official fellowship eligibility. Applicants must hold a bachelor degree.")
    page.insert_text((72, 100), "Applications close on 31 December 2099.")
    payload = document.tobytes()
    document.close()
    text = pdf_text(payload)
    assert "Applicants must hold a bachelor degree" in text
    assert "31 December 2099" in text
