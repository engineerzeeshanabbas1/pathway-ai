# Deployment readiness gate — 2026-12-19

This document records what was actually verified. It does not equate a passing unit suite with a successful production deployment.

## Verified in the available execution environment

- Python syntax compilation: passed on Python 3.13.5.
- Member 1, Member 2 and Member 3 assembly checks: passed. Member 1's checker has a narrowly scoped exception for Türkiye Scholarships' 10 distinct conditional rules; no requirement was removed or merged.
- Eligibility conformance suite: passed.
- Automated tests: **131 passed** using a temporary test-only Streamlit shim. This is not equivalent to running Streamlit itself. The Python 3.13 run emitted non-failing `datetime.utcnow()` deprecation warnings; the target Python 3.11 runtime has not been tested.
- Opportunity model validation: 21/21 records load; 146 requirement records are present.
- Opportunity data audit: **0 quote/source mismatches, 0 unapproved non-rejected curated rules, 1 explicitly rejected rule, 6 historical closed cycles, and 10 non-deadline planning/check markers**. Planning markers and vacancy-specific dates are labelled and are not exported as calendar deadlines.
- Ayesha demo acceptance: **1 eligible-now, 2 one-step-away, 8 future-target**. The eligible-now case is Google Summer of Code 2027; the two one-step-away cases are Imagine Cup and the Chinese Government Scholarship. The eligible result uses synthetic, explicitly self-reported demo evidence; the UI explains that such evidence is not independently verified. Ayesha's 65/100 CGPA is one point short of the official 70% Türkiye Scholarships bachelor threshold. A hypothetical increase to 70/100 unlocks that opportunity without changing the saved profile.
- Manual requirement evidence: optional, backward-compatible profile data; users can record a met/missing assessment and an evidence note. The result identifies it as self-reported.
- Smart CV import: local PDF text extraction now proposes multiple supported fields and requires individual student confirmation. Raw CV text and PDF bytes are not sent to AI; only an allowlisted skill list can be sent after consent.
- AI Application Assistant: includes motivation-letter and CV-bullet-point drafts, restricted to confirmed facts and labelled as drafts.
- Readiness PDF helper: automated test verifies a one-page PDF and its report heading; browser download path remains unverified.
- Security scanner: exits 0 with no findings. Reviewed HTML rendering sites are explicitly marked `# scan-ok` after checking static templates, escaped text and fixed status output.
- ZIP integrity: checked after final packaging.
- Live-feed publication now preserves AI-extracted rules as `proposed`; only a human curator can approve them. Existing verified snapshots display without a Groq key; the key is needed only to refresh/extract new feed content.

## PRD feature coverage snapshot

| PRD item | Code status | Evidence / limitation |
|---|---|---|
| FR-1 Student DNA Profile | Implemented | Profile fields, field confirmation state and backward-compatible per-requirement evidence records; browser flow unverified. |
| FR-2 Opportunity Radar | Implemented | 21 assigned records; expired cycles and planning markers are labelled rather than presented as live deadlines. |
| FR-3 Eligibility Engine and Evidence Ledger | Implemented | Conformance passes; manual evidence is explicitly self-reported, not independently verified. |
| FR-4 Future Readiness Engine | Implemented | Deterministic roadmap and dated actions; planning dates are labelled as markers. |
| FR-5 Opportunity Event Intelligence | Implemented | Profile/rule changes and deadline alerts are covered by tests; no live browser workflow test. |
| FR-6 Application Command Center | Implemented | Stages, document checklist, notes, and demo seed data covered by tests. |
| FR-7 Unlock Optimizer and What-If | Implemented | Same-scale CGPA simulation unlocks the verified Türkiye threshold; simulation does not mutate the saved profile. |
| FR-8 DNA Copilot | Implemented, runtime-unverified | Offline source fallback exists; live Groq path and actual Streamlit session not tested. |
| FR-9 Curator Console | Implemented, runtime-unverified | PIN gate, persistent HTTPS source captures, source history, stale/checked controls, proposal/publish workflow and RAG source ingestion exist; a human curator must review sources and current cycles. |
| FR-10 AI Application Assistant | Implemented, runtime-unverified | Motivation-letter and CV bullet drafts use confirmed facts, ask for missing facts, and are labelled drafts; live AI quality not tested. |
| FR-11 Unseen Opportunity Finder | Implemented | Ayesha acceptance test meets 1 eligible-now and at least 2 one-step-away; only confirmed live deadlines are eligible/one-step groups. |
| FR-12 Trust Shield | Implemented | Provenance/freshness warnings are present; current provider status still needs human review. |
| FR-13 Compare | Implemented | Up to three opportunities; browser flow unverified. |
| FR-14 Deadline Calendar Export | Implemented | ICS generator tested by unit tests; unconfirmed planning/rolling dates are excluded; no external calendar import test. |
| FR-15 Smart Profile Import | Implemented, runtime-unverified | Local conservative multi-field CV suggestions; each imported field requires student confirmation. |
| FR-16 Readiness Report | Implemented, runtime-unverified | One-page PDF generator tested; Streamlit download interaction not browser-tested. |

## Remaining release blockers

1. **Python 3.11 / real Streamlit runtime is not verified.** The available environment is Python 3.13.5 and does not have Streamlit installed. An installation attempt failed because package-index DNS/network access is unavailable. There is no Python 3.11 interpreter available. Therefore `streamlit run app.py`, the real browser flow, and the six-step acceptance walkthrough have not been performed. Do not claim that the app has been runtime-verified.
2. **Live Groq integration is not verified.** The Groq package/key are unavailable in this environment. Offline fallback is implemented, but live drafting and Copilot responses need a configured test environment.
3. **Provider-cycle freshness needs a human release review.** Six records represent published cycles that have closed. Eleven records use planning markers, vacancy-specific dates, or check-date placeholders rather than a published universal deadline. These are labelled and excluded from confirmed-deadline groups/calendar export, but a curator must review the official pages immediately before real users rely on them.
4. **No cloud deployment was performed.** No GitHub push, Streamlit Community Cloud app creation, hosted secrets configuration, production database or production authentication setup was performed. The current MVP remains SQLite + Streamlit. It is suitable only for a synthetic-data demo/staging deployment until durable production infrastructure is implemented and tested.
5. **Production persistence and authentication are not implemented.** The PRD describes Supabase Auth/Google sign-in and PostgreSQL row-level security for production. The current MVP uses SQLite and self-built authentication; do not use it for real student personal data or treat the Streamlit filesystem as durable storage.
6. **Manual evidence is self-reported.** The product displays this explicitly. A self-attestation is not documentary or provider verification; students must check official rules and supporting records before applying.
7. **AI-assisted feed records need curator approval.** The pipeline verifies source and deadline evidence automatically, but every extracted rule stays proposed until an authenticated curator approves it. A configured curator account/PIN and a human review session are required before any imported rule can affect eligibility.

## Pre-deploy commands

Run from the project root in Python 3.11 after installing `requirements.txt` (and `requirements-dev.txt` for tests):

```bash
python tools/check_member.py 1 .
python tools/check_member.py 2 .
python tools/check_member.py 3 .
python tools/conformance_eligibility.py .
python tools/audit_data_quality.py .
python tools/security_scan.py .
pytest -q
python -m compileall -q app.py core engines rag views pipeline tests tools
streamlit run app.py
```

Then manually complete all six PRD acceptance-demo steps, including two separately registered accounts, offline Copilot, event de-duplication, and the Ayesha opportunity groups. A green unit-test run alone is not a release approval.

## Deployment boundary

The current MVP is SQLite + Streamlit. A synthetic-data demo/staging deployment can use Streamlit Community Cloud after the Python 3.11 runtime smoke test passes in CI and a human browser walkthrough is completed. Select Python 3.11 in deployment settings and enter secrets only in the host Secrets field. The runtime dependency file pins Streamlit and keeps pytest in `requirements-dev.txt`.

A trusted production deployment is **not ready** until Supabase Auth/Google sign-in, PostgreSQL row-level security, durable private storage, backup/restore, retention/deletion, and two-account isolation are implemented and tested as specified by the PRD. The hosted SQLite MVP must not be used as durable storage for real student records. Do not commit `.env`, `.streamlit/secrets.toml`, databases, generated RAG indexes, or real student data to the public repository.
