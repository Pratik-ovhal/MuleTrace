"""Account Review page — calm side-by-side comparison."""

from __future__ import annotations

import html
from typing import Dict

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from muletrace.ui.components import (
    render_footer,
    render_page_header,
    render_section_head,
    render_top_bar,
    risk_badge_html,
)
from muletrace.ui.data_cache import (
    get_accounts,
    get_features,
    get_reasons,
    get_scores,
    get_transactions,
)
from muletrace.ui.formatting import format_inr, format_minutes
from muletrace.ui.theme import COLORS

top_search = render_top_bar(search_key="review_search")

accounts_df = get_accounts()
features_df = get_features()
scores_df = get_scores()
reasons_map = get_reasons()
transactions_df = get_transactions()

acc_meta = accounts_df.copy()
acc_meta["account_id"] = acc_meta["account_id"].astype(str)
merged = scores_df.merge(features_df, on="account_id", how="left").merge(
    acc_meta[["account_id", "account_type", "created_date", "city"]],
    on="account_id",
    how="left",
)
merged["account_id"] = merged["account_id"].astype(str)
merged_idx = merged.set_index("account_id")
all_account_ids = sorted(merged["account_id"].tolist())

top_flagged_id = str(
    scores_df.sort_values(["final_score", "rule_score"], ascending=[False, False]).iloc[0]["account_id"]
)
shop_candidates = merged[
    (merged["account_type"].astype(str).str.lower() == "shopkeeper")
    & (merged["flagged"] == 0)
].sort_values("in_count", ascending=False)
default_shop_id = (
    str(shop_candidates.iloc[0]["account_id"])
    if not shop_candidates.empty
    else str(scores_df.sort_values("final_score", ascending=True).iloc[0]["account_id"])
)

initial_left = st.session_state.get("selected_review_account") or top_flagged_id
if top_search and top_search.upper() in merged_idx.index.str.upper():
    match_id = next(a for a in all_account_ids if a.upper() == top_search.upper())
    initial_left = match_id
    st.session_state["selected_review_account"] = match_id
if initial_left not in merged_idx.index:
    initial_left = top_flagged_id

render_page_header(
    "Account review",
    "Compare a flagged pass-through account against an unflagged high-volume shopkeeper",
)

p_col1, p_col2 = st.columns(2, gap="medium")
with p_col1:
    left_id = st.selectbox(
        "Primary account",
        options=all_account_ids,
        index=all_account_ids.index(initial_left),
        key="rev_pick_left",
    )
with p_col2:
    right_id = st.selectbox(
        "Comparison account",
        options=all_account_ids,
        index=all_account_ids.index(default_shop_id),
        key="rev_pick_right",
    )

st.session_state["selected_review_account"] = left_id


def _render_account_card(aid: str) -> None:
    row = merged_idx.loc[aid]
    score = int(row["final_score"])
    band = str(row["band"])
    flagged = bool(int(row["flagged"]))
    acc_type = str(row["account_type"]).replace("_", " ").capitalize()
    city = str(row["city"])
    age_days = float(row["account_age_days"]) if pd.notna(row["account_age_days"]) else 0.0
    age_txt = f"{age_days / 365:.1f} yr" if age_days >= 365 else f"{int(round(age_days))} d"

    status_label = "Flagged for review" if flagged else "Not flagged"
    reasons = reasons_map.get(aid, {}).get("reasons", [])
    summary = " · ".join(reasons[:2]) if reasons else "No summary available"

    med_hold = format_minutes(float(row["passthrough_median_min"]))
    max_s2h = int(row["max_senders_2h"])
    shared_dev = int(row["shared_device_accounts"])

    st.markdown(
        f"""
        <div class="mt-card" style="min-height:196px;display:flex;flex-direction:column;justify-content:space-between;">
            <div>
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
                    <span style="font-size:12px;font-weight:500;color:{COLORS['text_secondary']};">{html.escape(status_label)}</span>
                    {risk_badge_html(band, score, prefix_score=True)}
                </div>
                <div style="display:flex;justify-content:space-between;align-items:baseline;padding-bottom:10px;margin-bottom:10px;border-bottom:1px solid {COLORS['hairline']};">
                    <span class="mt-mono" style="font-size:18px;font-weight:500;color:{COLORS['text_primary']};">{html.escape(aid)}</span>
                    <span style="font-size:12px;color:{COLORS['text_muted']};">{age_txt} · {html.escape(acc_type)} · {html.escape(city)}</span>
                </div>
                <p style="font-size:13px;line-height:20px;color:{COLORS['text_secondary']};margin:0 0 12px 0;">
                    {html.escape(summary)}
                </p>
            </div>
            <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px;border-top:1px solid {COLORS['hairline']};padding-top:12px;">
                <div>
                    <div style="font-size:12px;color:{COLORS['text_muted']};">Median hold</div>
                    <div class="mt-mono" style="font-size:14px;font-weight:500;color:{COLORS['text_primary']};">{html.escape(med_hold)}</div>
                </div>
                <div>
                    <div style="font-size:12px;color:{COLORS['text_muted']};">Max senders (2h)</div>
                    <div class="mt-mono" style="font-size:14px;font-weight:500;color:{COLORS['text_primary']};">{max_s2h}</div>
                </div>
                <div>
                    <div style="font-size:12px;color:{COLORS['text_muted']};">Shared devices</div>
                    <div class="mt-mono" style="font-size:14px;font-weight:500;color:{COLORS['text_primary']};">{shared_dev}</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


c_left, c_right = st.columns(2, gap="medium")
with c_left:
    _render_account_card(left_id)
with c_right:
    _render_account_card(right_id)


def _signal_strengths(aid: str) -> Dict[str, float]:
    r = merged_idx.loc[aid]
    return {
        "Fast forwarding": round(float(np.clip(float(r["fast_forward_share"]) * 100.0, 0, 100)), 1),
        "2h sender burst": round(float(np.clip((float(r["max_senders_2h"]) / 10.0) * 100.0, 0, 100)), 1),
        "New-account burst": 100.0 if int(r["new_burst"]) > 0 else round(float(np.clip((1.0 - float(r["account_age_days"]) / 30.0) * 50.0, 0, 50)), 1),
        "Shared devices": round(float(np.clip((float(r["shared_device_accounts"]) / 3.0) * 100.0, 0, 100)), 1),
        "Round amounts": round(float(np.clip(float(r["round_share"]) * 100.0, 0, 100)), 1),
        "Night activity": round(float(np.clip((float(r["night_share"]) / 0.25) * 100.0, 0, 100)), 1),
    }


render_section_head("Signal strength comparison", "Normalised 0–100 scale")

s_left = _signal_strengths(left_id)
s_right = _signal_strengths(right_id)
signal_names = list(s_left.keys())[::-1]

left_score = int(merged_idx.loc[left_id, "final_score"])
right_score = int(merged_idx.loc[right_id, "final_score"])

fig = go.Figure()
fig.add_trace(
    go.Bar(
        y=signal_names,
        x=[s_right[k] for k in signal_names],
        name=f"{right_id} ({right_score}/100)",
        orientation="h",
        marker_color="#CBD2DC",
        text=[f"{s_right[k]:.0f}" for k in signal_names],
        textposition="outside",
        textfont=dict(family="Source Code Pro, monospace", size=11, color=COLORS["text_muted"]),
    )
)
fig.add_trace(
    go.Bar(
        y=signal_names,
        x=[s_left[k] for k in signal_names],
        name=f"{left_id} ({left_score}/100)",
        orientation="h",
        marker_color=COLORS["risk_high"] if left_score >= 70 else COLORS["navy"],
        text=[f"{s_left[k]:.0f}" for k in signal_names],
        textposition="outside",
        textfont=dict(family="Source Code Pro, monospace", size=11, color=COLORS["text_primary"]),
    )
)
fig.update_layout(
    barmode="group",
    height=320,
    margin=dict(l=8, r=40, t=28, b=8),
    plot_bgcolor=COLORS["surface"],
    paper_bgcolor=COLORS["surface"],
    xaxis=dict(range=[0, 112], showgrid=True, gridcolor="#EDF0F3", zeroline=False, tickfont=dict(family="Source Code Pro, monospace", size=11, color=COLORS["text_muted"])),
    yaxis=dict(title=None, tickfont=dict(size=13, color=COLORS["text_primary"])),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0, font=dict(size=12)),
    font=dict(family="Inter, sans-serif", color=COLORS["text_primary"]),
)
st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def _recent_txns_with_hold(aid: str, limit: int = 8) -> pd.DataFrame:
    tx = transactions_df[
        (transactions_df["from_account"].astype(str) == aid)
        | (transactions_df["to_account"].astype(str) == aid)
    ].copy()
    if tx.empty:
        return pd.DataFrame(
            columns=["Time", "Amount", "Direction", "Counterparty", "Channel", "Minutes until moved onward"]
        )

    tx = tx.sort_values("timestamp").reset_index(drop=True)
    out_times = tx.loc[tx["from_account"].astype(str) == aid, "timestamp"].to_numpy()

    hold_labels, directions, counterparties = [], [], []
    for row in tx.itertuples(index=False):
        if str(row.from_account) == aid:
            directions.append("Outbound")
            counterparties.append(str(row.to_account))
            hold_labels.append("—")
        else:
            directions.append("Inbound")
            counterparties.append(str(row.from_account))
            idx = int(np.searchsorted(out_times, row.timestamp.to_datetime64(), side="left"))
            if idx < len(out_times):
                diff_min = (pd.Timestamp(out_times[idx]) - row.timestamp).total_seconds() / 60.0
                hold_labels.append(format_minutes(diff_min))
            else:
                hold_labels.append("Retained")

    out_df = pd.DataFrame(
        {
            "Time": tx["timestamp"].dt.strftime("%Y-%m-%d %H:%M"),
            "Amount": tx["amount_inr"].map(lambda v: format_inr(float(v))),
            "Direction": directions,
            "Counterparty": counterparties,
            "Channel": tx["channel"].astype(str),
            "Minutes until moved onward": hold_labels,
        }
    )
    return out_df.tail(limit).iloc[::-1].reset_index(drop=True)


t_head, t_tog = st.columns([6, 4], vertical_alignment="bottom")
with t_head:
    render_section_head("Last 8 transactions", "")
with t_tog:
    txn_choice = st.radio(
        "Show transactions for",
        options=[left_id, right_id],
        horizontal=True,
        label_visibility="collapsed",
        key="rev_txn_toggle",
    )

recent_df = _recent_txns_with_hold(txn_choice, limit=8)
if recent_df.empty:
    st.info(f"No transactions recorded for {txn_choice}")
else:
    st.dataframe(recent_df, width="stretch", hide_index=True)

with st.expander(f"Raw feature values ({left_id} vs {right_id})"):
    compare_cols = [
        "in_count", "out_count", "unique_senders", "unique_receivers",
        "total_in", "total_out", "forward_ratio", "passthrough_median_min",
        "fast_forward_share", "max_senders_2h", "max_receivers_2h",
        "night_share", "round_share", "account_age_days",
        "shared_device_accounts", "in_cycle", "chain_depth",
        "neighbor_risk", "rule_score", "ml_prob", "final_score",
    ]
    avail = [c for c in compare_cols if c in merged_idx.columns]
    comp_df = pd.DataFrame(
        {
            "Feature": avail,
            left_id: [merged_idx.loc[left_id, c] for c in avail],
            right_id: [merged_idx.loc[right_id, c] for c in avail],
        }
    )
    st.dataframe(comp_df, width="stretch", hide_index=True)

render_footer()
