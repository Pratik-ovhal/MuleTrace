"""Alerts page — proactive alert queue, dark theme (Phase 2B, Step 2.11e)."""

from __future__ import annotations

import html

import plotly.graph_objects as go
import streamlit as st

from muletrace import config
from muletrace.ui.components import (
    render_alerts_skeleton,
    render_footer,
    render_page_header,
    render_section_head,
    render_top_bar,
    risk_badge_html,
    score_bar_html,
    stat_card,
)
from muletrace.ui.data_cache import get_features, get_frozen_config, get_reasons, get_scores
from muletrace.ui.formatting import display_label, format_int, format_timestamp
from muletrace.ui.theme import COLORS

render_top_bar()
render_page_header(
    "Alerts",
    "Accounts scored as potential mule risk, highest first.",
)

# Show flat skeleton while data loads from cache
loading_slot = st.empty()
loading_slot.markdown(render_alerts_skeleton(rows=6), unsafe_allow_html=True)

scores_df = get_scores()
features_df = get_features()
reasons_map = get_reasons()
frozen_cfg = get_frozen_config()
alert_threshold = int(frozen_cfg.get("alert_threshold", 34))

loading_slot.empty()

meta_cols = ["account_id"] + [c for c in ("connected_accounts", "last_activity") if c in features_df.columns]
queue = scores_df.merge(features_df[meta_cols], on="account_id", how="left")
queue["account_id"] = queue["account_id"].astype(str)
queue["top_pattern"] = queue["account_id"].map(
    lambda aid: display_label(reasons_map.get(aid, {}).get("top_pattern", "Normal activity"))
)
queue["top_reason"] = queue["account_id"].map(
    lambda aid: (reasons_map.get(aid, {}).get("reasons") or ["—"])[0]
)
queue["connected_accounts"] = queue.get("connected_accounts", 0).fillna(0).astype(int)
queue["last_activity"] = queue.get("last_activity", "").fillna("").astype(str)

dispositions = st.session_state.get("dispositions", {})
cleared_ids = {aid for aid, status in dispositions.items() if status == "cleared"}

flagged_df = queue[queue["flagged"] == 1].copy()
open_df = flagged_df[~flagged_df["account_id"].isin(cleared_ids)].copy()

# 4 flat KPI cards
total_accounts = len(scores_df)
open_alerts_count = len(open_df)
high_risk_count = int((open_df["band"] == "HIGH").sum())
cleared_today_count = len(cleared_ids)

c1, c2, c3, c4 = st.columns(4)
with c1:
    stat_card("Accounts monitored", format_int(total_accounts))
with c2:
    stat_card("Open alerts", format_int(open_alerts_count))
with c3:
    stat_card("High risk", format_int(high_risk_count))
with c4:
    stat_card("Cleared today", format_int(cleared_today_count), "This session")

st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

# Filter row with Account ID filter + Export queue
risk_options = ["All risk levels", "High (70 to 100)", "Medium (40 to 69)", "Low (<40)"]
pattern_options = ["All patterns"] + sorted(flagged_df["top_pattern"].unique().tolist())

f_col0, f_col1, f_col2, f_col3, f_col4 = st.columns([2.0, 2.4, 2.4, 1.4, 1.6], vertical_alignment="bottom")
with f_col0:
    selected_risk = st.selectbox("Risk level", risk_options, index=0)
with f_col1:
    selected_pattern = st.selectbox("Pattern detected", pattern_options, index=0)
with f_col2:
    search_query = st.text_input(
        "Search account ID",
        placeholder="Search account ID",
        key="alerts_filter_account_id",
    ).strip()
with f_col3:
    max_rows = st.selectbox("Rows", [15, 30, 50, 150], index=0)

include_cleared = st.checkbox("Include cleared accounts", value=False)

filtered = flagged_df.copy() if include_cleared else open_df.copy()
if selected_risk.startswith("High"):
    filtered = filtered[filtered["band"] == "HIGH"]
elif selected_risk.startswith("Medium"):
    filtered = filtered[filtered["band"] == "MEDIUM"]
elif selected_risk.startswith("Low"):
    filtered = filtered[filtered["band"] == "LOW"]

if selected_pattern != "All patterns":
    filtered = filtered[filtered["top_pattern"] == selected_pattern]

if search_query:
    q = search_query.upper()
    filtered = filtered[filtered["account_id"].str.upper().str.contains(q, na=False)]

filtered = filtered.sort_values(["final_score", "rule_score", "account_id"], ascending=[False, False, True])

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
with f_col4:
    st.download_button(
        label="Export queue",
        data=csv_bytes,
        file_name="muletrace_alerts_filtered.csv",
        mime="text/csv",
        width="stretch",
    )

# Alert queue table (flat #1F1F1F rows with 1px filled dividers)
render_section_head(
    "Alert queue",
    f"Showing {min(len(filtered), max_rows):,} of {len(filtered):,} alerts · threshold {alert_threshold}",
)

if filtered.empty:
    st.info("No alerts match the current filters.")
else:
    display_df = filtered.head(max_rows)
    h_cols = st.columns([1.25, 1.35, 1.25, 1.55, 3.0, 0.75, 1.55, 0.95])
    headers = ["Account ID", "Risk score", "Risk level", "Pattern detected", "Top reason", "Connected", "Last activity", ""]
    for hc, title in zip(h_cols, headers):
        hc.markdown(
            f'<div class="caption-5" style="color:var(--mt-ink-subtle);padding:8px 0;">{title}</div>'
            f'<div class="mt-rule-strong"></div>',
            unsafe_allow_html=True,
        )

    for row in display_df.itertuples(index=False):
        r_cols = st.columns([1.25, 1.35, 1.25, 1.55, 3.0, 0.75, 1.55, 0.95], vertical_alignment="center")
        aid = str(row.account_id)
        cleared_note = (
            '<div class="caption-5" style="color:var(--mt-ink-subtle);">Cleared</div>'
            if aid in cleared_ids
            else ""
        )
        r_cols[0].markdown(
            f'<span class="mt-mono body-5" style="color:var(--mt-ink-primary);">{html.escape(aid)}</span>{cleared_note}',
            unsafe_allow_html=True,
        )
        r_cols[1].markdown(score_bar_html(row.final_score, row.band), unsafe_allow_html=True)
        r_cols[2].markdown(risk_badge_html(row.band), unsafe_allow_html=True)
        r_cols[3].markdown(
            f'<span class="mt-chip">{html.escape(str(row.top_pattern))}</span>',
            unsafe_allow_html=True,
        )
        r_cols[4].markdown(
            f'<span class="body-6" style="color:var(--mt-ink-secondary);">{html.escape(str(row.top_reason))}</span>',
            unsafe_allow_html=True,
        )
        r_cols[5].markdown(
            f'<span class="mt-mono body-6" style="color:var(--mt-ink-secondary);">{int(row.connected_accounts)}</span>',
            unsafe_allow_html=True,
        )
        r_cols[6].markdown(
            f'<span class="caption-5" style="color:var(--mt-ink-secondary);">{html.escape(format_timestamp(row.last_activity))}</span>',
            unsafe_allow_html=True,
        )
        if r_cols[7].button("Review", key=f"rev_{aid}", type="secondary", width="stretch"):
            st.session_state["review_prefill_account"] = aid
            st.switch_page("pages/3_Account_Review.py")

        st.markdown('<div class="mt-rule"></div>', unsafe_allow_html=True)

# Alerts by pattern (flat dark teal bars inside #1F1F1F card)
render_section_head("Alerts by pattern", f"{len(open_df):,} open alerts")

if open_df.empty:
    st.info("No open alerts to display.")
else:
    pat_counts = (
        open_df["top_pattern"]
        .value_counts()
        .reset_index()
        .rename(columns={"top_pattern": "Pattern", "count": "Alerts"})
        .sort_values("Alerts", ascending=True)
    )
    max_val = max(int(pat_counts["Alerts"].max()), 1)
    fig = go.Figure(
        go.Bar(
            x=pat_counts["Alerts"],
            y=pat_counts["Pattern"],
            orientation="h",
            marker_color=COLORS["primary"],
            text=pat_counts["Alerts"],
            textposition="outside",
            textfont=dict(family="Geist Mono, ui-monospace, monospace", size=12, color=COLORS["ink_primary"]),
            width=0.45,
        )
    )
    fig.update_layout(
        height=max(200, 40 * len(pat_counts) + 32),
        margin=dict(l=8, r=48, t=8, b=8),
        plot_bgcolor=COLORS["surface_card"],
        paper_bgcolor=COLORS["surface_card"],
        xaxis=dict(
            range=[0, max_val * 1.15],
            showgrid=False,
            showticklabels=False,
            zeroline=False,
        ),
        yaxis=dict(title=None, tickfont=dict(size=14, color=COLORS["ink_secondary"])),
        font=dict(family="Manrope, system-ui, sans-serif", color=COLORS["ink_primary"]),
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

render_footer()
