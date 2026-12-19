"""Presentation helpers that distinguish real deadlines from planning markers."""
from __future__ import annotations
from core import config


def deadline_label(opportunity) -> str:
    """Return an honest user-facing deadline label for curated opportunity records."""
    description = (opportunity.description or "").casefold()
    deadline = opportunity.deadline.isoformat()
    if "not a universal deadline" in description:
        return f"Planning marker: {deadline} — varies by programme; check the official consortium"
    if "no universal deadline" in description:
        return "Varies by vacancy — check the official vacancy notice"
    if "date field is the check date" in description or "not an announced deadline" in description:
        return "Call closed — next deadline not announced"
    if any(marker in description for marker in ("planning marker", "planning date", "planning record", "planning proxy")):
        return f"Planning marker: {deadline} — not confirmed by the provider"
    timezone = opportunity.timezone or "Not specified"
    if opportunity.deadline < config.today():
        return f"{deadline} — closed cycle ({timezone})"
    return f"{deadline} ({timezone})"


def has_confirmed_deadline(opportunity) -> bool:
    """Whether a date is a published deadline suitable for calendar export."""
    description = (opportunity.description or "").casefold()
    return not any(marker in description for marker in (
        "no universal deadline", "not a universal deadline", "date field is the check date", "not an announced deadline",
        "planning marker", "planning date", "planning record", "planning proxy", "end-of-window marker",
    ))
