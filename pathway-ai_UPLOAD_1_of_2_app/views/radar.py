"""Opportunity discovery radar."""
from __future__ import annotations
import html
from uuid import uuid4
import streamlit as st
from core import theme, store, session, config, presentation
from core.models import Application
from engines import eligibility, optimizer, trust, calendar_export


def _open(opp_id):
    session.go("detail", opp_id)


def render() -> None:
    theme.inject_css()
    theme.page_header("Opportunity Radar", "Discover, filter and save opportunities matched to your goals.")
    try:
        profile = session.get_current_profile()
        if profile is None:
            st.info("Sign in to explore opportunities.")
            return
        opps = store.load_opportunities()
        results = eligibility.evaluate_all(profile, opps)
    except Exception:
        st.warning("Opportunity data is temporarily unavailable.")
        return
    if not opps:
        st.info("No opportunities are loaded yet.")
        return
    q = st.text_input("Search opportunities", placeholder="Search title, provider or field")
    c1, c2, c3 = st.columns(3)
    categories = c1.multiselect("Category", sorted({o.category for o in opps}), default=[])
    funding_options = sorted({o.funding for o in opps if o.funding})
    funding = c2.multiselect("Funding", funding_options, default=[])
    levels = c3.multiselect("Study level", ["Bachelor", "Master", "PhD"], default=[])
    c4, c5, c6 = st.columns(3)
    fields = c4.multiselect("Field", sorted({f for o in opps for f in o.fields if f != "Any"}), default=[])
    open_only = c5.checkbox("Open only", value=True)
    days = c6.number_input("Deadline within days (0 = any)", min_value=0, max_value=730, value=0, step=7)
    sort_by = st.selectbox("Sort", ["Best readiness", "Soonest deadline", "Title"])
    today = config.today()
    filtered = []
    for opp in opps:
        if q and q.lower() not in f"{opp.title} {opp.provider} {' '.join(opp.fields)}".lower():
            continue
        if categories and opp.category not in categories: continue
        if funding and opp.funding not in funding: continue
        if levels and not set(levels).intersection(opp.study_levels): continue
        if fields and not ("Any" in opp.fields or set(fields).intersection(opp.fields)): continue
        if open_only and (opp.deadline < today or not presentation.has_confirmed_deadline(opp)): continue
        if days and not (0 <= (opp.deadline - today).days <= days): continue
        filtered.append(opp)
    if sort_by == "Best readiness": filtered.sort(key=lambda o: results.get(o.id).readiness_pct if results.get(o.id) else 0, reverse=True)
    elif sort_by == "Soonest deadline": filtered.sort(key=lambda o: o.deadline)
    else: filtered.sort(key=lambda o: o.title.lower())
    try:
        groups = optimizer.group_unseen(profile, opps, results)
    except Exception:
        groups = {"eligible_now": [], "one_step_away": [], "future_target": []}
    tab_unseen, tab_all = st.tabs(["Unseen for you", "All opportunities"])
    with tab_unseen:
        labels = [("eligible_now", "Eligible now"), ("one_step_away", "One step away"), ("future_target", "Future target")]
        by_id = {o.id: o for o in filtered}
        for key, label in labels:
            st.subheader(label)
            ids = [oid for oid in groups.get(key, []) if oid in by_id]
            if not ids:
                st.caption("No matching opportunities in this group.")
            for oid in ids:
                _render_card(by_id[oid], profile, results.get(oid), 'unseen')
    with tab_all:
        st.caption(f"Showing {len(filtered)} of {len(opps)} opportunities.")
        for opp in filtered:
            _render_card(opp, profile, results.get(opp.id), 'all')
    try:
        if st.button("Download deadlines (.ics)"):
            data = calendar_export.build_ics(filtered, profile)
            st.download_button("Download calendar file", data=data, file_name="pathway-deadlines.ics", mime="text/calendar")
    except Exception:
        st.warning("Calendar export is currently unavailable.")


def _toggle_compare(opp_id, key):
    ids = [i for i in st.session_state.get("compare_ids", []) if i != opp_id]
    if st.session_state.get(key):
        if len(ids) < 3: ids.append(opp_id)
        else: st.session_state["compare_limit_hit"] = True
    st.session_state["compare_ids"] = ids


_CHIP = {"eligible": "eligible", "needs_verification": "needs_verification", "not_yet_eligible": "not_yet_eligible", "not_eligible": "not_eligible"}


def _render_card(opp, profile, result, scope="main"):
    report = trust.trust_report(opp)
    with st.container(border=True):
        chip = theme.badge(_CHIP.get(result.verdict, result.verdict)) if result else ""
        theme.opp_head(opp.title, opp.provider, opp.category, chip)
        theme.pills([presentation.deadline_label(opp), opp.funding or "", f"Trust {report.score}/100"])
        if result:
            self_reported = any(r.classification == "mandatory" and r.evidence.startswith("Self-reported:") for r in result.results)
            st.markdown(f'<div class="oc-muted">{result.readiness_pct}% ready</div>' + theme.progress_bar(result.readiness_pct), unsafe_allow_html=True)  # scan-ok: numeric values and fixed markup.
            if self_reported:
                st.caption("Includes student-reported evidence, not independently verified.")
        b0, b1, b2 = st.columns([1, 1, 4])
        if b0.button("Open", key=f"open-{scope}-{opp.id}", type="primary"):
            _open(opp.id)
        if b1.button("Save", key=f"save-{scope}-{opp.id}"):
            try:
                store.upsert_application(Application(id=uuid4().hex, profile_id=profile.id, opportunity_id=opp.id, stage="Saved"))
                st.success("Saved to your applications.")
            except Exception:
                st.warning("Could not save this opportunity.")
        ckey = f"compare-check-{scope}-{opp.id}"
        st.session_state[ckey] = opp.id in st.session_state.get("compare_ids", [])
        b2.checkbox("Compare", key=ckey, on_change=_toggle_compare, args=(opp.id, ckey))
        if st.session_state.pop("compare_limit_hit", False):
            st.warning("You can compare up to three opportunities.")
