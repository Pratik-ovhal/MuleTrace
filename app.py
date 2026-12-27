"""MuleTrace multipage Streamlit entry point (st.navigation)."""

import sys
from pathlib import Path

import streamlit as st

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from muletrace.ui.components import render_sidebar_brand, render_sidebar_footer  # noqa: E402
from muletrace.ui.data_cache import get_scores  # noqa: E402
from muletrace.ui.theme import inject_theme  # noqa: E402

st.set_page_config(
    page_title="MuleTrace — Potential Mule Detection",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize session state for analyst demo dispositions
if "dispositions" not in st.session_state:
    st.session_state["dispositions"] = {}
if "selected_review_account" not in st.session_state:
    st.session_state["selected_review_account"] = None

inject_theme()
render_sidebar_brand()

pages = [
    st.Page("pages/1_Alerts.py", title="Alerts", icon=":material/notifications_active:", default=True),
    st.Page("pages/2_Trace_a_Complaint.py", title="Trace a Complaint", icon=":material/account_tree:"),
    st.Page("pages/3_Account_Review.py", title="Account Review", icon=":material/manage_search:"),
    st.Page("pages/4_Model_Performance.py", title="Model Performance", icon=":material/analytics:"),
]

nav = st.navigation(pages)

try:
    scores_df = get_scores()
    cleared_ids = {k for k, v in st.session_state["dispositions"].items() if v == "cleared"}
    flagged_ids = set(scores_df.loc[scores_df["flagged"] == 1, "account_id"].astype(str))
    open_count = len(flagged_ids - cleared_ids)
except Exception:
    open_count = None

render_sidebar_footer(open_alerts_count=open_count)
nav.run()
