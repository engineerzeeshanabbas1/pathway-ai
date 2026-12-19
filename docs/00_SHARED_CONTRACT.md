# PATHWAY AI STUDIO: SHARED BUILD CONTRACT (paste this FIRST in every member's AI chat)

Pathway AI Studio is a Streamlit (Python 3.11) app: an AI opportunity assistant, evaluator and manager for students.
It finds opportunities for the student's field, evaluates eligibility requirement by requirement with source evidence,
plans readiness, re-evaluates when things change, and tracks applications. Three people build it in parallel with AI;
Member 1 assembles. **Your module must plug in without edits**, so follow this contract EXACTLY.

## 0. Rules for the AI (apply to every file you write)
1. Output ONLY the files listed in your brief, each in its own code block, preceded by its exact path as a heading. No extra files.
2. Never modify shared files: `core/models.py`, `core/config.py`, `core/theme.py` (provided; paste them in the chat). Import from them.
3. Python 3.11, type hints, short docstrings, no TODO or placeholder code, no pseudo-code. Every function in your brief must exist with the EXACT name, arguments and return type given.
4. Allowed libraries only: those in `requirements.txt` plus the standard library. No new dependencies.
5. Never hardcode secrets. Use `core.config.secret("NAME")`. Use `core.config.today()` instead of `date.today()`.
6. Pages must never crash: wrap external calls (AI, network, files) in try/except and show `st.warning` or a fallback.
7. Escape any user text or source text before putting it in HTML (`html.escape`). Use `unsafe_allow_html` only for strings you built.
8. Never send names, emails, passwords, identity numbers or documents to the AI model. Send only the minimum profile facts needed.
9. Work in the phases listed in your brief (one phase per message) so no file is cut off. After the last phase print: "ASSUMPTIONS", "HOW I TESTED", "KNOWN LIMITS".
10. If something in your brief is ambiguous, choose the simplest behaviour consistent with this contract and list it under ASSUMPTIONS. Do not ask questions.

## 1. Repository layout and OWNERSHIP
```
pathway-ai-studio/
  app.py                         M1   navigation + page registry
  requirements.txt  .streamlit/config.toml     provided
  core/models.py core/config.py core/theme.py  SHARED (provided, read-only)
  core/store.py                  M1   SQLite persistence
  core/session.py                M1   current profile + page navigation helper
  core/auth.py                   M1   self-built accounts (register, login, lockout, delete)
  views/auth.py                  M1   sign in / create account / demo accounts page
  core/ai_client.py              M1   Groq wrapper
  core/extraction.py             M1   AI proposes requirements from source text
  engines/eligibility.py         M2   rule engine
  engines/readiness.py           M2   roadmap
  engines/optimizer.py           M2   unlock ranking, what-if, unseen grouping
  engines/events.py              M3   change detection + events
  engines/trust.py               M3   Trust Shield
  engines/calendar_export.py     M3   .ics export
  rag/retriever.py rag/ingest.py rag/copilot.py   M3   RAG
  views/dashboard.py profile.py applications.py curator.py          M1
  views/detail.py roadmap.py compare.py                              M2
  views/radar.py events_feed.py copilot.py                           M3
  data/demo_profiles.json                    M1
  data/opportunities/m1.json m2.json m3.json each member: 7 real opportunities (JSON list of Opportunity)
  data/sources/<opportunity_id>.txt          each member: official text for their own 7
  tests/test_store.py tests/test_auth.py (M1) tests/test_eligibility.py tests/test_optimizer.py (M2) tests/test_events.py tests/test_trust.py tests/test_rag.py (M3)
```

## 2. Data models
Defined in `core/models.py` (provided). Key points: `Profile`, `Opportunity` (contains `requirements: list[Requirement]`),
`Requirement`, `EligibilityResult` (contains `RequirementResult`s), `Action`, `UnlockSuggestion`, `SimulationResult`,
`TrustReport`, `Event`, `Application`, `CopilotAnswer`. All dates are `datetime.date`.

## 3. Requirement fields, operators and value formats (ALL data and the engine must follow this table)
| field | operator | value format | profile data compared | default changeability |
|---|---|---|---|---|
| nationality | in / not_in | list of country names, e.g. ["Pakistan","India"] or ["Any"] | profile.nationality | unchangeable |
| country_of_residence | in / not_in | list of countries | profile.country_of_residence | unchangeable |
| degree_level | in | list of "Bachelor"/"Master"/"PhD" (level being pursued) | profile.degree_level | unchangeable |
| completed_degree | contains_any | list of levels | profile.completed_degrees | time |
| field_of_study | in | list from config.FIELDS; ["Any"] always met | profile.field | unchangeable |
| cgpa | gte | number on the scale stated in `unit` as "scale 4.0" | profile.cgpa, profile.cgpa_scale | addressable |
| semester | gte / lte / between | int, or [min,max] | profile.semester | time |
| graduation_window | between | ["YYYY-MM-DD","YYYY-MM-DD"] | profile.expected_graduation | time (passed window = unchangeable) |
| age | lte / gte / between | int, or [min,max]; age = as_of.year - birth_year | profile.birth_year | unchangeable |
| language_test | gte | dict of accepted tests, e.g. {"IELTS":6.5,"TOEFL":80}; any one satisfied = met | profile.language_scores | addressable |
| experience_months | gte | int | profile.experience_months | addressable |
| publications | gte | int | profile.publications | addressable |
| certificate | contains_any | list of keywords (case-insensitive substring) | profile.certificates | addressable |
| skill | contains_any | list of keywords | profile.skills | addressable |
| documents | manual | text such as "Two recommendation letters" | not machine checkable | addressable |
| other | manual | free text | not machine checkable | addressable |

`applies_if` (a Condition with the same field/operator/value rules) restricts a requirement to some students; if it does not
match the profile the result is `not_applicable`.

## 4. Evaluation semantics (implemented by M2, relied on by everyone)
* Result status per requirement: `met` | `missing` (evidence absent OR failing) | `unverified` (evidence ambiguous: manual rule, cgpa scale mismatch, field listed in profile.unverified_fields) | `not_applicable`.
* Overall verdict: only requirements with classification `mandatory` and status != not_applicable count.
  `eligible` = all met. `needs_verification` = none missing but at least one unverified.
  `not_yet_eligible` = a mandatory requirement is missing and every missing one is not "unchangeable".
  `not_eligible` = at least one missing mandatory requirement is "unchangeable". Preferred rules never change the verdict.
* `readiness_pct` = round(100 * mandatory_met / mandatory_total) (0 if total is 0).
* Date-sensitive rules (age, graduation_window) are evaluated at `as_of` = the opportunity deadline. Everything else uses the current profile.
* Only requirements with `approval_state == "approved"` are evaluated. Unknown is never "met".
* `core.config.today()` is "today". An opportunity with deadline < today() is CLOSED.

## 5. Function contracts (signatures are fixed)
### M1: core
```python
# core/store.py  (SQLite at config.DB_PATH; create tables on first use)
def init_db() -> None
def reset_demo() -> None                                   # wipe DB, reseed profiles from data/demo_profiles.json
def list_profiles() -> list[Profile]
def get_profile(profile_id: str) -> Profile | None
def save_profile(profile: Profile) -> None                 # upsert; sets updated_at to now
def load_opportunities() -> list[Opportunity]              # seed JSON files in config.OPPORTUNITY_DIR, overridden by newer saved versions in DB
def get_opportunity(opportunity_id: str) -> Opportunity | None
def save_opportunity(opp: Opportunity) -> Opportunity      # curator publish: stores as version = previous+1, returns saved copy
def add_event(event: Event) -> bool                        # False (and no insert) if dedup_key already exists
def list_events(profile_id: str, unread_only: bool = False) -> list[Event]   # newest first
def mark_event_read(event_id: str) -> None
def upsert_application(app: Application) -> None
def list_applications(profile_id: str) -> list[Application]
def get_application(profile_id: str, opportunity_id: str) -> Application | None
def add_report(opportunity_id: str, profile_id: str, text: str) -> None      # "report an error"
def create_user(email: str, password_hash: str, display_name: str) -> str | None   # returns new user id; None if the email already exists. A blank Profile(id=user_id) is created too
def get_user_by_email(email: str) -> dict | None           # keys: id, email, password_hash, failed_attempts, locked_until (ISO str or None)
def set_login_state(user_id: str, failed_attempts: int, locked_until: str | None) -> None
def delete_user_data(user_id: str) -> None                 # removes user, profile, events, applications, reports
def list_reports() -> list[dict]                                              # keys: opportunity_id, profile_id, text, created_at

# core/session.py
def get_current_profile() -> Profile                       # profile of the signed-in user (st.session_state["user_id"] == profile id); never another user's
def set_current_profile(profile: Profile) -> None          # save_profile + keep session in sync
def go(page_key: str, opportunity_id: str | None = None) -> None
#   sets st.session_state["selected_opp_id"] if given, then st.switch_page(st.session_state["_pages"][page_key])

# core/ai_client.py
def chat(system: str, user: str, temperature: float = 0.2, max_tokens: int = 700) -> str | None
#   Groq chat completion; model = secret("GROQ_MODEL", "llama-3.3-70b-versatile"); key = secret("GROQ_API_KEY").
#   Returns None on ANY failure (no key, timeout, rate limit). Timeout 20 s. Never raises.
def available() -> bool                                    # True if a key is configured

# core/extraction.py
def propose_requirements(source_text: str, opportunity_id: str) -> list[Requirement]
#   Uses ai_client.chat to extract requirements as JSON matching section 3, validates each with Pydantic,
#   drops invalid ones, returns them with approval_state="proposed" and source_quote copied from the text.
#   Returns [] if AI unavailable.
```
# core/auth.py  (MVP accounts, stored in SQLite; production moves to Supabase Auth)
def register(email: str, password: str, display_name: str) -> tuple[bool, str]     # (ok, message)
def login(email: str, password: str) -> tuple[bool, str]       # on success sets st.session_state["user_id"] and ["profile_id"]
def login_demo(profile_id: str) -> None                        # signs in as one of the 4 demo profiles (no password)
def logout() -> None                                           # clears user_id, profile_id and every other session key
def current_user_id() -> str | None
def delete_account(password: str) -> tuple[bool, str]          # re-checks the password, then store.delete_user_data
def export_my_data() -> dict                                   # profile, applications, events of the signed-in user only
def hash_password(password: str) -> str                        # "scrypt$16384$8$1$<salt hex>$<hash hex>"
def verify_password(password: str, stored: str) -> bool       # hmac.compare_digest
### M2: engines
```python
# engines/eligibility.py
def evaluate(profile: Profile, opp: Opportunity, as_of: date | None = None) -> EligibilityResult
def evaluate_all(profile: Profile, opps: list[Opportunity]) -> dict[str, EligibilityResult]   # key = opportunity id

# engines/readiness.py
def build_roadmap(profile: Profile, opps: list[Opportunity], results: dict[str, EligibilityResult]) -> list[Action]
#   one Action per distinct missing/unverified mandatory requirement (group identical needs across opportunities), sorted by priority

# engines/optimizer.py
def rank_unlocks(profile: Profile, opps: list[Opportunity], top_n: int = 5) -> list[UnlockSuggestion]
def simulate(profile: Profile, opps: list[Opportunity], changes: dict) -> SimulationResult   # never mutates or saves the real profile
def group_unseen(profile: Profile, opps: list[Opportunity], results: dict[str, EligibilityResult]) -> dict[str, list[str]]
#   keys exactly: "eligible_now", "one_step_away", "future_target"   (values are opportunity ids; closed opportunities excluded)
```
### M3: engines + rag
```python
# engines/events.py
def profile_change_events(old: Profile, new: Profile, opps: list[Opportunity]) -> list[Event]
def opportunity_change_events(old: Opportunity, new: Opportunity, profiles: list[Profile]) -> list[Event]
def deadline_events(profile: Profile, opps: list[Opportunity], days: int = 14) -> list[Event]
#   dedup_key formats:
#   profile change:  f"{profile.id}:{opp.id}:{type}:{old_verdict}->{new_verdict}"
#   rule change:     f"{profile.id}:{opp.id}:requirement_changed:v{old.version}->v{new.version}"
#   deadline:        f"{profile.id}:{opp.id}:deadline_approaching:{opp.deadline.isoformat()}"
# engines/trust.py
def trust_report(opp: Opportunity) -> TrustReport
# engines/calendar_export.py
def build_ics(opps: list[Opportunity], profile: Profile) -> bytes      # valid RFC 5545 text, UTF-8; deadline + "start by" (deadline minus 14 days) all-day events
# rag/ingest.py
def build_index() -> int                                              # reads config.SOURCE_DIR/*.txt, writes index to config.INDEX_DIR, returns chunk count
# rag/retriever.py
def retrieve(query: str, opportunity_id: str | None = None, k: int = 4) -> list[Citation]
#   sentence-transformers all-MiniLM-L6-v2 + FAISS; if those imports fail or the index is missing, fall back to scikit-learn TF-IDF over the same chunks.
# rag/copilot.py
def answer(question: str, profile: Profile, opportunity_id: str | None = None) -> CopilotAnswer
```
### Pages (M1/M2/M3): every file in `views/` exposes `def render() -> None`. Start with `theme.inject_css()` then `theme.page_header(...)`.

## 6. Session state keys and page keys
`st.session_state["profile_id"]` current profile id. `["selected_opp_id"]` opportunity being viewed. `["_pages"]` dict page_key -> st.Page (set by app.py).
Page keys: `auth, dashboard, profile, radar, detail, roadmap, compare, events, applications, copilot, curator`.
Sidebar order: Dashboard, Profile, Radar, Opportunity, Roadmap, Compare, Events, Applications, Copilot, Curator.
Every page that needs data does: `profile = session.get_current_profile(); opps = store.load_opportunities(); results = eligibility.evaluate_all(profile, opps)`. Cache nothing that depends on the profile without keying on `profile.updated_at`.

## 7. Opportunity data standard (each member builds 7 REAL opportunities)
* Use real, currently open or recurring opportunities from OFFICIAL provider pages only. Mix categories (Scholarship, Internship, Fellowship, Research, Exchange, Competition, Funded Programme) and fields; at least 2 should be accessible to Pakistan-based students.
* Each `Requirement.source_quote` must be copied word for word from the official page; `source_ref` names the section. `official_url` is the provider's own domain.
* Set `last_checked` and every requirement's `last_verified` to the date you verified it. Set `deadline` to the real next deadline (if unknown or rolling, use the best published date and say so in `description`).
* Application documents (CV, letters, statement, certificates to upload) are `documents` rules with operator `manual` and classification `preferred` (they appear in the documents checklist and never block eligibility). Use `mandatory` + `manual` ONLY for a true eligibility condition that cannot be machine-checked (the verdict is then `needs_verification`).
* Study `examples/example_opportunity.json` and `examples/example_profile.json` for the exact JSON format (the example is fictional: never copy its facts).
* Provide 5 to 9 requirements each, using only fields from section 3. Include at least one `documents` requirement and one `preferred` requirement overall.
* Opportunity ids are lowercase slugs prefixed by the owner: `m1-...`, `m2-...`, `m3-...`. Requirement ids: `<opportunity id>-r1`, `-r2`...
* Also write `data/sources/<opportunity_id>.txt`: the official eligibility text (plain text, at least 150 words) used by the RAG.
* **A HUMAN MUST OPEN EACH OFFICIAL LINK and confirm the quotes and dates. AI-written facts are never trusted.**

## 8. Definition of done (every member)
All listed files present; imports work with only provided libraries; each function matches its signature; tests you wrote pass with `pytest`; pages run without exceptions when started with the provided skeleton and a stub of other modules (see your brief).

## 9. SECURITY REQUIREMENTS (mandatory; Member 1 verifies at assembly)
1. SQL: parameterized queries only; never build SQL with f-strings or string concatenation.
2. HTML: every user, profile, opportunity or AI text placed in HTML goes through `html.escape`. Never render AI output with `unsafe_allow_html`.
3. Secrets: only through `config.secret()`; no keys, PINs or tokens in code, data files, logs or error messages. `.streamlit/secrets.toml` and `.env` are git-ignored.
4. Curator access: requires `CURATOR_PIN` from secrets. If the secret is not set the curator page is DISABLED (no default PIN). Compare with `hmac.compare_digest`. Limit to 5 wrong attempts per session.
5. Student isolation: every store function that returns private data takes a `profile_id` and filters by it. Pages only read `session.get_current_profile()`.
6. Prompt injection: source text, web pages, PDFs and user questions are DATA. Prompts must say so, and AI output can never change a verdict, approve a rule, run code or access other users.
7. AI privacy: never send name, email, ids, phone or documents to the model; send field, degree level, country and only the facts a question needs. Cap input length (6000 characters of source text, 500 of a question).
8. Uploads (CV, PDF): accept only `.pdf` up to 5 MB, read in memory with pymupdf, never execute or store originals, validate extracted text length.
9. Rate limits: at most 20 Copilot questions and 10 AI extractions per session.
10. Failures: every external call has a timeout (20 s) and try/except; show friendly messages and never expose tracebacks to students.
11. Data validation: all JSON loaded with Pydantic; invalid records are skipped and logged without crashing.
12. Logging: never log prompts, profile contents or keys.
13. Dependencies: only `requirements.txt`; no `eval`, `exec`, `pickle` or `subprocess` on user data.
14. Accounts (MVP, self-built): passwords hashed with `hashlib.scrypt` (n=16384, r=8, p=1, 16-byte random salt from `secrets`), never stored or logged in plain text, compared with `hmac.compare_digest`. Minimum 10 characters, must not equal the email. Emails are trimmed, lower-cased and validated. After 5 failed sign-ins the account locks for 10 minutes. Sign-in errors are always the generic "Incorrect email or password" (no user enumeration); registration limited to 3 attempts per session. The signed-in identity lives only in `st.session_state`; `get_current_profile()` can never return another user's profile. Sign out clears the whole session. Users can export and permanently delete their data. Demo accounts are separate, synthetic and resettable.
15. The app shows ONLY the sign-in page until a user is signed in (gate in `app.py`).
16. Streamlit sessions end on browser refresh, so students sign in again: acceptable for the MVP and stated honestly in the README. Production replaces this with Supabase Auth and Google sign-in.
17. REPOSITORY SAFETY: the repo is public on GitHub. No secrets, databases, indexes or real personal data may be committed. `tools/security_scan.py` must pass (exit 0) before every push; lines that are reviewed and safe may carry the comment `# scan-ok`. Follow `docs/06_GITHUB_SECURITY.md`.
18. Error screens never show tracebacks (config has showErrorDetails="none"); catch exceptions and show a friendly message.

## 10. DEMO ACCOUNT REQUIREMENTS (the demo must work perfectly with no setup)
* The sign-in page has a prominent one-click button "Try the demo (Ayesha, Pakistan, Computer Science)" plus the other 3 demo students. One click signs in with NO password, no Groq key and no internet.
* After `login_demo`, EVERY page must show meaningful content: a populated dashboard, the Radar with the Unseen groups, the Evidence Ledger with a mix of Met / Missing / Unverified, a roadmap with real actions, What-If that unlocks something, at least 2 saved applications, and an events feed with at least 1 event.
* `store.reset_demo()` therefore seeds, besides the 4 profiles: for `demo-ayesha`, applications for the first two opportunities (stage "Saved" and "Preparing") and one event produced by the rule: the first open opportunity for which she is `not_yet_eligible` gets a `deadline_approaching`-style event only if `engines.events` is importable; otherwise a plain static welcome event with dedup_key `demo-ayesha:welcome`.
* `demo-ayesha` is designed to be a near-miss on purpose (no language test, CGPA 3.4/4.0, semester 6), so that adding an IELTS score in What-If visibly unlocks opportunities. Member 1 must check this after merging all data; adjust only the demo profile numbers (never the official requirements) to guarantee at least 2 opportunities in "One step away" and at least 1 in "Eligible now".
* Demo accounts are shared: edits are allowed but the sidebar button "Reset demo data" restores the original state. Demo users cannot delete the account, change a password or open the Curator console.
* Copilot works without a Groq key (shows source snippets with `fallback_used=True`).
