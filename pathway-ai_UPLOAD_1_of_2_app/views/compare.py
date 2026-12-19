"""Side-by-side comparison of up to three opportunities."""
from __future__ import annotations
import streamlit as st
from core import session, store, theme, presentation
from engines import eligibility


def render() -> None:
    theme.inject_css(); theme.page_header("Compare opportunities", "Review fit, requirements and deadlines side by side")
    try:
        profile = session.get_current_profile(); opps = store.load_opportunities(); results = eligibility.evaluate_all(profile, opps)
        by_id = {o.id: o for o in opps}
        initial = [x for x in st.session_state.get("compare_ids", []) if x in by_id][:3]
        selected = st.multiselect("Choose up to three", list(by_id), default=initial, max_selections=3, format_func=lambda x: by_id[x].title)
        if not selected: st.info("Select opportunities to compare."); return
        columns = st.columns(len(selected)); ranked = []
        for col, oid in zip(columns, selected):
            opp, result = by_id[oid], results[oid]
            met = sum(r.status == "met" and r.classification == "mandatory" for r in result.results)
            missing = sum(r.status == "missing" and r.classification == "mandatory" for r in result.results)
            with col:
                with st.container(border=True):
                  theme.opp_head(opp.title, opp.provider, opp.category)
                st.write(f"Funding: {opp.funding}"); st.write(f"Deadline: {presentation.deadline_label(opp)}")
                st.write(f"Level: {', '.join(opp.study_levels) or 'Not specified'}")
                self_reported = any(r.classification == "mandatory" and r.evidence.startswith("Self-reported:") for r in result.results)
                verdict_label = "Eligible — based on your evidence" if result.verdict == "eligible" and self_reported else None
                st.markdown(theme.badge(result.verdict, verdict_label), unsafe_allow_html=True)  # scan-ok: theme.badge escapes the optional label.
                if self_reported: st.caption("Includes student-reported evidence; not independently verified.")
                st.metric("Readiness", f"{result.readiness_pct}%")
                st.write(f"Mandatory met/missing: {met}/{missing}")
                st.write("Documents: " + (", ".join(opp.documents) if opp.documents else "Not listed"))
                ranked.append((result.readiness_pct, opp.deadline, opp.title))
        best = sorted(ranked, key=lambda x: (-x[0], x[1]))[0]
        st.caption(f"Best fit by readiness, then earliest deadline: {best[2]}")
    except Exception:
        st.warning("Comparison is temporarily unavailable. Please try again.")
