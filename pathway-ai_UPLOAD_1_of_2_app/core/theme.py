"""Aurora Light design system: tokens, CSS and UI helpers used by every page."""
import html
import streamlit as st

PRIMARY, TEXT, MUTED = "#543E93", "#241A44", "#6B6390"
STATUS = {  # key -> (label, fg, bg, icon)
    "met": ("Met", "#0B7A55", "#E6F6EF", ""),
    "missing": ("Missing", "#BE123C", "#FDE8EE", ""),
    "unverified": ("Unverified", "#B45309", "#FEF3E2", ""),
    "not_applicable": ("Not applicable", "#596579", "#EEF1F7", ""),
    "eligible": ("Eligible", "#0B7A55", "#E6F6EF", ""),
    "needs_verification": ("Needs verification", "#B45309", "#FEF3E2", ""),
    "not_yet_eligible": ("Not yet eligible", "#B45309", "#FEF3E2", ""),
    "not_eligible": ("Not eligible", "#BE123C", "#FDE8EE", ""),
}
CSS = f"""
<style>
@font-face {{ font-family:'Plus Jakarta Sans'; font-weight:400; font-style:normal; font-display:swap; src:url('/app/static/fonts/plus-jakarta-sans-latin-400-normal.woff2') format('woff2'); }}
@font-face {{ font-family:'Plus Jakarta Sans'; font-weight:500; font-style:normal; font-display:swap; src:url('/app/static/fonts/plus-jakarta-sans-latin-500-normal.woff2') format('woff2'); }}
@font-face {{ font-family:'Plus Jakarta Sans'; font-weight:600; font-style:normal; font-display:swap; src:url('/app/static/fonts/plus-jakarta-sans-latin-600-normal.woff2') format('woff2'); }}
@font-face {{ font-family:'Plus Jakarta Sans'; font-weight:700; font-style:normal; font-display:swap; src:url('/app/static/fonts/plus-jakarta-sans-latin-700-normal.woff2') format('woff2'); }}
@font-face {{ font-family:'Plus Jakarta Sans'; font-weight:800; font-style:normal; font-display:swap; src:url('/app/static/fonts/plus-jakarta-sans-latin-800-normal.woff2') format('woff2'); }}
@font-face {{ font-family:'Sora'; font-weight:600; font-style:normal; font-display:swap; src:url('/app/static/fonts/sora-latin-600-normal.woff2') format('woff2'); }}
@font-face {{ font-family:'Sora'; font-weight:700; font-style:normal; font-display:swap; src:url('/app/static/fonts/sora-latin-700-normal.woff2') format('woff2'); }}
@font-face {{ font-family:'Sora'; font-weight:800; font-style:normal; font-display:swap; src:url('/app/static/fonts/sora-latin-800-normal.woff2') format('woff2'); }}
:root {{
  --pur:#543E93; --plum:#803487; --yel:#F8B700; --ora:#FD7C52; --ink:#241A44; --muted:#6B6390;
  --cream:#FBF8F3; --lav:#F4F0FB; --line:rgba(84,62,147,.14); --ok:#12A36B; --bad:#E0334C;
  --shadow:0 1px 2px rgba(36,26,68,.05),0 14px 34px -14px rgba(84,62,147,.28);
}}
html, body, [class*="css"], .stApp {{ font-family:'Plus Jakarta Sans',system-ui,sans-serif; color:var(--ink); }}
h1,h2,h3,h4 {{ font-family:'Sora','Plus Jakarta Sans',sans-serif !important; color:var(--ink); letter-spacing:-.02em; font-weight:700; }}
.stApp {{ background:radial-gradient(700px 380px at 100% 0%, rgba(248,183,0,.16), transparent 62%),
  radial-gradient(760px 420px at 0% 100%, rgba(128,52,135,.10), transparent 60%), var(--cream); }}
[data-testid="stHeader"] {{ background:transparent; }}
.block-container {{ padding-top:1.6rem; max-width:1200px; animation:pgIn .55s cubic-bezier(.2,.7,.2,1) both; }}
@keyframes pgIn {{ from {{ opacity:0; transform:translateY(16px); }} to {{ opacity:1; transform:none; }} }}
@keyframes drift {{ 0%,100% {{ background-position:0% 50%; }} 50% {{ background-position:100% 50%; }} }}
@keyframes floaty {{ 0%,100% {{ transform:translateY(0) rotate(0); }} 50% {{ transform:translateY(-12px) rotate(4deg); }} }}
@keyframes ringIn {{ from {{ stroke-dashoffset:var(--full); }} to {{ stroke-dashoffset:var(--off); }} }}
@keyframes barIn {{ from {{ width:0; }} }}
@keyframes pop {{ from {{ opacity:0; transform:translateY(14px) scale(.97); }} to {{ opacity:1; transform:none; }} }}
/* hero */
.oc-hero {{ position:relative; overflow:hidden; color:#fff; border-radius:28px; padding:38px 40px; margin-bottom:24px; min-height:150px;
  background:linear-gradient(125deg,#3E2C78 0%,#543E93 40%,#803487 100%); background-size:200% 200%; animation:drift 16s ease-in-out infinite;
  box-shadow:0 26px 50px -24px rgba(84,62,147,.75); }}
.oc-hero::before {{ content:""; position:absolute; inset:0; background-image:radial-gradient(rgba(255,255,255,.16) 1.4px,transparent 1.6px); background-size:22px 22px;
  mask-image:linear-gradient(100deg,transparent 30%,#000 90%); }}
.oc-hero .s1 {{ position:absolute; right:7%; top:-50px; width:190px; height:190px; border-radius:50%; background:var(--yel); opacity:.95; animation:floaty 8s ease-in-out infinite; }}
.oc-hero .s2 {{ position:absolute; right:19%; bottom:-46px; width:120px; height:120px; border-radius:50%; background:var(--ora); animation:floaty 10s ease-in-out infinite reverse; }}
.oc-hero .s3 {{ position:absolute; right:3%; bottom:22px; width:64px; height:64px; border-radius:18px; background:rgba(255,255,255,.2); transform:rotate(18deg); animation:floaty 9s ease-in-out infinite; }}
.oc-hero svg.cap {{ position:absolute; right:9.5%; top:26px; width:112px; filter:drop-shadow(0 10px 14px rgba(36,26,68,.35)); animation:floaty 7s ease-in-out infinite; }}
.oc-hero h1 {{ position:relative; color:#fff !important; margin:0; font-size:2.2rem; font-weight:800; max-width:70%; }}
.oc-hero p {{ position:relative; margin:10px 0 0; font-size:1.05rem; opacity:.92; max-width:58%; }}
.oc-eyebrow {{ position:relative; display:inline-block; font-size:.72rem; font-weight:800; letter-spacing:.16em; text-transform:uppercase; color:#3a2800;
  background:var(--yel); padding:5px 13px; border-radius:999px; margin-bottom:14px; }}
/* stat tiles */
.oc-tiles {{ display:grid; grid-template-columns:repeat(4,1fr); gap:16px; margin:0 0 22px; }}
.oc-tile {{ position:relative; overflow:hidden; border-radius:22px; padding:20px 22px; color:#fff; box-shadow:var(--shadow); animation:pop .6s cubic-bezier(.2,.7,.2,1) both; transition:transform .25s ease, box-shadow .25s ease; }}
.oc-tile:hover {{ transform:translateY(-5px) scale(1.01); box-shadow:0 22px 40px -16px rgba(84,62,147,.5); }}
.oc-tile:nth-child(2) {{ animation-delay:.08s; }} .oc-tile:nth-child(3) {{ animation-delay:.16s; }} .oc-tile:nth-child(4) {{ animation-delay:.24s; }}
.oc-tile::after {{ content:""; position:absolute; right:-26px; bottom:-26px; width:96px; height:96px; border-radius:50%; background:rgba(255,255,255,.18); }}
.oc-tile .n {{ font:800 2.6rem 'Sora',sans-serif; line-height:1; }}
.oc-tile .l {{ margin-top:8px; font-weight:700; font-size:.82rem; letter-spacing:.05em; text-transform:uppercase; opacity:.95; }}
.oc-tile .ic {{ position:absolute; right:16px; top:14px; width:34px; height:34px; opacity:.9; }}
.t1 {{ background:linear-gradient(135deg,#F8B700,#FDA900); color:#3a2800; }} .t2 {{ background:linear-gradient(135deg,#FD7C52,#F4603A); }}
.t3 {{ background:linear-gradient(135deg,#543E93,#6B4FB8); }} .t4 {{ background:linear-gradient(135deg,#803487,#A04AA8); }}
/* cards */
[data-testid="stVerticalBlockBorderWrapper"] {{ position:relative; background:#fff; border:1px solid var(--line) !important; border-radius:22px !important; box-shadow:var(--shadow);
  transition:transform .25s ease, box-shadow .25s ease; animation:pop .55s cubic-bezier(.2,.7,.2,1) both; overflow:hidden; }}
[data-testid="stVerticalBlockBorderWrapper"]::before {{ content:""; position:absolute; left:0; top:18px; bottom:18px; width:4px; border-radius:0 6px 6px 0; background:linear-gradient(180deg,var(--yel),var(--ora)); opacity:0; transition:opacity .25s ease; }}
[data-testid="stVerticalBlockBorderWrapper"]:hover::before {{ opacity:1; }}
[data-testid="stVerticalBlockBorderWrapper"]:hover {{ transform:translateY(-3px); box-shadow:0 22px 40px -18px rgba(84,62,147,.42); }}
.oc-card {{ background:#fff; border:1px solid var(--line); border-radius:22px; padding:18px 22px; margin-bottom:14px; box-shadow:var(--shadow); }}
.oc-muted {{ color:var(--muted); font-size:.9rem; }}
.oc-title {{ font:700 1.08rem 'Sora',sans-serif; margin:0 0 2px; }}
.oc-badge {{ display:inline-flex; align-items:center; gap:6px; border-radius:999px; padding:4px 13px; font-weight:700; font-size:.78rem; margin-right:6px; }}
.oc-badge::before {{ content:""; width:7px; height:7px; border-radius:50%; background:currentColor; }}
[data-testid="stMetric"] {{ background:#fff; border:1px solid var(--line); border-radius:18px; padding:14px 18px; box-shadow:var(--shadow); }}
[data-testid="stMetricValue"] {{ font-family:'Sora',sans-serif; font-weight:800; color:var(--pur); }}
.oc-bar {{ height:9px; border-radius:99px; background:rgba(84,62,147,.12); overflow:hidden; margin:6px 0 2px; }}
.oc-bar i {{ display:block; height:100%; border-radius:99px; background:linear-gradient(90deg,var(--yel),var(--ora)); animation:barIn .9s cubic-bezier(.2,.7,.2,1) both; }}
/* buttons */
.stButton>button, .stDownloadButton>button, .stLinkButton>a {{ border-radius:14px; font-weight:700; border:1.5px solid rgba(84,62,147,.25); background:#fff; color:var(--pur); transition:all .2s ease; }}
.stButton>button:hover, .stDownloadButton>button:hover, .stLinkButton>a:hover {{ border-color:var(--pur); background:var(--lav); color:var(--pur); transform:translateY(-2px); box-shadow:0 10px 20px -10px rgba(84,62,147,.5); }}
.stButton>button[kind="primary"], [data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {{ background:linear-gradient(135deg,#F8B700,#FDA400); border:none; color:#2A1B57; box-shadow:0 12px 24px -10px rgba(248,183,0,.9); }}
.stButton>button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover, [data-testid="stBaseButton-primaryFormSubmit"]:hover {{ color:#2A1B57; filter:brightness(1.05); transform:translateY(-3px); }}
/* tabs */
[data-testid="stTabList"], [data-baseweb="tab-list"] {{ gap:6px; background:rgba(84,62,147,.08); padding:5px; border-radius:16px; flex-wrap:wrap; }}
[data-testid="stTab"], button[role="tab"] {{ border-radius:12px; padding:8px 16px; color:var(--muted); font-weight:700; transition:all .2s ease; }}
[data-testid="stTab"][aria-selected="true"], button[role="tab"][aria-selected="true"] {{ background:var(--pur); color:#fff; box-shadow:0 8px 16px -8px rgba(84,62,147,.8); }}
[data-testid="stTab"][aria-selected="true"] p {{ color:#fff; }}
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"], [data-testid="stTabHighlight"], [data-testid="stTabBorder"] {{ display:none !important; }}
/* inputs */
[data-baseweb="input"], [data-baseweb="select"]>div, [data-baseweb="textarea"], .stDateInput>div>div {{ border-radius:14px !important; background:#fff !important; border-color:rgba(84,62,147,.22) !important; }}
[data-baseweb="input"]:focus-within, [data-baseweb="select"]>div:focus-within, [data-baseweb="textarea"]:focus-within {{ box-shadow:0 0 0 3px rgba(248,183,0,.35) !important; border-color:var(--yel) !important; }}
[data-testid="stAlert"] {{ border-radius:16px; border:1px solid var(--line); }}
[data-testid="stExpander"] {{ border:1px solid var(--line); border-radius:18px; background:#fff; overflow:hidden; }}
[data-testid="stChatMessage"] {{ background:#fff; border:1px solid var(--line); border-radius:18px; }}
[data-testid="stChatInput"] {{ border-radius:18px; box-shadow:var(--shadow); }}
hr {{ border-color:var(--line) !important; }}
/* sidebar */
[data-testid="stSidebar"] {{ background:linear-gradient(190deg,#2A1D5C 0%,#3F2D7C 45%,#5B2F7E 110%); border-right:none; box-shadow:12px 0 40px -20px rgba(36,26,68,.6); }}
[data-testid="stSidebar"] * {{ color:#F3EEFF; }}
[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {{ border-radius:14px; padding:10px 14px; margin:3px 0; font-weight:600; transition:all .2s ease; }}
[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover {{ background:rgba(255,255,255,.14); transform:translateX(4px); }}
[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {{ background:var(--yel); box-shadow:0 10px 20px -10px rgba(248,183,0,.9); }}
[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] * {{ color:#2A1B57 !important; font-weight:800; }}
[data-testid="stSidebar"] .stButton>button {{ background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.28); color:#fff; width:100%; }}
[data-testid="stSidebar"] .stButton>button:hover {{ background:rgba(255,255,255,.24); color:#fff; }}
[data-testid="stSidebar"] hr {{ border-color:rgba(255,255,255,.2) !important; }}
.oc-brand {{ display:flex; align-items:center; gap:12px; margin:6px 0 10px; }}
.oc-logo {{ width:44px; height:44px; border-radius:14px; display:grid; place-items:center; background:var(--yel); box-shadow:0 12px 22px -10px rgba(248,183,0,.9); }}
.oc-logo svg {{ width:26px; }}
.oc-brand b {{ font:800 1.3rem 'Sora',sans-serif; color:#fff; letter-spacing:-.02em; }}
.oc-brand small {{ display:block; color:#E9DFFF; font-weight:600; font-size:.66rem; letter-spacing:.12em; text-transform:uppercase; }}
.oc-user {{ display:flex; align-items:center; gap:10px; padding:11px 13px; border-radius:16px; background:rgba(255,255,255,.14); border:1px solid rgba(255,255,255,.22); margin:8px 0; }}
.oc-user b {{ color:#fff; }}
.oc-avatar {{ width:36px; height:36px; border-radius:50%; display:grid; place-items:center; color:#2A1B57 !important; font-weight:800; background:var(--yel); }}

/* section headers, avatars, steps */
.oc-sec {{ display:flex; align-items:baseline; gap:12px; margin:26px 0 12px; }}
.oc-sec h3 {{ margin:0; font-size:1.25rem; }} .oc-sec span {{ color:var(--muted); font-size:.9rem; }}
.oc-sec::before {{ content:""; width:6px; height:22px; border-radius:6px; background:linear-gradient(180deg,var(--yel),var(--ora)); align-self:center; }}
.oc-head {{ display:flex; align-items:center; gap:14px; }}
.oc-av {{ flex:none; width:46px; height:46px; border-radius:15px; display:grid; place-items:center; color:#fff; font:800 1rem 'Sora',sans-serif; box-shadow:0 10px 18px -10px rgba(36,26,68,.6); }}
.oc-pills {{ display:flex; flex-wrap:wrap; gap:8px; margin:10px 0 4px; }}
.oc-pill {{ display:inline-flex; align-items:center; gap:6px; background:var(--lav); color:var(--pur); border-radius:999px; padding:4px 12px; font-size:.78rem; font-weight:700; }}
.oc-step {{ display:flex; align-items:center; gap:14px; }}
.oc-num {{ flex:none; width:40px; height:40px; border-radius:50%; display:grid; place-items:center; font:800 1rem 'Sora',sans-serif; color:#2A1B57; background:var(--yel); box-shadow:0 0 0 6px rgba(248,183,0,.18); }}
.oc-feed {{ display:flex; gap:14px; align-items:flex-start; }}
.oc-dot {{ flex:none; width:12px; height:12px; border-radius:50%; margin-top:7px; background:var(--ora); box-shadow:0 0 0 5px rgba(253,124,82,.2); }}
.oc-dot.read {{ background:#C9C1E4; box-shadow:none; }}
.oc-new {{ background:var(--ora); color:#fff; border-radius:999px; padding:2px 10px; font-size:.68rem; font-weight:800; letter-spacing:.08em; }}
.oc-cmp {{ text-align:center; padding:6px 0 2px; }} .oc-cmp .big {{ font:800 2.4rem 'Sora',sans-serif; color:var(--pur); }}
.oc-empty {{ text-align:center; padding:34px 10px; color:var(--muted); }}
/* mobile bottom navigation */
.st-key-bnav {{ display:none; }}
@media (max-width:820px) {{
  .st-key-bnav {{ display:block; position:fixed; left:10px; right:10px; width:auto !important; max-width:calc(100vw - 20px); box-sizing:border-box; overflow:hidden; bottom:10px; z-index:1000; background:rgba(36,26,68,.95); backdrop-filter:blur(16px);
    border-radius:26px; padding:6px; box-shadow:0 18px 40px -10px rgba(36,26,68,.7); animation:pop .5s ease both; }}
  .st-key-bnav [data-testid="stHorizontalBlock"] {{ flex-direction:row !important; flex-wrap:nowrap !important; gap:2px !important; }}
  .st-key-bnav [data-testid="stColumn"] {{ min-width:0 !important; flex:1 1 0 !important; width:auto !important; }}
  .st-key-bnav a {{ flex-direction:column !important; gap:2px !important; padding:8px 0 6px !important; border-radius:20px; justify-content:center; text-align:center; color:#CFC4EE !important; transition:all .2s ease; }}
  .st-key-bnav a {{ width:100% !important; }} .st-key-bnav a, .st-key-bnav a * {{ color:#E4DAFA !important; }} .st-key-bnav a p {{ font-size:.64rem !important; font-weight:700; margin:0; }} .st-key-bnav a [data-testid="stIconMaterial"] {{ font-size:1.5rem !important; }}
  .st-key-bnav a[aria-current="page"] {{ background:var(--yel) !important; box-shadow:0 8px 16px -8px rgba(248,183,0,.9); transform:translateY(-3px); }} .st-key-bnav a[aria-current="page"], .st-key-bnav a[aria-current="page"] * {{ color:#2A1B57 !important; }}
  .st-key-bnav a:active {{ transform:scale(.94); }}
  .block-container, [data-testid="stMainBlockContainer"] {{ padding-bottom:120px !important; animation:none !important; transform:none !important; }}
}}

/* ---- typography and component polish ---- */
html {{ font-size:16px; }}
.stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea, .stApp button, .stApp select {{ font-family:'Plus Jakarta Sans',system-ui,sans-serif; }}
.stApp p, .stApp li {{ font-size:.97rem; line-height:1.6; }}
[data-testid="stWidgetLabel"] p, label p {{ font-size:.84rem !important; font-weight:700 !important; color:var(--ink) !important; letter-spacing:.01em; }}
[data-testid="stCaptionContainer"] p, .stCaption {{ font-size:.82rem !important; color:var(--muted) !important; line-height:1.5; }}
h2 {{ font-size:1.55rem !important; }} h3 {{ font-size:1.25rem !important; }} h4 {{ font-size:1.12rem !important; margin:0 0 .3rem !important; }}
[data-baseweb="input"] input, [data-baseweb="select"] div, textarea {{ font-size:.95rem !important; font-weight:500; }}
[data-baseweb="input"], [data-baseweb="select"]>div {{ min-height:46px; }}
[data-baseweb="input"], [data-baseweb="select"]>div, [data-baseweb="textarea"] {{ background:#FFFFFF !important; border:1.5px solid rgba(84,62,147,.18) !important; box-shadow:0 1px 2px rgba(36,26,68,.04); transition:all .2s ease; }}
[data-baseweb="input"]:hover, [data-baseweb="select"]>div:hover {{ border-color:rgba(84,62,147,.45) !important; }}
[data-baseweb="popover"] ul, [data-baseweb="menu"] {{ border-radius:16px !important; box-shadow:0 24px 50px -16px rgba(36,26,68,.35) !important; }}
[data-baseweb="menu"] li {{ font-size:.92rem; }} [data-baseweb="menu"] li:hover {{ background:var(--lav) !important; }}
[data-baseweb="tag"] {{ background:var(--lav) !important; color:var(--pur) !important; border-radius:999px !important; font-weight:700; }}
.stButton>button, .stDownloadButton>button, .stLinkButton>a, [data-testid="stFormSubmitButton"]>button {{ min-height:44px; padding:0 20px; font-size:.9rem; letter-spacing:.01em; }}
[data-testid="stCheckbox"] label p, [data-testid="stRadio"] label p {{ font-weight:600 !important; font-size:.92rem !important; }}
[data-testid="stForm"] {{ background:#fff; border:1px solid var(--line); border-radius:22px; padding:22px; box-shadow:var(--shadow); }}
[data-testid="stDataFrame"] {{ border-radius:16px; overflow:hidden; border:1px solid var(--line); }}
[data-testid="stFileUploaderDropzone"] {{ border:2px dashed rgba(84,62,147,.3); border-radius:20px; background:rgba(84,62,147,.04); transition:all .2s ease; }}
[data-testid="stFileUploaderDropzone"]:hover {{ border-color:var(--yel); background:rgba(248,183,0,.08); }}
[data-testid="stAlert"] {{ padding:14px 18px; box-shadow:0 8px 20px -14px rgba(36,26,68,.4); }}
[data-testid="stAlert"] p {{ font-size:.92rem; font-weight:500; }}
[data-testid="stExpander"] summary {{ font-weight:700; padding:12px 16px; }}
[data-testid="stVerticalBlockBorderWrapper"] {{ padding:4px 6px; }}
::-webkit-scrollbar {{ width:10px; height:10px; }} ::-webkit-scrollbar-thumb {{ background:rgba(84,62,147,.25); border-radius:10px; border:2px solid transparent; background-clip:padding-box; }}
/* sidebar navigation */
[data-testid="stSidebarNav"] {{ padding-top:6px; }}
[data-testid="stSidebarNavLink"] {{ min-height:44px; gap:12px; letter-spacing:.005em; }}
[data-testid="stSidebarNavLink"] span:not([data-testid="stIconMaterial"]), [data-testid="stSidebarNavLink"] p {{ font-size:.95rem !important; font-weight:600 !important; font-family:'Plus Jakarta Sans',sans-serif !important; }}
[data-testid="stSidebarNavLink"] [data-testid="stIconMaterial"] {{ font-size:1.3rem !important; opacity:.95; }}
[data-testid="stSidebarNavSeparator"], [data-testid="stNavSectionHeader"], [data-testid="stSidebarNav"] header {{ font-size:.68rem !important; font-weight:800 !important; letter-spacing:.16em; text-transform:uppercase; color:#BFAEF0 !important; padding:14px 14px 4px; }}
/* copilot console */
.cp-console {{ position:relative; overflow:hidden; border-radius:28px; padding:26px 28px; margin-bottom:20px; color:#fff;
  background:radial-gradient(520px 260px at 88% 10%, rgba(253,124,82,.45), transparent 60%), radial-gradient(480px 260px at 10% 110%, rgba(248,183,0,.30), transparent 60%), linear-gradient(135deg,#1E1448,#35266F 60%,#5B2F7E);
  box-shadow:0 30px 60px -28px rgba(30,20,72,.85); border:1px solid rgba(255,255,255,.12); }}
.cp-console::before {{ content:""; position:absolute; inset:0; background-image:linear-gradient(rgba(255,255,255,.06) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.06) 1px,transparent 1px); background-size:30px 30px; mask-image:radial-gradient(circle at 80% 30%,#000,transparent 72%); }}
.cp-row {{ position:relative; display:flex; align-items:center; gap:20px; }}
.cp-orb {{ flex:none; width:74px; height:74px; border-radius:50%; background:radial-gradient(circle at 32% 30%,#FFE9A6,#F8B700 45%,#FD7C52 100%); box-shadow:0 0 0 8px rgba(248,183,0,.15),0 0 50px 10px rgba(253,124,82,.55); animation:orb 3.2s ease-in-out infinite; }}
@keyframes orb {{ 0%,100% {{ transform:scale(1); box-shadow:0 0 0 8px rgba(248,183,0,.15),0 0 40px 8px rgba(253,124,82,.45); }} 50% {{ transform:scale(1.07); box-shadow:0 0 0 14px rgba(248,183,0,.10),0 0 70px 16px rgba(253,124,82,.7); }} }}
.cp-console h2 {{ color:#fff !important; margin:0 !important; font-size:1.5rem !important; }} .cp-console p {{ margin:4px 0 0; color:#E4DAFA; font-size:.95rem; }}
.cp-tags {{ position:relative; display:flex; flex-wrap:wrap; gap:8px; margin-top:16px; }}
.cp-tags span {{ background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.22); border-radius:999px; padding:5px 13px; font-size:.76rem; font-weight:700; backdrop-filter:blur(6px); }}
.cp-tags span::before {{ content:""; display:inline-block; width:7px; height:7px; border-radius:50%; background:var(--yel); margin-right:8px; box-shadow:0 0 8px var(--yel); }}
.st-key-cp-chips .stButton>button {{ background:linear-gradient(#fff,#fff) padding-box, linear-gradient(120deg,var(--yel),var(--ora),var(--plum)) border-box; border:1.5px solid transparent; border-radius:999px; font-weight:700; color:var(--pur); }}
[data-testid="stChatMessage"] {{ padding:16px 18px; margin-bottom:12px; animation:pop .45s ease both; }}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {{ background:linear-gradient(135deg,#543E93,#803487); border:none; box-shadow:0 18px 34px -18px rgba(84,62,147,.8); }}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) p {{ color:#fff; }}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {{ border-left:4px solid var(--yel); box-shadow:var(--shadow); }}
[data-testid="stChatInput"] {{ background:#fff; border:2px solid transparent; background:linear-gradient(#fff,#fff) padding-box, linear-gradient(120deg,var(--yel),var(--ora),var(--plum)) border-box; box-shadow:0 20px 40px -18px rgba(84,62,147,.55); }}
.oc-days {{ display:inline-block; background:var(--lav); color:var(--pur); border-radius:12px; padding:4px 12px; font:800 .78rem 'Sora',sans-serif; white-space:nowrap; }}
@media (prefers-reduced-motion: reduce) {{ * {{ animation:none !important; transition:none !important; }} }}
@media (max-width:900px) {{ .oc-tiles {{ grid-template-columns:repeat(2,1fr); }} .oc-hero h1, .oc-hero p {{ max-width:100%; }} .oc-hero svg.cap, .oc-hero .s3 {{ display:none; }} }}
@media (max-width:560px) {{ .oc-tiles {{ grid-template-columns:1fr 1fr; gap:10px; }} .oc-hero {{ padding:26px 22px; border-radius:22px; }} .oc-hero h1 {{ font-size:1.55rem; }}
  .oc-tile {{ padding:16px; }} .oc-tile .n {{ font-size:2rem; }} .block-container {{ padding:1rem .8rem; }} .oc-hero .s1 {{ right:-34px; top:-46px; width:110px; height:110px; }} .oc-hero .s2 {{ display:none; }} .oc-hero p {{ max-width:90%; }} }}
</style>
"""

_CAP = ('<svg class="cap" viewBox="0 0 120 90" fill="none"><polygon points="60,6 116,32 60,58 4,32" fill="#FFFFFF"/>'
        '<path d="M26 46v20c0 8 15 14 34 14s34-6 34-14V46L60 62Z" fill="#E9DFFF"/><path d="M110 36v26" stroke="#FD7C52" stroke-width="4" stroke-linecap="round"/>'
        '<circle cx="110" cy="66" r="6" fill="#FD7C52"/></svg>')
_ICONS = {"star": "M12 2l3 6.5 7 .9-5.2 4.8 1.4 7L12 17.8 5.8 21.2l1.4-7L2 9.4l7-.9z",
          "flag": "M5 3v18M5 4h12l-2 4 2 4H5", "bell": "M6 17h12l-1.5-2V10a4.5 4.5 0 00-9 0v5zM10 20h4",
          "folder": "M3 6h6l2 2h10v11H3z"}


def stat_tiles(items) -> None:
    """items: list of (label, value, icon_key). Responsive colour tiles."""
    out = []
    for i, (label, value, icon) in enumerate(items):
        path = _ICONS.get(icon, _ICONS["star"])
        out.append(f'<div class="oc-tile t{i+1}"><svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="{path}"/></svg>'
                   f'<div class="n">{int(value)}</div><div class="l">{html.escape(str(label))}</div></div>')
    st.markdown('<div class="oc-tiles">' + "".join(out) + '</div>', unsafe_allow_html=True)  # scan-ok: numeric values, escaped labels, fixed icon paths.


_AVC = ["#543E93", "#803487", "#FD7C52", "#D99A00", "#3F6FD8", "#0F9D8A"]


def section(title: str, sub: str = "") -> None:
    st.markdown(f'<div class="oc-sec"><h3>{html.escape(title)}</h3><span>{html.escape(sub)}</span></div>', unsafe_allow_html=True)  # scan-ok: escaped text in fixed markup.


def opp_head(title: str, provider: str, category: str, chip_html: str = "") -> None:
    """Avatar + title + provider row used on opportunity cards. chip_html must come from badge()."""
    ini = "".join(w[0] for w in provider.split()[:2]).upper() or "O"
    colour = _AVC[sum(map(ord, provider)) % len(_AVC)]
    st.markdown(f'<div class="oc-head"><div class="oc-av" style="background:{colour}">{html.escape(ini)}</div><div style="flex:1"><div class="oc-title">{html.escape(title)}</div>'
                f'<div class="oc-muted">{html.escape(provider)} · {html.escape(category)}</div></div><div>{chip_html}</div></div>', unsafe_allow_html=True)  # scan-ok: all text escaped; chip_html is from badge().


def pills(items) -> None:
    st.markdown('<div class="oc-pills">' + "".join(f'<span class="oc-pill">{html.escape(str(i))}</span>' for i in items if i) + '</div>', unsafe_allow_html=True)  # scan-ok: escaped.


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)  # scan-ok: static template; dynamic text is HTML-escaped or fixed enum output.


def badge(key: str, text: str | None = None) -> str:
    """Return HTML for a status badge. key is any key of STATUS."""
    label, fg, bg, icon = STATUS.get(key, (key, MUTED, "#EEF1F7", "•"))
    return f'<span class="oc-badge" style="color:{fg};background:{bg}">{icon} {html.escape(text or label)}</span>'


def card(title: str, body_html: str = "") -> None:
    """Render a card. title is escaped; body_html must already be escaped by the caller."""
    st.markdown(f'<div class="oc-card"><h4>{html.escape(title)}</h4>{body_html}</div>', unsafe_allow_html=True)  # scan-ok: title is escaped; body_html contract requires pre-escaped markup (no current call sites).


def page_header(title: str, subtitle: str = "", eyebrow: str = "Pathway AI") -> None:
    st.markdown(f'<div class="oc-hero"><i class="s1"></i><i class="s2"></i><i class="s3"></i>{_CAP}<span class="oc-eyebrow">{html.escape(eyebrow)}</span><h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p></div>', unsafe_allow_html=True)  # scan-ok: static template; dynamic text is HTML-escaped or fixed enum output.


def readiness_ring(pct: int, label: str = "Readiness") -> None:
    """The signature Readiness Ring: animated SVG ring."""
    pct = max(0, min(100, int(pct))); full = 264; off = full * (1 - pct / 100)
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:16px"><svg width="96" height="96" viewBox="0 0 100 100">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#543E93"/><stop offset="1" stop-color="#FD7C52"/></linearGradient></defs>'
        f'<circle cx="50" cy="50" r="42" fill="none" stroke="rgba(84,62,147,.12)" stroke-width="9"/>'
        f'<circle cx="50" cy="50" r="42" fill="none" stroke="url(#g)" stroke-width="9" stroke-linecap="round" transform="rotate(-90 50 50)" '
        f'stroke-dasharray="{full}" style="--full:{full};--off:{off:.1f};stroke-dashoffset:{off:.1f};animation:ringIn 1.1s cubic-bezier(.2,.7,.2,1) both"/>'
        f'<text x="50" y="57" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="22" fill="#241A44">{pct}%</text></svg>'
        f'<div class="oc-muted">{html.escape(label)}</div></div>', unsafe_allow_html=True)  # scan-ok: static template; dynamic text is HTML-escaped or fixed enum output.


def progress_bar(pct: int) -> str:
    """Return HTML for a thin animated progress bar (pct is clamped)."""
    pct = max(0, min(100, int(pct)))
    return f'<div class="oc-bar"><i style="width:{pct}%"></i></div>'


def brand() -> None:
    st.markdown('<div class="oc-brand"><div class="oc-logo"><svg viewBox="0 0 120 90" fill="none"><polygon points="60,8 114,34 60,60 6,34" fill="#543E93"/><path d="M28 48v18c0 7 14 12 32 12s32-5 32-12V48L60 62Z" fill="#803487"/></svg></div><div><b>Pathway AI</b><small>Find · Prove · Prepare</small></div></div>', unsafe_allow_html=True)  # scan-ok: fixed static markup.


def user_chip(name: str) -> None:
    initial = (name.strip()[:1] or "S").upper()
    st.markdown(f'<div class="oc-user"><div class="oc-avatar">{html.escape(initial)}</div><div><b>{html.escape(name)}</b></div></div>', unsafe_allow_html=True)  # scan-ok: name is HTML-escaped.
