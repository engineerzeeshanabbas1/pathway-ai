"""Usage: python tools/conformance_eligibility.py <repo_folder>   (folder containing core/ and engines/eligibility.py)
Golden tests every eligibility engine must pass."""
import sys
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()))
from core.models import Opportunity, Profile, Requirement
from engines.eligibility import evaluate

D = date(2026, 12, 1)
def R(i, field, op, value, cls="mandatory", unit=None, applies_if=None, state="approved", ch=None):
    return Requirement(id=f"o-r{i}", opportunity_id="o", field=field, operator=op, value=value, unit=unit, classification=cls,
                       description=f"rule {i}", source_quote="quote", applies_if=applies_if, approval_state=state, changeability=ch, last_verified=D)
def O(*reqs, deadline=date(2027, 3, 1)):
    return Opportunity(id="o", title="T", provider="P", category="Scholarship", deadline=deadline, official_url="https://x.org",
                       requirements=list(reqs), last_checked=D)
def P(**kw):
    base = dict(id="p", display_name="D", nationality="Pakistan", country_of_residence="Pakistan", degree_level="Master", field="Computer Science",
                cgpa=3.4, cgpa_scale=4.0, language_scores={"IELTS": 7.0}, experience_months=6, birth_year=2000)
    base.update(kw); return Profile(**base)
BASE = [R(1, "nationality", "in", ["Pakistan", "India"]), R(2, "degree_level", "in", ["Master"]), R(3, "cgpa", "gte", 3.0, unit="scale 4.0"),
        R(4, "language_test", "gte", {"IELTS": 6.5, "TOEFL": 80}), R(5, "experience_months", "gte", 12, cls="preferred"),
        R(6, "documents", "manual", "Two recommendation letters", cls="preferred")]
def stat(res, rid): return next(x.status for x in res.results if x.requirement_id == rid)

def test_all():
    r = evaluate(P(), O(*BASE)); assert r.verdict == "eligible" and r.readiness_pct == 100 and r.mandatory_total == 4          # A
    assert stat(r, "o-r5") == "missing" and stat(r, "o-r6") == "unverified"                                                  # F preferred never changes verdict
    r = evaluate(P(language_scores={}), O(*BASE)); assert r.verdict == "not_yet_eligible" and stat(r, "o-r4") == "missing" and r.readiness_pct == 75  # B
    r = evaluate(P(language_scores={"IELTS": 6.0}), O(*BASE)); assert stat(r, "o-r4") == "missing"
    r = evaluate(P(language_scores={"TOEFL": 90}), O(*BASE)); assert stat(r, "o-r4") == "met"
    r = evaluate(P(nationality="Nigeria"), O(*BASE)); assert r.verdict == "not_eligible" and stat(r, "o-r1") == "missing"        # C
    r = evaluate(P(cgpa=8.1, cgpa_scale=10.0), O(*BASE)); assert stat(r, "o-r3") == "unverified" and r.verdict == "needs_verification"  # D
    r = evaluate(P(cgpa=None), O(*BASE)); assert stat(r, "o-r3") == "missing" and r.verdict == "not_yet_eligible"             # E
    r = evaluate(P(cgpa=2.9), O(*BASE)); assert stat(r, "o-r3") == "missing" and r.verdict == "not_yet_eligible"
    r = evaluate(P(unverified_fields=["cgpa"]), O(*BASE)); assert stat(r, "o-r3") == "unverified"                             # J
    from core.models import Condition
    cond = R(7, "age", "lte", 30, applies_if=Condition(field="nationality", operator="in", value=["India"]))
    r = evaluate(P(birth_year=1980), O(*BASE, cond)); assert stat(r, "o-r7") == "not_applicable" and r.verdict == "eligible" and r.mandatory_total == 4  # G
    r = evaluate(P(birth_year=1996), O(R(1, "age", "lte", 30))); assert r.verdict == "not_eligible"                           # I age at deadline 2027: 31
    r = evaluate(P(birth_year=1997), O(R(1, "age", "lte", 30))); assert r.verdict == "eligible"
    r = evaluate(P(), O(*BASE, R(8, "certificate", "contains_any", ["AWS"], state="proposed"))); assert r.verdict == "eligible" and all(x.requirement_id != "o-r8" for x in r.results)  # H
    r = evaluate(P(certificates=["AWS Cloud Practitioner"]), O(R(1, "certificate", "contains_any", ["aws"]))); assert r.verdict == "eligible"
    r = evaluate(P(), O(R(1, "certificate", "contains_any", ["aws"]))); assert r.verdict == "not_yet_eligible"
    r = evaluate(P(), O(R(1, "other", "manual", "Must be in good standing"))); assert r.verdict == "needs_verification"
    r = evaluate(P(expected_graduation=date(2027, 6, 1)), O(R(1, "graduation_window", "between", ["2027-01-01", "2027-12-31"]))); assert r.verdict == "eligible"
    r = evaluate(P(expected_graduation=date(2029, 6, 1)), O(R(1, "graduation_window", "between", ["2027-01-01", "2027-12-31"]))); assert r.verdict == "not_eligible"
    r = evaluate(P(semester=3), O(R(1, "semester", "gte", 5))); assert r.verdict == "not_yet_eligible"
    r = evaluate(P(semester=9), O(R(1, "semester", "between", [3, 6]))); assert r.verdict == "not_eligible"
    r = evaluate(P(field="Law"), O(R(1, "field_of_study", "in", ["Any"]))); assert r.verdict == "eligible"
    r = evaluate(P(), O()); assert r.readiness_pct == 0 and r.mandatory_total == 0
    r = evaluate(P(), O(R(1, "nationality", "in", ["Pakistan"], ch="addressable")).model_copy()); assert r.verdict == "eligible"
    r = evaluate(P(nationality="India"), O(R(1, "nationality", "in", ["Pakistan"], ch="addressable"))); assert r.verdict == "not_yet_eligible"  # override honoured
    assert evaluate(P(), O(*BASE), as_of=date(2026, 1, 1)).as_of == date(2026, 1, 1)
    print("conformance: all eligibility checks passed")

test_all()
