"""Shared allowlist, limits and model validation for the feed pipeline."""
from __future__ import annotations
import hashlib, json, os
from pathlib import Path
from urllib.parse import urlparse
import yaml
from pydantic import BaseModel, ConfigDict, Field
from core.models import Opportunity

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "pipeline" / "sources.yaml"
IMPORTED_DIR = ROOT / "data" / "imported"
MAX_PAGE_BYTES = 1_000_000
MAX_TEXT_CHARS = 60_000
TIMEOUT_SECONDS = 20

class FeedCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    opportunity: Opportunity
    fetched_url: str
    deadline_quote: str = Field(min_length=8, max_length=1000)
    content_hash: str = Field(min_length=64, max_length=64)
    last_checked_utc: str


def settings() -> dict:
    cfg = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
    cfg["watch_list"] = _watch_urls_from_records()
    return cfg


def allowed_host(host: str, cfg: dict | None = None) -> bool:
    cfg = cfg or settings()
    host = (host or "").lower().rstrip(".")
    if not host:
        return False
    if any(host == d or host.endswith("." + d) for d in cfg["allowed_domains"]):
        return True
    return any(host.endswith(suffix) for suffix in cfg["allowed_suffixes"])


def validate_url(url: str, cfg: dict | None = None) -> bool:
    try:
        parsed = urlparse(url)
        return parsed.scheme == "https" and bool(parsed.hostname) and allowed_host(parsed.hostname, cfg)
    except Exception:
        return False


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()


def _watch_urls_from_records() -> list[str]:
    urls: set[str] = set()
    for path in sorted((ROOT / "data" / "opportunities").glob("*.json")):
        try:
            records = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(records, list):
                urls.update(str(x["official_url"]) for x in records if isinstance(x, dict) and x.get("official_url"))
        except (OSError, ValueError, TypeError):
            continue
    return sorted(urls)


def watch_urls() -> list[str]:
    return [u for u in settings()["watch_list"] if validate_url(u)]


def live_enabled() -> bool:
    return os.getenv("LIVE_FEED_ENABLED", "true").strip().lower() not in {"0", "false", "no", "off"}
