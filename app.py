"""MuleTrace multipage Streamlit entry point (brand at top + custom hidden nav)."""

import sys
from pathlib import Path

import streamlit as st

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from muletrace.ui.components import render_sidebar_brand  # noqa: E402
from muletrace.ui.theme import inject_theme  # noqa: E402

st.set_page_config(
    page_title="MuleTrace — Potential Mule Detection",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize session state for analyst demo dispositions
if "dispositions" not in st.session_state:
    st.session_state["dispositions"] = {}
if "selected_review_account" not in st.session_state:
    st.session_state["selected_review_account"] = None

inject_theme()

page_alerts = st.Page("pages/1_Alerts.py", title="Alerts", default=True)
page_trace = st.Page("pages/2_Trace_a_Complaint.py", title="Trace a complaint")
page_review = st.Page("pages/3_Account_Review.py", title="Account review")
page_perf = st.Page("pages/4_Model_Performance.py", title="Model performance")

pages = [page_alerts, page_trace, page_review, page_perf]
nav = st.navigation(pages, position="hidden")

# Render brand first at the very top of the sidebar, then exactly the 4 links
render_sidebar_brand()
with st.sidebar:
    for p in pages:
        st.page_link(p, label=p.title)

nav.run()
