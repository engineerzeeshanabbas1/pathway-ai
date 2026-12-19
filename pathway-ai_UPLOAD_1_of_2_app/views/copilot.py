"""Chat interface for the source-grounded opportunity copilot."""
from __future__ import annotations
import streamlit as st
from core import theme, store, session
from rag.copilot import answer


def render() -> None:
    theme.inject_css()
    st.markdown('<div class="cp-console"><div class="cp-row"><div class="cp-orb"></div><div><h2>Pathway Copilot</h2><p>Your AI guide, grounded in official sources and your own eligibility results.</p></div></div>'
                '<div class="cp-tags"><span>Source-grounded</span><span>Eligibility engine</span><span>Cited answers</span></div></div>', unsafe_allow_html=True)  # scan-ok: fixed static markup.
    try:
        profile = session.get_current_profile()
        if profile is None:
            st.info("Sign in to use the copilot.")
            return
        opps = store.load_opportunities()
    except Exception:
        st.warning("Copilot data is temporarily unavailable.")
        return
    choices = {"All opportunities": None}
    choices.update({o.title: o.id for o in opps})
    scope = st.selectbox("Opportunity scope", list(choices))
    history = st.session_state.setdefault("copilot_history", [])
    count = int(st.session_state.get("copilot_question_count", 0))
    for item in history:
        with st.chat_message(item["role"]):
            st.write(item["text"])
            if item.get("citations"):
                with st.expander("Sources"):
                    for citation in item["citations"]:
                        cget = (lambda k: citation.get(k) if isinstance(citation, dict) else getattr(citation, k, None))
                        st.markdown(f"**{cget('title')}** — {cget('snippet')}")
                        if cget("url"): st.markdown(f"[Open official source]({cget('url')})")
            if item.get("used_eligibility_engine"):
                st.caption("Answered by the eligibility engine")
            if item.get("fallback_used"):
                st.warning("AI service unavailable, showing sources only")
    st.caption(f"{count}/20 questions used in this session")
    with st.container(key="cp-chips"):
        chip_cols = st.columns(3)
        for chip_col, suggestion in zip(chip_cols, ["Am I eligible?", "What documents do I need?", "What should I improve first?"]):
            with chip_col:
                if st.button(suggestion, key="suggest-" + suggestion, use_container_width=True):
                    _submit(suggestion, choices[scope], profile)
                    st.rerun()
    prompt = st.chat_input("Ask about eligibility, deadlines or requirements…", disabled=count >= 20)
    if prompt:
        _submit(prompt, choices[scope], profile)
        st.rerun()


def _submit(question, opportunity_id, profile):
    count = int(st.session_state.get("copilot_question_count", 0))
    if count >= 20:
        st.warning("You have reached the 20-question session limit.")
        return
    history = st.session_state.setdefault("copilot_history", [])
    history.append({"role": "user", "text": question})
    try:
        result = answer(question, profile, opportunity_id)
        history.append({"role": "assistant", "text": result.text,
                        "citations": [c.model_dump() for c in result.citations],
                        "used_eligibility_engine": result.used_eligibility_engine,
                        "fallback_used": result.fallback_used})
    except Exception:
        history.append({"role": "assistant", "text": "I could not answer just now. Please check the official provider page."})
    st.session_state["copilot_question_count"] = count + 1
