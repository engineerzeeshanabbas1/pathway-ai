import streamlit as st
from core import store
from core.models import Profile

def get_current_profile() -> Profile:
    store.init_db()
    uid=st.session_state.get("user_id")
    if uid and st.session_state.get("profile_id")==uid:
        profile=store.get_profile(uid)
        if profile: return profile
    # Never expose a demo or another account's profile through an anonymous session.
    if uid:
        raise RuntimeError("Your session is no longer valid. Please sign in again.")
    raise PermissionError("Sign in to access a student profile.")

def set_current_profile(profile: Profile) -> None:
    uid=st.session_state.get("user_id")
    if not uid or uid != profile.id: raise PermissionError("Profile access denied.")
    store.save_profile(profile)
    st.session_state["profile_id"]=profile.id

def go(page_key: str, opportunity_id: str | None = None) -> None:
    if opportunity_id: st.session_state["selected_opp_id"]=opportunity_id
    page=st.session_state.get("_pages",{}).get(page_key)
    if page is not None: st.switch_page(page)
