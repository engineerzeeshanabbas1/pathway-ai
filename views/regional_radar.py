"""Additive region and category view over the existing opportunity corpus."""
from __future__ import annotations

from urllib.parse import quote, urlparse
import os

import streamlit as st

from core import config, session, store, theme
from engines import eligibility, trust

REGIONS = (
    "Anywhere", "Europe", "North America", "Asia", "Africa",
    "Middle East", "Oceania", "South America",
)

COUNTRIES = {
    "Europe": {"united kingdom", "uk", "germany", "france", "italy", "spain", "netherlands", "sweden", "norway", "finland", "denmark", "switzerland", "austria", "belgium", "ireland", "poland", "hungary", "portugal", "czech republic", "romania", "turkey", "türkiye"},
    "North America": {"united states", "usa", "canada", "mexico"},
    "Asia": {"pakistan", "india", "china", "japan", "south korea", "korea", "singapore", "malaysia", "indonesia", "thailand", "vietnam", "philippines", "bangladesh", "sri lanka", "nepal", "taiwan"},
    "Africa": {"south africa", "egypt", "kenya", "nigeria", "ghana", "morocco", "ethiopia", "tanzania", "uganda", "rwanda"},
    "Middle East": {"saudi arabia", "united arab emirates", "uae", "qatar", "kuwait", "oman", "bahrain", "jordan", "lebanon", "israel", "iran", "iraq", "palestine"},
    "Oceania": {"australia", "new zealand", "fiji", "papua new guinea"},
    "South America": {"brazil", "argentina", "chile", "colombia", "peru", "uruguay", "ecuador", "bolivia", "paraguay"},
}
CATEGORIES = (
    "Scholarships", "Internships", "Jobs", "Conferences",
    "Hackathons", "Research", "Fellowships", "Exchange programmes",
)


def _category(opp) -> str | None:
    """Map existing model categories to display-only category cards."""
    base = opp.category.lower()
    text = f"{opp.title} {opp.description}".lower()
    if "hackathon" in text:
        return "Hackathons"
    if "conference" in text or "congress" in text:
        return "Conferences"
    if "job" in text or "career" in text or "vacancy" in text or "employment" in text:
        return "Jobs"
    return {
        "scholarship": "Scholarships",
        "internship": "Internships",
        "fellowship": "Fellowships",
        "research": "Research",
        "exchange": "Exchange programmes",
        "competition": "Hackathons",
        "funded programme": "Scholarships",
    }.get(base)


def _in_region(opp, region: str) -> bool:
    if region == "Anywhere":
        return True
    allowed = COUNTRIES.get(region, set())
    hosts = [country.strip().lower() for country in opp.host_countries]
    if any("global" in country or "remote" in country or "multiple duty stations" in country for country in hosts):
        return True
    if region == "Europe" and any("european" in country for country in hosts):
        return True
    return any(country in allowed for country in hosts)


def render() -> None:
    theme.inject_css()
    theme.page_header("Regional Opportunity Radar", "Filter the existing opportunity catalogue by destination and category.")
    try:
        profile = session.get_current_profile()
        opportunities = store.load_opportunities()
        results = eligibility.evaluate_all(profile, opportunities)
    except Exception:
        st.warning("Opportunity data is temporarily unavailable.")
        return
    if not opportunities:
        st.info("No opportunities are currently available.")
        return

    refreshed = store.feed_last_refreshed()
    feed_enabled = os.getenv("LIVE_FEED_ENABLED", "true").lower() not in {"0", "false", "no", "off"}
    if refreshed and feed_enabled:
        st.info(f"Last refreshed: {refreshed} · Verified feed snapshots available")
    elif not feed_enabled:
        st.info("Live feed display is disabled. Curated opportunities remain available.")
    else:
        st.info("No verified feed refresh is recorded yet. Curated opportunities remain available.")
    region = st.selectbox("Region", REGIONS, index=0, key="regional-radar-region")
    region_items = [opp for opp in opportunities if _in_region(opp, region)]
    st.caption(f"Showing {len(region_items)} opportunities for {region}. Region filtering does not change eligibility results.")
    tabs = st.tabs(list(CATEGORIES))
    for tab, category in zip(tabs, CATEGORIES):
        with tab:
            items = [opp for opp in region_items if _category(opp) == category]
            if category == "Jobs":
                st.caption("Job searches open in your browser. Pathway AI does not fetch job-board pages.")
                job_query = st.text_input("Job title or keywords", key="regional-job-query")
                job_location = st.text_input("Job location", key="regional-job-location")
                if job_query.strip() and job_location.strip():
                    left, right = st.columns(2)
                    left.link_button("Search Indeed", "https://www.indeed.com/jobs?q=" + quote(job_query.strip(), safe="") + "&l=" + quote(job_location.strip(), safe=""))
                    right.link_button("Search LinkedIn", "https://www.linkedin.com/jobs/search/?keywords=" + quote(job_query.strip(), safe="") + "&location=" + quote(job_location.strip(), safe=""))
            if not items:
                st.info(f"No {category.lower()} are present in the current curated or verified imported catalogue for this region.")
                continue
            for opp in items:
                result = results.get(opp.id)
                report = trust.trust_report(opp)
                with st.container(border=True):
                    st.text(opp.title)
                    st.text(f"Provider: {opp.provider}")
                    st.text(f"Category: {opp.category}")
                    st.text(f"Deadline: {opp.deadline.isoformat()} ({opp.timezone})")
                    metadata = store.get_feed_metadata(opp.id)
                    trust_label = metadata.get("trust_label") if metadata else report.badge
                    st.text(f"Trust: {trust_label}")
                    if result:
                        st.text(f"Eligibility: {result.verdict.replace('_', ' ').title()} · {result.readiness_pct}% ready")
                    st.caption(f"Last checked: {metadata.get('last_checked_utc', opp.last_checked.isoformat()) if metadata else opp.last_checked.isoformat()}")
                    if metadata.get("deadline_quote"):
                        st.text(f"Deadline evidence: {metadata['deadline_quote']}")
                    pending_rules = [r for r in opp.requirements if r.approval_state == "proposed"]
                    if pending_rules:
                        st.warning(
                            f"{len(pending_rules)} extracted requirement(s) are awaiting curator approval. "
                            "They are not used to determine eligibility yet."
                        )
                    if opp.description:
                        st.text(opp.description)
                    with st.expander("Requirement evidence and exact source quotes"):
                        approved = [r for r in opp.requirements if r.approval_state == "approved"]
                        if not approved:
                            st.caption("No approved requirement evidence is available.")
                        for requirement in approved:
                            st.text(f"{requirement.classification.title()} · {requirement.description}")
                            st.text(requirement.source_quote)
                            if requirement.source_ref:
                                st.caption(requirement.source_ref)
                    parsed = urlparse(opp.official_url)
                    if parsed.scheme == "https" and parsed.hostname:
                        st.link_button("Open official page", opp.official_url, key=f"regional-open-{opp.id}")
                    else:
                        st.warning("The saved official link is not a valid HTTPS URL and is not opened here.")
                    if metadata:
                        with st.expander("Report a problem with this feed item"):
                            report_text = st.text_area("What is wrong?", max_chars=1000, key=f"feed-report-text-{opp.id}")
                            if st.button("Report a problem", key=f"feed-report-{opp.id}"):
                                try:
                                    count = store.report_imported_opportunity(profile.id, opp.id, report_text)
                                    st.success(f"Report recorded ({count}/3 distinct accounts).")
                                    if count >= 3:
                                        st.warning("This item has been hidden after three reports.")
                                        st.rerun()
                                except ValueError as exc:
                                    st.warning(str(exc))
