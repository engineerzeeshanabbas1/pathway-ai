"""REFERENCE implementation of engines/eligibility.py (contract sections 3 and 4). Member 2 may start from it,
must keep every behaviour, and must pass tools/conformance_eligibility.py. Pure Python, deterministic."""
import re
from datetime import date
from typing import Any
from core.models import (Condition, EligibilityResult, Opportunity, Profile, Requirement, RequirementResult)

DEFAULT_CHANGE = {"nationality": "unchangeable", "country_of_residence": "unchangeable", "degree_level": "unchangeable",
                  "field_of_study": "unchangeable", "age": "unchangeable", "completed_degree": "time", "semester": "time",
                  "graduation_window": "time", "cgpa": "addressable", "language_test": "addressable",
                  "experience_months": "addressable", "publications": "addressable", "certificate": "addressable",
                  "skill": "addressable", "documents": "addressable", "other": "addressable"}
PROFILE_FIELD = {"cgpa": "cgpa", "language_test": "language_scores", "nationality": "nationality",
                 "country_of_residence": "country_of_residence", "field_of_study": "field", "degree_level": "degree_level",
                 "experience_months": "experience_months", "publications": "publications", "certificate": "certificates",
                 "skill": "skills", "semester": "semester", "graduation_window": "expected_graduation", "age": "birth_year"}


def _n(x: Any) -> str:
    return str(x).strip().lower()


def _num(op: str, actual: float, value: Any) -> bool:
    if op == "gte": return actual >= value
    if op == "lte": return actual <= value
    if op == "between": return value[0] <= actual <= value[1]
    if op == "eq": return actual == value
    return False


def _check(p: Profile, field: str, op: str, value: Any, unit: str | None, as_of: date):
    """Return (status, evidence, explanation, changeability_override)."""
    if field in PROFILE_FIELD and PROFILE_FIELD[field] in p.unverified_fields:
        return "unverified", "Not confirmed", "You have not confirmed this profile field yet", None
    if op == "manual" or field in ("documents", "other"):
        return "unverified", "Cannot be checked automatically", f"Check yourself: {value}", None
    if field in ("nationality", "country_of_residence", "degree_level", "field_of_study"):
        actual = {"nationality": p.nationality, "country_of_residence": p.country_of_residence,
                  "degree_level": p.degree_level, "field_of_study": p.field}[field]
        vals = [_n(v) for v in value]
        ok = "any" in vals or _n(actual) in vals
        if op == "not_in": ok = "any" not in vals and _n(actual) not in vals
        return ("met" if ok else "missing"), str(actual), ("Matches the rule" if ok else f"Requires: {', '.join(map(str, value))}"), None
    if field == "completed_degree":
        ok = any(_n(d) in [_n(v) for v in value] for d in p.completed_degrees)
        return ("met" if ok else "missing"), ", ".join(p.completed_degrees) or "None", ("Completed degree found" if ok else f"Requires completed: {', '.join(value)}"), None
    if field == "cgpa":
        if p.cgpa is None: return "missing", "No CGPA on profile", "Add your CGPA to your profile", None
        m = re.search(r"[\d.]+", unit or "")
        scale = float(m.group()) if m else p.cgpa_scale
        if scale != p.cgpa_scale:
            return "unverified", f"CGPA {p.cgpa} / {p.cgpa_scale:g}", f"Provider uses scale {scale:g}; your CGPA is on scale {p.cgpa_scale:g}", None
        ok = _num(op, p.cgpa, value)
        return ("met" if ok else "missing"), f"CGPA {p.cgpa} / {p.cgpa_scale:g}", ("Meets the minimum" if ok else f"Minimum is {value} / {scale:g}"), None
    if field in ("semester", "experience_months", "publications"):
        actual = {"semester": p.semester, "experience_months": p.experience_months, "publications": p.publications}[field]
        if actual is None: return "missing", "Not on profile", f"Add your {field.replace('_', ' ')}", None
        ok = _num(op, actual, value)
        ov = None
        if not ok and field == "semester":
            hi = value[1] if op == "between" else (value if op == "lte" else None)
            ov = "unchangeable" if hi is not None and actual > hi else "time"
        return ("met" if ok else "missing"), str(actual), ("Meets the rule" if ok else f"Required: {op} {value}"), ov
    if field == "graduation_window":
        g = p.expected_graduation
        if g is None: return "missing", "No expected graduation date", "Add your expected graduation date", None
        s, e = date.fromisoformat(value[0]), date.fromisoformat(value[1])
        if s <= g <= e: return "met", g.isoformat(), "Within the window", None
        return "missing", g.isoformat(), f"Graduation must be between {value[0]} and {value[1]}", ("unchangeable" if g > e else "time")
    if field == "age":
        if p.birth_year is None: return "missing", "No birth year", "Add your birth year", None
        age = as_of.year - p.birth_year
        ok = _num(op, age, value)
        return ("met" if ok else "missing"), f"Age {age} at {as_of.isoformat()}", ("Within the age rule" if ok else f"Age rule: {op} {value}"), None
    if field == "language_test":
        mine = {_n(k): v for k, v in p.language_scores.items()}
        accepted = {_n(k): v for k, v in value.items()}
        shown = ", ".join(f"{k} {v:g}" for k, v in p.language_scores.items()) or "No language test"
        hit = [k for k, v in accepted.items() if k in mine and mine[k] >= v]
        if hit: return "met", shown, "An accepted test meets the minimum", None
        return "missing", shown, "Accepted: " + ", ".join(f"{k} {v:g}+" for k, v in value.items()), None
    if field in ("certificate", "skill"):
        pool = p.certificates if field == "certificate" else p.skills
        ok = any(_n(k) in _n(item) for k in value for item in pool)
        return ("met" if ok else "missing"), ", ".join(pool) or "None listed", ("Found a match" if ok else f"Needs one of: {', '.join(value)}"), None
    return "unverified", "Unknown rule type", "Rule cannot be evaluated automatically", None


def _applies(p: Profile, cond: Condition | None, as_of: date) -> bool:
    return cond is None or _check(p, cond.field, cond.operator, cond.value, None, as_of)[0] == "met"


def evaluate(profile: Profile, opp: Opportunity, as_of: date | None = None) -> EligibilityResult:
    as_of = as_of or opp.deadline
    results: list[RequirementResult] = []
    for r in opp.requirements:
        if r.approval_state != "approved": continue
        if not _applies(profile, r.applies_if, as_of):
            status, ev, ex, ov = "not_applicable", "Rule does not apply to you", "Its condition is not met by your profile", None
        else:
            status, ev, ex, ov = _check(profile, r.field, r.operator, r.value, r.unit, as_of)
        results.append(RequirementResult(requirement_id=r.id, status=status, classification=r.classification,
                                         description=r.description, source_quote=r.source_quote, evidence=ev, explanation=ex,
                                         changeability=r.changeability or ov or DEFAULT_CHANGE.get(r.field, "addressable")))
    mand = [x for x in results if x.classification == "mandatory" and x.status != "not_applicable"]
    met = [x for x in mand if x.status == "met"]
    missing = [x for x in mand if x.status == "missing"]
    unver = [x for x in mand if x.status == "unverified"]
    if missing:
        verdict = "not_eligible" if any(x.changeability == "unchangeable" for x in missing) else "not_yet_eligible"
    elif unver: verdict = "needs_verification"
    else: verdict = "eligible"
    pct = round(100 * len(met) / len(mand)) if mand else 0
    return EligibilityResult(opportunity_id=opp.id, profile_id=profile.id, verdict=verdict, results=results,
                             mandatory_total=len(mand), mandatory_met=len(met), readiness_pct=pct, as_of=as_of)


def evaluate_all(profile: Profile, opps: list[Opportunity]) -> dict[str, EligibilityResult]:
    return {o.id: evaluate(profile, o) for o in opps}
