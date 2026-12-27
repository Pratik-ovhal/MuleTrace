"""Account Review page — side-by-side comparison (PLAN.md Step 2.4)."""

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

# Top bar search
top_search = render_top_bar(search_key="review_search")

# Load cached real data (no labels)
accounts_df = get_accounts()
features_df = get_features()
scores_df = get_scores()
reasons_map = get_reasons()
transactions_df = get_transactions()

# Merge metadata for lookups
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

# Dynamic defaults (no hardcoded IDs, no labels)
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

# Respect navigation from Alerts / Trace / top search
initial_left = st.session_state.get("selected_review_account") or top_flagged_id
if top_search and top_search.upper() in merged_idx.index.str.upper():
    match_id = next(a for a in all_account_ids if a.upper() == top_search.upper())
    initial_left = match_id
    st.session_state["selected_review_account"] = match_id
if initial_left not in merged_idx.index:
    initial_left = top_flagged_id

# Header row with Stitch gold info pill
h_left, h_right = st.columns([6, 2.5])
with h_left:
    render_page_header(
        "Account Review",
        "Compare a flagged pass-through account against a normal high-volume merchant account.",
    )
with h_right:
    st.markdown(
        '<div style="text-align:right;margin-top:12px;">'
        '<span class="mt-badge mt-badge-gold">Synthetic dataset comparison</span></div>',
        unsafe_allow_html=True,
    )

# Account pickers
p_col1, p_col2 = st.columns(2)
with p_col1:
    left_id = st.selectbox(
        "Primary account (left)",
        options=all_account_ids,
        index=all_account_ids.index(initial_left),
        key="rev_pick_left",
    )
with p_col2:
    right_id = st.selectbox(
        "Comparison account (right)",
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
    acc_type = str(row["account_type"]).replace("_", " ").title()
    city = str(row["city"])
    age_days = float(row["account_age_days"]) if pd.notna(row["account_age_days"]) else 0.0
    age_txt = f"{age_days / 365:.1f} yr" if age_days >= 365 else f"{int(round(age_days))} d"

    status_label = "Flagged for review" if flagged else "Not flagged"
    status_color = COLORS["on_risk_high_container"] if flagged else COLORS["on_safe_container"]

    reasons = reasons_map.get(aid, {}).get("reasons", [])
    summary = " · ".join(reasons[:2]) if reasons else "No summary available."

    med_hold = format_minutes(float(row["passthrough_median_min"]))
    max_s2h = int(row["max_senders_2h"])
    shared_dev = int(row["shared_device_accounts"])

    st.markdown(
        f"""
        <div class="mt-card" style="min-height:208px;display:flex;flex-direction:column;justify-content:space-between;">
            <div>
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
                    <span style="font-size:12.5px;font-weight:700;color:{status_color};">{html.escape(status_label)}</span>
                    {risk_badge_html(band, score, prefix_score=True)}
                </div>
                <div style="display:flex;justify-content:space-between;align-items:baseline;border-bottom:1px solid {COLORS['outline_variant']};padding-bottom:8px;margin-bottom:10px;">
                    <span class="mt-mono" style="font-size:19px;font-weight:700;color:{COLORS['navy']};">{html.escape(aid)}</span>
                    <span style="font-size:12.5px;color:{COLORS['on_surface_variant']};">Age {age_txt} · {html.escape(acc_type)} · {html.escape(city)}</span>
                </div>
                <p style="font-size:13.5px;line-height:1.45;color:{COLORS['navy']};margin:0 0 12px 0;">
                    {html.escape(summary)}
                </p>
            </div>
            <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;border-top:1px solid {COLORS['outline_variant']};padding-top:10px;">
                <div>
                    <div style="font-size:11.5px;color:{COLORS['on_surface_variant']};font-weight:600;">Median hold</div>
                    <div class="mt-mono" style="font-size:13.5px;font-weight:700;">{html.escape(med_hold)}</div>
                </div>
                <div>
                    <div style="font-size:11.5px;color:{COLORS['on_surface_variant']};font-weight:600;">Max senders (2h)</div>
                    <div class="mt-mono" style="font-size:13.5px;font-weight:700;">{max_s2h}</div>
                </div>
                <div>
                    <div style="font-size:11.5px;color:{COLORS['on_surface_variant']};font-weight:600;">Shared devices</div>
                    <div class="mt-mono" style="font-size:13.5px;font-weight:700;">{shared_dev} linked</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


c_left, c_right = st.columns(2)
with c_left:
    _render_account_card(left_id)
with c_right:
    _render_account_card(right_id)


# ---------------- Signal Strength Comparison (Plotly, normalized 0-100 from real features) ----------------
def _signal_strengths(aid: str) -> Dict[str, float]:
    r = merged_idx.loc[aid]
    return {
        "Money forwarded fast": round(float(np.clip(float(r["fast_forward_share"]) * 100.0, 0, 100)), 1),
        "Unique senders (2h burst)": round(float(np.clip((float(r["max_senders_2h"]) / 10.0) * 100.0, 0, 100)), 1),
        "New-account burst": 100.0 if int(r["new_burst"]) > 0 else round(float(np.clip((1.0 - float(r["account_age_days"]) / 30.0) * 50.0, 0, 50)), 1),
        "Shared devices": round(float(np.clip((float(r["shared_device_accounts"]) / 3.0) * 100.0, 0, 100)), 1),
        "Round amounts": round(float(np.clip(float(r["round_share"]) * 100.0, 0, 100)), 1),
        "Night activity": round(float(np.clip((float(r["night_share"]) / 0.25) * 100.0, 0, 100)), 1),
    }


st.markdown(
    f'<div style="font-size:18px;font-weight:600;color:{COLORS["navy"]};margin:8px 0 4px 0;">'
    f'Signal Strength Comparison (0–100 normalised)</div>',
    unsafe_allow_html=True,
)

s_left = _signal_strengths(left_id)
s_right = _signal_strengths(right_id)
signal_names = list(s_left.keys())[::-1]

left_score = int(merged_idx.loc[left_id, "final_score"])
left_band = str(merged_idx.loc[left_id, "band"])
right_score = int(merged_idx.loc[right_id, "final_score"])
right_band = str(merged_idx.loc[right_id, "band"])

fig = go.Figure()
fig.add_trace(
    go.Bar(
        y=signal_names,
        x=[s_right[k] for k in signal_names],
        name=f"{right_id} ({right_score}/100 · {right_band})",
        orientation="h",
        marker_color=COLORS["action_green"] if right_band == "LOW" else COLORS["gold"],
        text=[f"{s_right[k]:.0f}" for k in signal_names],
        textposition="outside",
    )
)
fig.add_trace(
    go.Bar(
        y=signal_names,
        x=[s_left[k] for k in signal_names],
        name=f"{left_id} ({left_score}/100 · {left_band})",
        orientation="h",
        marker_color=COLORS["risk_high"] if left_band == "HIGH" else COLORS["risk_medium"],
        text=[f"{s_left[k]:.0f}" for k in signal_names],
        textposition="outside",
    )
)
fig.update_layout(
    barmode="group",
    height=330,
    margin=dict(l=10, r=40, t=30, b=15),
    plot_bgcolor=COLORS["surface"],
    paper_bgcolor=COLORS["surface"],
    xaxis=dict(range=[0, 112], showgrid=True, gridcolor=COLORS["surface_variant"], title="Normalised signal strength (0–100)"),
    yaxis=dict(title=None),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
    font=dict(family="Inter, sans-serif", color=COLORS["navy"], size=13),
)
st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


# ---------------- Last 8 Transactions with Minutes Until Moved Onward ----------------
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

    hold_labels = []
    directions = []
    counterparties = []
    for row in tx.itertuples(index=False):
        is_out = str(row.from_account) == aid
        if is_out:
            directions.append("Outbound")
            counterparties.append(str(row.to_account))
            hold_labels.append("—")
        else:
            directions.append("Inbound")
            counterparties.append(str(row.from_account))
            # Find next outgoing timestamp >= this inbound timestamp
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


t_head, t_tog = st.columns([6, 4])
with t_head:
    st.markdown(
        f'<div style="font-size:18px;font-weight:600;color:{COLORS["navy"]};margin:10px 0 4px 0;">'
        f'Last 8 Transactions</div>',
        unsafe_allow_html=True,
    )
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
    st.info(f"No transactions recorded for {txn_choice}.")
else:
    st.dataframe(recent_df, width="stretch", hide_index=True)

with st.expander(f"Inspect raw feature table values ({left_id} vs {right_id})"):
    compare_cols = [
        "in_count",
        "out_count",
        "unique_senders",
        "unique_receivers",
        "total_in",
        "total_out",
        "forward_ratio",
        "passthrough_median_min",
        "fast_forward_share",
        "max_senders_2h",
        "max_receivers_2h",
        "night_share",
        "round_share",
        "account_age_days",
        "shared_device_accounts",
        "in_cycle",
        "chain_depth",
        "neighbor_risk",
        "rule_score",
        "ml_prob",
        "final_score",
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
