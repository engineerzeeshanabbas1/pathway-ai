"""Opportunity detail and requirement evidence ledger."""
from __future__ import annotations
import html
from datetime import date
import streamlit as st
from core import config, session, store, theme, presentation
from engines import eligibility


def render() -> None:
    theme.inject_css(); theme.page_header("Opportunity details", "Evidence-led eligibility and application checklist")
    try:
        profile = session.get_current_profile(); opps = store.load_opportunities()
        if not opps: st.info("No opportunities are available yet."); return
        ids = [o.id for o in opps]
        selected = st.session_state.get("selected_opp_id")
        if selected in ids:
            default = ids.index(selected)
        else:
            try:
                from engines.eligibility import evaluate_all
                res = evaluate_all(profile, opps)
                live = [o for o in opps if o.deadline >= config.today() and o.id in res and presentation.has_confirmed_deadline(o)]
                best = max(live, key=lambda o: res[o.id].readiness_pct) if live else None
                default = ids.index(best.id) if best else 0
            except Exception:
                default = 0
        oid = st.selectbox("Choose an opportunity", ids, index=default, format_func=lambda x: next(o.title for o in opps if o.id == x))
        st.session_state["selected_opp_id"] = oid
        opp = next(o for o in opps if o.id == oid); result = eligibility.evaluate(profile, opp)
        st.subheader(opp.title); st.caption(f"{opp.provider} · {opp.category} · {opp.funding}")
        days_left = (opp.deadline - config.today()).days
        deadline_text = presentation.deadline_label(opp)
        st.write(f"Deadline: {deadline_text}" if not presentation.has_confirmed_deadline(opp) else (f"Deadline: {deadline_text} ({days_left} days remaining)" if days_left >= 0 else f"Deadline: {deadline_text}"))
        st.link_button("Official opportunity page", opp.official_url)
        stale = (config.today() - opp.last_checked).days > config.STALE_AFTER_DAYS
        st.warning("Source may be stale; verify the official page.") if stale else st.success("Source checked recently")
        try:
            from engines.trust import trust_report
            report = trust_report(opp); st.caption(f"Trust Shield: {report.badge} · {report.score}/100")
        except Exception: st.caption("Trust Shield report is unavailable in this build.")
        has_self_reported = any(
            r.classification == "mandatory" and r.evidence.startswith("Self-reported:") for r in result.results
        )
        verdict_label = "Eligible — based on your evidence" if result.verdict == "eligible" and has_self_reported else None
        st.markdown(theme.badge(result.verdict, verdict_label), unsafe_allow_html=True); theme.readiness_ring(result.readiness_pct)  # scan-ok: theme.badge returns a fixed status template with escaped text.
        if has_self_reported:
            st.caption("At least one mandatory condition is based on your self-reported evidence and has not been independently verified.")
        for classification in ("mandatory", "preferred"):
            st.subheader(classification.title())
            for rr in [r for r in result.results if r.classification == classification]:
                st.markdown(theme.badge(rr.status), unsafe_allow_html=True)  # scan-ok: theme.badge returns a fixed status template with escaped text.
                st.markdown(f"**{html.escape(rr.description)}**")
                st.write(f"Your profile: {rr.evidence}")
                st.write(rr.explanation)
                requirement = next((item for item in opp.requirements if item.id == rr.requirement_id), None)
                if requirement and (requirement.operator == "manual" or requirement.field in ("other", "documents")):
                    saved = profile.requirement_evidence.get(rr.requirement_id, {})
                    current_status = saved.get("status", "unverified") if isinstance(saved, dict) else "unverified"
                    status_options = ["Not confirmed", "I meet this", "I do not meet this"]
                    selected_status = {"unverified": 0, "met": 1, "missing": 2}.get(current_status, 0)
                    with st.expander("Confirm or update your evidence"):
                        st.caption("This is your own attestation, not an independent verification. Include a short explanation or record reference; do not enter sensitive document numbers.")
                        with st.form(f"manual-evidence-{rr.requirement_id}"):
                            choice = st.selectbox("Your assessment", status_options, index=selected_status, key=f"manual-status-{rr.requirement_id}")
                            note = st.text_area("Evidence or explanation (required)", value=saved.get("evidence", "") if isinstance(saved, dict) else "", max_chars=500, key=f"manual-note-{rr.requirement_id}")
                            save_evidence = st.form_submit_button("Save evidence")
                        if save_evidence:
                            updated = profile.model_copy(deep=True)
                            if choice == "Not confirmed":
                                updated.requirement_evidence.pop(rr.requirement_id, None)
                            elif len(note.strip()) >= 5:
                                updated.requirement_evidence[rr.requirement_id] = {
                                    "status": "met" if choice == "I meet this" else "missing",
                                    "evidence": note.strip()[:500],
                                }
                            else:
                                st.error("Please add at least five characters of evidence or explanation.")
                                updated = None
                            if updated is not None:
                                old_profile = profile
                                session.set_current_profile(updated)
                                created = 0
                                try:
                                    from engines.events import profile_change_events
                                    for event in profile_change_events(old_profile, updated, opps):
                                        created += int(store.add_event(event))
                                except Exception:
                                    st.warning("Evidence saved, but update alerts could not be generated.")
                                st.success(f"Evidence saved. {created} update(s) added to your events.")
                                st.rerun()
                with st.expander("Official wording"):
                    st.write(rr.source_quote); st.caption(rr.source_ref or "Source section not specified")
        st.subheader("Documents checklist")
        for doc in opp.documents: st.checkbox(doc, key=f"doc-{opp.id}-{doc}")
        if st.button("Save to my applications"):
            from core.models import Application
            store.upsert_application(Application(id=f"{profile.id}-{opp.id}", profile_id=profile.id, opportunity_id=opp.id, stage="Saved"))
            st.success("Saved to your applications.")
        with st.expander("Report an error"):
            report_text = st.text_area("What should be corrected?")
            if st.button("Submit report"):
                store.add_report(opp.id, profile.id, report_text[:2000]); st.success("Report submitted.")
    except Exception:
        st.warning("Opportunity details could not be loaded. Please return to the Radar and try again.")
