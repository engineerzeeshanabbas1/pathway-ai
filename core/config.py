"""SHARED CONTRACT FILE. Do not modify."""
import os
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "pathway.db"
OPPORTUNITY_DIR = DATA_DIR / "opportunities"      # m1.json, m2.json, m3.json (each: JSON list of Opportunity)
SOURCE_DIR = DATA_DIR / "sources"                 # <opportunity_id>.txt official text for RAG
INDEX_DIR = DATA_DIR / "index"                    # generated RAG index
DEMO_PROFILES = DATA_DIR / "demo_profiles.json"

APP_NAME = "Pathway AI"
TAGLINE = "Find it. Prove it. Prepare for it."

FIELDS = ["Computer Science", "Engineering", "Business", "Medicine & Health", "Natural Sciences",
          "Social Sciences", "Arts & Humanities", "Law", "Education", "Any"]

STALE_AFTER_DAYS = 14
CLOSING_SOON_DAYS = 14


def today() -> date:
    """Single source of 'today'. Set env PATHWAY_TODAY=YYYY-MM-DD to freeze the date for a stable demo."""
    v = os.environ.get("PATHWAY_TODAY")
    return date.fromisoformat(v) if v else date.today()


def secret(name: str, default: str | None = None) -> str | None:
    """Read from env first, then Streamlit secrets. Never hardcode keys."""
    if name in os.environ:
        return os.environ[name]
    try:
        import streamlit as st
        return st.secrets.get(name, default)
    except Exception:
        return default
