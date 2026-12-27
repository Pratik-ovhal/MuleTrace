"""Shared transactions table and money-trail components for Trace & Account Review.

Used by both `pages/2_Trace_a_Complaint.py` and `pages/3_Account_Review.py`
to avoid duplicate logic while keeping page-specific `st.session_state` keys isolated.
"""

from __future__ import annotations

import html
import time

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from muletrace.trace import find_transaction, list_account_transactions, trace_money_trail
from muletrace.ui.components import (
    hint_banner,
    render_reason_list,
    render_section_head,
    risk_badge_html,
)
from muletrace.ui.data_cache import (
    get_devices,
    get_features,
    get_reasons,
    get_scores,
    get_transactions,
)
from muletrace.ui.formatting import format_inr, format_minutes
from muletrace.ui.graph_view import build_trace_graph_html
from muletrace.ui.theme import COLORS


def inject_green_form_button_css() -> None:
    """Style st.form_submit_button in primary green to match the Trace/Review CTA spec."""
    st.markdown(
        f"""
        <style>
        div[data-testid="stFormSubmitButton"] > button {{
            background-color: {COLORS["action_green"]} !important;
            border: 1px solid {COLORS["action_green"]} !important;
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }}
        div[data-testid="stFormSubmitButton"] > button:hover {{
            background-color: {COLORS["action_green_hover"]} !important;
            border-color: {COLORS["action_green_hover"]} !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner=False)
def cached_account_transactions(
    account_id: str,
    date_from_str: str = "",
    date_to_str: str = "",
    min_amount: float | None = None,
    max_amount: float | None = None,
    direction: str = "All",
) -> pd.DataFrame:
    """Cached transaction listing including ALL inputs in the cache key."""
    transactions_df = get_transactions()
    scores_df = get_scores()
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
def cached_money_trail(txn_id: str) -> dict | None:
    """Cached forward money-trail trace keyed by txn_id."""
    transactions_df = get_transactions()
    scores_df = get_scores()
    devices_df = get_devices()
    seed = find_transaction(transactions_df, txn_id=txn_id)
    if seed is None:
        return None
    return trace_money_trail(seed, transactions_df, scores_df, devices=devices_df)


def render_transactions_table(
    txns_df: pd.DataFrame,
    heading: str,
    table_key: str,
    empty_message: str = "No transactions match the selected filters",
) -> str | None:
    """Render single-row selectable transactions table; return selected txn_id or None."""
    if txns_df is None or txns_df.empty:
        render_section_head(heading, "0 transactions")
        st.info(empty_message)
        return None

    n_txns = len(txns_df)
    noun = "transaction" if n_txns == 1 else "transactions"
    render_section_head(heading, f"{n_txns:,} {noun}")

    # Reserve callout slot directly above the transactions table
    banner_slot = st.empty()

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

    selection_event = st.dataframe(
        display_df,
        width="stretch",
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key=table_key,
    )

    selected_rows: list[int] = []
    if selection_event is not None and hasattr(selection_event, "selection"):
        selected_rows = list(selection_event.selection.get("rows", []))

    selected_txn_id: str | None = None
    if selected_rows:
        row_idx = int(selected_rows[0])
        if 0 <= row_idx < len(txns_df):
            selected_txn_id = str(txns_df.iloc[row_idx]["txn_id"])

    if selected_txn_id:
        banner_slot.markdown(
            hint_banner("success", f"Showing money trail for {selected_txn_id}"),
            unsafe_allow_html=True,
        )
    else:
        banner_slot.markdown(
            hint_banner(
                "info",
                "Check the box next to a transaction to see its money trail.",
                "Each row is one payment. The trail shows where that money went next.",
            ),
            unsafe_allow_html=True,
        )
    return selected_txn_id


def render_money_trail_panel(
    selected_txn_id: str,
    state_prefix: str,
    show_open_review_button: bool = True,
) -> None:
    """Render Stage 3 money trail: pyvis graph, legend, timeline, and inspection panel."""
    t0 = time.perf_counter()
    trace_result = cached_money_trail(selected_txn_id)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    if trace_result is None:
        st.error("Selected transaction could not be traced")
        return

    scores_df = get_scores()
    features_df = get_features()
    reasons_map = get_reasons()
    score_lookup = scores_df.set_index(scores_df["account_id"].astype(str))
    feat_lookup = features_df.set_index(features_df["account_id"].astype(str))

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

        # Quiet inline legend (full perimeter border container, nested radius)
        st.markdown(
            f'<div class="mt-inner-tile" style="display:flex;flex-wrap:wrap;gap:16px;margin-top:8px;font-size:12px;line-height:16px;'
            f'color:{COLORS["text_secondary"]};">'
            f'<span><span style="display:inline-block;width:8px;height:8px;border-radius:9999px;background:{COLORS["victim_stroke"]};margin-right:8px;"></span>Victim</span>'
            f'<span><span style="display:inline-block;width:8px;height:8px;border-radius:9999px;background:{COLORS["risk_high"]};margin-right:8px;"></span>High risk (70 to 100)</span>'
            f'<span><span style="display:inline-block;width:8px;height:8px;border-radius:9999px;background:{COLORS["risk_medium"]};margin-right:8px;"></span>Medium risk (40 to 69)</span>'
            f'<span><span style="display:inline-block;width:8px;height:8px;border-radius:9999px;background:{COLORS["outline"]};margin-right:8px;"></span>Low (&lt;40)</span>'
            f'<span><span style="display:inline-block;width:8px;height:8px;border-radius:2px;background:{COLORS["device_stroke"]};margin-right:8px;"></span>Shared device</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        # Hop timeline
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
                gap_val = float(edge["gap_minutes"])
                gap_str = "+0m" if gap_val <= 0 else f"+{format_minutes(gap_val)}"
                cards_html += (
                    f'<div style="min-width:144px;flex:1;padding:12px;border-radius:12px;'
                    f'background:{COLORS["surface"]};border:1px solid {COLORS["hairline"]};">'
                    f'<div class="mt-mono" style="font-size:12px;line-height:16px;color:{COLORS["text_muted"]};">{ts_short} · {date_short}</div>'
                    f'<div style="font-size:14px;line-height:20px;font-weight:500;color:{COLORS["text_primary"]};margin:4px 0;">{html.escape(amt_str)} '
                    f'<span class="mt-mono" style="font-size:12px;line-height:16px;color:{COLORS["text_muted"]};">{gap_str}</span></div>'
                    f'<div class="mt-mono" style="font-size:12px;line-height:16px;color:{COLORS["text_secondary"]};">{html.escape(str(edge["from"]))} → {html.escape(str(edge["to"]))}</div>'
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
            key=f"{state_prefix}_inspect_acc_{selected_txn_id}",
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
                f'<div style="font-size:14px;line-height:20px;font-weight:500;color:{COLORS["text_primary"]};margin-bottom:4px;">Why this was flagged</div>'
                f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">'
                f'<span class="mt-mono" style="font-size:14px;line-height:20px;font-weight:500;">{html.escape(sel_acc)}</span>'
                f'<span style="font-size:12px;line-height:16px;color:{COLORS["text_muted"]};">{html.escape(status_txt)}</span>'
                f'</div>'
                f'<div class="mt-rule" style="margin-bottom:12px;"></div>'
                f'<div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:4px;">'
                f'<span style="font-size:12px;line-height:16px;color:{COLORS["text_muted"]};">Risk score</span>'
                f'{risk_badge_html(band)}'
                f'</div>'
                f'<div class="mt-mono" style="font-size:30px;line-height:36px;font-weight:600;color:{COLORS["text_primary"]};font-variant-numeric:tabular-nums;">'
                f'{fscore}<span style="font-size:16px;line-height:24px;color:{COLORS["text_muted"]};font-weight:400;"> / 100</span>'
                f'</div>'
                f'</div>'
            )
            st.markdown(card_html, unsafe_allow_html=True)

            render_reason_list(reason_list[:4], band=band)
            st.markdown("<div style='height:16px;'></div>", unsafe_allow_html=True)

            if st.button(
                "Mark for investigation",
                type="primary",
                width="stretch",
                key=f"{state_prefix}_inv_{selected_txn_id}_{sel_acc}",
            ):
                st.session_state["dispositions"][sel_acc] = "investigation"
                st.rerun()

            if st.button(
                "Mark as cleared",
                type="secondary",
                width="stretch",
                key=f"{state_prefix}_clr_{selected_txn_id}_{sel_acc}",
            ):
                st.session_state["dispositions"][sel_acc] = "cleared"
                st.rerun()

            if disp:
                st.caption(f"Demo status: {status_txt}")

            if show_open_review_button and st.button(
                "Open account review",
                width="stretch",
                key=f"{state_prefix}_open_rev_{selected_txn_id}_{sel_acc}",
            ):
                st.session_state["review_prefill_account"] = sel_acc
                st.switch_page("pages/3_Account_Review.py")
