# Integration audit — 2026-12-19

## Assembly and compatibility

- Combined the original shared skeleton and Member 1, Member 2 and Member 3 output archives.
- Preserved the original PRD, shared contract document, member briefs, examples and assignment list. The only shared-model change is an optional, backward-compatible per-requirement evidence field, documented below as necessary for the PRD Evidence Ledger.
- All 21 opportunity records load against the shared Pydantic model; 146 requirement records are present; all 21 records carry an explicit timezone label.
- All three `check_member.py` checks and `conformance_eligibility.py` pass. Member 1's Türkiye Scholarships record has 10 separate conditional rules; the checker now has a one-record exception rather than collapsing distinct official thresholds.
- `security_scan.py` exits 0 with no findings. Reviewed safe HTML templates/outputs are marked `# scan-ok`; dynamic text is escaped or fixed enum output.
- Python compilation succeeds in the available Python 3.13.5 environment.
- Automated suite: 131 passed using a temporary test-only Streamlit shim. Streamlit itself is not installed, so this does not establish a real UI launch. Python 3.13 emitted non-failing `datetime.utcnow()` deprecation warnings.

## Corrective work completed

1. **Official evidence audit:** added exact provider excerpts and corrected source quotations against official provider pages. Latest audit reports zero quote/source mismatches and zero unapproved non-rejected rules. One Mitacs requirement remains explicitly rejected because its quoted graduation window belongs to a different partner section.
2. **Cycle and date handling:** corrected the DAAD STEM call date from the approximate date to the official database page's displayed date. The data audit distinguishes six expired published cycles from ten rolling, planning, vacancy-specific or check-date markers. The UI labels these clearly; non-confirmed dates are excluded from calendar exports and deadline alerts.
3. **Ayesha acceptance:** updated only synthetic demo data and used the existing official Türkiye Scholarships 70% bachelor threshold. Ayesha's 65/100 score produces a single actionable CGPA gap; the What-If simulation to 70/100 unlocks the opportunity. The original kit mentioned an IELTS What-If unlock, but none of the 21 assigned official opportunity records has a published numeric language-test threshold; using IELTS would require inventing a threshold. The demo therefore uses the verified 70% CGPA threshold instead, with no official requirement weakened or fabricated. Demo requirement attestations are explicitly labelled synthetic/self-reported; Google Summer of Code 2027 supplies the confirmed-deadline eligible-now case; Imagine Cup and the Chinese Government Scholarship each have one explicit remaining manual gap. Stipendium Hungaricum has two unverified Pakistan-specific partner/field checks. Hult Prize and Türkiye Scholarships retain planning markers until their current-cycle closing dates are confirmed; Erasmus Mundus uses a general-window planning proxy because each consortium sets its own deadline. CERN's live 2027 vacancy now confirms the 21 January 2027, 23:59 Geneva-time closing date, so it is treated as a published deadline rather than a planning marker. Current confirmed-live distribution: one eligible-now, two one-step-away and eight future-target. Türkiye Scholarships remains a future planning target until the 2027 call deadline is confirmed; its verified 70% CGPA requirement still supports a clearly labelled What-If preparation scenario.
4. **Manual Evidence Ledger:** added an optional backward-compatible `Profile.requirement_evidence` map. This is a documented compatibility implementation detail: existing profiles deserialize unchanged because the field defaults to an empty map. It allows the student to record a met/missing assessment and short evidence note for a genuinely manual rule. Results identify the note as self-reported and not independently verified. This is necessary for the PRD's requirement-by-requirement evidence ledger and for a useful manual-review flow; it does not auto-approve curator rules.
5. **Smart Profile Import:** expanded local PDF extraction from skills-only suggestions to conservative multi-field suggestions for supported profile fields. Every proposed field requires individual user confirmation. PDF bytes and raw CV text remain local; optional AI receives only an allowlisted skill list after consent.
6. **AI Application Assistant:** added CV bullet-point drafting alongside motivation-letter drafting. Prompts restrict output to confirmed facts, request missing facts rather than inventing them, and label the output as a draft.
7. **Deadline integrity:** introduced shared presentation helpers so rolling dates, planning markers and closed cycles are not displayed as confirmed deadlines. Calendar export and approaching-deadline alerts skip non-confirmed date markers.
8. **Curator source workflow:** added persistent HTTPS source captures, curator confirmation, source history, stale/checked controls, and RAG retrieval from saved captures. Publishing a new deadline or rule now requires a saved source capture.
9. **Security review:** documented and marked the reviewed static/escaped HTML rendering sites; updated the scanner to honor the repository's documented `# scan-ok` convention.
10. **Readiness Report:** FR-16's one-page local PDF generation remains included and is covered by the PDF helper test.
11. **Groq model compatibility:** replaced the retired `llama-3.3-70b-versatile` default with the current `openai/gpt-oss-20b` model ID and updated the secrets example; the live service still requires a configured key and runtime test.

## Demo acceptance evidence

`tests/test_demo_acceptance.py` asserts:
- At least one eligible-now opportunity.
- At least two one-step-away opportunities.
- The CGPA What-If scenario improves/unlocks Türkiye Scholarships.
- The saved demo profile remains unchanged by simulation.

`core/store.py` seeds Ayesha's two application records and one event on first database initialization. Demo reset restores synthetic data only.

## Remaining unverified items

1. The environment runs Python 3.13.5, has no Python 3.11 interpreter, and has no Streamlit or Groq package. A Streamlit installation attempt failed due DNS/network unavailability. A real `streamlit run app.py` smoke test and browser walkthrough therefore remain unperformed.
2. Live Groq Copilot and drafting are not tested. Offline fallback is implemented.
3. Six opportunity records are closed published cycles; ten date fields are explicitly marked as planning, rolling, vacancy-specific or check-date markers. A human curator must review official pages immediately before a public release.
4. No GitHub push, Streamlit Cloud deployment, hosted secrets configuration, Supabase setup or production database migration was performed. Those steps require the user's deployment account and credentials and are not claimed as completed.

## Honest release status

The integrated code, data validation, demo acceptance tests and security scan now pass in the available test environment. The repository is **deployment-prepared but not deployment-certified** because Python 3.11/real Streamlit runtime and live AI service checks could not be run here. Do not describe it as fully production-verified until the remaining runtime and human provider-cycle review are completed.


## Release-candidate hardening — 2026-12-19

- Corrected the Member 1 structural checker for the Türkiye Scholarships record: it contains 10 distinct conditional rules because Bachelor/Master/PhD age limits and undergraduate/graduate/health-sciences academic thresholds cannot safely be collapsed. The exception is limited to `m1-turkiye-burslari`; other records retain the 5–9 requirement bound. No eligibility requirement was removed or weakened.
- Corrected live-feed publication to keep all AI-extracted requirements `proposed`. Automatic source/deadline verification is not curator approval. The existing PIN-protected Curator Console is the approval path; proposed rules are excluded from eligibility until a human curator approves them.
- Corrected feed display so already-committed verified snapshots remain visible without `GROQ_API_KEY`. The key is needed only by the refresh/extraction pipeline. `LIVE_FEED_ENABLED` remains the visibility switch.
- Latest data audit: 21 opportunities, 146 requirements, zero quote/source mismatches, zero unapproved non-rejected curated rules, one explicitly rejected rule, six historical closed cycles, and ten non-deadline planning/check markers.
- Latest Ayesha distribution: 1 eligible now, 2 one-step away, 8 future targets.
- Latest test run: 131 passed with a temporary test-only Streamlit shim on Python 3.13.5. This does not replace a Python 3.11 real-Streamlit smoke test.
- CI was strengthened to run all member checks, compile, eligibility conformance, data audit, security scan, pytest, and a real Streamlit health-endpoint smoke test under Python 3.11. The workflow itself still needs to execute on GitHub before its result can be claimed.

- Refreshed the CERN Summer Student Programme 2027 record from the live official vacancy: deadline before 21 January 2027 at 23:59 Geneva time (CET), with the date now treated as confirmed.
