import streamlit as st
from core import store, theme, auth
from views import dashboard, profile, radar, detail, roadmap, compare, events_feed, applications, copilot, curator, regional_radar, add_opportunity

st.set_page_config(page_title="Pathway AI",page_icon=":material/explore:",layout="wide",initial_sidebar_state="auto")
theme.inject_css()
store.init_db()

if auth.current_user_id() is None:
    from views import auth as auth_view
    pg=st.navigation([st.Page(auth_view.render,title="Sign in",icon=":material/lock:")])
    pg.run()
    st.stop()

modules={
    "dashboard": dashboard.render, "profile": profile.render, "radar": radar.render,
    "regional_radar": regional_radar.render, "add_opportunity": add_opportunity.render,
    "detail": detail.render, "roadmap": roadmap.render, "compare": compare.render,
    "events": events_feed.render, "applications": applications.render,
    "copilot": copilot.render, "curator": curator.render,
}

profile=store.get_profile(auth.current_user_id())
if profile is None:
    auth.logout()
    st.rerun()
with st.sidebar:
    theme.brand()
    theme.user_chip(profile.display_name if profile else "Student")
    if auth.current_user_id().startswith("demo-"):
        st.caption("Demo account: synthetic data")
        if st.button("Reset demo data"):
            store.reset_demo(); auth.login_demo(auth.current_user_id()); st.rerun()
    if st.button("Sign out"):
        auth.logout(); st.rerun()

if not st.session_state.get("_sb_open"):
    st.session_state["_sb_open"]=True
    import streamlit.components.v1 as components
    components.html("""<script>
    let n=0;const t=setInterval(()=>{n++;const d=window.parent.document;
      if(window.parent.innerWidth>900){const b=d.querySelector('[data-testid="stExpandSidebarButton"],[data-testid="stSidebarCollapsedControl"] button,[data-testid="collapsedControl"] button');if(b){b.click();clearInterval(t);return;}}
      if(d.querySelector('[data-testid="stSidebar"][aria-expanded="true"]')||n>20)clearInterval(t);},250);
    </script>""",height=0)

pages=[
    st.Page(modules["dashboard"],title="Dashboard",icon=":material/dashboard:",url_path="dashboard"),
    st.Page(modules["profile"],title="Profile",icon=":material/person:",url_path="profile"),
    st.Page(modules["radar"],title="Radar",icon=":material/explore:",url_path="radar"),
    st.Page(modules["regional_radar"],title="Regional Radar",icon=":material/public:",url_path="regional-radar"),
    st.Page(modules["add_opportunity"],title="Add Your Own",icon=":material/add_circle:",url_path="add-your-own"),
    st.Page(modules["detail"],title="Opportunity",icon=":material/target:",url_path="detail"),
    st.Page(modules["roadmap"],title="Roadmap",icon=":material/route:",url_path="roadmap"),
    st.Page(modules["compare"],title="Compare",icon=":material/compare_arrows:",url_path="compare"),
    st.Page(modules["events"],title="Events",icon=":material/notifications:",url_path="events"),
    st.Page(modules["applications"],title="Applications",icon=":material/folder_open:",url_path="applications"),
    st.Page(modules["copilot"],title="Copilot",icon=":material/auto_awesome:",url_path="copilot"),
    st.Page(modules["curator"],title="Curator",icon=":material/admin_panel_settings:",url_path="curator"),
]
st.session_state["_pages"]={key:page for key,page in zip(["dashboard","profile","radar","regional_radar","add_opportunity","detail","roadmap","compare","events","applications","copilot","curator"],pages)}
pg=st.navigation({"Home":[pages[0],pages[1]],"Discover":[pages[2],pages[3],pages[4],pages[5],pages[7]],"Prepare":[pages[6],pages[9],pages[10],pages[8]],"Admin":[pages[11]]})
with st.container(key="bnav"):
    _cols=st.columns(5)
    for _c,(_i,_lab,_ic) in zip(_cols,[(0,"Home",":material/dashboard:"),(2,"Radar",":material/explore:"),(6,"Roadmap",":material/route:"),(10,"Copilot",":material/auto_awesome:"),(9,"Apps",":material/folder_open:")]):
        with _c: st.page_link(pages[_i],label=_lab,icon=_ic)
_active={"dashboard":1,"radar":2,"roadmap":3,"copilot":4,"applications":5}.get(getattr(pg,"url_path","") or "dashboard")
if _active:
    st.markdown(f"<style>.st-key-bnav [data-testid='stColumn']:nth-child({_active}) a{{background:#F8B700 !important;box-shadow:0 8px 16px -8px rgba(248,183,0,.9);transform:translateY(-3px);}}.st-key-bnav [data-testid='stColumn']:nth-child({_active}) a,.st-key-bnav [data-testid='stColumn']:nth-child({_active}) a *{{color:#2A1B57 !important;}}</style>",unsafe_allow_html=True)  # scan-ok: _active is an int from a fixed map.
pg.run()
