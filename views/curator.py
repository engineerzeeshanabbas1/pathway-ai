"""PIN-protected curator tools for reviewing and publishing source-backed rules."""
from __future__ import annotations

import hmac
import json
from datetime import timedelta
import streamlit as st

from core import auth, config, extraction, store, theme
from core.models import Requirement


def _registered_account_can_access(user_id: str | None) -> bool:
    """Demo and anonymous identities cannot enter curator authentication."""
    return bool(user_id and not user_id.startswith("demo-"))


def _proposal_is_selected(index: int, opportunity_id: str) -> bool:
    proposals = st.session_state.get("_curator_proposals", [])
    if index >= len(proposals):
        return False
    return (
        proposals[index].get("opportunity_id") == opportunity_id
        and bool(st.session_state.get(f"proposal-{index}", False))
    )


def render() -> None:
    """Render the curator console only for an authenticated non-demo user."""
    pin_secret = config.secret("CURATOR_PIN")
    if not pin_secret:
        st.info("Curator console disabled")
        return

    user_id = auth.current_user_id()
    if not _registered_account_can_access(user_id):
        st.info("Curator access is available only to registered accounts.")
        return

    theme.inject_css()
    theme.page_header("Curator console", "Review source-backed rules before publishing changes.")

    # Bind the unlock state to the current registered account, not just the browser session.
    if st.session_state.get("_curator_ok_for") != user_id:
        failures = int(st.session_state.get("_curator_failures", 0))
        if failures >= 5:
            st.info("Curator access is temporarily unavailable for this session.")
            return
        pin = st.text_input("Curator PIN", type="password")
        if st.button("Unlock curator"):
            if hmac.compare_digest(pin, str(pin_secret)):
                st.session_state["_curator_ok_for"] = user_id
                st.session_state.pop("_curator_failures", None)
                st.rerun()
            else:
                st.session_state["_curator_failures"] = failures + 1
                st.error("Unable to unlock curator console.")
        return

    opportunities = store.load_opportunities()
    if not opportunities:
        st.info("No opportunity data is available.")
        return

    tabs = st.tabs(["Review requirements", "Propose from source", "Publish", "Error reports"])

    with tabs[0]:
        selected = st.selectbox(
            "Opportunity", opportunities, key="curator-review", format_func=lambda item: item.title
        )
        captures = store.list_source_captures(selected.id)
        st.caption(f"Last source check: {selected.last_checked.isoformat()} · {len(captures)} saved source capture(s)")
        for capture in captures:
            with st.expander(f"Source capture · {capture['captured_at'][:10]} · {capture['source_url']}"):
                st.code(capture["text"][:6000])
        check_col, stale_col = st.columns(2)
        if check_col.button("Mark source checked today", key=f"source-checked-{selected.id}"):
            changed = selected.model_copy(deep=True)
            changed.last_checked = config.today()
            saved = store.save_opportunity(changed)
            st.success(f"Source freshness updated in version {saved.version}.")
            st.rerun()
        if stale_col.button("Mark source stale", key=f"source-stale-{selected.id}"):
            changed = selected.model_copy(deep=True)
            changed.last_checked = config.today() - timedelta(days=config.STALE_AFTER_DAYS + 1)
            saved = store.save_opportunity(changed)
            st.warning(f"Source marked stale in version {saved.version}.")
            st.rerun()
        for requirement in selected.requirements:
            with st.expander(f"Requirement {requirement.id} · {requirement.approval_state}"):
                st.text(requirement.description)
                st.code(requirement.source_quote)
                edited = st.text_area(
                    "Requirement JSON", requirement.model_dump_json(indent=2), key=f"edit-{requirement.id}"
                )
                approve_col, reject_col = st.columns(2)
                for column, state in ((approve_col, "approved"), (reject_col, "rejected")):
                    if column.button(state.title(), key=f"{state}-{requirement.id}"):
                        try:
                            payload = json.loads(edited)
                            payload["approval_state"] = state
                            payload["last_verified"] = config.today()
                            replacement = Requirement.model_validate(payload)
                            changed = selected.model_copy(deep=True)
                            changed.requirements = [
                                replacement if item.id == requirement.id else item
                                for item in changed.requirements
                            ]
                            saved = store.save_opportunity(changed)
                            st.success(f"Saved version {saved.version}.")
                            st.rerun()
                        except Exception:
                            st.error("Invalid requirement JSON. No changes were published.")

    with tabs[1]:
        selected = st.selectbox(
            "Opportunity to extract for", opportunities, key="curator-source", format_func=lambda item: item.title
        )
        source_url = st.text_input("Official provider/partner source URL (HTTPS)")
        source = st.text_area("Paste official source text (maximum 6,000 characters)", height=220)
        source_confirmed = st.checkbox("I confirm this URL and text come from an official provider or authorised partner source.")
        if st.button("Save source capture and propose requirements"):
            if len(source) > 6000:
                st.error("Source text exceeds 6,000 characters.")
            elif not source.strip() or not source_url.strip():
                st.warning("Provide both the official source URL and source text.")
            elif not source_confirmed:
                st.error("Confirm the official source before saving or extracting rules.")
            else:
                try:
                    capture_id = store.save_source_capture(selected.id, source_url, source, user_id)
                    proposals = extraction.propose_requirements(source, selected.id)
                    proposal_payloads = []
                    for item in proposals:
                        payload = item.model_dump(mode="json")
                        payload["source_ref"] = source_url.strip()
                        proposal_payloads.append(payload)
                    st.session_state["_curator_proposals"] = proposal_payloads
                    st.session_state["_curator_proposal_opportunity"] = selected.id
                    st.session_state["_curator_source_capture_id"] = capture_id
                    st.success(f"Official source capture saved. {len(proposals)} proposed rule(s) extracted.")
                except Exception as exc:
                    st.error(f"Source capture could not be saved: {exc}")
        proposals = st.session_state.get("_curator_proposals", [])
        if st.session_state.get("_curator_proposal_opportunity") == selected.id:
            for index, item in enumerate(proposals):
                st.text(f"Proposal {index + 1}: {item.get('description', '')}")
                st.code(item.get("source_quote", ""))
                st.checkbox(f"Include proposed requirement {index + 1}", key=f"proposal-{index}")

    with tabs[2]:
        selected = st.selectbox(
            "Opportunity to publish", opportunities, key="curator-publish", format_func=lambda item: item.title
        )
        deadline = st.date_input("Deadline", value=selected.deadline)
        if st.button("Preview changes"):
            st.session_state["_curator_preview"] = {
                "id": selected.id,
                "deadline": deadline.isoformat(),
                "version": selected.version,
            }
        preview = st.session_state.get("_curator_preview", {})
        if preview.get("id") == selected.id:
            chosen = [
                item for index, item in enumerate(st.session_state.get("_curator_proposals", []))
                if _proposal_is_selected(index, selected.id)
            ]
            saved_captures = store.list_source_captures(selected.id)
            st.write({
                "Current deadline": selected.deadline.isoformat(),
                "New deadline": deadline.isoformat(),
                "Current version": selected.version,
                "Selected proposed rules": len(chosen),
            })
            for item in chosen:
                st.text("New rule: " + str(item.get("description", "")))
                st.text("Evidence: " + str(item.get("source_quote", "")))
            if st.button("Approve & publish", type="primary"):
                if not saved_captures:
                    st.error("Save an official source capture before publishing a deadline or new rules.")
                    return
                changed = selected.model_copy(deep=True)
                changed.deadline = deadline
                changed.last_checked = config.today()
                existing = {item.id for item in changed.requirements}
                for item in chosen:
                    try:
                        payload = dict(item)
                        payload["approval_state"] = "approved"
                        proposed = Requirement.model_validate(payload)
                        if proposed.id not in existing:
                            changed.requirements.append(proposed)
                            existing.add(proposed.id)
                    except Exception:
                        continue
                saved = store.save_opportunity(changed)
                affected = 0
                try:
                    from engines.events import opportunity_change_events
                    for event in opportunity_change_events(selected, saved, store.list_profiles()):
                        affected += int(store.add_event(event))
                except Exception:
                    st.warning("Opportunity published, but student change events could not be generated yet.")
                st.success(f"Published version {saved.version}; {affected} student update(s) created.")
                st.rerun()

    with tabs[3]:
        reports = store.list_reports()
        if not reports:
            st.caption("No error reports have been submitted.")
        for report in reports:
            st.text(json.dumps(report, ensure_ascii=False))
