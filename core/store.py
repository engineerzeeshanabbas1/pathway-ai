"""SQLite persistence layer. Private records are always scoped to a profile id."""
from __future__ import annotations
import json, logging, os, re, sqlite3, uuid
from contextlib import contextmanager
from datetime import datetime
from urllib.parse import urlparse
from pathlib import Path
from core import config
from core.models import Profile, Opportunity, Event, Application
log = logging.getLogger(__name__)

@contextmanager
def _connect():
    Path(config.DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(config.DB_PATH), timeout=10)
    con.row_factory = sqlite3.Row
    try:
        with con:
            yield con
    finally:
        con.close()

def init_db() -> None:
    with _connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS profiles(id TEXT PRIMARY KEY, json TEXT NOT NULL, updated_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS opportunity_versions(id TEXT NOT NULL, version INTEGER NOT NULL, json TEXT NOT NULL, PRIMARY KEY(id,version));
        CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, profile_id TEXT NOT NULL, opportunity_id TEXT NOT NULL, dedup_key TEXT UNIQUE NOT NULL, json TEXT NOT NULL, read INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS applications(profile_id TEXT NOT NULL, opportunity_id TEXT NOT NULL, json TEXT NOT NULL, PRIMARY KEY(profile_id,opportunity_id));
        CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY AUTOINCREMENT, opportunity_id TEXT NOT NULL, profile_id TEXT NOT NULL, text TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS source_captures(id TEXT PRIMARY KEY, opportunity_id TEXT NOT NULL, source_url TEXT NOT NULL, text TEXT NOT NULL, captured_at TEXT NOT NULL, captured_by TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, display_name TEXT NOT NULL, failed_attempts INTEGER NOT NULL DEFAULT 0, locked_until TEXT);
        CREATE TABLE IF NOT EXISTS own_opportunities(profile_id TEXT NOT NULL, opportunity_id TEXT NOT NULL, json TEXT NOT NULL, created_at TEXT NOT NULL, PRIMARY KEY(profile_id,opportunity_id));
        CREATE TABLE IF NOT EXISTS feed_reports(opportunity_id TEXT NOT NULL, profile_id TEXT NOT NULL, text TEXT NOT NULL, created_at TEXT NOT NULL, PRIMARY KEY(opportunity_id,profile_id));
        CREATE TABLE IF NOT EXISTS hidden_feed(opportunity_id TEXT PRIMARY KEY, hidden_at TEXT NOT NULL, reason TEXT NOT NULL);
        """)
        count = c.execute("SELECT COUNT(*) FROM profiles").fetchone()[0]
    if count == 0:
        _seed_profiles()
        _seed_demo_extras()

def _seed_profiles():
    path = config.DEMO_PROFILES
    if not Path(path).exists(): return
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        for item in raw:
            try: save_profile(Profile.model_validate(item))
            except Exception: log.warning("Skipped invalid demo profile")
    except Exception: log.warning("Could not load demo profiles")

def reset_demo() -> None:
    """Restore synthetic demo records without touching registered accounts."""
    demo_ids = ("demo-ayesha", "demo-bilal", "demo-sara", "demo-daniel")
    with _connect() as c:
        c.execute("DELETE FROM events WHERE profile_id IN (?, ?, ?, ?)", demo_ids)
        c.execute("DELETE FROM applications WHERE profile_id IN (?, ?, ?, ?)", demo_ids)
        c.execute("DELETE FROM reports WHERE profile_id IN (?, ?, ?, ?)", demo_ids)
        c.execute("DELETE FROM own_opportunities WHERE profile_id IN (?, ?, ?, ?)", demo_ids)
        c.execute("DELETE FROM feed_reports WHERE profile_id IN (?, ?, ?, ?)", demo_ids)
        c.execute("DELETE FROM profiles WHERE id IN (?, ?, ?, ?)", demo_ids)
    _seed_profiles()
    _seed_demo_extras()

def _seed_demo_extras() -> None:
    # Avoid recursive initialization when tests or installations have no demo profile file.
    with _connect() as c:
        if not c.execute("SELECT 1 FROM profiles WHERE id='demo-ayesha'").fetchone():
            return
    # Populate the Ayesha demo with the minimum useful dashboard content.
    try:
        all_opps = load_opportunities()
        ayesha = get_profile("demo-ayesha")
        if ayesha:
            for i, stage in enumerate(("Saved", "Preparing")):
                if i < len(all_opps):
                    upsert_application(Application(
                        id=f"demo-app-{i}", profile_id=ayesha.id,
                        opportunity_id=all_opps[i].id, stage=stage,
                    ))
            event = None
            open_opps = [o for o in all_opps if o.deadline >= config.today()]
            try:
                from engines.events import deadline_events
                from engines.eligibility import evaluate
                for candidate in open_opps:
                    if evaluate(ayesha, candidate).verdict == "not_yet_eligible":
                        event = next(iter(deadline_events(ayesha, [candidate])), None)
                        if event:
                            break
            except Exception:
                # Engines may not be present until the other members' merge.
                event = None
            if event is None:
                event = Event(
                    id="demo-welcome", profile_id=ayesha.id,
                    opportunity_id=all_opps[0].id if all_opps else "welcome",
                    type="opportunity_opened", title="Welcome to Pathway AI",
                    detail="Your synthetic demo workspace is ready.",
                    why_it_matters="Explore opportunities and track your preparation.",
                    next_action="Review your profile and open the Radar.",
                    dedup_key="demo-ayesha:welcome",
                )
            add_event(event)
    except Exception:
        log.exception("Could not seed demo extras")

def list_profiles() -> list[Profile]:
    init_db()
    with _connect() as c: rows = c.execute("SELECT json FROM profiles ORDER BY id").fetchall()
    out=[]
    for row in rows:
        try: out.append(Profile.model_validate_json(row["json"]))
        except Exception: log.warning("Skipped invalid stored profile")
    return out

def get_profile(profile_id: str) -> Profile | None:
    init_db()
    with _connect() as c: row=c.execute("SELECT json FROM profiles WHERE id=?",(profile_id,)).fetchone()
    if not row: return None
    try: return Profile.model_validate_json(row["json"])
    except Exception: log.warning("Invalid stored profile"); return None

def save_profile(profile: Profile) -> None:
    profile.updated_at = datetime.utcnow()
    with _connect() as c:
        c.execute("INSERT INTO profiles(id,json,updated_at) VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET json=excluded.json,updated_at=excluded.updated_at",(profile.id,profile.model_dump_json(),profile.updated_at.isoformat()))

def load_opportunities() -> list[Opportunity]:
    init_db()
    found={}
    folder=Path(config.OPPORTUNITY_DIR)
    if folder.exists():
        for file in folder.glob("*.json"):
            try: raw=json.loads(file.read_text(encoding="utf-8"))
            except Exception: log.warning("Skipped invalid opportunity file: %s",file.name); continue
            if not isinstance(raw,list): log.warning("Skipped non-list opportunity file: %s",file.name); continue
            for item in raw:
                try:
                    opp=Opportunity.model_validate(item)
                    if opp.id not in found or opp.version>found[opp.id].version: found[opp.id]=opp
                except Exception: log.warning("Skipped invalid opportunity entry in %s",file.name)
    # Optional imported feed is isolated from curated records and fails closed without its key.
    feed_enabled = os.getenv("LIVE_FEED_ENABLED", "true").strip().lower() not in {"0", "false", "no", "off"}
    # Published feed snapshots are already verified artifacts. Display them
    # without requiring a live AI credential; only the refresh pipeline needs
    # GROQ_API_KEY. This keeps the core app useful during AI outages.
    if feed_enabled:
        imported_folder = config.DATA_DIR / "imported"
        if imported_folder.exists():
            for file in imported_folder.glob("*.json"):
                try: raw=json.loads(file.read_text(encoding="utf-8"))
                except Exception: log.warning("Skipped invalid imported opportunity file: %s",file.name); continue
                if not isinstance(raw,list): log.warning("Skipped non-list imported opportunity file: %s",file.name); continue
                for item in raw:
                    try:
                        if not isinstance(item,dict) or item.get("feed_metadata",{}).get("trust_label") != "Auto-verified":
                            continue
                        with _connect() as hidden_check:
                            if hidden_check.execute("SELECT 1 FROM hidden_feed WHERE opportunity_id=?", (item.get("id"),)).fetchone():
                                continue
                        opp=Opportunity.model_validate(item)
                        if opp.id not in found or opp.version>found[opp.id].version: found[opp.id]=opp
                    except Exception: log.warning("Skipped invalid imported opportunity entry in %s",file.name)
    with _connect() as c: rows=c.execute("SELECT id,version,json FROM opportunity_versions ORDER BY version").fetchall()
    for row in rows:
        try:
            opp=Opportunity.model_validate_json(row["json"])
            if opp.id not in found or opp.version>found[opp.id].version: found[opp.id]=opp
        except Exception: log.warning("Skipped invalid saved opportunity")
    return sorted(found.values(),key=lambda x:x.deadline)

def get_opportunity(opportunity_id: str) -> Opportunity | None:
    return next((o for o in load_opportunities() if o.id==opportunity_id),None)

def save_opportunity(opp: Opportunity) -> Opportunity:
    old=get_opportunity(opp.id)
    saved=opp.model_copy(deep=True); saved.version=(old.version+1 if old else max(1,opp.version))
    with _connect() as c: c.execute("INSERT OR REPLACE INTO opportunity_versions(id,version,json) VALUES(?,?,?)",(saved.id,saved.version,saved.model_dump_json()))
    return saved

def add_event(event: Event) -> bool:
    init_db()
    try:
        with _connect() as c: c.execute("INSERT INTO events(id,profile_id,opportunity_id,dedup_key,json,read,created_at) VALUES(?,?,?,?,?,?,?)",(event.id,event.profile_id,event.opportunity_id,event.dedup_key,event.model_dump_json(),int(event.read),event.created_at.isoformat()))
        return True
    except sqlite3.IntegrityError: return False

def list_events(profile_id: str, unread_only: bool = False) -> list[Event]:
    init_db()
    sql="SELECT json FROM events WHERE profile_id=?"
    args=[profile_id]
    if unread_only: sql+=" AND read=0"
    sql+=" ORDER BY created_at DESC"
    with _connect() as c: rows=c.execute(sql,args).fetchall()
    out=[]
    for r in rows:
        try: out.append(Event.model_validate_json(r["json"]))
        except Exception: log.warning("Skipped invalid event")
    return out

def mark_event_read(event_id: str) -> None:
    """Mark an event read only when it belongs to the signed-in profile."""
    try:
        import streamlit as st
        profile_id = st.session_state.get("profile_id")
        user_id = st.session_state.get("user_id")
    except Exception:
        profile_id = None
        user_id = None
    if not profile_id or not user_id or profile_id != user_id:
        return
    with _connect() as c:
        row = c.execute(
            "SELECT json FROM events WHERE id=? AND profile_id=?",
            (event_id, profile_id),
        ).fetchone()
        if row:
            try:
                event = Event.model_validate_json(row["json"])
                event.read = True
                c.execute(
                    "UPDATE events SET read=1,json=? WHERE id=? AND profile_id=?",
                    (event.model_dump_json(), event_id, profile_id),
                )
            except Exception:
                log.warning("Could not mark event read")

def upsert_application(app: Application) -> None:
    app.updated_at=datetime.utcnow()
    with _connect() as c: c.execute("INSERT INTO applications(profile_id,opportunity_id,json) VALUES(?,?,?) ON CONFLICT(profile_id,opportunity_id) DO UPDATE SET json=excluded.json",(app.profile_id,app.opportunity_id,app.model_dump_json()))

def list_applications(profile_id: str) -> list[Application]:
    with _connect() as c: rows=c.execute("SELECT json FROM applications WHERE profile_id=? ORDER BY rowid",(profile_id,)).fetchall()
    out=[]
    for r in rows:
        try: out.append(Application.model_validate_json(r["json"]))
        except Exception: log.warning("Skipped invalid application")
    return out

def get_application(profile_id: str, opportunity_id: str) -> Application | None:
    with _connect() as c: row=c.execute("SELECT json FROM applications WHERE profile_id=? AND opportunity_id=?",(profile_id,opportunity_id)).fetchone()
    if not row: return None
    try: return Application.model_validate_json(row["json"])
    except Exception: return None

def add_report(opportunity_id: str, profile_id: str, text: str) -> None:
    with _connect() as c: c.execute("INSERT INTO reports(opportunity_id,profile_id,text,created_at) VALUES(?,?,?,?)",(opportunity_id,profile_id,text[:4000],datetime.utcnow().isoformat()))

def create_user(email: str, password_hash: str, display_name: str) -> str | None:
    import secrets
    uid="user-"+secrets.token_urlsafe(12)
    profile=Profile(id=uid,display_name=display_name,nationality="",country_of_residence="",degree_level="Bachelor",field="Any")
    try:
        with _connect() as c:
            c.execute("INSERT INTO users(id,email,password_hash,display_name) VALUES(?,?,?,?)",(uid,email,password_hash,display_name))
            c.execute("INSERT INTO profiles(id,json,updated_at) VALUES(?,?,?)",(uid,profile.model_dump_json(),profile.updated_at.isoformat()))
        return uid
    except sqlite3.IntegrityError: return None

def get_user_by_email(email: str) -> dict | None:
    with _connect() as c: row=c.execute("SELECT id,email,password_hash,failed_attempts,locked_until FROM users WHERE email=?",(email,)).fetchone()
    return dict(row) if row else None

def set_login_state(user_id: str, failed_attempts: int, locked_until: str | None) -> None:
    with _connect() as c: c.execute("UPDATE users SET failed_attempts=?,locked_until=? WHERE id=?",(failed_attempts,locked_until,user_id))

def delete_user_data(user_id: str) -> None:
    with _connect() as c:
        c.execute("DELETE FROM events WHERE profile_id=?",(user_id,)); c.execute("DELETE FROM applications WHERE profile_id=?",(user_id,))
        c.execute("DELETE FROM reports WHERE profile_id=?",(user_id,)); c.execute("DELETE FROM own_opportunities WHERE profile_id=?",(user_id,)); c.execute("DELETE FROM feed_reports WHERE profile_id=?",(user_id,)); c.execute("DELETE FROM profiles WHERE id=?",(user_id,))
        c.execute("DELETE FROM users WHERE id=?",(user_id,))

def save_source_capture(opportunity_id: str, source_url: str, text: str, captured_by: str) -> str:
    """Persist a curator-confirmed official source capture for audit and offline retrieval."""
    parsed = urlparse((source_url or "").strip())
    content = (text or "").strip()
    if not opportunity_id.strip() or parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("A valid HTTPS source URL and opportunity are required.")
    if not content or len(content) > 6000:
        raise ValueError("Source text must contain 1–6,000 characters.")
    if not captured_by.strip():
        raise ValueError("An authenticated curator identity is required.")
    init_db()
    capture_id = "src-" + uuid.uuid4().hex
    with _connect() as c:
        c.execute(
            "INSERT INTO source_captures(id,opportunity_id,source_url,text,captured_at,captured_by) VALUES(?,?,?,?,?,?)",
            (capture_id, opportunity_id, source_url.strip(), content, datetime.utcnow().isoformat(), captured_by),
        )
    try:
        from rag.retriever import invalidate_cache
        invalidate_cache()
    except Exception:
        pass
    return capture_id


def list_source_captures(opportunity_id: str | None = None) -> list[dict]:
    """List curator source captures; callers must already be inside the curator or retrieval path."""
    init_db()
    sql = "SELECT id,opportunity_id,source_url,text,captured_at,captured_by FROM source_captures"
    args: tuple = ()
    if opportunity_id:
        sql += " WHERE opportunity_id=?"
        args = (opportunity_id,)
    sql += " ORDER BY captured_at DESC"
    with _connect() as c:
        rows = c.execute(sql, args).fetchall()
    return [dict(row) for row in rows]


def list_reports() -> list[dict]:
    with _connect() as c: rows=c.execute("SELECT opportunity_id,profile_id,text,created_at FROM reports ORDER BY created_at DESC").fetchall()
    return [dict(r) for r in rows]


def save_own_opportunity(profile_id: str, opportunity: Opportunity) -> None:
    """Save a student-owned opportunity privately to that signed-in profile."""
    if not profile_id or not opportunity.id.startswith(f"own-{profile_id}-"):
        raise PermissionError("Private opportunity ownership check failed.")
    validated = Opportunity.model_validate(opportunity.model_dump())
    init_db()
    with _connect() as c:
        c.execute("INSERT INTO own_opportunities(profile_id,opportunity_id,json,created_at) VALUES(?,?,?,?) ON CONFLICT(profile_id,opportunity_id) DO UPDATE SET json=excluded.json", (profile_id, validated.id, validated.model_dump_json(), datetime.utcnow().isoformat()))


def list_own_opportunities(profile_id: str) -> list[Opportunity]:
    """Return only opportunities owned by the requested signed-in profile."""
    if not profile_id:
        return []
    init_db()
    with _connect() as c:
        rows = c.execute("SELECT json FROM own_opportunities WHERE profile_id=? ORDER BY created_at DESC", (profile_id,)).fetchall()
    out = []
    for row in rows:
        try:
            out.append(Opportunity.model_validate_json(row["json"]))
        except Exception:
            log.warning("Skipped invalid private opportunity")
    return out


def get_feed_metadata(opportunity_id: str) -> dict:
    """Read non-sensitive metadata for an imported feed record by its validated id."""
    if not opportunity_id or not re.fullmatch(r"[a-z0-9-]{1,100}", opportunity_id):
        return {}
    folder = config.DATA_DIR / "imported"
    if not folder.exists():
        return {}
    for file in folder.glob("*.json"):
        try:
            records = json.loads(file.read_text(encoding="utf-8"))
            for item in records if isinstance(records, list) else []:
                if isinstance(item, dict) and item.get("id") == opportunity_id:
                    return item.get("feed_metadata", {}) if isinstance(item.get("feed_metadata"), dict) else {}
        except Exception:
            continue
    return {}


def report_imported_opportunity(profile_id: str, opportunity_id: str, text: str) -> int:
    """Count one report per account; hide an imported item at three distinct reports."""
    if not profile_id or not opportunity_id or not re.fullmatch(r"[a-z0-9-]{1,100}", opportunity_id):
        raise ValueError("A valid signed-in account and feed item are required.")
    if not text or len(text.strip()) < 3:
        raise ValueError("Please describe the problem briefly.")
    if not get_feed_metadata(opportunity_id):
        raise ValueError("This is not an imported feed item.")
    init_db()
    with _connect() as c:
        c.execute("INSERT OR IGNORE INTO feed_reports(opportunity_id,profile_id,text,created_at) VALUES(?,?,?,?)", (opportunity_id, profile_id, text.strip()[:1000], datetime.utcnow().isoformat()))
        count = c.execute("SELECT COUNT(*) FROM feed_reports WHERE opportunity_id=?", (opportunity_id,)).fetchone()[0]
        if count >= 3:
            c.execute("INSERT OR REPLACE INTO hidden_feed(opportunity_id,hidden_at,reason) VALUES(?,?,?)", (opportunity_id, datetime.utcnow().isoformat(), "Three distinct account reports"))
    return count


def feed_last_refreshed() -> str | None:
    """Return the newest successful imported-feed check timestamp, if present."""
    folder = config.DATA_DIR / "imported"
    latest = None
    marker = folder / ".last_refreshed"
    if marker.is_file():
        try:
            value = marker.read_text(encoding="utf-8").strip()
            if value:
                latest = value
        except OSError:
            pass
    if not folder.exists():
        return latest
    for file in folder.glob("*.json"):
        try:
            records = json.loads(file.read_text(encoding="utf-8"))
            for item in records if isinstance(records, list) else []:
                meta = item.get("feed_metadata", {}) if isinstance(item, dict) else {}
                value = meta.get("last_checked_utc") if isinstance(meta, dict) else None
                if isinstance(value, str) and (latest is None or value > latest):
                    latest = value
        except Exception:
            continue
    return latest
