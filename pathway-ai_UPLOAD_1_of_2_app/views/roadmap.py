"""Readiness roadmap, unlock suggestions and safe what-if simulator."""
from __future__ import annotations
import html
import streamlit as st
from core import session, store, theme, presentation
from engines import eligibility, optimizer, readiness


def render() -> None:
    theme.inject_css(); theme.page_header("Your roadmap", "Turn eligibility gaps into practical next steps")
    try:
        profile = session.get_current_profile(); opps = store.load_opportunities(); results = eligibility.evaluate_all(profile, opps)
        theme.section("Readiness actions","Do these in order")
        actions = readiness.build_roadmap(profile, opps, results)
        if not actions: st.info("No actionable mandatory gaps found.")
        for action in actions:
            with st.container(border=True):
                st.markdown(f'<div class="oc-step"><div class="oc-num">{int(action.priority)}</div><div class="oc-title">{html.escape(action.title)}</div></div>', unsafe_allow_html=True)  # scan-ok: escaped title, numeric priority.
                titles = [o.title for o in opps if o.id in action.opportunity_ids]
                st.write("Supports: " + ", ".join(titles))
                target_opps = [o for o in opps if o.id in action.opportunity_ids]
                marker_opps = [o for o in target_opps if not presentation.has_confirmed_deadline(o)]
                target_opp = min(marker_opps, key=lambda o: o.deadline) if marker_opps else (min(target_opps, key=lambda o: o.deadline) if target_opps else None)
                target_label = presentation.deadline_label(target_opp) if target_opp else str(action.target_date)
                st.caption(f"Target: {target_label} · Latest start: {action.latest_start} · Effort: {action.effort_weeks or 'Unknown'} weeks")
                st.selectbox("Status", ["todo", "doing", "done"], key=f"roadmap-{action.id}")
        theme.section("Unlock optimizer","The one move that opens the most doors")
        for suggestion in optimizer.rank_unlocks(profile, opps):
            unlocked = [o.title + (" (planning marker; next call not confirmed)" if not presentation.has_confirmed_deadline(o) else "") for o in opps if o.id in suggestion.unlocks]
            with st.container(border=True):
                st.markdown(f"**{suggestion.title}**")
                theme.pills([f"{suggestion.effort_weeks} weeks", f"Impact {suggestion.score:.2f}"])
                st.write("Would unlock: " + (", ".join(unlocked) if unlocked else "No immediate full unlock"))
        theme.section("What-if simulator","Try a change without touching your profile")
        supported_fields = {
            req.field for opp in opps for req in opp.requirements
            if req.approval_state == "approved" and req.classification == "mandatory"
        }
        changes = {}
        with st.form("what-if"):
            if "cgpa" in supported_fields:
                changes["cgpa"] = st.number_input(
                    f"CGPA (scale {profile.cgpa_scale:g})", min_value=0.0,
                    max_value=float(profile.cgpa_scale), value=float(profile.cgpa or 0), step=0.1,
                )
            if "language_test" in supported_fields:
                language_test = st.selectbox("Language test", ["IELTS", "TOEFL", "PTE"])
                language_score = st.number_input("Language score", min_value=0.0, max_value=160.0, value=6.5, step=0.5)
                changes["language_scores"] = {**profile.language_scores, language_test: language_score}
            if "experience_months" in supported_fields:
                changes["experience_months"] = st.number_input(
                    "Experience months", min_value=0, max_value=240, value=int(profile.experience_months)
                )
            if "certificate" in supported_fields:
                certificate = st.text_input("Add certificate (optional)")
                changes["certificates"] = list(profile.certificates) + ([certificate.strip()] if certificate.strip() else [])
            if not changes:
                st.caption("No currently approved structured requirement can be simulated. Review the Evidence Ledger for manual requirements.")
            submitted = st.form_submit_button("Run hypothetical scenario", disabled=not bool(changes))
        if submitted and changes:
            sim = optimizer.simulate(profile, opps, changes)
            st.info("Hypothetical scenario. Your saved profile is unchanged.")
            changed_rows = []
            for oid in sim.before:
                if sim.before[oid] == sim.after[oid]:
                    continue
                opportunity = next((o for o in opps if o.id == oid), None)
                changed_rows.append({
                    "Opportunity": opportunity.title if opportunity else oid,
                    "Deadline status": presentation.deadline_label(opportunity) if opportunity else "Not available",
                    "Before": sim.before[oid],
                    "After": sim.after[oid],
                })
            if changed_rows:
                st.dataframe(changed_rows, use_container_width=True)
            else:
                st.info("This hypothetical change does not alter any current eligibility verdict.")
    except Exception:
        st.warning("The roadmap could not be generated. Please check that your profile is complete and try again.")
