"""Build a deterministic, grouped readiness roadmap."""
from __future__ import annotations
import hashlib
import json
import math
from collections import defaultdict
from datetime import timedelta
from typing import Any
from core import config
from core.models import Action, EligibilityResult, Opportunity, Profile

EFFORT = {"language_test": 8, "certificate": 6, "experience_months": 12, "cgpa": 16,
          "documents": 2, "other": 2, "unverified": 1}


def _norm(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, default=str).casefold()


def _title(field: str, value: Any, description: str) -> str:
    if field == "language_test":
        test, score = next(iter(value.items()))
        return f"Take {test} and score {score}+"
    if field == "certificate": return f"Earn: {', '.join(map(str, value))}"
    if field == "skill": return f"Build skill: {', '.join(map(str, value))}"
    if field == "cgpa": return f"Raise CGPA to {value}"
    if field == "experience_months": return f"Build {value} months of experience"
    if field in {"documents", "other"}: return f"Prepare: {value}"
    if field == "publications": return f"Build publication record to {value}"
    if field == "semester": return f"Meet semester requirement: {value}"
    return f"Confirm your {field.replace('_', ' ')} on your profile"


def build_roadmap(profile: Profile, opps: list[Opportunity], results: dict[str, EligibilityResult]) -> list[Action]:
    """Group common actionable mandatory gaps across open opportunities."""
    groups: dict[tuple[str, str], dict[str, Any]] = {}
    by_id = {o.id: o for o in opps if o.deadline >= config.today()}
    for opp_id, result in results.items():
        opp = by_id.get(opp_id)
        if not opp: continue
        for rr in result.results:
            if rr.classification != "mandatory" or rr.status not in {"missing", "unverified"} or rr.changeability == "unchangeable":
                continue
            req = next((r for r in opp.requirements if r.id == rr.requirement_id), None)
            if req is None: continue
            val = req.value
            key = (req.field, _norm(val))
            group = groups.setdefault(key, {"field": req.field, "value": val, "req": req, "opps": [], "deadlines": [], "category": rr.changeability})
            group["opps"].append(opp_id)
            group["deadlines"].append(opp.deadline)
    ordered = sorted(groups.values(), key=lambda g: (-len(set(g["opps"])), min(g["deadlines"]), g["field"], _norm(g["value"])))
    actions = []
    for rank, g in enumerate(ordered, 1):
        field, value = g["field"], g["value"]
        effort = EFFORT.get(field, EFFORT["unverified"] if field in profile.unverified_fields else None)
        if field == "experience_months":
            gap = max(0, int(value) - int(profile.experience_months or 0))
            effort = max(12, math.ceil(gap / 3) * 12) if gap else 12
        target = min(g["deadlines"])
        latest = target - timedelta(weeks=effort) if effort is not None else None
        digest = hashlib.md5(_norm(value).encode("utf-8")).hexdigest()[:10]
        actions.append(Action(id=f"{profile.id}-{field}-{digest}", profile_id=profile.id,
            opportunity_ids=sorted(set(g["opps"])), requirement_id=g["req"].id,
            title=(f"Confirm your {field.replace('_', ' ')} on your profile" if field in profile.unverified_fields
                   else _title(field, value, g["req"].description)), category=g["category"], priority=rank,
            effort_weeks=effort, target_date=target, latest_start=latest))
    return actions
