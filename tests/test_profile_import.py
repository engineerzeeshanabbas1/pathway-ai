from core.models import Profile
from views.profile import _extract_cv_profile_suggestions, _apply_cv_profile_suggestions


def test_cv_import_extracts_only_supported_fields_and_ignores_contacts():
    text = """Jane Student
Email: jane@example.com
Phone: +1 555 123 4567
Education
BS Civil Engineering
University of Example
CGPA: 3.45/4.00
Expected Graduation: 2027-06-30
Skills
Python, AutoCAD, GIS
Certifications
OSHA Safety Certificate
Experience
Site Engineering Intern
"""
    suggestions = _extract_cv_profile_suggestions(text)
    assert suggestions["skills"] == ["AutoCAD", "GIS", "Python"]
    assert suggestions["cgpa"] == 3.45
    assert suggestions["cgpa_scale"] == 4.0
    assert suggestions["institution"] == "University of Example"
    assert suggestions["field"] == "Engineering"
    assert suggestions["expected_graduation"].isoformat() == "2027-06-30"
    assert "jane@example.com" not in str(suggestions)
    assert "+1 555" not in str(suggestions)


def test_cv_import_applies_only_student_selected_fields_and_confirms_them():
    profile = Profile(
        id="p1", display_name="Student", nationality="Pakistan", country_of_residence="Pakistan",
        degree_level="Bachelor", field="Any", skills=["Python"], unverified_fields=["skills", "cgpa"],
    )
    updated = _apply_cv_profile_suggestions(profile, {"skills": ["Python", "AutoCAD"], "cgpa": 3.2})
    assert updated.skills == ["Python", "AutoCAD"]
    assert updated.cgpa == 3.2
    assert updated.unverified_fields == []
    assert profile.cgpa is None
    assert profile.skills == ["Python"]
