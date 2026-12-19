import streamlit as st
from core import store, session, theme, config, presentation
from core.models import Verdict


def _build_readiness_report(profile, opps, results, actions) -> bytes:
    """Create the PRD's one-page, locally generated readiness PDF."""
    import fitz

    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    x, y = 42, 48
    page.insert_text((x, y), "PATHWAY AI STUDIO", fontsize=10, color=(0.35, 0.29, 0.90))
    y += 30
    page.insert_text((x, y), "Student Readiness Report", fontsize=21, color=(0.09, 0.14, 0.23))
    y += 26
    page.insert_text((x, y), f"Prepared: {config.today().isoformat()}  |  Student: {profile.display_name[:70]}", fontsize=9)
    y += 24
    summary = [
        f"Field: {profile.field}   Degree: {profile.degree_level}",
        f"Nationality: {profile.nationality}   Institution: {profile.institution or 'Not provided'}",
        f"CGPA: {profile.cgpa if profile.cgpa is not None else 'Not provided'} / {profile.cgpa_scale:g}",
    ]
    for line in summary:
        page.insert_text((x, y), line[:105], fontsize=9)
        y += 15
    y += 10
    page.insert_text((x, y), "ELIGIBILITY SNAPSHOT", fontsize=11, color=(0.09, 0.14, 0.23))
    y += 18
    open_opps = [o for o in opps if o.deadline >= config.today()]
    counts = {v: sum(1 for o in open_opps if results.get(o.id) and results[o.id].verdict == v)
              for v in ("eligible", "needs_verification", "not_yet_eligible", "not_eligible")}
    for label, value in counts.items():
        page.insert_text((x, y), f"{label.replace('_', ' ').title()}: {value}", fontsize=9)
        y += 14
    y += 8
    page.insert_text((x, y), "MATCHED OPPORTUNITIES", fontsize=11, color=(0.09, 0.14, 0.23))
    y += 18
    for opp in sorted(open_opps, key=lambda item: item.deadline)[:8]:
        result = results.get(opp.id)
        if result is None:
            continue
        line = f"{opp.title[:48]} — {result.verdict.replace('_', ' ')} — {presentation.deadline_label(opp)}"
        page.insert_text((x, y), line[:105], fontsize=8.5)
        y += 14
    y += 8
    page.insert_text((x, y), "ROADMAP PRIORITIES", fontsize=11, color=(0.09, 0.14, 0.23))
    y += 18
    for action in actions[:6]:
        marker = next((o for o in opps if o.id in action.opportunity_ids and not presentation.has_confirmed_deadline(o)), None)
        target_opp = marker or next((o for o in opps if o.id in action.opportunity_ids), None)
        target = presentation.deadline_label(target_opp) if target_opp else (action.target_date or 'to be set')
        line = f"{action.priority}. {action.title} (target: {target})"
        page.insert_text((x, y), line[:105], fontsize=8.5)
        y += 14
    y = min(y + 18, 790)
    page.insert_textbox(fitz.Rect(x, y, 550, 825),
        "Eligibility is an evidence-based assessment, not a prediction of admission or selection. "
        "Unverified requirements need confirmation. Check every deadline and requirement on the official provider page.",
        fontsize=8, color=(0.35, 0.39, 0.46))
    return doc.tobytes()

def render() -> None:
    theme.inject_css()
    profile=session.get_current_profile(); opps=store.load_opportunities()
    theme.page_header(f"Welcome back, {profile.display_name.split()[0] if profile and profile.display_name else 'Student'}","Here is where you stand today and the next step that matters most.","Your learning pathway")
    profile=session.get_current_profile(); opps=store.load_opportunities()
    try:
        from engines.eligibility import evaluate_all
        results=evaluate_all(profile,opps)
    except Exception: results={}
    open_opps=[o for o in opps if o.deadline>=config.today() and presentation.has_confirmed_deadline(o)]
    pcts=[results[o.id].readiness_pct for o in open_opps if o.id in results]
    avg=round(sum(pcts)/len(pcts)) if pcts else 0
    try:
        from engines.optimizer import rank_unlocks
        suggestions=rank_unlocks(profile,opps,top_n=1)
    except Exception: suggestions=[]
    apps=store.list_applications(profile.id); events=store.list_events(profile.id)
    open_ids={o.id for o in open_opps}
    try:
        from engines.optimizer import group_unseen
        unseen = group_unseen(profile, opps, results)
        eligible = len(unseen["eligible_now"])
        near = len(unseen["one_step_away"])
    except Exception:
        eligible = sum(1 for oid, r in results.items() if oid in open_ids and r.verdict == "eligible")
        near = sum(1 for oid, r in results.items() if oid in open_ids and
                   r.verdict in {"not_yet_eligible", "needs_verification"} and
                   sum(x.classification == "mandatory" and x.status in {"missing", "unverified"}
                       for x in r.results) == 1)
    theme.stat_tiles([("Eligible now",eligible,"star"),("One step away",near,"flag"),("Unread events",len(store.list_events(profile.id,True)),"bell"),("Applications",len(apps),"folder")])
    st.caption("Eligibility uses confirmed profile details. Any manual condition you confirm is labelled self-reported and is not independently verified.")
    left,right=st.columns([1,1.2],gap="large")
    with left:
        with st.container(border=True):
            st.markdown("#### Readiness")
            theme.readiness_ring(avg,"Average mandatory readiness across open opportunities")
        with st.container(border=True):
            st.markdown("#### Your next best action")
            if suggestions:
                st.markdown(f"**{suggestions[0].title}**")
                st.caption("This one step moves you closer to:")
                for oid in suggestions[0].unlocks:
                    item=next((o for o in opps if o.id==oid),None)
                    if item:
                        suffix = " (planning marker, next call not confirmed)" if not presentation.has_confirmed_deadline(item) else ""
                        st.markdown(f"- {item.title}{suffix}")
            else: st.write("Complete your roadmap and confirm your profile details.")
    with right:
        with st.container(border=True):
            st.markdown("#### Upcoming deadlines")
            for o in open_opps[:5]:
                days=(o.deadline-config.today()).days
                a,b2=st.columns([4,1])
                with a:
                    theme.opp_head(o.title, o.provider, presentation.deadline_label(o), f'<span class="oc-days">{int(days)} days</span>')
                if b2.button("View",key=f"dash-{o.id}"):
                    st.session_state["selected_opp_id"]=o.id
                    page=st.session_state.get("_pages",{}).get("detail")
                    if page: st.switch_page(page)
        with st.container(border=True):
            st.markdown("#### Recent activity")
            if not events: st.caption("No recent events yet.")
            for e in events[:3]: st.markdown(f"**{e.title}**  \n{e.detail}")
    try:
        from engines.readiness import build_roadmap
        report_actions = build_roadmap(profile, opps, results) if results else []
        report_bytes = _build_readiness_report(profile, open_opps, results, report_actions)
        st.download_button("Download one-page readiness report (PDF)", report_bytes,
                           file_name="pathway_readiness_report.pdf", mime="application/pdf")
    except Exception:
        st.caption("Readiness report is temporarily unavailable.")
