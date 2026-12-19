"""Usage: python tools/check_member.py N [folder]   (folder = repo root containing your files; default '.')
Checks required files exist, required functions exist with the right argument names, and data validates."""
import ast, json, sys
from pathlib import Path

REQ = {
 1: {"core/store.py": {"init_db":[], "reset_demo":[], "list_profiles":[], "get_profile":["profile_id"], "save_profile":["profile"],
        "load_opportunities":[], "get_opportunity":["opportunity_id"], "save_opportunity":["opp"], "add_event":["event"],
        "list_events":["profile_id","unread_only"], "mark_event_read":["event_id"], "upsert_application":["app"],
        "list_applications":["profile_id"], "get_application":["profile_id","opportunity_id"], "add_report":["opportunity_id","profile_id","text"], "create_user":["email","password_hash","display_name"], "get_user_by_email":["email"], "set_login_state":["user_id","failed_attempts","locked_until"], "delete_user_data":["user_id"], "list_reports":[]},
     "core/auth.py": {"register":["email","password","display_name"], "login":["email","password"], "login_demo":["profile_id"], "logout":[], "current_user_id":[], "delete_account":["password"], "export_my_data":[], "hash_password":["password"], "verify_password":["password","stored"]},
     "views/auth.py": {"render":[]}, "tests/test_auth.py": {},
     "core/session.py": {"get_current_profile":[], "set_current_profile":["profile"], "go":["page_key","opportunity_id"]},
     "core/ai_client.py": {"chat":["system","user","temperature","max_tokens"], "available":[]},
     "core/extraction.py": {"propose_requirements":["source_text","opportunity_id"]},
     "app.py": {}, "views/dashboard.py": {"render":[]}, "views/profile.py": {"render":[]}, "views/applications.py": {"render":[]}, "views/curator.py": {"render":[]},
     "data/demo_profiles.json": None, "data/opportunities/m1.json": None, "tests/test_store.py": {}, "README.md": None},
 2: {"engines/eligibility.py": {"evaluate":["profile","opp","as_of"], "evaluate_all":["profile","opps"]},
     "engines/readiness.py": {"build_roadmap":["profile","opps","results"]},
     "engines/optimizer.py": {"rank_unlocks":["profile","opps","top_n"], "simulate":["profile","opps","changes"], "group_unseen":["profile","opps","results"]},
     "views/detail.py": {"render":[]}, "views/roadmap.py": {"render":[]}, "views/compare.py": {"render":[]},
     "data/opportunities/m2.json": None, "tests/test_eligibility.py": {}, "tests/test_optimizer.py": {}},
 3: {"engines/events.py": {"profile_change_events":["old","new","opps"], "opportunity_change_events":["old","new","profiles"], "deadline_events":["profile","opps","days"]},
     "engines/trust.py": {"trust_report":["opp"]}, "engines/calendar_export.py": {"build_ics":["opps","profile"]},
     "rag/ingest.py": {"build_index":[]}, "rag/retriever.py": {"retrieve":["query","opportunity_id","k"]},
     "rag/copilot.py": {"answer":["question","profile","opportunity_id"]},
     "views/radar.py": {"render":[]}, "views/events_feed.py": {"render":[]}, "views/copilot.py": {"render":[]},
     "data/opportunities/m3.json": None, "data/rag_eval.json": None, "tests/test_events.py": {}, "tests/test_trust.py": {}, "tests/test_rag.py": {}},
}
EXPECTED_IDS = {1: ['m1-chevening', 'm1-gsoc', 'm1-cern-summer-student', 'm1-rotary-peace', 'm1-imagine-cup', 'm1-turkiye-burslari', 'm1-erasmus-mundus'], 2: ['m2-commonwealth-masters', 'm2-daad-study', 'm2-mitacs-globalink', 'm2-un-internship', 'm2-nasa-space-apps', 'm2-stipendium-hungaricum', 'm2-fulbright-pakistan'], 3: ['m3-gates-cambridge', 'm3-mext', 'm3-aga-khan-isp', 'm3-daad-rise', 'm3-global-ugrad', 'm3-hult-prize', 'm3-csc-china']}
FIELDS = {"nationality","country_of_residence","degree_level","completed_degree","field_of_study","cgpa","semester","graduation_window",
          "age","language_test","experience_months","publications","certificate","skill","documents","other"}

def main():
    n = int(sys.argv[1]); root = Path(sys.argv[2] if len(sys.argv) > 2 else ".")
    sys.path.insert(0, str(root))
    errs = []
    for rel, funcs in REQ[n].items():
        p = root / rel
        if not p.exists(): errs.append(f"MISSING FILE {rel}"); continue
        if rel.endswith(".py"):
            try: tree = ast.parse(p.read_text())
            except SyntaxError as e: errs.append(f"SYNTAX ERROR {rel}: {e}"); continue
            defs = {x.name: [a.arg for a in x.args.args] for x in ast.walk(tree) if isinstance(x, ast.FunctionDef)}
            for fn, args in (funcs or {}).items():
                if fn not in defs: errs.append(f"{rel}: missing function {fn}")
                elif defs[fn][:len(args)] != args: errs.append(f"{rel}: {fn} arguments {defs[fn]} should start with {args}")
        if rel.endswith(".json"):
            try: json.loads(p.read_text())
            except Exception as e: errs.append(f"BAD JSON {rel}: {e}")
    try:
        from core.models import Opportunity, Profile
        opp_file = root / f"data/opportunities/m{n}.json"
        if opp_file.exists():
            opps = [Opportunity.model_validate(o) for o in json.loads(opp_file.read_text())]
            if len(opps) != 7: errs.append(f"expected 7 opportunities, found {len(opps)}")
            if sorted(o.id for o in opps) != sorted(EXPECTED_IDS[n]): errs.append(f"opportunity ids must be exactly {EXPECTED_IDS[n]}")
            for o in opps:
                if not o.id.startswith(f"m{n}-"): errs.append(f"{o.id}: id must start with m{n}-")
                if not o.official_url.startswith("https://"): errs.append(f"{o.id}: official_url must be https")
                # Türkiye Scholarships has separate age and academic thresholds for
            # Bachelor, Master, PhD and Health Sciences. Those distinct conditional
            # rules are required for accurate evaluation, so this one record may
            # contain 10 rather than collapsing materially different criteria.
            max_requirements = 10 if o.id == "m1-turkiye-burslari" else 9
            if not 5 <= len(o.requirements) <= max_requirements:
                errs.append(f"{o.id}: needs 5-{max_requirements} requirements")
                for r in o.requirements:
                    if r.field not in FIELDS: errs.append(f"{r.id}: unknown field {r.field}")
                    if r.source_quote.strip() == "": errs.append(f"{r.id}: empty source_quote")
                src = root / f"data/sources/{o.id}.txt"
                if not src.exists() or len(src.read_text().split()) < 150: errs.append(f"{o.id}: data/sources/{o.id}.txt missing or under 150 words")
        pf = root / "data/demo_profiles.json"
        if n == 1 and pf.exists():
            ps = [Profile.model_validate(x) for x in json.loads(pf.read_text())]
            if len(ps) != 4: errs.append(f"expected 4 demo profiles, found {len(ps)}")
    except ImportError as e:
        errs.append(f"cannot import shared models (put skeleton/core in the folder): {e}")
    except Exception as e:
        errs.append(f"DATA VALIDATION FAILED: {e}")
    print("\n".join(errs) if errs else f"Member {n}: all checks passed")
    sys.exit(1 if errs else 0)
main()
