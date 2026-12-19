from datetime import date
from core.models import Opportunity, Profile, Requirement
from engines.eligibility import evaluate


def _profile(evidence=None):
    return Profile(
        id="p1", display_name="Student", nationality="Pakistan", country_of_residence="Pakistan",
        degree_level="Bachelor", field="Computer Science", requirement_evidence=evidence or {},
    )


def _opportunity():
    return Opportunity(
        id="manual-check", title="Manual check", provider="Provider", category="Scholarship",
        deadline=date(2027, 1, 1), official_url="https://example.org", last_checked=date(2026, 12, 19),
        requirements=[Requirement(
            id="manual-check-r1", opportunity_id="manual-check", field="other", operator="manual",
            value="Confirm a provider-specific condition", classification="mandatory",
            description="Confirm the provider-specific condition.", source_quote="The applicant must meet the condition.",
            last_verified=date(2026, 12, 19),
        )],
    )


def test_manual_requirement_stays_unverified_without_student_evidence():
    result = evaluate(_profile(), _opportunity())
    assert result.verdict == "needs_verification"
    assert result.results[0].status == "unverified"


def test_manual_requirement_can_be_marked_met_with_explicit_self_report():
    profile = _profile({"manual-check-r1": {"status": "met", "evidence": "I checked the provider condition and have the required record."}})
    result = evaluate(profile, _opportunity())
    assert result.verdict == "eligible"
    assert result.results[0].status == "met"
    assert "Self-reported" in result.results[0].evidence
    assert "not independently verified" in result.results[0].explanation


def test_manual_requirement_can_be_marked_missing_with_explicit_evidence():
    profile = _profile({"manual-check-r1": {"status": "missing", "evidence": "I do not currently meet this condition."}})
    result = evaluate(profile, _opportunity())
    assert result.verdict == "not_yet_eligible"
    assert result.results[0].status == "missing"


def test_short_or_invalid_attestation_does_not_satisfy_manual_rule():
    profile = _profile({"manual-check-r1": {"status": "met", "evidence": "yes"}})
    result = evaluate(profile, _opportunity())
    assert result.verdict == "needs_verification"
    assert result.results[0].status == "unverified"


def test_manual_evidence_change_triggers_an_eligibility_event():
    from engines.events import profile_change_events
    old = _profile()
    new = _profile({"manual-check-r1": {"status": "met", "evidence": "I checked the provider condition and have the required record."}})
    events = profile_change_events(old, new, [_opportunity()])
    assert len(events) == 1
    assert events[0].type == "newly_eligible"
    assert "needs_verification → eligible" in events[0].detail
