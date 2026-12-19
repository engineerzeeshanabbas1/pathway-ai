"""Deterministic fail-closed verification of extracted feed candidates."""
from __future__ import annotations
from urllib.parse import urlparse
import re
from pipeline.common import allowed_host, settings, validate_url
from core import config
from pipeline.fetch import fetch_page
from engines.trust import trust_report

EARLY_SENSITIVE_PATTERN = re.compile(r"(?:before|prior to|upfront|at registration|initial screening|to access (?:the )?application).{0,100}(?:passport|bank statement|credit card|payment details|national id|identity document)|(?:passport|bank statement|credit card|payment details|national id|identity document).{0,100}(?:before|prior to|upfront|at registration|initial screening|to access (?:the )?application)", re.I | re.S)

def _mandatory_signature(items: list[dict]) -> set[str]:
    return {str(x.get("source_quote", "")).strip() for x in items if isinstance(x, dict) and str(x.get("source_quote", "")).strip()}


def verify_candidate(candidate, second: dict | None, fetched_page: dict | None = None) -> tuple[bool, str]:
    cfg = settings()
    url = candidate.fetched_url
    if not validate_url(url, cfg):
        return False, "URL is not HTTPS on an allowed domain."
    parsed = urlparse(url)
    if not allowed_host(parsed.hostname or "", cfg):
        return False, "Provider domain is not allowlisted."
    page = fetched_page or fetch_page(url, cfg)
    if not page or page.get("url") != url:
        return False, "Provider page could not be fetched without a redirect."
    text = page.get("text", "")
    opp = candidate.opportunity
    if candidate.deadline_quote not in text:
        return False, "Deadline quote is not present verbatim."
    if opp.deadline <= config.today():
        return False, "Deadline is not in the future."
    for req in opp.requirements:
        if len(req.source_quote.strip()) < 8 or req.source_quote not in text:
            return False, "A requirement quote is missing, too short or not present verbatim."
    low = text.casefold()
    fee_signal = re.search(r"(?:application|processing|registration) fee.{0,45}(?:required|must|pay|charged|[$€£]\s?\d|\d+\s?(?:usd|eur|gbp))|(?:pay|charged|payment)\s+(?:an?\s+)?(?:application|processing|registration) fee", low)
    explicit_no_fee = re.search(r"(?:no|without|waived|free of)\s+(?:any\s+)?(?:application|processing|registration) fee", low)
    if opp.fee_required or (fee_signal and not explicit_no_fee):
        return False, "Potential application fee detected."
    if EARLY_SENSITIVE_PATTERN.search(text):
        return False, "Early sensitive-document request needs human review."
    if opp.provider.casefold() not in low:
        return False, "Provider identity could not be matched to the fetched page text."
    if not second or second.get("deadline") != opp.deadline.isoformat() or second.get("deadline_quote") not in text:
        return False, "Independent deadline extraction did not agree."
    first_mandatory = {r.source_quote for r in opp.requirements if r.classification == "mandatory"}
    if _mandatory_signature(second.get("mandatory_requirements", [])) != first_mandatory:
        return False, "Independent mandatory-requirement extraction did not agree."
    approved_copy = opp.model_copy(update={"last_checked": config.today(), "requirements": [r.model_copy(update={"approval_state": "approved"}) for r in opp.requirements]})
    trust = trust_report(approved_copy)
    if trust.flags:
        return False, "Existing Trust Shield checks failed: " + "; ".join(trust.flags)
    return True, "All deterministic, Trust Shield and independent extraction checks passed."
