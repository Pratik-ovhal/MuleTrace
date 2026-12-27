"""Trace a Complaint page — 3-stage reactive investigation flow (PLAN.md Step 2.7).

Stage 1: Search (empty on open; Victim account ID + collapsed Optional filters)
Stage 2: Transactions table for that account (single-row selection)
Stage 3: Money trail graph, timeline, and risk explanation (only after row selected)
"""

from __future__ import annotations

import streamlit as st

from muletrace.ui.components import render_footer, render_page_header, render_top_bar
from muletrace.ui.data_cache import get_accounts
from muletrace.ui.transaction_trail import (
    cached_account_transactions,
    inject_green_form_button_css,
    render_money_trail_panel,
    render_transactions_table,
)

inject_green_form_button_css()
render_top_bar(search_key="trace_search")

accounts_df = get_accounts()
valid_accounts = set(accounts_df["account_id"].astype(str).str.upper().tolist())

# Initialize page-specific session state (strictly empty on fresh open)
state_defaults = {
    "trace_searched_account": "",
    "trace_account_not_found": False,
    "trace_filters": {
        "date_from": "",
        "date_to": "",
        "min_amount": None,
        "max_amount": None,
        "direction": "All",
    },
    "trace_txns_df": None,
    "trace_selected_txn_id": None,
    "trace_table_version": 0,
}
for key, val in state_defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val

# One-time prefill if another page navigated here with an account ID
prefill_account = st.session_state.pop("trace_prefill_account", None)
if prefill_account is not None:
    st.session_state["trace_victim_input"] = str(prefill_account).strip().upper()

render_page_header(
    "Trace a complaint",
    "Search an account, select a transaction, and inspect where the money moved next",
)

# STAGE 1: Search
with st.form("trace_search_form", clear_on_submit=False):
    s_col, b_col = st.columns([6.5, 1.5], vertical_alignment="bottom")
    with s_col:
        victim_raw = st.text_input(
            "Victim account ID",
            placeholder="e.g. ACC004128",
            key="trace_victim_input",
        )
    with b_col:
        trace_submitted = st.form_submit_button("Trace", width="stretch")

    with st.expander("Optional filters", expanded=False):
        f1, f2, f3, f4, f5 = st.columns(5)
        with f1:
            date_from = st.date_input("Date from", value=None, key="trace_date_from")
        with f2:
            date_to = st.date_input("Date to", value=None, key="trace_date_to")
        with f3:
            min_amount = st.number_input(
                "Minimum amount (₹)",
                min_value=0.0,
                value=None,
                step=500.0,
                placeholder="No min",
                key="trace_min_amt",
            )
        with f4:
            max_amount = st.number_input(
                "Maximum amount (₹)",
                min_value=0.0,
                value=None,
                step=500.0,
                placeholder="No max",
                key="trace_max_amt",
            )
        with f5:
            direction = st.selectbox(
                "Direction",
                options=["All", "Sent", "Received"],
                index=0,
                key="trace_direction",
            )

if trace_submitted:
    cleaned_acc = str(victim_raw or "").strip().upper()
    st.session_state["trace_selected_txn_id"] = None
    st.session_state["trace_table_version"] += 1

    if not cleaned_acc:
        st.session_state["trace_searched_account"] = ""
        st.session_state["trace_account_not_found"] = False
        st.session_state["trace_txns_df"] = None
        st.warning("Enter a victim account ID to search")
    elif cleaned_acc not in valid_accounts:
        st.session_state["trace_searched_account"] = cleaned_acc
        st.session_state["trace_account_not_found"] = True
        st.session_state["trace_txns_df"] = None
    else:
        df_str = date_from.isoformat() if date_from is not None else ""
        dt_str = date_to.isoformat() if date_to is not None else ""
        min_amt_val = float(min_amount) if min_amount is not None else None
        max_amt_val = float(max_amount) if max_amount is not None else None

        st.session_state["trace_searched_account"] = cleaned_acc
        st.session_state["trace_account_not_found"] = False
        st.session_state["trace_filters"] = {
            "date_from": df_str,
            "date_to": dt_str,
            "min_amount": min_amt_val,
            "max_amount": max_amt_val,
            "direction": direction,
        }
        st.session_state["trace_txns_df"] = cached_account_transactions(
            account_id=cleaned_acc,
            date_from_str=df_str,
            date_to_str=dt_str,
            min_amount=min_amt_val,
            max_amount=max_amt_val,
            direction=direction,
        )

# STAGE 2: Transactions table
searched_acc = st.session_state.get("trace_searched_account", "")
not_found = bool(st.session_state.get("trace_account_not_found", False))
txns_df = st.session_state.get("trace_txns_df")

if not searched_acc:
    st.info("Enter a victim account ID above and press Trace to view its transactions")
    render_footer()
    st.stop()

if not_found:
    st.error("Account not found in the data")
    render_footer()
    st.stop()

table_key = f"trace_txn_table_{st.session_state['trace_table_version']}"
selected_txn_id = render_transactions_table(
    txns_df=txns_df,
    heading=f"Transactions for {searched_acc}",
    table_key=table_key,
    empty_message="No transactions match the selected filters",
)
st.session_state["trace_selected_txn_id"] = selected_txn_id

if txns_df is None or txns_df.empty:
    render_footer()
    st.stop()

if not selected_txn_id:
    st.caption("Select a transaction to see its money trail.")
    render_footer()
    st.stop()

# STAGE 3: Money trail
render_money_trail_panel(
    selected_txn_id=selected_txn_id,
    state_prefix="trace",
    show_open_review_button=True,
)

render_footer()
