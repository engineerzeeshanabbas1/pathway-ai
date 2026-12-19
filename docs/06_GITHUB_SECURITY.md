# GITHUB AND DEPLOYMENT SECURITY (Member 1 follows at assembly)
Before the first push:
1. Copy `tools/` and the whole `skeleton/` (including `.gitignore`, `.github/`, `SECURITY.md`) to the repo root.
2. Run `python tools/security_scan.py .` and fix everything it reports. Run `git status` and confirm no `secrets.toml`, `.env`, `.db` or `data/index` files are staged.
3. Never type a real key into any file in the repo. Keys live only in `.streamlit/secrets.toml` (local, ignored) and in Streamlit Cloud > App settings > Secrets.
4. If a key was ever committed: revoke it in the provider console immediately and create a new one. Deleting the commit is not enough.
GitHub settings (Settings > Security): enable Secret scanning and Push protection, Dependabot alerts, and branch protection on `main` (require the `ci` check). Enable two-factor authentication on every member's GitHub account. Invite members with the minimum role they need.
Streamlit Cloud: deploy from `main`; set secrets in the app settings; keep the repo free of the database file (the app creates `data/pathway.db` at runtime); use a long random `CURATOR_PIN`.
Groq: use a key created only for this project with a usage limit if available; rotate it after the hackathon.
Dependencies: pin versions in `requirements.txt` after the final successful run (`pip freeze` for the direct dependencies) and keep Dependabot on.
After merging all members' files run the scan again. The CI workflow runs it on every push.
