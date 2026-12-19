"""Create profile, opportunity, and deadline change events."""
from __future__ import annotations
from uuid import uuid4
from datetime import timedelta
from core import config, presentation
from core.models import Event, Opportunity, Profile
from engines import eligibility


def _dump(model):
    return model.model_dump(mode="python")


def _verdict(profile: Profile, opp: Opportunity):
    return eligibility.evaluate(profile, opp).verdict


def _result_map(result):
    return {r.requirement_id: r for r in result.results}


def _flips(old_result, new_result):
    a, b = _result_map(old_result), _result_map(new_result)
    parts = []
    for rid in sorted(set(a) | set(b)):
        before, after = a.get(rid), b.get(rid)
        if (before is None or after is None or before.status != after.status
                or before.evidence != after.evidence):
            item = after or before
            parts.append(f"{item.description}: {(before.status if before else 'absent')} → {(after.status if after else 'absent')}; evidence {(before.evidence if before else 'absent')} → {(after.evidence if after else 'absent')}")
    return "; ".join(parts) or "Eligibility verdict changed."


def _event(profile_id, opp_id, event_type, title, detail, why, action, dedup):
    return Event(id=uuid4().hex, profile_id=profile_id, opportunity_id=opp_id, type=event_type,
                 title=title, detail=detail, why_it_matters=why, next_action=action, dedup_key=dedup)


def profile_change_events(old: Profile, new: Profile, opps: list[Opportunity]) -> list[Event]:
    """Re-evaluate only opportunities whose rules reference changed profile facts."""
    old_data = old.model_dump(exclude={"updated_at"})
    new_data = new.model_dump(exclude={"updated_at"})
    if old_data == new_data:
        return []

    changed_profile_fields = {
        key for key in set(old_data) | set(new_data)
        if key not in {"requirement_evidence", "unverified_fields"} and old_data.get(key) != new_data.get(key)
    }
    changed_profile_fields.update(set(old.unverified_fields) ^ set(new.unverified_fields))
    if "cgpa_scale" in changed_profile_fields:
        changed_profile_fields.add("cgpa")
    old_evidence = old.requirement_evidence or {}
    new_evidence = new.requirement_evidence or {}
    changed_requirement_ids = {
        key for key in set(old_evidence) | set(new_evidence)
        if old_evidence.get(key) != new_evidence.get(key)
    }
    field_to_profile = {
        "nationality": "nationality", "country_of_residence": "country_of_residence",
        "degree_level": "degree_level", "completed_degree": "completed_degrees",
        "field_of_study": "field", "cgpa": "cgpa", "semester": "semester",
        "graduation_window": "expected_graduation", "age": "birth_year",
        "language_test": "language_scores", "experience_months": "experience_months",
        "publications": "publications", "certificate": "certificates", "skill": "skills",
    }

    def affected(opp: Opportunity) -> bool:
        for req in opp.requirements:
            if req.id in changed_requirement_ids:
                return True
            if field_to_profile.get(req.field) in changed_profile_fields:
                return True
            if req.applies_if and field_to_profile.get(req.applies_if.field) in changed_profile_fields:
                return True
        return False

    events = []
    for opp in opps:
        if opp.deadline < config.today() or not affected(opp):
            continue
        try:
            before = eligibility.evaluate(old, opp)
            after = eligibility.evaluate(new, opp)
        except Exception:
            continue
        detail_changes = _flips(before, after)
        if before.verdict == after.verdict and detail_changes == "Eligibility verdict changed.":
            continue
        kind = ("newly_eligible" if after.verdict == "eligible" else
                "eligibility_lost" if before.verdict == "eligible" else "verdict_changed")
        missing = next((r.description for r in after.results if r.status in {"missing", "unverified"} and r.classification == "mandatory"), None)
        action = "Open the Evidence Ledger and review your requirements." if after.verdict == "eligible" else (missing or "Review the opportunity requirements and update your profile.")
        events.append(_event(new.id, opp.id, kind,
            f"You are now eligible for {opp.title}" if kind == "newly_eligible" else f"Your eligibility changed for {opp.title}",
            f"{before.verdict} → {after.verdict}. {detail_changes}",
            "Your profile update changed how this opportunity evaluates your application.", action,
            f"{new.id}:{opp.id}:{kind}:{before.verdict}->{after.verdict}"))
    return events


def opportunity_change_events(old: Opportunity, new: Opportunity, profiles: list[Profile]) -> list[Event]:
    """Emit one rule/deadline change event per affected profile and event type."""
    events = []
    old_reqs = {r.id: r for r in old.requirements}
    new_reqs = {r.id: r for r in new.requirements}
    changes = []
    for rid in sorted(set(old_reqs) | set(new_reqs)):
        a, b = old_reqs.get(rid), new_reqs.get(rid)
        if a is None:
            changes.append(f"Requirement added: {b.description}")
        elif b is None:
            changes.append(f"Requirement removed: {a.description}")
        elif (a.value, a.operator, a.classification, a.description, a.source_quote,
              a.approval_state, a.changeability, a.applies_if) != (
              b.value, b.operator, b.classification, b.description, b.source_quote,
              b.approval_state, b.changeability, b.applies_if):
            if (a.value, a.operator, a.classification) != (b.value, b.operator, b.classification):
                changes.append(f"{a.description} changed from {a.value} to {b.value}")
            else:
                changes.append(f"Requirement evidence, wording or approval changed: {a.description}")
    for profile in profiles:
        if old.deadline != new.deadline:
            events.append(_event(profile.id, new.id, "deadline_changed", f"Deadline changed for {new.title}",
                f"Deadline changed from {old.deadline.isoformat()} to {new.deadline.isoformat()}.",
                "Your application timeline may need to change.", "Review your application plan and calendar.",
                f"{profile.id}:{new.id}:deadline_changed:v{old.version}->v{new.version}"))
        if changes:
            try:
                before, after = eligibility.evaluate(profile, old), eligibility.evaluate(profile, new)
                detail = "; ".join(changes) + f". Verdict: {before.verdict} → {after.verdict}."
                kind = "newly_eligible" if before.verdict != "eligible" and after.verdict == "eligible" else "eligibility_lost" if before.verdict == "eligible" and after.verdict != "eligible" else "requirement_changed"
            except Exception:
                detail, kind = "; ".join(changes), "requirement_changed"
            events.append(_event(profile.id, new.id, kind, f"Requirements changed for {new.title}", detail,
                "The provider changed or clarified its eligibility rules.", "Recheck each changed requirement and your supporting evidence.",
                f"{profile.id}:{new.id}:requirement_changed:v{old.version}->v{new.version}"))
    return events


def deadline_events(profile: Profile, opps: list[Opportunity], days: int = 14) -> list[Event]:
    """Create approaching-deadline events for relevant open opportunities."""
    today = config.today()
    from core import store
    existing = set()
    try:
        existing = {e.dedup_key for e in store.list_events(profile.id)}
    except Exception:
        pass
    events = []
    for opp in opps:
        if not presentation.has_confirmed_deadline(opp):
            continue
        remaining = (opp.deadline - today).days
        if remaining < 0 or remaining > max(0, days):
            continue
        relevant = False
        try:
            relevant = any(a.opportunity_id == opp.id for a in store.list_applications(profile.id))
        except Exception:
            pass
        if not relevant:
            try:
                relevant = _verdict(profile, opp) in {"eligible", "not_yet_eligible", "needs_verification"}
            except Exception:
                continue
        key = f"{profile.id}:{opp.id}:deadline_approaching:{opp.deadline.isoformat()}"
        if relevant and key not in existing:
            events.append(_event(profile.id, opp.id, "deadline_approaching", f"Deadline approaching: {opp.title}",
                f"The deadline is {opp.deadline.isoformat()} ({opp.timezone}; {remaining} days remaining).",
                "There is limited time left to complete and submit your application.",
                "Open the opportunity and review your remaining checklist.", key))
    return events
