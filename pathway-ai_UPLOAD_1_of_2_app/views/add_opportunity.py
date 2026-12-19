"""Private Add Your Own Opportunity page."""
from __future__ import annotations
from datetime import date
from urllib.parse import urlparse
from uuid import uuid4
import streamlit as st
from core import config, session, store, theme
from core.models import Opportunity
from core.extraction import propose_requirements
from engines.eligibility import evaluate
from pipeline.own import pdf_text, url_text

CATEGORIES = ["Scholarship", "Internship", "Fellowship", "Research", "Exchange", "Competition", "Funded Programme"]


def render() -> None:
    theme.inject_css()
    theme.page_header("Add Your Own Opportunity", "Extract evidence from an official page or PDF and keep the record private to your account.")
    try:
        profile = session.get_current_profile()
    except Exception:
        st.info("Sign in to add a private opportunity.")
        return

    title = st.text_input("Opportunity title", key="own-title")
    provider = st.text_input("Provider name", key="own-provider")
    category = st.selectbox("Category", CATEGORIES, key="own-category")
    deadline = st.date_input("Application deadline", value=config.today(), key="own-deadline")
    host_countries = st.text_input("Host country or countries (comma separated)", key="own-countries")
    fields = st.text_input("Eligible fields (comma separated; use Any if unrestricted)", value="Any", key="own-fields")
    official_url = st.text_input("Official HTTPS page URL", key="own-url")
    uploaded = st.file_uploader("Or upload the official programme PDF (maximum 5 MB)", type=["pdf"], key="own-pdf")

    if st.button("Extract requirements", type="primary", key="own-extract"):
        try:
            parsed = urlparse(official_url.strip()) if official_url.strip() else None
            if uploaded is None and (parsed is None or parsed.scheme != "https" or not parsed.hostname):
                raise ValueError("Enter an official HTTPS URL or upload the official programme PDF.")
            if uploaded is not None and official_url.strip() and (parsed.scheme != "https" or not parsed.hostname):
                raise ValueError("If supplied, the official page URL must use HTTPS.")
            source = pdf_text(uploaded.getvalue()) if uploaded is not None else url_text(official_url.strip())
            opportunity_id = f"own-{profile.id}-{uuid4().hex[:12]}"
            proposals = propose_requirements(source, opportunity_id)
            st.session_state["_own_capture"] = {"source": source, "url": official_url.strip(), "id": opportunity_id, "proposals": [r.model_dump(mode="json") for r in proposals]}
            st.success(f"Source captured. {len(proposals)} requirement(s) extracted for your review.")
        except ValueError as exc:
            st.warning(str(exc))
        except Exception:
            st.warning("The source could not be processed. No file or source data was saved.")

    capture = st.session_state.get("_own_capture")
    if not capture:
        st.caption("Enter the opportunity details and source, then extract its requirements.")
        return
    st.markdown("### Review extracted requirements")
    st.caption("Source text is treated as untrusted data. Confirm each rule only if its wording and quote match the provider source.")
    approved_ids = []
    for item in capture["proposals"]:
        checked = st.checkbox(
            f"Confirm: {item['description']} — {item['source_quote']}",
            value=False, key=f"own-confirm-{item['id']}",
        )
        if checked:
            approved_ids.append(item["id"])
    deadline_quote = st.text_input("Exact deadline quote from the captured source", key="own-deadline-quote")
    if st.button("Evaluate and save privately", key="own-save"):
        try:
            if not title.strip() or not provider.strip():
                raise ValueError("Enter the opportunity title and provider.")
            if capture["url"] and not capture["url"].startswith("https://"):
                raise ValueError("The official page URL must use HTTPS.")
            if not deadline_quote.strip() or deadline_quote not in capture["source"]:
                raise ValueError("The deadline quote must appear exactly in the captured source text.")
            requirements = []
            for raw in capture["proposals"]:
                raw["approval_state"] = "approved" if raw["id"] in approved_ids else "proposed"
                requirements.append(raw)
            opp = Opportunity(
                id=capture["id"], title=title.strip()[:200], provider=provider.strip()[:200], category=category,
                host_countries=[x.strip() for x in host_countries.split(",") if x.strip()][:20],
                fields=[x.strip() for x in fields.split(",") if x.strip()][:20] or ["Any"],
                deadline=deadline, timezone="UTC", official_url=capture["url"],
                official_domain_note="Student-added source; not independently verified by Pathway AI.",
                description=f"My own opportunity. Deadline evidence: {deadline_quote}. Check the official provider page for current terms.",
                requirements=requirements, last_checked=config.today(),
            )
            result = evaluate(profile, opp)
            store.save_own_opportunity(profile.id, opp)
            st.session_state["_own_saved_result"] = {"id": opp.id, "verdict": result.verdict, "readiness": result.readiness_pct}
            st.success("Saved privately to your account. Trust label: My own.")
            st.write(f"**Eligibility:** {result.verdict.replace('_', ' ').title()} · {result.readiness_pct}% ready")
            st.caption("Only confirmed rules are evaluated. Unconfirmed or missing evidence cannot be treated as met.")
        except ValueError as exc:
            st.warning(str(exc))
        except Exception:
            st.warning("The opportunity could not be saved. Your existing records were not changed.")

    st.markdown("### Your private opportunities")
    own_items = store.list_own_opportunities(profile.id)
    if not own_items:
        st.caption("You have not saved any private opportunities yet.")
    for opp in own_items:
        result = evaluate(profile, opp)
        with st.container(border=True):
            st.write(f"**{opp.title}** · {opp.provider}")
            st.caption(f"My own · Deadline: {opp.deadline.isoformat()} · Last checked: {opp.last_checked.isoformat()}")
            st.write(f"Eligibility: {result.verdict.replace('_', ' ').title()}")
            for req in opp.requirements:
                st.write(f"{req.description}: {req.source_quote}")
            st.link_button("Open official page", opp.official_url, key=f"own-open-{opp.id}")
