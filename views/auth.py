import streamlit as st
from core import auth, store, theme

def render() -> None:
    theme.inject_css()
    theme.page_header("Welcome to Pathway AI","Find it. Prove it. Prepare for it.")
    st.write("Sign in to your private workspace, create an account, or explore with synthetic demo profiles.")
    tabs=st.tabs(["Sign in","Create account","Try a demo student"])
    with tabs[0]:
        with st.form("sign_in"):
            email=st.text_input("Email")
            password=st.text_input("Password",type="password")
            submitted=st.form_submit_button("Sign in",type="primary")
        if submitted:
            ok,msg=auth.login(email,password)
            if ok: st.success(msg); st.rerun()
            else: st.error(msg)
    with tabs[1]:
        with st.form("create_account"):
            name=st.text_input("Display name")
            email=st.text_input("Email address")
            password=st.text_input("Password (at least 10 characters)",type="password")
            confirm=st.text_input("Confirm password",type="password")
            adult=st.checkbox("I am 18 or older and understand this is a prototype")
            submitted=st.form_submit_button("Create account",type="primary")
        if submitted:
            if password!=confirm: st.error("Passwords do not match.")
            elif not adult: st.error("Please confirm the prototype notice.")
            else:
                ok,msg=auth.register(email,password,name)
                if ok:
                    lok,_lmsg=auth.login(email,password)
                    if lok: st.rerun()
                    else: st.success(msg)
                else: st.error(msg)
    with tabs[2]:
        st.info("Demo accounts contain synthetic data. No password or Groq key is needed.")
        for p in store.list_profiles():
            if not p.id.startswith("demo-"): continue
            st.text(f"{p.display_name} · {p.nationality} · {p.field}")
            if st.button("Try this demo student",key=f"demo-{p.id}",type="primary" if p.id=="demo-ayesha" else "secondary"):
                auth.login_demo(p.id); st.rerun()
