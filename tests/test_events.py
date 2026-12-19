"""Tests for Member 3 event generation."""
from __future__ import annotations
import sys, types
from datetime import date
from pathlib import Path

# M2 is built in parallel; provide a deterministic evaluator when running this member alone.
try:
    import engines.eligibility  # noqa: F401
except ImportError:
    fake = types.ModuleType("engines.eligibility")
    fake.evaluate = lambda profile, opp: None
    sys.modules["engines.eligibility"] = fake

from core.models import Opportunity, Profile, Requirement, EligibilityResult, RequirementResult
from engines import events


def profile(cgpa=2.5):
    return Profile(id="p1", display_name="Test", nationality="Pakistan", country_of_residence="Pakistan",
                   degree_level="Bachelor", field="Computer Science", cgpa=cgpa)


def opportunity(deadline="2027-01-30", version=1, value=3.0):
    oid = "m3-test"
    req = Requirement(id=oid+"-r1", opportunity_id=oid, field="cgpa", operator="gte", value=value,
        unit="scale 4.0", classification="mandatory", description="Minimum CGPA",
        source_quote="Minimum CGPA is required.", last_verified=date(2026, 12, 18))
    return Opportunity(id=oid, title="Test award", provider="Provider", category="Scholarship", deadline=deadline,
        official_url="https://provider.example/apply", official_domain_note="Official provider", requirements=[req],
        last_checked=date(2026, 12, 18), version=version)


def evaluator(profile, opp):
    met = profile.cgpa is not None and profile.cgpa >= opp.requirements[0].value
    status = "met" if met else "missing"
    verdict = "eligible" if met else "not_yet_eligible"
    item = RequirementResult(requirement_id=opp.requirements[0].id, status=status, classification="mandatory",
        description=opp.requirements[0].description, source_quote=opp.requirements[0].source_quote,
        evidence=str(profile.cgpa), explanation="CGPA checked", changeability="addressable")
    return EligibilityResult(opportunity_id=opp.id, profile_id=profile.id, verdict=verdict, results=[item],
        mandatory_total=1, mandatory_met=int(met), readiness_pct=100 if met else 0, as_of=date(2027, 1, 30))


def test_profile_change_newly_eligible_and_dedup_key_stable(monkeypatch):
    monkeypatch.setattr(events.eligibility, "evaluate", evaluator)
    old, new, opp = profile(2.5), profile(3.5), opportunity()
    first = events.profile_change_events(old, new, [opp])
    second = events.profile_change_events(old, new, [opp])
    assert len(first) == 1
    assert first[0].type == "newly_eligible"
    assert first[0].dedup_key == second[0].dedup_key


def test_unchanged_profile_emits_nothing(monkeypatch):
    monkeypatch.setattr(events.eligibility, "evaluate", evaluator)
    p = profile()
    assert events.profile_change_events(p, p.model_copy(update={"updated_at": p.updated_at}), [opportunity()]) == []


def test_rule_change_names_requirement(monkeypatch):
    monkeypatch.setattr(events.eligibility, "evaluate", evaluator)
    old, new = opportunity(value=3.0), opportunity(value=3.3, version=2)
    result = events.opportunity_change_events(old, new, [profile(3.2)])
    assert result
    assert any("Minimum CGPA changed from 3.0 to 3.3" in event.detail for event in result)


def test_deadline_event_window(monkeypatch):
    monkeypatch.setattr(events.config, "today", lambda: date(2026, 12, 18))
    monkeypatch.setattr(events.eligibility, "evaluate", evaluator)
    class Store:
        @staticmethod
        def list_events(profile_id): return []
        @staticmethod
        def list_applications(profile_id): return []
    monkeypatch.setitem(sys.modules, "core.store", Store)
    result = events.deadline_events(profile(2.5), [opportunity("2026-12-25")], days=14)
    assert len(result) == 1 and result[0].type == "deadline_approaching"
    assert events.deadline_events(profile(2.5), [opportunity("2027-02-01")], days=14) == []


def test_profile_change_emits_event_when_evidence_changes_but_verdict_does_not(monkeypatch):
    def same_verdict_evaluator(profile, opp):
        first = RequirementResult(requirement_id="r1", status="met", classification="mandatory",
            description="CGPA", source_quote="quote", evidence=str(profile.cgpa),
            explanation="checked", changeability="addressable")
        second = RequirementResult(requirement_id="r2", status="missing", classification="mandatory",
            description="Experience", source_quote="quote", evidence="0", explanation="gap",
            changeability="addressable")
        return EligibilityResult(opportunity_id=opp.id, profile_id=profile.id, verdict="not_yet_eligible",
            results=[first, second], mandatory_total=2, mandatory_met=1, readiness_pct=50, as_of=date(2027,1,30))
    monkeypatch.setattr(events.eligibility, "evaluate", same_verdict_evaluator)
    old, new, opp = profile(2.5), profile(2.8), opportunity()
    result = events.profile_change_events(old, new, [opp])
    assert len(result) == 1
    assert result[0].type == "verdict_changed"
    assert "evidence 2.5 → 2.8" in result[0].detail


def test_profile_change_rechecks_only_opportunities_using_changed_fields(monkeypatch):
    calls = []
    def tracked(profile, opp):
        calls.append(opp.id)
        return evaluator(profile, opp)
    monkeypatch.setattr(events.eligibility, "evaluate", tracked)
    cgpa_opp = opportunity()
    unrelated = Opportunity(
        id="unrelated", title="Unrelated", provider="Provider", category="Scholarship",
        deadline="2027-01-30", official_url="https://provider.example/apply",
        last_checked=date(2026, 12, 18), requirements=[Requirement(
            id="unrelated-r1", opportunity_id="unrelated", field="other", operator="manual",
            value="A condition", classification="mandatory", description="Manual condition",
            source_quote="The condition applies.", last_verified=date(2026, 12, 18),
        )],
    )
    events.profile_change_events(profile(2.5), profile(3.5), [cgpa_opp, unrelated])
    assert calls == [cgpa_opp.id, cgpa_opp.id]


def test_display_name_only_change_does_not_reevaluate_opportunities(monkeypatch):
    def should_not_run(*args):
        raise AssertionError("Unrelated profile edits must not re-evaluate eligibility")
    monkeypatch.setattr(events.eligibility, "evaluate", should_not_run)
    old = profile()
    new = old.model_copy(update={"display_name": "New Display Name"})
    assert events.profile_change_events(old, new, [opportunity()]) == []


def test_deadline_event_skips_planning_marker(monkeypatch):
    monkeypatch.setattr(events.config, "today", lambda: date(2026, 12, 18))
    class Store:
        @staticmethod
        def list_events(profile_id): return []
        @staticmethod
        def list_applications(profile_id): return []
    monkeypatch.setitem(sys.modules, "core.store", Store)
    marker = opportunity("2026-12-25")
    marker.description = "No universal deadline is published; the date field is a check date only."
    assert events.deadline_events(profile(), [marker], days=14) == []
