"""Deterministic trust checks for opportunity listings."""
from urllib.parse import urlparse
from core import config, presentation
from core.models import Opportunity, TrustReport

_FREE_HOSTS = ("blogspot.", "wixsite.", "weebly.", "github.io", "linktr.ee", "wordpress.com")


def trust_report(opp: Opportunity) -> TrustReport:
    """Score source provenance and freshness without making eligibility claims."""
    score, flags, positives = 100, [], []
    host = (urlparse(opp.official_url).hostname or "").lower()
    if any(x in host for x in _FREE_HOSTS) or not opp.official_domain_note.strip():
        score -= 10
        flags.append("Official domain could not be established from the listing metadata.")
    else:
        positives.append("Provider domain is identified as official.")
    if urlparse(opp.official_url).scheme.lower() != "https":
        score -= 25
        flags.append("The official URL does not use HTTPS.")
    else:
        positives.append("Official URL uses HTTPS.")
    if opp.fee_required:
        score -= 30
        flags.append("Charges an application fee. Official scholarships rarely do")
    else:
        positives.append("No application fee is recorded.")
    age = (config.today() - opp.last_checked).days
    if age > config.STALE_AFTER_DAYS:
        score -= 15
        flags.append(f"Source check is stale ({age} days old).")
    else:
        positives.append("Source check is within the freshness window.")
    approved = [r for r in opp.requirements if r.approval_state == "approved" and r.source_quote.strip()]
    if not approved:
        score -= 20
        flags.append("No approved requirements have supporting source quotes.")
    else:
        positives.append(f"{len(approved)} approved requirement(s) include source quotes.")
    if presentation.has_confirmed_deadline(opp) and opp.deadline < config.today():
        flags.append("Opportunity deadline has passed.")
    score = max(0, min(100, score))
    badge = "Verified official" if score >= 80 else "Check source" if score >= 50 else "Caution"
    return TrustReport(opportunity_id=opp.id, badge=badge, score=score, flags=flags, positives=positives)
