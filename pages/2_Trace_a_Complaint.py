"""Trace a Complaint page — 3-stage reactive investigation flow (PLAN.md Step 2.7).

Stage 1: Search (empty on open; Victim account ID + collapsed Optional filters)
Stage 2: Transactions table for that account (single-row selection)
Stage 3: Money trail graph, timeline, and risk explanation (only after row selected)
"""

from __future__ import annotations

import html
import time

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from muletrace.trace import find_transaction, list_account_transactions, trace_money_trail
from muletrace.ui.components import (
    render_footer,
    render_page_header,
    render_reason_list,
    render_section_head,
    render_top_bar,
    risk_badge_html,
)
from muletrace.ui.data_cache import (
    get_accounts,
    get_devices,
    get_features,
    get_reasons,
    get_scores,
    get_transactions,
)
from muletrace.ui.formatting import format_inr, format_minutes
from muletrace.ui.graph_view import build_trace_graph_html
from muletrace.ui.theme import COLORS

# Scoped green styling for the Stage 1 "Trace" button
st.markdown(
    f"""
    <style>
    div[data-testid="stFormSubmitButton"] > button {{
        background-color: {COLORS["action_green"]} !important;
        border-color: {COLORS["action_green"]} !important;
        color: #FFFFFF !important;
        font-weight: 500;
    }}
    div[data-testid="stFormSubmitButton"] > button:hover {{
        background-color: #155E39 !important;
        border-color: #155E39 !important;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

# Top bar (shell consistency)
render_top_bar(search_key="trace_search")

# Load cached non-label data
accounts_df = get_accounts()
transactions_df = get_transactions()
scores_df = get_scores()
devices_df = get_devices()
reasons_map = get_reasons()
features_df = get_features()

valid_accounts = set(accounts_df["account_id"].astype(str).str.upper().tolist())
feat_lookup = features_df.set_index(features_df["account_id"].astype(str))
score_lookup = scores_df.set_index(scores_df["account_id"].astype(str))


# Cached wrappers that include ALL inputs in their cache keys
@st.cache_data(show_spinner=False)
def _cached_account_txns(
    account_id: str,
    date_from_str: str,
    date_to_str: str,
    min_amount: float | None,
    max_amount: float | None,
    direction: str,
) -> pd.DataFrame:
    return list_account_transactions(
        account_id=account_id,
        transactions=transactions_df,
        scores=scores_df,
        date_from=date_from_str or None,
        date_to=date_to_str or None,
        min_amount=min_amount,
        max_amount=max_amount,
        direction=direction,
    )


@st.cache_data(show_spinner=False)
def _cached_trace(txn_id: str) -> dict | None:
    seed = find_transaction(transactions_df, txn_id=txn_id)
    if seed is None:
        return None
    return trace_money_trail(seed, transactions_df, scores_df, devices=devices_df)


# Initialize session state (strictly empty on fresh open)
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

# Page heading
render_page_header(
    "Trace a complaint",
    "Search an account, select a transaction, and inspect where the money moved next",
)

# ---------------- STAGE 1: SEARCH ----------------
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
    # Always reset selected transaction & old graph on every Trace submission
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

        txns_res = _cached_account_txns(
            account_id=cleaned_acc,
            date_from_str=df_str,
            date_to_str=dt_str,
            min_amount=min_amt_val,
            max_amount=max_amt_val,
            direction=direction,
        )
        st.session_state["trace_searched_account"] = cleaned_acc
        st.session_state["trace_account_not_found"] = False
        st.session_state["trace_filters"] = {
            "date_from": df_str,
            "date_to": dt_str,
            "min_amount": min_amt_val,
            "max_amount": max_amt_val,
            "direction": direction,
        }
        st.session_state["trace_txns_df"] = txns_res

# ---------------- STAGE 2: TRANSACTIONS OF THAT ACCOUNT ----------------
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

if txns_df is None or txns_df.empty:
    render_section_head(f"Transactions for {searched_acc}", "0 transactions")
    st.info("No transactions match the selected filters")
    render_footer()
    st.stop()

n_txns = len(txns_df)
noun = "transaction" if n_txns == 1 else "transactions"
render_section_head(f"Transactions for {searched_acc}", f"{n_txns:,} {noun}")

display_df = pd.DataFrame(
    {
        "Transaction ID": txns_df["txn_id"].astype(str),
        "Date and time": txns_df["timestamp"].astype(str),
        "Direction": txns_df["direction"].astype(str),
        "Counterparty": txns_df["counterparty"].astype(str),
        "Amount": txns_df["amount_inr"].map(lambda v: format_inr(float(v))),
        "Channel": txns_df["channel"].astype(str),
        "Counterparty risk": txns_df["counterparty_band"].map(
            lambda b: f"{'●' if b == 'HIGH' else ('◐' if b == 'MEDIUM' else '○')} {b}"
        ),
    }
)

table_key = f"trace_txn_table_{st.session_state['trace_table_version']}"
selection_event = st.dataframe(
    display_df,
    width="stretch",
    hide_index=True,
    on_select="rerun",
    selection_mode="single-row",
    key=table_key,
)

selected_rows = []
if selection_event is not None and hasattr(selection_event, "selection"):
    selected_rows = list(selection_event.selection.get("rows", []))

if selected_rows:
    row_idx = int(selected_rows[0])
    if 0 <= row_idx < len(txns_df):
        st.session_state["trace_selected_txn_id"] = str(txns_df.iloc[row_idx]["txn_id"])
else:
    st.session_state["trace_selected_txn_id"] = None

selected_txn_id = st.session_state.get("trace_selected_txn_id")
if not selected_txn_id:
    st.caption("Select a transaction to see its money trail.")
    render_footer()
    st.stop()

# ---------------- STAGE 3: MONEY TRAIL (only after a row is selected) ----------------
t0 = time.perf_counter()
trace_result = _cached_trace(selected_txn_id)
elapsed_ms = (time.perf_counter() - t0) * 1000.0

if trace_result is None:
    st.error("Selected transaction could not be traced")
    render_footer()
    st.stop()

receiving_acc = str(trace_result["seed_txn"]["to"])
render_section_head(
    f"Trail starts from the receiving account {receiving_acc}",
    f"Transaction {selected_txn_id} · traced in {elapsed_ms:.0f} ms",
)

onward_edges = [e for e in trace_result["edges"] if str(e["txn_id"]) != str(selected_txn_id)]
no_onward = len(onward_edges) == 0

graph_col, panel_col = st.columns([8.2, 3.8], gap="medium")

with graph_col:
    if no_onward:
        st.info("Money stayed in this account. No onward transfers found.")
        recv_node = next(
            (n for n in trace_result["nodes"] if str(n["id"]) == receiving_acc),
            trace_result["nodes"][0],
        )
        single_node_trace = {
            "seed_txn": trace_result["seed_txn"],
            "nodes": [recv_node],
            "edges": [],
            "timeline": [],
            "shared_devices": [],
            "total_elapsed_minutes": 0.0,
            "max_hop_reached": 0,
            "capped": False,
        }
        with st.spinner("Rendering graph"):
            graph_html = build_trace_graph_html(single_node_trace, height_px=340)
            components.html(graph_html, height=352, scrolling=False)
    else:
        n_nodes = len(trace_result["nodes"])
        n_edges = len(trace_result["edges"])
        n_dev = len(trace_result["shared_devices"])
        meta_txt = f"{n_nodes} accounts · {n_edges} transfers · {n_dev} shared devices"
        if trace_result.get("capped"):
            meta_txt += " · capped at 40 nodes"

        st.markdown(
            f'<div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:6px;">'
            f'<span style="font-size:14px;font-weight:500;color:{COLORS["text_primary"]};">Money trail network</span>'
            f'<span style="font-size:12px;color:{COLORS["text_muted"]};">{html.escape(meta_txt)}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )
        with st.spinner("Rendering network graph"):
            graph_html = build_trace_graph_html(trace_result, height_px=440)
            components.html(graph_html, height=452, scrolling=False)

    # Quiet inline legend
    st.markdown(
        f"""
        <div style="display:flex;flex-wrap:wrap;gap:16px;padding:10px 4px;font-size:12px;color:{COLORS['text_secondary']};border-bottom:1px solid {COLORS['hairline']};">
            <span><span style="display:inline-block;width:8px;height:8px;border-radius:9999px;background:{COLORS['victim_stroke']};margin-right:6px;"></span>Victim</span>
            <span><span style="display:inline-block;width:8px;height:8px;border-radius:9999px;background:{COLORS['risk_high']};margin-right:6px;"></span>High risk (70–100)</span>
            <span><span style="display:inline-block;width:8px;height:8px;border-radius:9999px;background:{COLORS['risk_medium']};margin-right:6px;"></span>Medium risk (40–69)</span>
            <span><span style="display:inline-block;width:8px;height:8px;border-radius:9999px;background:{COLORS['outline']};margin-right:6px;"></span>Low (&lt;40)</span>
            <span><span style="display:inline-block;width:8px;height:8px;border-radius:2px;background:{COLORS['device_stroke']};margin-right:6px;"></span>Shared device</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Transfer timeline
    if not no_onward:
        timeline = trace_result["timeline"]
        elapsed_str = format_minutes(float(trace_result["total_elapsed_minutes"]))
        max_hop = int(trace_result["max_hop_reached"])
        render_section_head("Transfer timeline", f"{elapsed_str} across {max_hop} hops")

        cards_html = ""
        for edge in timeline[:8]:
            ts_short = str(edge["timestamp"])[11:16]
            date_short = str(edge["timestamp"])[5:10]
            amt_str = format_inr(float(edge["amount_inr"]))
            gap_str = f"+{int(round(float(edge['gap_minutes'])))}m"
            cards_html += (
                f'<div style="min-width:140px;flex:1;padding:12px;border-radius:8px;'
                f'background:{COLORS["surface"]};border:1px solid {COLORS["hairline"]};">'
                f'<div class="mt-mono" style="font-size:11px;color:{COLORS["text_muted"]};">{ts_short} · {date_short}</div>'
                f'<div style="font-size:14px;font-weight:500;color:{COLORS["text_primary"]};margin:4px 0;">{html.escape(amt_str)} '
                f'<span class="mt-mono" style="font-size:12px;color:{COLORS["text_muted"]};">{gap_str}</span></div>'
                f'<div class="mt-mono" style="font-size:11px;color:{COLORS["text_secondary"]};">{html.escape(str(edge["from"]))} → {html.escape(str(edge["to"]))}</div>'
                f'</div>'
            )
        st.markdown(
            f'<div style="display:flex;gap:8px;overflow-x:auto;padding-bottom:8px;">{cards_html}</div>',
            unsafe_allow_html=True,
        )
        if len(timeline) > 8:
            with st.expander(f"All {len(timeline)} transfers"):
                st.dataframe(timeline, width="stretch", hide_index=True)

with panel_col:
    # Default selectbox to highest-risk account in this trail
    trail_nodes_sorted = sorted(
        trace_result["nodes"],
        key=lambda n: (-int(n["final_score"]), int(n["hop"]), str(n["id"])),
    )
    inspect_options = [str(n["id"]) for n in trail_nodes_sorted]
    inspect_labels = {
        str(n["id"]): f"{n['id']} · {str(n['band']).capitalize()} {int(n['final_score'])} · Hop {int(n['hop'])}"
        for n in trail_nodes_sorted
    }

    sel_acc = st.selectbox(
        "Inspect an account in this trail",
        options=inspect_options,
        index=0,
        format_func=lambda aid: inspect_labels.get(aid, aid),
        key=f"inspect_acc_{selected_txn_id}",
    )

    if sel_acc in score_lookup.index:
        s_row = score_lookup.loc[sel_acc]
        fscore = int(s_row["final_score"])
        band = str(s_row["band"])
        flagged = bool(int(s_row["flagged"]))
        dispositions = st.session_state.get("dispositions", {})
        disp = dispositions.get(sel_acc)

        if disp == "investigation":
            status_txt = "Marked for investigation"
        elif disp == "cleared":
            status_txt = "Marked as cleared"
        elif flagged:
            status_txt = "Flagged for review"
        else:
            status_txt = "Not flagged"

        reason_info = reasons_map.get(sel_acc, {})
        reason_list = list(reason_info.get("reasons", []))
        if sel_acc in feat_lookup.index and len(reason_list) < 4:
            age_d = float(feat_lookup.loc[sel_acc, "account_age_days"])
            age_txt = f"Account opened {int(round(age_d))} days before first activity"
            if not any("created" in r.lower() or "opened" in r.lower() for r in reason_list):
                reason_list.append(age_txt)

        card_html = (
            f'<div class="mt-card">'
            f'<div style="font-size:14px;font-weight:500;color:{COLORS["text_primary"]};margin-bottom:4px;">Why this was flagged</div>'
            f'<div style="display:flex;justify-content:space-between;align-items:center;padding-bottom:12px;margin-bottom:12px;border-bottom:1px solid {COLORS["hairline"]};">'
            f'<span class="mt-mono" style="font-size:13px;font-weight:500;">{html.escape(sel_acc)}</span>'
            f'<span style="font-size:12px;color:{COLORS["text_muted"]};">{html.escape(status_txt)}</span>'
            f'</div>'
            f'<div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:4px;">'
            f'<span style="font-size:12px;color:{COLORS["text_muted"]};">Risk score</span>'
            f'{risk_badge_html(band)}'
            f'</div>'
            f'<div style="font-size:32px;font-weight:500;letter-spacing:-0.02em;color:{COLORS["text_primary"]};font-variant-numeric:tabular-nums;margin-bottom:12px;">'
            f'{fscore}<span style="font-size:16px;color:{COLORS["text_muted"]};font-weight:400;"> / 100</span>'
            f'</div>'
            f'</div>'
        )
        st.markdown(card_html, unsafe_allow_html=True)

        render_reason_list(reason_list[:4], band=band)
        st.markdown("<div style='height:16px;'></div>", unsafe_allow_html=True)

        if st.button("Mark for investigation", type="primary", width="stretch", key=f"inv_{selected_txn_id}_{sel_acc}"):
            st.session_state["dispositions"][sel_acc] = "investigation"
            st.rerun()

        if st.button("Mark as cleared", type="secondary", width="stretch", key=f"clr_{selected_txn_id}_{sel_acc}"):
            st.session_state["dispositions"][sel_acc] = "cleared"
            st.rerun()

        if disp:
            st.caption(f"Demo status: {status_txt}")

        if st.button("Open account review", width="stretch", key=f"open_rev_{selected_txn_id}_{sel_acc}"):
            st.session_state["selected_review_account"] = sel_acc
            st.switch_page("pages/3_Account_Review.py")

render_footer()
