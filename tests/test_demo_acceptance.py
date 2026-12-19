import json
from pathlib import Path
from core.models import Opportunity, Profile
from engines.eligibility import evaluate_all
from engines.optimizer import group_unseen, rank_unlocks, simulate

ROOT = Path(__file__).parents[1]


def _demo_data():
    profile = Profile.model_validate(json.loads((ROOT / "data/demo_profiles.json").read_text())[0])
    opportunities = []
    for path in (ROOT / "data/opportunities").glob("*.json"):
        opportunities.extend(Opportunity.model_validate(item) for item in json.loads(path.read_text()))
    return profile, opportunities


def test_ayesha_demo_has_required_unseen_distribution_and_what_if_unlock():
    profile, opportunities = _demo_data()
    results = evaluate_all(profile, opportunities)
    groups = group_unseen(profile, opportunities, results)
    assert len(groups["eligible_now"]) >= 1
    assert "m1-gsoc" in groups["eligible_now"]
    assert len(groups["one_step_away"]) >= 2
    assert "m1-imagine-cup" in groups["one_step_away"]
    assert "m3-csc-china" in groups["one_step_away"]
    assert "m2-stipendium-hungaricum" in groups["future_target"]
    assert "m1-turkiye-burslari" in groups["future_target"]
    turkiye_status = {item.requirement_id: item.status for item in results["m1-turkiye-burslari"].results}
    assert turkiye_status["m1-turkiye-burslari-r2"] == "met"
    assert turkiye_status["m1-turkiye-burslari-r9"] == "not_applicable"
    assert turkiye_status["m1-turkiye-burslari-r10"] == "not_applicable"
    assert "m3-hult-prize" in groups["future_target"]
    assert "m1-cern-summer-student" in groups["future_target"]
    assert "m1-erasmus-mundus" in groups["future_target"]  # Its 2027 date is a planning marker, not a confirmed call deadline.
    suggestions = rank_unlocks(profile, opportunities, top_n=5)
    assert any("m1-turkiye-burslari" in item.unlocks for item in suggestions)
    scenario = simulate(profile, opportunities, {"cgpa": 70.0})
    assert "m1-turkiye-burslari" in scenario.improved
    assert profile.cgpa == 65.0
    assert profile.cgpa_scale == 100.0


def test_demo_manual_evidence_is_explicitly_self_reported():
    profile, opportunities = _demo_data()
    results = evaluate_all(profile, opportunities)
    gsoc = results["m1-gsoc"]
    assert gsoc.verdict == "eligible"
    assert all("Self-reported" in item.evidence for item in gsoc.results if item.requirement_id in {"m1-gsoc-r1", "m1-gsoc-r2", "m1-gsoc-r3", "m1-gsoc-r4", "m1-gsoc-r5", "m1-gsoc-r7"})


def test_turkiye_age_limits_are_degree_specific():
    profile, opportunities = _demo_data()
    turkiye = next(item for item in opportunities if item.id == "m1-turkiye-burslari")
    from engines.eligibility import evaluate
    master = profile.model_copy(update={"degree_level": "Master", "birth_year": 1998, "cgpa": 80.0})
    master_status = {item.requirement_id: item.status for item in evaluate(master, turkiye).results}
    assert master_status["m1-turkiye-burslari-r2"] == "not_applicable"
    assert master_status["m1-turkiye-burslari-r9"] == "met"
    assert master_status["m1-turkiye-burslari-r10"] == "not_applicable"
    phd = profile.model_copy(update={"degree_level": "PhD", "birth_year": 1993, "cgpa": 95.0})
    phd_status = {item.requirement_id: item.status for item in evaluate(phd, turkiye).results}
    assert phd_status["m1-turkiye-burslari-r2"] == "not_applicable"
    assert phd_status["m1-turkiye-burslari-r9"] == "not_applicable"
    assert phd_status["m1-turkiye-burslari-r10"] == "met"
