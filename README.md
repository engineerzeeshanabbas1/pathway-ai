# Pathway AI Studio — integrated team build

**Find it. Prove it. Prepare for it.**

Pathway AI Studio is a Streamlit MVP that helps students discover opportunities, evaluate eligibility requirement by requirement, build a preparation roadmap, manage applications and understand changes that affect their plans. This repository integrates the original shared skeleton with the assigned Member 1, Member 2 and Member 3 modules against the original PRD.

## Requirements

- Python 3.11 (the project target)
- Runtime dependencies listed in `requirements.txt`; add `requirements-dev.txt` for tests

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
# For local development and tests: pip install -r requirements-dev.txt
```

Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`. Set a private `CURATOR_PIN`; add `GROQ_API_KEY` and `GROQ_MODEL` only if live AI assistance is required. The example defaults to Groq's current `openai/gpt-oss-20b` model; provider usage limits and charges may apply. The app remains usable without a Groq key. Never commit the secrets file.

```bash
streamlit run app.py
```

The deterministic profile, eligibility, application, calendar and demo flows are designed to work without a Groq key or internet access once dependencies are installed. Copilot uses local source excerpts when live AI is unavailable.

## Tests and checks

Run from the repository root:

```bash
python tools/check_member.py 1 .
python tools/check_member.py 2 .
python tools/check_member.py 3 .
python tools/conformance_eligibility.py .
python tools/audit_data_quality.py .
python tools/security_scan.py .
pytest -q
python -m compileall -q app.py core engines rag views pipeline tests tools
```

The data audit checks that every requirement quote appears verbatim in its corresponding official-source capture, flags unapproved rules, and distinguishes expired published cycles from date markers. Do not bypass a failed audit by inventing quotations or deadlines. The live-feed pipeline keeps AI-extracted requirements proposed until a human curator approves them. Previously committed verified feed snapshots remain visible without a Groq key; the key is needed only to refresh the feed.

## Current verification status

- 131 automated tests pass in the available environment using a temporary test-only Streamlit shim.
- All three member checks and eligibility conformance pass. The Türkiye Scholarships record has a documented, one-record 10-rule exception because its separate degree/field thresholds must not be collapsed.
- The current opportunity corpus has 21 records and 146 requirements; the data audit reports zero quote/source mismatches and zero unapproved non-rejected rules.
- Ayesha's demo acceptance test passes: at least one eligible-now, at least two one-step-away, and a CGPA What-If scenario that unlocks the official 70% Türkiye Scholarships threshold.
- The security scanner passes with no findings.

**Important:** this is not yet runtime-certified. The available environment is Python 3.13.5 and does not have Streamlit, Groq or a Python 3.11 interpreter. A package installation attempt failed because network/DNS access was unavailable. Therefore a real `streamlit run app.py`, browser walkthrough, and live Groq test have not been performed. See [`docs/DEPLOYMENT_READINESS.md`](docs/DEPLOYMENT_READINESS.md) for the exact remaining release gate.

## Opportunity data and trust

The app contains 21 assigned opportunities. Six records represent published cycles that have closed; ten use rolling, planning, vacancy-specific or check-date markers rather than a confirmed universal deadline. All 21 records carry an explicit timezone label. The interface labels planning markers and does not export unconfirmed markers as calendar deadlines or generate approaching-deadline alerts for them. A human curator must re-check official provider pages before real users rely on a cycle.

Manual eligibility evidence entered by a student is labelled **self-reported** and is not independently verified by Pathway AI Studio. Students must check the provider's current requirements and supporting records before applying. AI outputs are drafts only and never approve eligibility rules or change verdicts.

## Privacy and security

- CV PDFs are processed locally, limited to 5 MB, and not stored or sent to the model. Students review and confirm each detected profile field. Only an allowlisted list of skill terms can be sent to AI after explicit consent.
- AI drafting uses confirmed profile facts only and must ask about missing information rather than inventing facts.
- Accounts use local SQLite and scrypt password hashing. Streamlit session identity is cleared on browser refresh, so students sign in again.
- Demo accounts contain synthetic data and can be reset. Demo users cannot access the curator console or delete accounts.
- Never commit `.env`, `.streamlit/secrets.toml`, databases, generated RAG indexes or real student data.

## Deployment boundary

The current MVP is local SQLite + Streamlit. The intended lightweight host is Streamlit Community Cloud. In its deployment Advanced settings, explicitly select Python 3.11 (the platform default may differ) and paste the contents of your private secrets file into the host Secrets field. **Do not publish this build as a trusted eligibility product until the Python 3.11/real Streamlit smoke test, six-step PRD browser walkthrough and final human provider-cycle review are completed.** No GitHub push, cloud app creation, hosted secrets configuration, Supabase setup or production database migration has been performed in this session. Supabase/Google sign-in, production database hosting, scheduled monitoring and external messaging remain later roadmap items in the PRD, not included in this MVP.

The original PRD is preserved at `docs/Pathway_AI_Studio_PRD.pdf`; the original shared contract, member briefs, assembly guide and security instructions are preserved under `docs/`.
