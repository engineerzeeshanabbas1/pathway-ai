# Deploy Pathway AI securely (Streamlit Community Cloud + GitHub)

## 1. Before you push
1. Unzip, then run `pip install -r requirements.txt` and `streamlit run app.py`. Click the demo student and open every page.
2. Run `pytest -q` and `python tools/security_scan.py .`. Both must pass.
3. Make sure `data/*.db` and `.streamlit/secrets.toml` do NOT exist in the folder (they are in .gitignore).

## 2. GitHub (do this first, as the repo owner)
1. Turn on two-factor sign-in for every team member.
2. Create the repository. Public is fine because no secrets are stored in it.
3. Settings > Code security: enable Secret scanning and Push protection, and Dependabot alerts.
4. Settings > Branches: protect `main` (require a pull request and the CI check).
5. Settings > Secrets and variables > Actions: add `GROQ_API_KEY` and `CONTACT_EMAIL` (only needed for the live feed workflow).
6. Push the project. Check the Actions tab: the CI (tests and security scan) must be green.

## 3. Streamlit Community Cloud
1. Go to share.streamlit.io and sign in with GitHub. Authorise only this repository.
2. New app: pick the repository, branch `main`, main file `app.py`.
3. Advanced settings: Python 3.11. Paste secrets (TOML), never into the repo:
   ```
   CURATOR_PIN = "choose-a-long-random-pin"
   GROQ_API_KEY = "your key from console.groq.com"
   GROQ_MODEL = "a model name that is active in your Groq console"
   ```
4. Deploy. First boot can take a few minutes. If the app runs out of memory, remove `sentence-transformers` and `faiss-cpu` from requirements.txt; the Copilot falls back to TF-IDF automatically.

## 4. After deploy: smoke test (5 minutes)
Demo sign-in > Dashboard > Radar (Open, Save, Compare) > Roadmap what-if > Copilot question > Events > Applications > .ics download. Repeat once on a phone and check the bottom navigation bar.

## 5. Security habits
- Never paste a real key into a file, chat or issue. If one leaks: revoke it in Groq at once and create a new one.
- Use synthetic data only. The MVP uses SQLite and self-built sign-in; Streamlit's free storage can reset.
- Keep the curator PIN secret. The curator page stays disabled when `CURATOR_PIN` is not set.
- Restrict the app to invited people in Streamlit sharing settings if you do not want it public before judging.
- Production plan: move to Supabase (database, Auth, Google sign-in) with row-level security.
