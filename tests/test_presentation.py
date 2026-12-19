from datetime import date
from core.models import Opportunity, Profile
from core.presentation import deadline_label, has_confirmed_deadline
from engines.calendar_export import build_ics


def _opp(description, deadline=date(2027, 1, 1), oid="x"):
    return Opportunity(id=oid, title="Test", provider="Provider", category="Scholarship",
        deadline=deadline, official_url="https://example.org", last_checked=date(2026, 12, 19),
        description=description)


def test_non_universal_deadline_is_never_presented_as_a_date():
    opp = _opp("No universal deadline is published; individual vacancies set dates.")
    assert deadline_label(opp).startswith("Varies by vacancy")
    assert not has_confirmed_deadline(opp)


def test_planning_marker_is_clearly_labelled():
    opp = _opp("31 March 2027 is a planning marker only.")
    assert "not confirmed" in deadline_label(opp)
    assert not has_confirmed_deadline(opp)


def test_calendar_skips_unconfirmed_deadline_markers():
    profile = Profile(id="p", display_name="Student", nationality="Pakistan", country_of_residence="Pakistan", degree_level="Bachelor", field="Engineering")
    confirmed = _opp("Official application deadline is published.", oid="confirmed")
    marker = _opp("No universal deadline is published.", oid="marker")
    data = build_ics([confirmed, marker], profile).decode("utf-8")
    assert "confirmed-deadline@pathway" in data
    assert "marker-deadline@pathway" not in data
    assert "Deadline timezone: UTC" in data


def test_confirmed_deadline_label_includes_provider_timezone():
    opp = _opp("Official deadline published.")
    opp.timezone = "Asia/Karachi"
    assert deadline_label(opp) == f"{opp.deadline.isoformat()} (Asia/Karachi)"


def test_start_by_and_deadline_calendar_events_include_provider_timezone():
    profile = Profile(id="p", display_name="Student", nationality="Pakistan", country_of_residence="Pakistan", degree_level="Bachelor", field="Engineering")
    opportunity = _opp("Official deadline published.", oid="confirmed")
    opportunity.timezone = "Asia/Karachi"
    data = build_ics([opportunity], profile).decode("utf-8")
    assert "confirmed-start@pathway" in data
    assert "confirmed-deadline@pathway" in data
    assert data.count("Deadline timezone: Asia/Karachi") == 2


def test_general_erasmus_window_proxy_is_not_a_confirmed_deadline():
    opp = _opp("31 January is a general-window planning proxy, not a universal deadline.")
    assert not has_confirmed_deadline(opp)
    assert "Planning marker" in deadline_label(opp)
