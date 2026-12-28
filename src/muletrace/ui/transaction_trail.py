"""Shared transactions table and money trail components for Trace and Account review.

Used by both `pages/2_Trace_a_Complaint.py` and `pages/3_Account_Review.py`
to avoid duplicate logic while keeping page-specific `st.session_state` keys isolated.
"""

from __future__ import annotations

import html
import time

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from muletrace.exports import (
    build_case_summary,
    build_trace_csv,
    build_trace_graphml,
    filter_trace_by_step,
)
from muletrace.trace import find_transaction, list_account_transactions, trace_money_trail
from muletrace.ui.components import (
    hint_banner,
    render_reason_list,
    render_section_head,
    risk_badge_html,
    score_bar_html,
)
from muletrace.ui.data_cache import (
    get_devices,
    get_features,
    get_reasons,
    get_scores,
    get_transactions,
)
from muletrace.ui.formatting import display_label, format_inr, format_minutes, format_timestamp
from muletrace.ui.graph_view import build_trace_graph_html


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
    """Cached forward money trail trace keyed by txn_id."""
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
    """Render single row selectable transactions table; return selected txn_id or None."""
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
            "Date and time": txns_df["timestamp"].map(format_timestamp),
            "Direction": txns_df["direction"].astype(str).map(
                lambda d: f"↑ {d}" if d == "Sent" else f"↓ {d}"
            ),
            "Counterparty": txns_df["counterparty"].astype(str),
            "Amount": txns_df["amount_inr"].map(lambda v: format_inr(float(v))),
            "Channel": txns_df["channel"].astype(str),
            "Counterparty risk": txns_df["counterparty_band"].map(
                lambda b: f"{'▲' if b == 'HIGH' else ('—' if b == 'MEDIUM' else '✓')} {display_label(b)}"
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
        column_config={
            "Transaction ID": st.column_config.TextColumn("Transaction ID", width="medium"),
            "Date and time": st.column_config.TextColumn("Date and time", width="medium"),
            "Direction": st.column_config.TextColumn("Direction", width="small"),
            "Counterparty": st.column_config.TextColumn("Counterparty", width="small"),
            "Amount": st.column_config.TextColumn("Amount", width="small"),
            "Channel": st.column_config.TextColumn("Channel", width="small"),
            "Counterparty risk": st.column_config.TextColumn("Counterparty risk", width="small"),
        },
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
            hint_banner(
                "success",
                f"Showing money trail for {selected_txn_id}",
                "Check another row to switch the trail, or uncheck to clear the selection.",
            ),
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
    """Render Stage 3 money trail: dark graph, legend, inspection panel, and hop timeline."""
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
    st.markdown(
        f'<div class="body-5" style="color:var(--mt-ink-secondary);margin:16px 0 8px 0;">'
        f'Trail starts from the receiving account <span class="mt-mono" style="color:var(--mt-ink-primary);">{html.escape(receiving_acc)}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

    onward_edges = [e for e in trace_result["edges"] if str(e["txn_id"]) != str(selected_txn_id)]
    no_onward = len(onward_edges) == 0

    full_timeline = list(trace_result.get("timeline", []))
    active_trace = trace_result

    graph_col, panel_col = st.columns([8, 4], gap="medium")

    with graph_col:
        if not no_onward and len(full_timeline) > 1:
            replay_step = st.slider(
                "Fund flow replay (transfers in order)",
                min_value=1,
                max_value=len(full_timeline),
                value=len(full_timeline),
                key=f"{state_prefix}_replay_{selected_txn_id}",
            )
            active_trace = filter_trace_by_step(trace_result, replay_step)
            latest_edge = active_trace["timeline"][-1]
            st.markdown(
                f'<div class="caption-5" style="color:var(--mt-ink-secondary);margin-bottom:8px;">'
                f'Showing transfer {replay_step} of {len(full_timeline)} · '
                f'{html.escape(format_timestamp(latest_edge["timestamp"]))}'
                f'</div>',
                unsafe_allow_html=True,
            )

        n_nodes = len(active_trace["nodes"])
        n_edges = len(active_trace["edges"])
        n_dev = len(active_trace["shared_devices"])
        meta_txt = f"{n_nodes} connected nodes · {n_edges} transfers · {n_dev} shared devices · {elapsed_ms:.0f} ms"
        if active_trace.get("capped"):
            meta_txt += " · capped at 40"

        st.markdown(
            f'<div class="mt-card" style="padding:16px;">'
            f'<div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:12px;">'
            f'<span class="title-3" style="color:var(--mt-ink-primary);">Money trail</span>'
            f'<span class="caption-5" style="color:var(--mt-ink-subtle);">{html.escape(meta_txt)}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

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
            graph_html = build_trace_graph_html(single_node_trace, height_px=340)
            components.html(graph_html, height=348, scrolling=False)
        else:
            graph_html = build_trace_graph_html(active_trace, height_px=420)
            components.html(graph_html, height=428, scrolling=False)

        # Inline legend strip inside full-perimeter inner tile
        st.markdown(
            '<div class="mt-inner-tile" style="display:flex;flex-wrap:wrap;gap:16px;margin-top:12px;">'
            '<span class="caption-5" style="color:var(--mt-ink-secondary);"><span style="display:inline-block;width:8px;height:8px;border-radius:9999px;background-color:var(--mt-primary);margin-right:8px;"></span>Victim</span>'
            '<span class="caption-5" style="color:var(--mt-ink-secondary);"><span style="display:inline-block;width:8px;height:8px;border-radius:9999px;background-color:var(--mt-risk-high);margin-right:8px;"></span>High risk</span>'
            '<span class="caption-5" style="color:var(--mt-ink-secondary);"><span style="display:inline-block;width:8px;height:8px;border-radius:9999px;background-color:var(--mt-risk-medium);margin-right:8px;"></span>Medium risk</span>'
            '<span class="caption-5" style="color:var(--mt-ink-secondary);"><span style="display:inline-block;width:8px;height:8px;border-radius:9999px;background-color:var(--mt-risk-low);margin-right:8px;"></span>Low risk</span>'
            '<span class="caption-5" style="color:var(--mt-ink-secondary);"><span style="display:inline-block;width:8px;height:8px;border-radius:2px;background-color:var(--mt-ink-subtle);margin-right:8px;"></span>Shared device</span>'
            '</div></div>',
            unsafe_allow_html=True,
        )

    with panel_col:
        trail_nodes_sorted = sorted(
            trace_result["nodes"],
            key=lambda n: (-int(n["final_score"]), int(n["hop"]), str(n["id"])),
        )
        inspect_options = [str(n["id"]) for n in trail_nodes_sorted]
        inspect_labels = {
            str(n["id"]): f"{n['id']} ({display_label(n['band'])} risk)"
            for n in trail_nodes_sorted
        }

        st.markdown(
            '<div class="title-3" style="color:var(--mt-ink-primary);margin-bottom:8px;">Inspect an account in this trail</div>',
            unsafe_allow_html=True,
        )
        sel_acc = st.selectbox(
            "Inspect an account in this trail",
            options=inspect_options,
            index=0,
            format_func=lambda aid: inspect_labels.get(aid, aid),
            label_visibility="collapsed",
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

            st.markdown(
                f'<div class="mt-card">'
                f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">'
                f'<span class="caption-5" style="color:var(--mt-ink-secondary);">Risk score</span>'
                f'{risk_badge_html(band)}'
                f'</div>'
                f'<div style="margin-bottom:16px;">{score_bar_html(fscore, band)}</div>'
                f'<div class="caption-5" style="color:var(--mt-ink-subtle);margin-bottom:8px;">{html.escape(status_txt)}</div>'
                f'<div class="caption-3" style="color:var(--mt-ink-secondary);margin-bottom:8px;">Reasons for this score</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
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

            if show_open_review_button and st.button(
                "Open account review",
                type="secondary",
                width="stretch",
                key=f"{state_prefix}_open_rev_{selected_txn_id}_{sel_acc}",
            ):
                st.session_state["review_prefill_account"] = sel_acc
                st.switch_page("pages/3_Account_Review.py")

    # Timeline of hops full-width below graph + panel
    if not no_onward:
        timeline = active_trace["timeline"]
        elapsed_str = format_minutes(float(active_trace["total_elapsed_minutes"]))
        max_hop = int(active_trace["max_hop_reached"])
        render_section_head("Timeline of hops", f"{elapsed_str} across {max_hop} hops")

        cards_html = ""
        for idx, edge in enumerate(timeline[:6]):
            ts_str = format_timestamp(edge["timestamp"])
            amt_str = format_inr(float(edge["amount_inr"]))
            gap_val = float(edge["gap_minutes"])
            gap_lbl = "0 min later" if gap_val <= 0 else f"{format_minutes(gap_val)} later"
            id_color = "var(--mt-accent-text)" if idx == 0 else "var(--mt-ink-primary)"
            action_txt = f"Sent {amt_str}" if idx == 0 else f"Forwarded {amt_str}"
            cards_html += (
                f'<div class="mt-inner-tile" style="min-width:176px;flex:1;">'
                f'<div class="caption-5" style="color:var(--mt-ink-subtle);">{html.escape(ts_str)}</div>'
                f'<div class="mt-mono body-4" style="color:{id_color};margin:4px 0;">{html.escape(str(edge["from"]))} → {html.escape(str(edge["to"]))}</div>'
                f'<div class="caption-5" style="color:var(--mt-ink-secondary);">{html.escape(action_txt)} · {html.escape(gap_lbl)}</div>'
                f'</div>'
            )
        st.markdown(
            f'<div style="display:flex;flex-wrap:wrap;gap:12px;">{cards_html}</div>',
            unsafe_allow_html=True,
        )
        if len(timeline) > 6:
            with st.expander(f"All {len(timeline)} transfers"):
                show_tl = pd.DataFrame(
                    {
                        "Transaction ID": [str(e["txn_id"]) for e in timeline],
                        "Date and time": [format_timestamp(e["timestamp"]) for e in timeline],
                        "From": [str(e["from"]) for e in timeline],
                        "To": [str(e["to"]) for e in timeline],
                        "Amount": [format_inr(float(e["amount_inr"])) for e in timeline],
                        "Gap": [format_minutes(float(e["gap_minutes"])) for e in timeline],
                    }
                )
                st.dataframe(show_tl, width="stretch", hide_index=True)

    # Investigator case summary & network exports (Phase 5.2 & 5.3)
    render_section_head("Case summary and exports", "Template summary and network files")
    dispositions = st.session_state.get("dispositions", {})
    summary_text = build_case_summary(active_trace, reasons_map, dispositions=dispositions)
    csv_text = build_trace_csv(active_trace)
    graphml_text = build_trace_graphml(active_trace)

    dl1, dl2, dl3 = st.columns(3)
    with dl1:
        st.download_button(
            "Download case summary",
            data=summary_text,
            file_name=f"case_summary_{selected_txn_id}.txt",
            mime="text/plain",
            width="stretch",
            key=f"{state_prefix}_dl_summary_{selected_txn_id}",
        )
    with dl2:
        st.download_button(
            "Download trail CSV",
            data=csv_text,
            file_name=f"trail_{selected_txn_id}.csv",
            mime="text/csv",
            width="stretch",
            key=f"{state_prefix}_dl_csv_{selected_txn_id}",
        )
    with dl3:
        st.download_button(
            "Download GraphML",
            data=graphml_text,
            file_name=f"trail_{selected_txn_id}.graphml",
            mime="application/graphml+xml",
            width="stretch",
            key=f"{state_prefix}_dl_graphml_{selected_txn_id}",
        )

    with st.expander("Preview investigator case summary", expanded=False):
        st.code(summary_text, language=None)
