"""Publish only fully verified opportunities to the isolated imported data folder."""
from __future__ import annotations
import json, logging, re
from pathlib import Path
from pipeline.common import FeedCandidate, IMPORTED_DIR

log = logging.getLogger(__name__)


def publish(candidate: FeedCandidate, verification_message: str) -> Path:
    if verification_message != "All deterministic, Trust Shield and independent extraction checks passed.":
        raise ValueError("Candidate has not passed verification.")
    IMPORTED_DIR.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9-]+", "-", candidate.opportunity.id.lower()).strip("-")[:80]
    if not slug:
        raise ValueError("Opportunity id is not a safe filename.")
    path = IMPORTED_DIR / f"{slug}.json"
    # Source/deadline verification is automatic; eligibility rules still require
    # an authenticated human curator decision under the PRD. Never convert an
    # LLM-extracted proposal into an approved rule during feed publication.
    proposed_opportunity = candidate.opportunity.model_copy(update={
        "requirements": [r.model_copy(update={"approval_state": "proposed"}) for r in candidate.opportunity.requirements]
    })
    payload = proposed_opportunity.model_dump(mode="json")
    payload["feed_metadata"] = {
        "trust_label": "Auto-verified", "deadline_quote": candidate.deadline_quote,
        "content_hash": candidate.content_hash, "last_checked_utc": candidate.last_checked_utc,
        "verified": True,
    }
    path.write_text(json.dumps([payload], ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("Published verified opportunity %s", candidate.opportunity.id)
    return path
