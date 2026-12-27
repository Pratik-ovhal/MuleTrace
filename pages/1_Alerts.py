"""Alerts page — proactive alert queue (PLAN.md Step 2.2)."""

from __future__ import annotations

import html

import pandas as pd
import plotly.express as px
import streamlit as st

from muletrace import config
from muletrace.ui.components import (
    render_footer,
    render_page_header,
    render_top_bar,
    risk_badge_html,
    score_bar_html,
    stat_card,
)
from muletrace.ui.data_cache import get_features, get_frozen_config, get_reasons, get_scores
from muletrace.ui.formatting import format_int
from muletrace.ui.theme import COLORS

# Top bar search box
search_query = render_top_bar(search_key="alerts_search")

# Load cached real data (no labels)
scores_df = get_scores()
features_df = get_features()
reasons_map = get_reasons()
frozen_cfg = get_frozen_config()
alert_threshold = int(frozen_cfg.get("alert_threshold", 34))

# Merge scores + display metadata + detected pattern/reason
meta_cols = ["account_id"]
for col in ("connected_accounts", "last_activity"):
    if col in features_df.columns:
        meta_cols.append(col)

queue = scores_df.merge(features_df[meta_cols], on="account_id", how="left")
queue["account_id"] = queue["account_id"].astype(str)
queue["top_pattern"] = queue["account_id"].map(
    lambda aid: str(reasons_map.get(aid, {}).get("top_pattern", "Normal activity"))
)
queue["top_reason"] = queue["account_id"].map(
    lambda aid: (reasons_map.get(aid, {}).get("reasons") or ["—"])[0]
)
queue["connected_accounts"] = queue.get("connected_accounts", 0).fillna(0).astype(int)
queue["last_activity"] = queue.get("last_activity", "").fillna("").astype(str)

# Session-state demo dispositions
dispositions = st.session_state.get("dispositions", {})
cleared_ids = {aid for aid, status in dispositions.items() if status == "cleared"}

flagged_df = queue[queue["flagged"] == 1].copy()
open_df = flagged_df[~flagged_df["account_id"].isin(cleared_ids)].copy()

# Filter bar (Risk level, Pattern detected, search)
risk_options = ["All risk levels", "HIGH (70–100)", "MEDIUM (40–69)", "LOW (<40)"]
pattern_options = ["All patterns"] + sorted(flagged_df["top_pattern"].unique().tolist())

# Page heading + action buttons
col_title, col_exp, col_trace = st.columns([6, 1.5, 1.8])
with col_title:
    render_page_header(
        "Alerts — Potential Mule Activity",
        f"Accounts flagged for review (threshold ≥ {alert_threshold}/100 · all accounts, includes training data).",
    )
with col_trace:
    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
    if st.button("Trace a Complaint", type="primary", width="stretch"):
        st.switch_page("pages/2_Trace_a_Complaint.py")

# 4 KPI stat cards (strictly from real data + session state)
total_accounts = len(scores_df)
open_alerts_count = len(open_df)
high_risk_count = int((open_df["band"] == "HIGH").sum())
cleared_today_count = len(cleared_ids)

c1, c2, c3, c4 = st.columns(4)
with c1:
    stat_card(
        "Accounts monitored",
        format_int(total_accounts),
        "All synthetic accounts in dataset",
        accent_color=COLORS["navy"],
    )
with c2:
    stat_card(
        "Open alerts",
        format_int(open_alerts_count),
        f"Flagged (score ≥ {alert_threshold}) for review",
        accent_color=COLORS["gold"],
    )
with c3:
    stat_card(
        "High risk",
        format_int(high_risk_count),
        f"Score {config.HIGH_RISK_MIN}–100 · Priority triage",
        accent_color=COLORS["risk_high"],
    )
with c4:
    stat_card(
        "Cleared today",
        format_int(cleared_today_count),
        "Reviewed & marked cleared (session)",
        accent_color=COLORS["action_green"],
    )

# Filter controls card (no Date range or Detection mode per Step 2.2)
with st.container():
    f_col1, f_col2, f_col3, f_col4 = st.columns([2.2, 2.5, 2.0, 1.5])
    with f_col1:
        selected_risk = st.selectbox("Risk level", risk_options, index=0)
    with f_col2:
        selected_pattern = st.selectbox("Pattern detected (top signal)", pattern_options, index=0)
    with f_col3:
        include_cleared = st.checkbox("Show cleared accounts", value=False)
    with f_col4:
        max_rows = st.selectbox("Rows shown", [15, 30, 50, 150], index=0)

# Apply filters
filtered = flagged_df.copy() if include_cleared else open_df.copy()
if selected_risk.startswith("HIGH"):
    filtered = filtered[filtered["band"] == "HIGH"]
elif selected_risk.startswith("MEDIUM"):
    filtered = filtered[filtered["band"] == "MEDIUM"]
elif selected_risk.startswith("LOW"):
    filtered = filtered[filtered["band"] == "LOW"]

if selected_pattern != "All patterns":
    filtered = filtered[filtered["top_pattern"] == selected_pattern]

if search_query:
    q = search_query.upper()
    filtered = filtered[filtered["account_id"].str.upper().str.contains(q, na=False)]

filtered = filtered.sort_values(["final_score", "rule_score", "account_id"], ascending=[False, False, True])

# Populate header Export Queue button with currently filtered real CSV
export_cols = [
    "account_id",
    "final_score",
    "rule_score",
    "ml_prob",
    "band",
    "top_pattern",
    "top_reason",
    "connected_accounts",
    "last_activity",
]
csv_bytes = filtered[export_cols].to_csv(index=False).encode("utf-8")
with col_exp:
    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
    st.download_button(
        label="Export Queue",
        data=csv_bytes,
        file_name="muletrace_alerts_filtered.csv",
        mime="text/csv",
        width="stretch",
    )

# Alert Queue table header
st.markdown(
    f"""
    <div style="display:flex;justify-content:space-between;align-items:baseline;margin:6px 0 8px 0;">
        <span style="font-size:18px;font-weight:600;color:{COLORS['navy']};">Alert Queue</span>
        <span style="font-size:13px;color:{COLORS['on_surface_variant']};">
            Showing {min(len(filtered), max_rows):,} of {len(filtered):,} matching alerts ({len(flagged_df):,} total flagged) · Sorted by risk score
        </span>
    </div>
    """,
    unsafe_allow_html=True,
)

if filtered.empty:
    st.info("No alerts match your current filters.")
else:
    display_df = filtered.head(max_rows)
    # Column header strip
    h_cols = st.columns([1.25, 1.35, 1.35, 1.45, 3.15, 0.85, 1.4, 0.85])
    headers = ["Account ID", "Risk score", "Risk level", "Pattern detected", "Top reason", "Conn.", "Last activity", "Action"]
    for hc, title in zip(h_cols, headers):
        hc.markdown(
            f'<div style="font-size:12px;font-weight:600;color:{COLORS["on_surface_variant"]};'
            f'border-bottom:1px solid {COLORS["outline_variant"]};padding:6px 0;">{title}</div>',
            unsafe_allow_html=True,
        )

    for row in display_df.itertuples(index=False):
        r_cols = st.columns([1.25, 1.35, 1.35, 1.45, 3.15, 0.85, 1.4, 0.85], vertical_alignment="center")
        aid = str(row.account_id)
        badge_status = " · Cleared" if aid in cleared_ids else ""
        r_cols[0].markdown(
            f'<span class="mt-mono" style="font-weight:600;font-size:13px;">{html.escape(aid)}</span>'
            f'<div style="font-size:11px;color:{COLORS["on_surface_variant"]};">{badge_status.strip(" ·")}</div>',
            unsafe_allow_html=True,
        )
        r_cols[1].markdown(score_bar_html(row.final_score, row.band), unsafe_allow_html=True)
        r_cols[2].markdown(risk_badge_html(row.band, row.final_score), unsafe_allow_html=True)
        r_cols[3].markdown(
            f'<span class="mt-badge mt-badge-neutral">{html.escape(str(row.top_pattern))}</span>',
            unsafe_allow_html=True,
        )
        r_cols[4].markdown(
            f'<span style="font-size:12.5px;color:{COLORS["on_surface_variant"]};">'
            f'{html.escape(str(row.top_reason))}</span>',
            unsafe_allow_html=True,
        )
        r_cols[5].markdown(
            f'<span class="mt-mono" style="font-size:13px;">{int(row.connected_accounts)}</span>',
            unsafe_allow_html=True,
        )
        r_cols[6].markdown(
            f'<span class="mt-mono" style="font-size:11.5px;color:{COLORS["on_surface_variant"]};">'
            f'{html.escape(str(row.last_activity))}</span>',
            unsafe_allow_html=True,
        )
        if r_cols[7].button("Review", key=f"rev_{aid}", width="stretch"):
            st.session_state["selected_review_account"] = aid
            st.switch_page("pages/3_Account_Review.py")

        st.markdown(
            f'<div style="border-bottom:1px solid {COLORS["outline_variant"]};margin:2px 0;"></div>',
            unsafe_allow_html=True,
        )

# Alerts by pattern (horizontal bar chart from detected top signals)
st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)
st.markdown(
    f"""
    <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:4px;">
        <span style="font-size:18px;font-weight:600;color:{COLORS['navy']};">Alerts by pattern</span>
        <span style="font-size:13px;color:{COLORS['on_surface_variant']};">
            {len(open_df):,} open alerts across {open_df['top_pattern'].nunique() if not open_df.empty else 0} detected top signals
        </span>
    </div>
    """,
    unsafe_allow_html=True,
)

if open_df.empty:
    st.info("No open alerts to chart.")
else:
    pat_counts = (
        open_df["top_pattern"]
        .value_counts()
        .reset_index()
        .rename(columns={"top_pattern": "Pattern", "count": "Alerts"})
        .sort_values("Alerts", ascending=True)
    )
    fig = px.bar(
        pat_counts,
        x="Alerts",
        y="Pattern",
        orientation="h",
        text="Alerts",
        color_discrete_sequence=[COLORS["navy"]],
    )
    fig.update_traces(textposition="outside", marker_line_width=0)
    fig.update_layout(
        height=max(220, 42 * len(pat_counts) + 40),
        margin=dict(l=10, r=40, t=10, b=10),
        plot_bgcolor=COLORS["surface"],
        paper_bgcolor=COLORS["surface"],
        xaxis=dict(title=None, showgrid=True, gridcolor=COLORS["surface_variant"], zeroline=False),
        yaxis=dict(title=None),
        font=dict(family="Inter, sans-serif", color=COLORS["navy"], size=13),
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

render_footer()
