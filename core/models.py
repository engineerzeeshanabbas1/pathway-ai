"""SHARED CONTRACT FILE. Do not modify. Every module imports data types from here."""
from __future__ import annotations
from datetime import date, datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field

DegreeLevel = Literal["Bachelor", "Master", "PhD"]
Classification = Literal["mandatory", "preferred", "conditional"]
Operator = Literal["eq", "in", "not_in", "gte", "lte", "between", "contains_any", "manual"]
Changeability = Literal["addressable", "time", "unchangeable"]
ApprovalState = Literal["approved", "proposed", "rejected"]
ResultStatus = Literal["met", "missing", "unverified", "not_applicable"]
Verdict = Literal["eligible", "needs_verification", "not_yet_eligible", "not_eligible"]
EventType = Literal["newly_eligible", "eligibility_lost", "verdict_changed", "deadline_approaching",
                    "deadline_changed", "requirement_changed", "opportunity_opened", "opportunity_closed"]
Stage = Literal["Saved", "Researching", "Preparing", "Documents in Progress", "Ready to Apply",
                "Submitted", "Interview/Assessment", "Accepted", "Rejected", "Withdrawn"]
Category = Literal["Scholarship", "Internship", "Fellowship", "Research", "Exchange", "Competition", "Funded Programme"]


class Condition(BaseModel):
    """Used by Requirement.applies_if. Same field/operator/value semantics as a Requirement."""
    field: str
    operator: Operator
    value: Any


class Requirement(BaseModel):
    id: str                                   # e.g. "gks-2024-r3"
    opportunity_id: str
    field: str                                # see CONTRACT section 3 for allowed fields
    operator: Operator
    value: Any                                # format depends on field (CONTRACT section 3)
    unit: Optional[str] = None                # e.g. "scale 4.0" for cgpa
    classification: Classification = "mandatory"
    description: str                          # plain-language rule shown to the student
    source_quote: str                         # EXACT wording copied from the official source
    source_ref: Optional[str] = None          # e.g. "Eligibility section, page 2"
    applies_if: Optional[Condition] = None
    changeability: Optional[Changeability] = None   # None = engine default for the field
    approval_state: ApprovalState = "approved"
    last_verified: date


class Opportunity(BaseModel):
    id: str                                   # slug, e.g. "chevening-2026"
    title: str
    provider: str
    category: Category
    host_countries: list[str] = []
    study_levels: list[DegreeLevel] = []
    fields: list[str] = ["Any"]
    funding: str = ""                         # e.g. "Fully funded"
    open_date: Optional[date] = None
    deadline: date
    timezone: str = "UTC"
    official_url: str
    official_domain_note: str = ""            # why this domain is official
    fee_required: bool = False                # does the provider charge an application fee?
    description: str = ""
    documents: list[str] = []                 # required documents checklist
    requirements: list[Requirement] = []
    last_checked: date
    version: int = 1


class Profile(BaseModel):
    id: str
    display_name: str                         # demo/synthetic name only
    nationality: str
    country_of_residence: str
    institution: str = ""
    degree_level: DegreeLevel                 # level currently being pursued
    completed_degrees: list[DegreeLevel] = []
    field: str                                # one of config.FIELDS
    semester: Optional[int] = None
    expected_graduation: Optional[date] = None
    birth_year: Optional[int] = None
    cgpa: Optional[float] = None
    cgpa_scale: float = 4.0
    skills: list[str] = []
    certificates: list[str] = []
    experience_months: int = 0
    experiences: list[str] = []
    publications: int = 0
    language_scores: dict[str, float] = {}    # {"IELTS": 6.5}
    interests: list[str] = []
    goals: str = ""
    unverified_fields: list[str] = []         # fields the student has not confirmed
    requirement_evidence: dict[str, dict[str, str]] = Field(default_factory=dict)  # compatibility extension: optional per-rule evidence; absent on older profiles
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class RequirementResult(BaseModel):
    requirement_id: str
    status: ResultStatus
    classification: Classification
    description: str
    source_quote: str
    evidence: str                             # what the profile shows, e.g. "CGPA 3.2 / 4.0"
    explanation: str                          # why this status
    changeability: Changeability


class EligibilityResult(BaseModel):
    opportunity_id: str
    profile_id: str
    verdict: Verdict
    results: list[RequirementResult]
    mandatory_total: int
    mandatory_met: int
    readiness_pct: int                        # round(100*met/total applicable mandatory); denominator = mandatory_total
    as_of: date
    evaluated_at: datetime = Field(default_factory=datetime.utcnow)


class Action(BaseModel):
    id: str
    profile_id: str
    opportunity_ids: list[str]
    requirement_id: str
    title: str                                # "Take an IELTS test and score 6.5+"
    category: Changeability
    priority: int                             # 1 = highest
    effort_weeks: Optional[int] = None        # only if supportable, else None
    target_date: Optional[date] = None
    latest_start: Optional[date] = None
    status: Literal["todo", "doing", "done"] = "todo"


class UnlockSuggestion(BaseModel):
    title: str
    changes: dict[str, Any]                   # profile field -> hypothetical new value
    unlocks: list[str]                        # opportunity ids that become Eligible
    near_misses: list[str] = []
    effort_weeks: Optional[int] = None
    score: float = 0.0


class SimulationResult(BaseModel):
    changes: dict[str, Any]
    before: dict[str, Verdict]                # opportunity id -> verdict
    after: dict[str, Verdict]
    improved: list[str]
    worsened: list[str]


class TrustReport(BaseModel):
    opportunity_id: str
    badge: Literal["Verified official", "Check source", "Caution"]
    score: int                                # 0-100
    flags: list[str]
    positives: list[str]


class Event(BaseModel):
    id: str
    profile_id: str
    opportunity_id: str
    type: EventType
    title: str
    detail: str                               # what changed
    why_it_matters: str
    next_action: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    dedup_key: str
    read: bool = False


class Application(BaseModel):
    id: str
    profile_id: str
    opportunity_id: str
    stage: Stage = "Saved"
    checklist: dict[str, bool] = {}
    notes: str = ""
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Citation(BaseModel):
    source_id: str
    opportunity_id: Optional[str] = None
    title: str
    snippet: str
    url: Optional[str] = None


class CopilotAnswer(BaseModel):
    text: str
    citations: list[Citation] = []
    used_eligibility_engine: bool = False
    grounded: bool = True                     # False when sources were insufficient
    fallback_used: bool = False               # True when the AI service was unavailable
