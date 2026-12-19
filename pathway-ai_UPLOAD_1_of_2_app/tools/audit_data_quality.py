"""Audit opportunity data without inventing source text or deadlines.

Usage: python tools/audit_data_quality.py [repo_folder]
Exit 1 for quote/source mismatches, missing source files, invalid records,
or unapproved rules. Expired cycles are reported separately as closed records.
"""
from __future__ import annotations
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from pydantic import ValidationError

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
sys.path.insert(0, str(ROOT))
from core import config
TODAY = config.today()
errors: list[str] = []
summary = Counter()
ids: set[str] = set()
for path in sorted((ROOT / "data/opportunities").glob("*.json")):
    try:
        records = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"INVALID JSON {path.relative_to(ROOT)}: {type(exc).__name__}")
        continue
    if not isinstance(records, list):
        errors.append(f"NOT A LIST {path.relative_to(ROOT)}")
        continue
    for raw in records:
        oid = str(raw.get("id", "<missing-id>"))
        if oid in ids:
            errors.append(f"DUPLICATE OPPORTUNITY ID {oid}")
        ids.add(oid)
        try:
            from core.models import Opportunity
            opp = Opportunity.model_validate(raw)
        except (ValidationError, Exception) as exc:
            errors.append(f"INVALID OPPORTUNITY {oid}: {type(exc).__name__}")
            continue
        if not isinstance(raw.get("timezone"), str) or not raw.get("timezone", "").strip():
            errors.append(f"MISSING TIMEZONE {oid}")
        else:
            summary["timezone_records"] += 1
        source_path = ROOT / "data/sources" / f"{oid}.txt"
        if not source_path.exists():
            errors.append(f"MISSING SOURCE FILE {oid}")
            continue
        source = source_path.read_text(encoding="utf-8")
        if len(source.strip()) < 150:
            errors.append(f"SOURCE TOO SHORT {oid}: {len(source.strip())} chars")
        for req in opp.requirements:
            summary["requirements"] += 1
            if req.approval_state == "rejected":
                summary["rejected_rules"] += 1
                continue
            if req.source_quote.strip() not in source:
                summary["quote_mismatches"] += 1
                errors.append(f"QUOTE NOT IN SOURCE {oid}/{req.id}")
            if req.approval_state != "approved":
                summary["unapproved_rules"] += 1
                errors.append(f"UNAPPROVED RULE {oid}/{req.id}: {req.approval_state}")
        description = opp.description.casefold()
        non_deadline_marker = any(marker in description for marker in (
            "no universal deadline", "not a universal deadline", "date field is the check date", "not an announced deadline",
            "planning marker", "planning date", "planning record", "planning proxy", "end-of-window marker",
        ))
        if non_deadline_marker:
            summary["non_deadline_markers"] += 1
        elif opp.deadline < TODAY:
            summary["expired_opportunities"] += 1
        summary["opportunities"] += 1
print("Opportunity data audit")
print(f"Checked: {summary['opportunities']} opportunities; {summary['requirements']} requirements")
print(f"Explicit timezone records: {summary['timezone_records']}/{summary['opportunities']}")
print(f"Quote/source mismatches: {summary['quote_mismatches']}")
print(f"Expired published cycles: {summary['expired_opportunities']}")
print(f"Non-deadline date markers (not counted as published deadlines): {summary['non_deadline_markers']}")
print(f"Unapproved non-rejected rules: {summary['unapproved_rules']}")
print(f"Rejected rules retained for audit: {summary['rejected_rules']}")
print("Expired published cycles are historical/closed; planning markers and vacancy-specific dates must be labelled, not presented as confirmed deadlines.")
if errors:
    print("\nREVIEW REQUIRED")
    for error in errors:
        print("-", error)
    sys.exit(1)
print("Data audit passed.")
