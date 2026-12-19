"""Tests for deterministic Trust Shield scoring."""
from datetime import date
from core.models import Opportunity, Requirement
from engines.trust import trust_report
from core import config


def make_opp(url="https://provider.example/apply", fee=False, checked=None, quote=True, deadline="2027-02-01"):
    requirements = []
    if quote:
        requirements = [Requirement(id="r1", opportunity_id="m3-test", field="other", operator="manual",
            value="condition", description="Condition", source_quote="Applicants must qualify.", last_verified=date(2026, 12, 18))]
    return Opportunity(id="m3-test", title="Test", provider="Provider", category="Scholarship", deadline=deadline,
        official_url=url, official_domain_note="Official provider domain", fee_required=fee,
        requirements=requirements, last_checked=checked or config.today())


def test_fee_and_http_reduce_score():
    report = trust_report(make_opp(url="http://provider.example", fee=True))
    assert report.score == 45
    assert any("application fee" in flag.lower() for flag in report.flags)
    assert any("HTTPS" in flag for flag in report.flags)


def test_stale_source_reduces_score():
    report = trust_report(make_opp(checked=date(2026, 11, 1)))
    assert report.score == 85
    assert report.badge == "Verified official"
    assert any("stale" in flag.lower() for flag in report.flags)


def test_clean_official_source():
    report = trust_report(make_opp())
    assert report.score == 100
    assert report.badge == "Verified official"
    assert len(report.positives) >= 4
