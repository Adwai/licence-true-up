"""
Software Licence True-Up Exposure Optimizer - Streamlit entry point.

Run locally:      streamlit run app.py
Streamlit Cloud:  choose this file as the "Main file path".

On first start the app creates the SQLite database and the synthetic data
automatically, and marks any job that was interrupted by a restart as failed
(so it can be recovered). Mock LLM mode is the default: no API key needed.
"""

from __future__ import annotations

import streamlit as st

from config.settings import load_settings
from database.db import ensure_database
from services.job_service import recover_stale_jobs
from ui import pages
from ui.theme import apply_theme

st.set_page_config(page_title="Licence True-Up Optimizer", page_icon=":material/insights:", layout="wide")


@st.cache_resource
def startup():
    """Runs once per server process: settings, database, data, job recovery."""
    settings = load_settings()
    ensure_database(settings)
    recovered = recover_stale_jobs(settings)
    return settings, recovered


settings, recovered_jobs = startup()
apply_theme()


# st.Page needs a function with no arguments, so each page gets a tiny wrapper
def dashboard(): pages.dashboard(settings)  # noqa: E704
def run_audit(): pages.run_audit_page(settings)  # noqa: E704
def recommendations(): pages.recommendations_page(settings)  # noqa: E704
def why_this_number(): pages.why_page(settings)  # noqa: E704
def approvals(): pages.approvals_page(settings)  # noqa: E704
def logs_and_cost(): pages.logs_page(settings)  # noqa: E704
def failure_simulation(): pages.failure_page(settings)  # noqa: E704


page_objects = {
    "dashboard": st.Page(dashboard, title="Executive dashboard", icon=":material/dashboard:", default=True),
    "run": st.Page(run_audit, title="Run audit", icon=":material/play_circle:"),
    "recommendations": st.Page(recommendations, title="Recommendations", icon=":material/fact_check:"),
    "why": st.Page(why_this_number, title="Why this number?", icon=":material/calculate:"),
    "approvals": st.Page(approvals, title="Approvals", icon=":material/how_to_reg:"),
    "logs": st.Page(logs_and_cost, title="Logs and cost", icon=":material/monitoring:"),
    "failures": st.Page(failure_simulation, title="Failure simulation", icon=":material/science:"),
}
st.session_state["pages"] = page_objects

navigation = st.navigation({
    "Overview": [page_objects["dashboard"]],
    "Audit": [page_objects["run"], page_objects["recommendations"], page_objects["why"]],
    "Governance": [page_objects["approvals"]],
    "Operations": [page_objects["logs"], page_objects["failures"]],
})

with st.sidebar:
    st.markdown("#### Licence True-Up Optimizer")
    st.caption("CAT2-061 · Agentic AI · synthetic data only")
    st.caption(f"LLM mode: **{settings.llm_provider}**")
    if recovered_jobs:
        st.caption(f"{recovered_jobs} interrupted job(s) marked failed on startup.")

navigation.run()
