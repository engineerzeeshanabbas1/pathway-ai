"""RFC 5545 calendar export for opportunity deadlines."""
from datetime import timedelta
from core import config, presentation
from core.models import Opportunity, Profile


def _escape(value: str) -> str:
    return str(value).replace("\\", "\\\\").replace("\r\n", "\\n").replace("\n", "\\n").replace("\r", "\\n").replace(",", "\\,").replace(";", "\\;")


def _fold(line: str) -> str:
    """Fold a content line at 75 UTF-8 octets without splitting characters."""
    out, current = [], ""
    for char in line:
        if len((current + char).encode("utf-8")) > 75:
            out.append(current)
            current = " " + char
        else:
            current += char
    out.append(current)
    return "\r\n".join(out)


def build_ics(opps: list[Opportunity], profile: Profile) -> bytes:
    """Return a UTF-8 iCalendar with deadline and start-by events."""
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//PathwayAIStudio//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH"]
    for opp in opps:
        if not presentation.has_confirmed_deadline(opp):
            continue
        verdict = None
        try:
            from engines.eligibility import evaluate
            verdict = evaluate(profile, opp).verdict
        except Exception:
            pass
        description = opp.official_url + f" | Deadline timezone: {opp.timezone}" + (f" | Eligibility: {verdict}" if verdict else "")
        events = [(opp.deadline - timedelta(days=14), "Start by"), (opp.deadline, "Deadline")]
        for day, label in events:
            uid = f"{opp.id}-deadline@pathway" if label == "Deadline" else f"{opp.id}-start@pathway"
            lines.extend(["BEGIN:VEVENT", f"UID:{_escape(uid)}", f"DTSTAMP:{config.today().strftime('%Y%m%d')}T000000Z",
                          f"DTSTART;VALUE=DATE:{day.strftime('%Y%m%d')}",
                          f"SUMMARY:{_escape(label + ': ' + opp.title)}",
                          f"DESCRIPTION:{_escape(description)}", "END:VEVENT"])
    lines.append("END:VCALENDAR")
    return ("\r\n".join(_fold(line) for line in lines) + "\r\n").encode("utf-8")
