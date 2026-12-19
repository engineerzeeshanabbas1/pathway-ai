"""Orchestrate bounded discovery, extraction, verification and self-cleaning."""
from __future__ import annotations
import json, logging, os
from datetime import datetime, timezone
from urllib.parse import urlparse
from pathlib import Path
from pipeline.common import IMPORTED_DIR, live_enabled, settings
from core import config
from pipeline.fetch import run_fetch, fetch_page, domain_key
from pipeline.extract import extract_candidate, independent_check
from pipeline.verify import verify_candidate
from pipeline.publish import publish

log = logging.getLogger(__name__)


def _existing() -> dict[str, dict]:
    found = {}
    if not IMPORTED_DIR.exists():
        return found
    for path in IMPORTED_DIR.glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            for item in data if isinstance(data, list) else []:
                if isinstance(item, dict) and item.get("id"):
                    found[item["id"]] = {"path": path, "item": item}
        except (OSError, ValueError):
            log.warning("Skipped malformed imported file %s", path.name)
    return found


def _curated_ids() -> set[str]:
    ids = set()
    from pipeline.common import ROOT
    for path in (ROOT / "data" / "opportunities").glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            ids.update(str(item["id"]) for item in data if isinstance(item, dict) and item.get("id"))
        except (OSError, ValueError, TypeError):
            continue
    return ids


def is_duplicate(candidate, existing: dict[str, dict]) -> bool:
    """Detect repeated opportunity IDs and unchanged fetched-page hashes."""
    for record in existing.values():
        metadata = record["item"].get("feed_metadata", {})
        if record["item"].get("id") == candidate.opportunity.id or metadata.get("content_hash") == candidate.content_hash:
            return True
    return False


def _write_refresh_timestamp() -> None:
    IMPORTED_DIR.mkdir(parents=True, exist_ok=True)
    (IMPORTED_DIR / ".last_refreshed").write_text(datetime.now(timezone.utc).isoformat(), encoding="utf-8")


def run_pipeline() -> dict[str, int]:
    if not live_enabled():
        log.info("LIVE_FEED_ENABLED is false; live feed pipeline disabled.")
        return {"fetched": 0, "published": 0, "hidden": 0}
    if not os.getenv("GROQ_API_KEY"):
        log.info("GROQ_API_KEY is unset; extraction and publishing skipped. Curated opportunities remain available.")
        return {"fetched": 0, "published": 0, "hidden": 0}

    existing = _existing()
    curated_ids = _curated_ids()
    pages = run_fetch()
    by_url = {p["url"]: p for p in pages}
    page_counts = {}
    for page in pages:
        host = domain_key(urlparse(page["url"]).hostname or "")
        page_counts[host] = page_counts.get(host, 0) + 1
    max_per_domain = settings()["discovery"]["max_pages_per_domain_per_run"]
    published = hidden = 0

    # Revalidate prior feed items on every scheduled run; expired/gone/changed items are never left stale.
    for opportunity_id, record in list(existing.items()):
        item, path = record["item"], record["path"]
        metadata = item.get("feed_metadata", {})
        if item.get("deadline") and item["deadline"] <= config.today().isoformat():
            path.unlink(missing_ok=True); hidden += 1; continue
        url = item.get("official_url", "")
        page = by_url.get(url)
        if page is None:
            host = domain_key(urlparse(url).hostname or "")
            if page_counts.get(host, 0) >= max_per_domain:
                continue
            page = fetch_page(url)
            if page:
                page_counts[host] = page_counts.get(host, 0) + 1
        if not page:
            path.unlink(missing_ok=True); hidden += 1; continue
        from pipeline.common import content_hash
        if metadata.get("content_hash") != content_hash(page["text"]):
            candidate = extract_candidate(page)
            if candidate:
                second = independent_check(candidate, page["text"])
                ok, reason = verify_candidate(candidate, second, page)
                if ok:
                    publish(candidate, reason); published += 1
                else:
                    path.unlink(missing_ok=True); hidden += 1
            else:
                path.unlink(missing_ok=True); hidden += 1

    existing = _existing()
    max_new = 20
    for page in pages:
        if published >= max_new:
            break
        candidate = extract_candidate(page)
        if not candidate:
            continue
        if candidate.opportunity.id in curated_ids or is_duplicate(candidate, existing):
            continue
        second = independent_check(candidate, page["text"])
        ok, reason = verify_candidate(candidate, second, page)
        if not ok:
            log.info("Candidate held back: %s", reason)
            continue
        publish(candidate, reason)
        published += 1
    _write_refresh_timestamp()
    return {"fetched": len(pages), "published": published, "hidden": hidden}

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    print(json.dumps(run_pipeline(), sort_keys=True))
