"""Profile and opportunity change event feed."""
from __future__ import annotations
import html
import streamlit as st
from core import theme, store, session
from engines.events import deadline_events


def render() -> None:
    theme.inject_css()
    theme.page_header("Events", "Changes that may affect your eligibility and application timeline.")
    try:
        profile = session.get_current_profile()
        if profile is None:
            st.info("Sign in to view your events.")
            return
        if st.button("Check deadlines now"):
            created = deadline_events(profile, store.load_opportunities())
            for event in created:
                store.add_event(event)
            st.success(f"Added {len(created)} new deadline event(s).")
        events = sorted(store.list_events(profile.id), key=lambda e: e.created_at, reverse=True)
    except Exception:
        st.warning("Your event feed is temporarily unavailable.")
        return
    if not events:
        st.info("No events yet. Events appear when your profile changes, a curator updates an opportunity rule, or a saved/relevant deadline approaches.")
        return
    for event in events:
        with st.container(border=True):
            st.markdown(f'<div class="oc-feed"><div class="oc-dot{"" if not event.read else " read"}"></div><div><span class="oc-new">{"NEW" if not event.read else "SEEN"}</span></div></div>', unsafe_allow_html=True)  # scan-ok: fixed markup.
            st.markdown(f"#### {event.title}")
            st.write(event.detail)
            st.caption("Why it matters: " + event.why_it_matters)
            st.write("Next action: " + event.next_action)
            a, b = st.columns(2)
            if a.button("Open opportunity", key=f"event-open-{event.id}"):
                session.go("detail", event.opportunity_id)
            if not event.read and b.button("Mark read", key=f"event-read-{event.id}"):
                try:
                    store.mark_event_read(event.id)
                    st.rerun()
                except Exception:
                    st.warning("Could not update this event.")
