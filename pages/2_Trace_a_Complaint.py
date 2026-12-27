"""Trace a Complaint page — hero reactive money-trail screen."""

from __future__ import annotations

import html
import time

import streamlit as st
import streamlit.components.v1 as components

from muletrace.trace import find_transaction, trace_money_trail
from muletrace.ui.components import (
    render_footer,
    render_page_header,
    render_reason_list,
    render_section_head,
    render_top_bar,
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

top_search = render_top_bar(search_key="trace_search")

transactions_df = get_transactions()
scores_df = get_scores()
devices_df = get_devices()
reasons_map = get_reasons()
features_df = get_features()
feat_lookup = features_df.set_index(features_df["account_id"].astype(str))
score_lookup = scores_df.set_index(scores_df["account_id"].astype(str))


@st.cache_data(show_spinner=False)
def _default_seed_txn_id() -> str:
    top_accs = scores_df.sort_values("final_score", ascending=False).head(10)["account_id"].tolist()
    cands = transactions_df[
        transactions_df["to_account"].isin(top_accs) & (transactions_df["amount_inr"] >= 10000)
    ].sort_values("timestamp")
    if not cands.empty:
        return str(cands.iloc[0]["txn_id"])
    return str(transactions_df.iloc[0]["txn_id"])


default_txn_id = _default_seed_txn_id()
default_row = find_transaction(transactions_df, txn_id=default_txn_id)

if "trace_result" not in st.session_state:
    if default_row is not None:
        st.session_state["trace_result"] = trace_money_trail(
            default_row, transactions_df, scores_df, devices=devices_df
        )
        st.session_state["trace_selected_acc"] = str(default_row["to_account"])
    else:
        st.session_state["trace_result"] = None
        st.session_state["trace_selected_acc"] = None

active_trace = st.session_state.get("trace_result")
ref_label = str(active_trace["seed_txn"]["txn_id"]) if active_trace else "None"

h_left, h_right = st.columns([6.5, 2], vertical_alignment="bottom")
with h_left:
    render_page_header(
        "Trace a complaint",
        "Follow reported funds across onward hops and shared device links",
    )
with h_right:
    st.markdown(
        f'<div style="text-align:right;margin-bottom:22px;font-size:12px;color:{COLORS["text_muted"]};">'
        f'Reference <span class="mt-mono" style="color:{COLORS["text_primary"]};font-weight:500;">{html.escape(ref_label)}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

col_left, col_center, col_right = st.columns([2.8, 6.4, 2.8], gap="medium")

# LEFT PANEL
with col_left:
    st.markdown(
        f'<div style="font-size:14px;font-weight:500;color:{COLORS["text_primary"]};margin-bottom:8px;">Complaint input</div>',
        unsafe_allow_html=True,
    )
    with st.form("complaint_trace_form"):
        txn_id_input = st.text_input(
            "Transaction ID",
            value=default_txn_id,
            help="Leave blank to search by victim account, amount, and date",
        )
        victim_input = st.text_input(
            "Victim account ID",
            value=str(default_row["from_account"]) if default_row is not None else "",
        )
        amount_input = st.number_input(
            "Amount lost (₹)",
            min_value=0.0,
            value=float(default_row["amount_inr"]) if default_row is not None else 0.0,
            step=500.0,
        )
        date_input = st.text_input(
            "Date and time",
            value=str(default_row["timestamp"]) if default_row is not None else "",
        )
        submitted = st.form_submit_button("Trace the money", type="primary", width="stretch")

    if submitted:
        t0 = time.perf_counter()
        seed = find_transaction(
            transactions_df,
            txn_id=txn_id_input.strip() or None,
            victim_account=victim_input.strip() or None,
            amount_inr=amount_input if amount_input > 0 else None,
            timestamp=date_input.strip() or None,
        )
        if seed is None:
            st.error("No matching transaction found")
        else:
            result = trace_money_trail(seed, transactions_df, scores_df, devices=devices_df)
            result["trace_ms"] = round((time.perf_counter() - t0) * 1000.0, 1)
            st.session_state["trace_result"] = result
            st.session_state["trace_selected_acc"] = str(seed["to_account"])
            active_trace = result

    if active_trace:
        nodes = active_trace["nodes"]
        render_section_head("Accounts in trail", str(len(nodes)))
        if active_trace.get("capped"):
            st.caption("Capped at 40 accounts by largest transfer amount")

        trail_nodes = sorted(
            [n for n in nodes if n["role"] != "victim"],
            key=lambda n: (int(n["hop"]), -int(n["final_score"])),
        )
        acc_options = [str(n["id"]) for n in trail_nodes]
        current_sel = st.session_state.get("trace_selected_acc")
        if top_search and top_search.upper() in [a.upper() for a in acc_options]:
            current_sel = next(a for a in acc_options if a.upper() == top_search.upper())
            st.session_state["trace_selected_acc"] = current_sel
        if current_sel not in acc_options and acc_options:
            current_sel = acc_options[0]
            st.session_state["trace_selected_acc"] = current_sel

        for node in trail_nodes[:12]:
            aid = str(node["id"])
            score = int(node["final_score"])
            band = str(node["band"]).capitalize()
            hop = int(node["hop"])
            btn_label = f"{aid} · Hop {hop} · {band} {score}"
            if st.button(
                btn_label,
                key=f"trail_btn_{aid}",
                type="secondary",
                width="stretch",
            ):
                st.session_state["trace_selected_acc"] = aid
                st.rerun()

        if len(trail_nodes) > 12:
            pick = st.selectbox(
                "Other traced accounts",
                options=acc_options,
                index=acc_options.index(current_sel) if current_sel in acc_options else 0,
            )
            if pick != current_sel:
                st.session_state["trace_selected_acc"] = pick
                st.rerun()

# CENTER PANEL — primary visual moment
with col_center:
    if not active_trace:
        st.info("Enter a transaction ID and select Trace the money")
    else:
        n_nodes = len(active_trace["nodes"])
        n_edges = len(active_trace["edges"])
        n_dev = len(active_trace["shared_devices"])
        meta_txt = f"{n_nodes} accounts · {n_edges} transfers · {n_dev} shared devices"
        if active_trace.get("trace_ms") is not None:
            meta_txt += f" · {active_trace['trace_ms']:.0f} ms"

        st.markdown(
            f'<div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:8px;">'
            f'<span style="font-size:14px;font-weight:500;color:{COLORS["text_primary"]};">Money trail network</span>'
            f'<span style="font-size:12px;color:{COLORS["text_muted"]};">{html.escape(meta_txt)}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        with st.spinner("Rendering network graph"):
            graph_html = build_trace_graph_html(active_trace, height_px=440)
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

        timeline = active_trace["timeline"]
        elapsed_str = format_minutes(float(active_trace["total_elapsed_minutes"]))
        max_hop = int(active_trace["max_hop_reached"])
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

# RIGHT PANEL
with col_right:
    sel_acc = st.session_state.get("trace_selected_acc")
    if not sel_acc or sel_acc not in score_lookup.index:
        st.info("Select an account from the trail")
    else:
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
            f"""
            <div class="mt-card">
                <div style="font-size:14px;font-weight:500;color:{COLORS['text_primary']};margin-bottom:4px;">Why this was flagged</div>
                <div style="display:flex;justify-content:space-between;align-items:center;padding-bottom:12px;margin-bottom:12px;border-bottom:1px solid {COLORS['hairline']};">
                    <span class="mt-mono" style="font-size:13px;font-weight:500;">{html.escape(sel_acc)}</span>
                    <span style="font-size:12px;color:{COLORS['text_muted']};">{html.escape(status_txt)}</span>
                </div>
                <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:4px;">
                    <span style="font-size:12px;color:{COLORS['text_muted']};">Risk score</span>
                    {risk_badge_html(band)}
                </div>
                <div style="font-size:32px;font-weight:500;letter-spacing:-0.02em;color:{COLORS['text_primary']};font-variant-numeric:tabular-nums;margin-bottom:12px;">
                    {fscore}<span style="font-size:16px;color:{COLORS['text_muted']};font-weight:400;"> / 100</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        render_reason_list(reason_list[:4], band=band)
        st.markdown("<div style='height:16px;'></div>", unsafe_allow_html=True)

        if st.button("Mark for investigation", type="primary", width="stretch", key="btn_inv"):
            st.session_state["dispositions"][sel_acc] = "investigation"
            st.rerun()

        if st.button("Mark as cleared", type="secondary", width="stretch", key="btn_clr"):
            st.session_state["dispositions"][sel_acc] = "cleared"
            st.rerun()

        if disp:
            st.caption(f"Demo status: {status_txt}")

        if st.button("Open account review", width="stretch", key="btn_open_rev"):
            st.session_state["selected_review_account"] = sel_acc
            st.switch_page("pages/3_Account_Review.py")

render_footer()
