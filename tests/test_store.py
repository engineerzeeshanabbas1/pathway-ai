import json
from datetime import date
from core import store, config
from core.models import Profile, Opportunity, Event, Application

def profile(pid="p1"):
    return Profile(id=pid,display_name="Test Student",nationality="Pakistan",country_of_residence="Pakistan",degree_level="Bachelor",field="Computer Science")

def opportunity(oid="test-opp",version=1):
    return Opportunity(id=oid,title="Test opportunity",provider="Test provider",category="Scholarship",host_countries=["UK"],study_levels=["Master"],fields=["Any"],deadline=date(2027,1,1),official_url="https://example.org",last_checked=date(2026,12,1),version=version)

def setup_db(tmp_path,monkeypatch):
    monkeypatch.setattr(config,"DB_PATH",tmp_path/"test.db")
    monkeypatch.setattr(config,"DEMO_PROFILES",tmp_path/"missing.json")
    monkeypatch.setattr(config,"OPPORTUNITY_DIR",tmp_path/"opps")
    (tmp_path/"opps").mkdir()
    store.init_db()

def test_profile_save_get(tmp_path,monkeypatch):
    setup_db(tmp_path,monkeypatch)
    p=profile(); store.save_profile(p)
    got=store.get_profile("p1")
    assert got and got.display_name=="Test Student"

def test_event_dedup(tmp_path,monkeypatch):
    setup_db(tmp_path,monkeypatch)
    e=Event(id="e1",profile_id="p1",opportunity_id="o1",type="opportunity_opened",title="New",detail="d",why_it_matters="w",next_action="n",dedup_key="unique")
    assert store.add_event(e) is True
    assert store.add_event(e) is False

def test_application_upsert(tmp_path,monkeypatch):
    setup_db(tmp_path,monkeypatch)
    a=Application(id="a1",profile_id="p1",opportunity_id="o1",stage="Saved")
    store.upsert_application(a)
    a.stage="Preparing"; store.upsert_application(a)
    assert store.get_application("p1","o1").stage=="Preparing"
    assert len(store.list_applications("p1"))==1

def test_opportunity_versioning(tmp_path,monkeypatch):
    setup_db(tmp_path,monkeypatch)
    f=config.OPPORTUNITY_DIR/"m1.json"; f.write_text(json.dumps([opportunity().model_dump(mode="json")]))
    saved=store.save_opportunity(opportunity())
    assert saved.version==2
    assert store.get_opportunity("test-opp").version==2

def test_invalid_opportunity_json_skipped(tmp_path,monkeypatch):
    setup_db(tmp_path,monkeypatch)
    (config.OPPORTUNITY_DIR/"bad.json").write_text('{"not":"a list"}')
    assert store.load_opportunities()==[]


def test_reset_demo_preserves_registered_user_and_private_data(tmp_path, monkeypatch):
    setup_db(tmp_path, monkeypatch)
    monkeypatch.setattr(config, "DEMO_PROFILES", __import__("pathlib").Path(__file__).parents[1] / "data" / "demo_profiles.json")
    (config.OPPORTUNITY_DIR / "m1.json").write_text(json.dumps([
        opportunity("demo-opp-1").model_dump(mode="json"),
        opportunity("demo-opp-2").model_dump(mode="json"),
    ]), encoding="utf-8")
    from core.auth import hash_password
    uid = store.create_user("real@example.com", hash_password("test-password-long"), "Real Student")
    assert uid
    store.upsert_application(Application(id="real-app", profile_id=uid, opportunity_id="real-opp", stage="Saved"))
    event = Event(id="real-event", profile_id=uid, opportunity_id="real-opp", type="opportunity_opened", title="Private", detail="d", why_it_matters="w", next_action="n", dedup_key="real-event-key")
    assert store.add_event(event)

    store.reset_demo()

    assert store.get_user_by_email("real@example.com") is not None
    assert store.get_profile(uid) is not None
    assert len(store.list_applications(uid)) == 1
    assert len(store.list_events(uid)) == 1
    assert store.get_profile("demo-ayesha") is not None
    assert len(store.list_applications("demo-ayesha")) == 2
    assert len(store.list_events("demo-ayesha")) >= 1


def test_mark_event_read_is_scoped_to_signed_in_profile(tmp_path, monkeypatch):
    import streamlit as st
    setup_db(tmp_path, monkeypatch)
    own = Event(id="own", profile_id="p1", opportunity_id="o1", type="opportunity_opened", title="Own", detail="d", why_it_matters="w", next_action="n", dedup_key="own-key")
    other = Event(id="other", profile_id="p2", opportunity_id="o1", type="opportunity_opened", title="Other", detail="d", why_it_matters="w", next_action="n", dedup_key="other-key")
    store.add_event(own)
    store.add_event(other)
    st.session_state.clear()
    st.session_state["profile_id"] = "p1"
    st.session_state["user_id"] = "p1"
    store.mark_event_read("other")
    assert store.list_events("p2")[0].read is False
    store.mark_event_read("own")
    assert store.list_events("p1")[0].read is True


def test_first_database_initialization_seeds_complete_ayesha_demo(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "first-run.db")
    monkeypatch.setattr(config, "DEMO_PROFILES", __import__("pathlib").Path(__file__).parents[1] / "data" / "demo_profiles.json")
    monkeypatch.setattr(config, "OPPORTUNITY_DIR", tmp_path / "opps")
    config.OPPORTUNITY_DIR.mkdir()
    (config.OPPORTUNITY_DIR / "demo.json").write_text(
        json.dumps([opportunity("demo-opp-1").model_dump(mode="json"), opportunity("demo-opp-2").model_dump(mode="json")]),
        encoding="utf-8",
    )
    store.init_db()
    assert store.get_profile("demo-ayesha") is not None
    assert len(store.list_applications("demo-ayesha")) == 2
    assert len(store.list_events("demo-ayesha")) == 1
