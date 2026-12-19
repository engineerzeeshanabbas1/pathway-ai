# ASSEMBLY GUIDE (Member 1 only)

## Timeline (suggested)
| When | Everyone | Member 1 extra |
| --- | --- | --- |
| Hour 0 | Create GitHub repo `pathway-ai-studio`, add the `skeleton/` files. Each member starts their AI chat with contract + shared files + own brief | Set up Streamlit Cloud and Groq key |
| Day 1 | Phases 1-2 of own brief; test in isolation | Share store.py and models early so others can test |
| Day 1 evening | **Sync 1:** each member pushes engines/core files to a branch | Merge, run `pytest`, fix imports |
| Day 2 morning | Pages + data (phases 3-4); human-verify opportunities | Boot app, run through the demo |
| Day 2 afternoon | **Sync 2:** push everything | Final merge, deploy, demo rehearsal, freeze |

## Merge steps
1. Branches: `member1`, `member2`, `member3`. Each member commits only their own paths (section 1 of the contract), so merges never conflict.
2. Copy `skeleton/` to the repo root. Add `__init__.py` in `engines/`, `rag/`, `views/`.
3. `pip install -r requirements.txt`, run `python tools/conformance_eligibility.py .` and `pytest -q`. Fix by pasting the exact error + the owner's file into that owner's AI chat ("fix only this error, keep signatures").
4. Create `.streamlit/secrets.toml` from the example (`GROQ_API_KEY`, `GROQ_MODEL`, `CURATOR_PIN`). Check the model name in the Groq console; replace the default if it is retired.
5. Run `python -c "from rag.ingest import build_index; print(build_index())"` and `streamlit run app.py`.
6. Smoke test checklist (first: click the demo button and visit every page; all must show content): create two accounts and confirm neither can see the other's profile; wrong password, lockout after 5 tries and sign out work; sidebar shows 10 pages after sign-in; each demo profile loads; Radar lists about 21 opportunities; Evidence Ledger shows source quotes; What-If shows before/after and the profile stays unchanged; saving a profile change creates exactly one event (repeat save creates none); Curator publish of a changed requirement creates events; Copilot answers with citations; Copilot still shows sources with no Groq key; `.ics` downloads and opens in a calendar app.
7. Validate data: run a one-off script loading every JSON with `Opportunity.model_validate`; fix any failure with the owning member.
8. Security: follow `docs/06_GITHUB_SECURITY.md` and run `python tools/security_scan.py .` until it prints no problems.
9. Deploy: push to GitHub (public repo, secrets excluded), Streamlit Community Cloud -> New app -> `app.py`, paste secrets in Advanced settings. Set `PATHWAY_TODAY` to a fixed date in secrets if deadlines are about to pass before judging. Open the app yourself before the judging time because free apps sleep.
10. If the app runs out of memory on Streamlit Cloud, remove `sentence-transformers` and `faiss-cpu` from `requirements.txt`; the retriever automatically falls back to TF-IDF.

## Integration rules
* A mismatch between modules is fixed in the file whose signature differs from the contract, never in the contract.
* Do not let any member edit `core/models.py`. If a field is truly missing, Member 1 adds it with a default value and tells the others.
* Freeze features at the end of Day 2 afternoon; spend the last hours on data accuracy and rehearsal.
