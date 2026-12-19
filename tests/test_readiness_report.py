import json
from pathlib import Path
import fitz
from core.models import Opportunity, Profile
from engines.eligibility import evaluate_all
from engines.readiness import build_roadmap
from views.dashboard import _build_readiness_report

ROOT = Path(__file__).parents[1]


def test_readiness_report_is_a_single_page_pdf():
    profile = Profile.model_validate(json.loads((ROOT / "data/demo_profiles.json").read_text())[0])
    opportunities = []
    for path in (ROOT / "data/opportunities").glob("*.json"):
        opportunities.extend(Opportunity.model_validate(item) for item in json.loads(path.read_text()))
    results = evaluate_all(profile, opportunities)
    actions = build_roadmap(profile, opportunities, results)
    content = _build_readiness_report(profile, opportunities, results, actions)
    doc = fitz.open(stream=content, filetype="pdf")
    try:
        assert len(doc) == 1
        assert "Student Readiness Report" in doc[0].get_text()
    finally:
        doc.close()
