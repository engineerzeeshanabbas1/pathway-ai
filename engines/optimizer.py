"""What-if simulation and opportunity-unlock ranking."""
from __future__ import annotations
from copy import deepcopy
from typing import Any
import re
from core import config, presentation
from core.models import EligibilityResult, Opportunity, Profile, SimulationResult, UnlockSuggestion
from engines.eligibility import evaluate_all

_ORDER = {"not_eligible": 0, "not_yet_eligible": 1, "needs_verification": 2, "eligible": 3}


def simulate(profile: Profile, opps: list[Opportunity], changes: dict) -> SimulationResult:
    """Evaluate a deep hypothetical copy; never mutate the saved profile."""
    before_results = evaluate_all(profile, opps)
    safe_changes = deepcopy(changes)
    for key in ("skills", "certificates", "completed_degrees", "experiences", "interests", "unverified_fields"):
        if key in safe_changes: safe_changes[key] = deepcopy(safe_changes[key])
    hypothetical = profile.model_copy(update=safe_changes, deep=True)
    after_results = evaluate_all(hypothetical, opps)
    before = {k: v.verdict for k, v in before_results.items()}
    after = {k: v.verdict for k, v in after_results.items()}
    improved = [k for k in before if _ORDER[after[k]] > _ORDER[before[k]]]
    worsened = [k for k in before if _ORDER[after[k]] < _ORDER[before[k]]]
    return SimulationResult(changes=deepcopy(changes), before=before, after=after, improved=improved, worsened=worsened)


def _candidate(req: Any, profile: Profile) -> tuple[dict[str, Any], str, int] | None:
    f, v = req.field, req.value
    if f == "language_test" and isinstance(v, dict) and v:
        test, score = sorted(v.items())[0]
        scores = dict(profile.language_scores); scores[test] = max(float(score), scores.get(test, float("-inf")))
        return {"language_scores": scores}, f"Meet the {test} language requirement", 8
    if f == "certificate":
        certs = list(profile.certificates)
        for item in v:
            if not any(str(item).casefold() in x.casefold() for x in certs): certs.append(str(item))
        return {"certificates": certs}, f"Add certificate: {', '.join(map(str, v))}", 6
    if f == "experience_months": return {"experience_months": max(profile.experience_months, int(v))}, f"Build {v} months of experience", 12
    if f == "cgpa":
        scale_match = re.search(r"[\d.]+", str(req.unit or ""))
        required_scale = float(scale_match.group()) if scale_match else profile.cgpa_scale
        if required_scale == profile.cgpa_scale:
            return {"cgpa": max(profile.cgpa or 0, float(v))}, f"Raise CGPA to {v} / {required_scale:g}", 16
    if f == "skill":
        skills = list(profile.skills)
        skills.extend(str(x) for x in v if not any(str(x).casefold() in y.casefold() for y in skills))
        return {"skills": skills}, f"Build skill: {', '.join(map(str, v))}", 6
    return None


def rank_unlocks(profile: Profile, opps: list[Opportunity], top_n: int = 5) -> list[UnlockSuggestion]:
    """Rank plausible single-step profile improvements by unlocked opportunities."""
    open_opps = [o for o in opps if o.deadline >= config.today()]
    current = evaluate_all(profile, open_opps)
    candidates: dict[str, tuple[dict[str, Any], str, int]] = {}
    for opp in open_opps:
        result = current[opp.id]
        if result.verdict == "eligible": continue
        for rr in result.results:
            if rr.status != "missing" or rr.classification != "mandatory" or rr.changeability != "addressable": continue
            req = next((r for r in opp.requirements if r.id == rr.requirement_id), None)
            if req is None: continue
            candidate = _candidate(req, profile)
            if candidate:
                changes, title, effort = candidate
                candidates.setdefault(repr(sorted(changes.items())), (changes, title, effort))
    suggestions = []
    for changes, title, effort in candidates.values():
        sim = simulate(profile, open_opps, changes)
        unlocks = [oid for oid, verdict in sim.after.items() if verdict == "eligible" and sim.before.get(oid) != "eligible"]
        near = [oid for oid, verdict in sim.after.items() if verdict in {"not_yet_eligible", "needs_verification"} and sim.before.get(oid) != "eligible"]
        if not unlocks and not near: continue
        score = (2 * len(unlocks) + len(near)) / max(1, effort)
        suggestions.append(UnlockSuggestion(title=title, changes=changes, unlocks=unlocks, near_misses=near, effort_weeks=effort, score=score))
    return sorted(suggestions, key=lambda x: (-x.score, -len(x.unlocks), x.title))[:max(0, top_n)]


def group_unseen(profile: Profile, opps: list[Opportunity], results: dict[str, EligibilityResult]) -> dict[str, list[str]]:
    """Group open opportunities by current eligibility distance."""
    groups = {"eligible_now": [], "one_step_away": [], "future_target": []}
    for opp in opps:
        if opp.deadline < config.today() or opp.id not in results: continue
        result = results[opp.id]
        gaps = [r for r in result.results if r.classification == "mandatory" and r.status in {"missing", "unverified"}]
        if not presentation.has_confirmed_deadline(opp):
            if result.verdict != "not_eligible": groups["future_target"].append(opp.id)
            continue
        if result.verdict == "eligible": groups["eligible_now"].append(opp.id)
        elif result.verdict in {"not_yet_eligible", "needs_verification"} and len(gaps) == 1: groups["one_step_away"].append(opp.id)
        elif result.verdict != "not_eligible": groups["future_target"].append(opp.id)
    return groups
