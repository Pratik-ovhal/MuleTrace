"""Trace a Complaint page — hero reactive money-trail screen (PLAN.md Step 2.3)."""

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

# Top bar search
top_search = render_top_bar(search_key="trace_search")

# Load cached real data (no labels)
transactions_df = get_transactions()
scores_df = get_scores()
devices_df = get_devices()
reasons_map = get_reasons()
features_df = get_features()
feat_lookup = features_df.set_index(features_df["account_id"].astype(str))
score_lookup = scores_df.set_index(scores_df["account_id"].astype(str))

# Dynamically pick a real default complaint transaction (never hardcoded metrics)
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

# Initialize session state for active trace & selected node
if "trace_result" not in st.session_state:
    if default_row is not None:
        st.session_state["trace_result"] = trace_money_trail(
            default_row, transactions_df, scores_df, devices=devices_df
        )
        st.session_state["trace_selected_acc"] = str(default_row["to_account"])
    else:
        st.session_state["trace_result"] = None
        st.session_state["trace_selected_acc"] = None

# Header row with dynamic complaint reference derived from active txn_id
active_trace = st.session_state.get("trace_result")
ref_label = (
    f"Ref: {active_trace['seed_txn']['txn_id']}" if active_trace else "No active trace"
)

h_left, h_right = st.columns([6, 2])
with h_left:
    render_page_header(
        "Trace a Complaint",
        "Follow reported funds across connected accounts and shared device links for human review.",
    )
with h_right:
    st.markdown(
        f'<div style="text-align:right;margin-top:12px;">'
        f'<span class="mt-card" style="display:inline-block;padding:6px 12px;margin:0;font-size:12px;">'
        f'<strong>{html.escape(ref_label)}</strong></span></div>',
        unsafe_allow_html=True,
    )

# 3-Column Investigation Workspace (3 / 6 / 3 ratio matching Stitch design)
col_left, col_center, col_right = st.columns([2.9, 6.2, 2.9], gap="medium")

# ---------------- LEFT PANEL: Victim Complaint Form + Accounts in Trail ----------------
with col_left:
    st.markdown(
        f'<div style="font-size:17px;font-weight:600;color:{COLORS["navy"]};margin-bottom:6px;">'
        f'Victim complaint</div>',
        unsafe_allow_html=True,
    )
    with st.form("complaint_trace_form"):
        txn_id_input = st.text_input(
            "Transaction ID",
            value=default_txn_id,
            help="Leave blank to search by victim account, amount, and date below.",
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
            "Date and time (optional)",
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
            st.error("No matching transaction found. Check the Transaction ID or Victim account ID.")
        else:
            result = trace_money_trail(seed, transactions_df, scores_df, devices=devices_df)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            result["trace_ms"] = round(elapsed_ms, 1)
            st.session_state["trace_result"] = result
            st.session_state["trace_selected_acc"] = str(seed["to_account"])
            active_trace = result

    # Accounts in the trail list
    if active_trace:
        nodes = active_trace["nodes"]
        st.markdown(
            f"""
            <div style="display:flex;justify-content:space-between;align-items:center;margin:14px 0 6px 0;">
                <span style="font-size:16px;font-weight:600;color:{COLORS['navy']};">Accounts in the trail</span>
                <span class="mt-badge mt-badge-neutral">{len(nodes)}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if active_trace.get("capped"):
            st.caption("Showing top 40 accounts by largest transfer amounts.")

        # Selectable list sorted by hop then risk score descending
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
            band = str(node["band"])
            hop = int(node["hop"])
            end_tag = " · End" if node.get("end_of_trail") else ""
            is_sel = aid == current_sel
            btn_label = f"{aid}  |  Hop {hop}{end_tag}  ·  {band} {score}"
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
                "Inspect other traced accounts",
                options=acc_options,
                index=acc_options.index(current_sel) if current_sel in acc_options else 0,
            )
            if pick != current_sel:
                st.session_state["trace_selected_acc"] = pick
                st.rerun()

# ---------------- CENTER PANEL: PyVis Graph + Legend + Timeline ----------------
with col_center:
    if not active_trace:
        st.info("Enter a transaction ID or victim complaint details and click **Trace the money**.")
    else:
        n_nodes = len(active_trace["nodes"])
        n_edges = len(active_trace["edges"])
        n_dev = len(active_trace["shared_devices"])
        trace_ms = active_trace.get("trace_ms")
        meta_txt = f"{n_nodes} accounts · {n_edges} transfers · {n_dev} shared device(s)"
        if trace_ms is not None:
            meta_txt += f" · traced in {trace_ms:.0f} ms"

        st.markdown(
            f"""
            <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:4px;">
                <span style="font-size:17px;font-weight:600;color:{COLORS['navy']};">Money Trail Network</span>
                <span style="font-size:12px;color:{COLORS['on_surface_variant']};">{html.escape(meta_txt)}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.spinner("Rendering offline money-trail graph..."):
            graph_html = build_trace_graph_html(active_trace, height_px=430)
            components.html(graph_html, height=450, scrolling=False)

        # Legend strip matching Stitch design
        st.markdown(
            f"""
            <div class="mt-card" style="padding:10px 14px;display:flex;flex-wrap:wrap;gap:14px;align-items:center;font-size:12px;font-weight:600;">
                <span><span style="display:inline-block;width:11px;height:11px;border-radius:9999px;background:{COLORS['victim_fill']};border:2px solid {COLORS['victim_stroke']};vertical-align:middle;margin-right:5px;"></span>Victim</span>
                <span><span style="display:inline-block;width:11px;height:11px;border-radius:9999px;background:{COLORS['risk_high_container']};border:2px solid {COLORS['risk_high']};vertical-align:middle;margin-right:5px;"></span>High risk (70–100)</span>
                <span><span style="display:inline-block;width:11px;height:11px;border-radius:9999px;background:{COLORS['risk_medium_container']};border:2px solid {COLORS['risk_medium']};vertical-align:middle;margin-right:5px;"></span>Medium risk (40–69)</span>
                <span><span style="display:inline-block;width:11px;height:11px;border-radius:9999px;background:{COLORS['surface_variant']};border:2px solid {COLORS['outline']};vertical-align:middle;margin-right:5px;"></span>Normal / Low (&lt;40)</span>
                <span><span style="display:inline-block;width:11px;height:11px;border-radius:2px;background:{COLORS['device_fill']};border:2px solid {COLORS['device_stroke']};vertical-align:middle;margin-right:5px;"></span>Shared device (dashed link)</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Bottom horizontal Transfer Timeline
        timeline = active_trace["timeline"]
        elapsed_str = format_minutes(float(active_trace["total_elapsed_minutes"]))
        max_hop = int(active_trace["max_hop_reached"])
        st.markdown(
            f"""
            <div style="display:flex;justify-content:space-between;align-items:baseline;margin:10px 0 6px 0;">
                <span style="font-size:17px;font-weight:600;color:{COLORS['navy']};">Transfer Timeline</span>
                <span style="font-size:12px;font-weight:600;color:{COLORS['on_surface_variant']};">
                    Total elapsed: {html.escape(elapsed_str)} across {max_hop} hops
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        cards_html = ""
        for edge in timeline[:8]:
            ts_short = str(edge["timestamp"])[11:16]
            date_short = str(edge["timestamp"])[5:10]
            amt_str = format_inr(float(edge["amount_inr"]))
            gap_str = f"+{int(round(float(edge['gap_minutes'])))}m"
            cards_html += (
                f'<div style="min-width:138px;flex:1;padding:10px;border-radius:8px;'
                f'background:{COLORS["surface_variant"]};border:1px solid {COLORS["outline_variant"]};">'
                f'<div class="mt-mono" style="font-size:12px;font-weight:600;color:{COLORS["navy"]};">{ts_short} ({date_short})</div>'
                f'<div style="font-size:12.5px;font-weight:700;color:{COLORS["navy"]};margin:2px 0;">{html.escape(amt_str)} <span style="font-weight:500;color:{COLORS["on_surface_variant"]};">({gap_str})</span></div>'
                f'<div class="mt-mono" style="font-size:11px;color:{COLORS["on_surface_variant"]};">{html.escape(str(edge["from"]))} → {html.escape(str(edge["to"]))}</div>'
                f'</div>'
            )
        st.markdown(
            f'<div style="display:flex;gap:8px;overflow-x:auto;padding-bottom:6px;">{cards_html}</div>',
            unsafe_allow_html=True,
        )
        if len(timeline) > 8:
            with st.expander(f"View all {len(timeline)} transfers in trail"):
                st.dataframe(timeline, width="stretch", hide_index=True)

# ---------------- RIGHT PANEL: Why This Was Flagged ----------------
with col_right:
    sel_acc = st.session_state.get("trace_selected_acc")
    if not sel_acc or sel_acc not in score_lookup.index:
        st.info("Select an account from the trail list to inspect why it was flagged.")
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
        # Add account age line if not already represented (up to 4 reasons)
        if sel_acc in feat_lookup.index and len(reason_list) < 4:
            age_d = float(feat_lookup.loc[sel_acc, "account_age_days"])
            age_txt = f"Account opened {int(round(age_d))} days before first activity"
            if not any("created" in r.lower() or "opened" in r.lower() for r in reason_list):
                reason_list.append(age_txt)

        st.markdown(
            f"""
            <div class="mt-card">
                <div style="font-size:17px;font-weight:700;color:{COLORS['navy']};margin-bottom:4px;">Why this was flagged</div>
                <div style="display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid {COLORS['outline_variant']};padding-bottom:8px;margin-bottom:12px;">
                    <span class="mt-mono" style="font-weight:600;font-size:13px;">{html.escape(sel_acc)}</span>
                    <span style="font-size:12px;font-weight:600;color:{COLORS['on_surface_variant']};">{html.escape(status_txt)}</span>
                </div>
                <div style="display:flex;justify-content:space-between;align-items:center;background:{COLORS['surface_variant']};border:1px solid {COLORS['outline_variant']};border-radius:8px;padding:10px 12px;margin-bottom:12px;">
                    <div>
                        <div style="font-size:11.5px;color:{COLORS['on_surface_variant']};font-weight:600;">Risk score</div>
                        <div style="font-size:24px;font-weight:700;color:{COLORS['navy']};line-height:1.15;">{fscore}/100</div>
                    </div>
                    {risk_badge_html(band)}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        render_reason_list(reason_list[:4], band=band)
        st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

        if st.button("Mark for investigation", type="primary", width="stretch", key="btn_inv"):
            st.session_state["dispositions"][sel_acc] = "investigation"
            st.rerun()

        if st.button("Mark as cleared", type="secondary", width="stretch", key="btn_clr"):
            st.session_state["dispositions"][sel_acc] = "cleared"
            st.rerun()

        if disp:
            st.caption(f"Demo session status: **{status_txt}** (resets on reload).")

        if st.button("Open full Account Review", width="stretch", key="btn_open_rev"):
            st.session_state["selected_review_account"] = sel_acc
            st.switch_page("pages/3_Account_Review.py")

render_footer()
