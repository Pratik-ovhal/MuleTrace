"""Model Performance page — held-out TEST split metrics (PLAN.md Step 2.5).

Every metric displayed on this page is loaded dynamically from artifacts/metrics.json.
"""

from __future__ import annotations

import html

import plotly.graph_objects as go
import streamlit as st

from muletrace.ui.components import render_footer, render_page_header, render_top_bar, stat_card
from muletrace.ui.data_cache import get_metrics
from muletrace.ui.formatting import format_int, format_pct
from muletrace.ui.theme import COLORS

render_top_bar(search_key="perf_search")

metrics = get_metrics()
split = dict(metrics["split"])
cm = dict(metrics["confusion_matrix"])
baseline = dict(metrics["rule_only_baseline"])
latency = dict(metrics["latency"])
per_pattern = list(metrics["per_pattern_recall"])
hard_negs = list(metrics["hard_negatives"])
threshold = int(metrics["alert_threshold"])

render_page_header(
    "Model Performance",
    f"Evaluated on held-out {metrics['evaluated_on']} "
    f"({format_int(split['n_test_accounts'])} accounts, {split['n_test_rings']} unseen rings, threshold ≥ {threshold}).",
)

# Top 4 KPI cards (PLAN.md Step 2.5 — includes F1)
c1, c2, c3, c4 = st.columns(4)
with c1:
    stat_card(
        "Precision",
        format_pct(float(metrics["precision"])),
        "Share of flagged accounts labelled mule",
        accent_color=COLORS["action_green"],
    )
with c2:
    stat_card(
        "Recall",
        format_pct(float(metrics["recall"])),
        "Share of labelled mules flagged for review",
        accent_color=COLORS["navy"],
    )
with c3:
    stat_card(
        "False-alert rate",
        format_pct(float(metrics["false_alert_rate"])),
        "Share of normal accounts flagged unnecessarily",
        accent_color=COLORS["gold"],
    )
with c4:
    stat_card(
        "F1 score",
        f"{float(metrics['f1']):.4f}",
        f"PR-AUC: {float(metrics['pr_auc']):.4f} (TEST split)",
        accent_color=COLORS["action_green"],
    )

# Middle split: 2x2 Confusion Matrix + Rule-only vs Rules+ML comparison
m_left, m_right = st.columns(2, gap="medium")

with m_left:
    tp = int(cm["tp"])
    fn = int(cm["fn"])
    fp = int(cm["fp"])
    tn = int(cm["tn"])
    st.markdown(
        f"""
        <div class="mt-card" style="min-height:332px;">
            <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:14px;">
                <span style="font-size:18px;font-weight:600;color:{COLORS['navy']};">Confusion Matrix (2×2)</span>
                <span style="font-size:12px;font-weight:600;color:{COLORS['on_surface_variant']};">Predicted vs Actual (TEST)</span>
            </div>
            <div style="display:grid;grid-template-columns:100px 1fr 1fr;gap:10px;align-items:stretch;">
                <div></div>
                <div style="text-align:center;font-size:12px;font-weight:600;color:{COLORS['on_surface_variant']};padding:4px 0;">Predicted: Flagged</div>
                <div style="text-align:center;font-size:12px;font-weight:600;color:{COLORS['on_surface_variant']};padding:4px 0;">Predicted: Cleared</div>

                <div style="display:flex;align-items:center;font-size:12px;font-weight:600;color:{COLORS['on_surface_variant']};">Actual: Mule</div>
                <div style="background:{COLORS['safe_container']};border:1px solid {COLORS['action_green']};border-radius:8px;padding:18px 10px;text-align:center;">
                    <div style="font-size:28px;font-weight:700;color:{COLORS['on_safe_container']};">{format_int(tp)}</div>
                    <div style="font-size:12px;font-weight:600;color:{COLORS['on_safe_container']};">True mule</div>
                </div>
                <div style="background:{COLORS['risk_high_container']};border:1px solid {COLORS['risk_high']};border-radius:8px;padding:18px 10px;text-align:center;">
                    <div style="font-size:28px;font-weight:700;color:{COLORS['on_risk_high_container']};">{format_int(fn)}</div>
                    <div style="font-size:12px;font-weight:600;color:{COLORS['on_risk_high_container']};">Missed mule</div>
                </div>

                <div style="display:flex;align-items:center;font-size:12px;font-weight:600;color:{COLORS['on_surface_variant']};">Actual: Normal</div>
                <div style="background:{COLORS['risk_medium_container']};border:1px solid {COLORS['risk_medium']};border-radius:8px;padding:18px 10px;text-align:center;">
                    <div style="font-size:28px;font-weight:700;color:{COLORS['on_risk_medium_container']};">{format_int(fp)}</div>
                    <div style="font-size:12px;font-weight:600;color:{COLORS['on_risk_medium_container']};">False alert</div>
                </div>
                <div style="background:{COLORS['safe_container']};border:1px solid {COLORS['action_green']};border-radius:8px;padding:18px 10px;text-align:center;">
                    <div style="font-size:28px;font-weight:700;color:{COLORS['on_safe_container']};">{format_int(tn)}</div>
                    <div style="font-size:12px;font-weight:600;color:{COLORS['on_safe_container']};">Correctly cleared</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with m_right:
    st.markdown(
        f'<div style="font-size:18px;font-weight:600;color:{COLORS["navy"]};margin-bottom:4px;">'
        f'Rule-based only vs Rules + ML model</div>',
        unsafe_allow_html=True,
    )
    metric_labels = ["PR-AUC", "F1", "False-alert rate", "Recall", "Precision"]
    rule_vals = [
        float(baseline["pr_auc"]) * 100.0,
        float(baseline["f1"]) * 100.0,
        float(baseline["false_alert_rate"]) * 100.0,
        float(baseline["recall"]) * 100.0,
        float(baseline["precision"]) * 100.0,
    ]
    hyb_vals = [
        float(metrics["pr_auc"]) * 100.0,
        float(metrics["f1"]) * 100.0,
        float(metrics["false_alert_rate"]) * 100.0,
        float(metrics["recall"]) * 100.0,
        float(metrics["precision"]) * 100.0,
    ]
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=metric_labels,
            x=rule_vals,
            name="Rule-based only",
            orientation="h",
            marker_color=COLORS["outline"],
            text=[f"{v:.2f}%" for v in rule_vals],
            textposition="outside",
        )
    )
    fig.add_trace(
        go.Bar(
            y=metric_labels,
            x=hyb_vals,
            name="Rules + ML",
            orientation="h",
            marker_color=COLORS["action_green"],
            text=[f"{v:.2f}%" for v in hyb_vals],
            textposition="outside",
        )
    )
    fig.update_layout(
        barmode="group",
        height=295,
        margin=dict(l=10, r=52, t=28, b=10),
        plot_bgcolor=COLORS["surface"],
        paper_bgcolor=COLORS["surface"],
        xaxis=dict(range=[0, 112], showgrid=True, gridcolor=COLORS["surface_variant"], title="Percentage (%)"),
        yaxis=dict(title=None),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        font=dict(family="Inter, sans-serif", color=COLORS["navy"], size=12.5),
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

# Bottom split: Per-pattern recall & Hard-negative table
b_left, b_right = st.columns([4.4, 7.6], gap="medium")

with b_left:
    rows_html = ""
    for item in per_pattern:
        pat_name = str(item["pattern_type"]).replace("_", " ").title()
        caught = int(item["caught"])
        total = int(item["total"])
        rec_pct = format_pct(float(item["recall"]), decimals=1)
        rows_html += (
            f"<tr>"
            f"<td style='font-weight:600;'>{html.escape(pat_name)}</td>"
            f"<td class='mt-mono' style='text-align:right;'>{caught} / {total}</td>"
            f"<td class='mt-mono' style='text-align:right;font-weight:600;'>{rec_pct}</td>"
            f"</tr>"
        )
    st.markdown(
        f"""
        <div class="mt-card">
            <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:10px;">
                <span style="font-size:17px;font-weight:600;color:{COLORS['navy']};">Per-pattern recall (TEST)</span>
                <span style="font-size:12px;color:{COLORS['on_surface_variant']};">Mule patterns caught</span>
            </div>
            <table class="mt-table">
                <thead>
                    <tr>
                        <th>Pattern</th>
                        <th style="text-align:right;">Caught / Total</th>
                        <th style="text-align:right;">Recall</th>
                    </tr>
                </thead>
                <tbody>{rows_html}</tbody>
            </table>
        </div>
        """,
        unsafe_allow_html=True,
    )

with b_right:
    hn_rows = ""
    for item in hard_negs:
        label = str(item["label"])
        desc = str(item["description"])
        flagged = int(item["flagged"])
        total = int(item["total"])
        hn_rows += (
            f"<tr>"
            f"<td style='font-weight:600;white-space:nowrap;'>{html.escape(label)}</td>"
            f"<td style='color:{COLORS['on_surface_variant']};'>{html.escape(desc)}</td>"
            f"<td class='mt-mono' style='text-align:right;white-space:nowrap;font-weight:600;'>{flagged} / {total}</td>"
            f"</tr>"
        )
    st.markdown(
        f"""
        <div class="mt-card">
            <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:10px;">
                <span style="font-size:17px;font-weight:600;color:{COLORS['navy']};">Hard cases handled correctly</span>
                <span style="font-size:12px;color:{COLORS['on_surface_variant']};">Benign high-volume patterns (TEST)</span>
            </div>
            <table class="mt-table">
                <thead>
                    <tr>
                        <th>Category</th>
                        <th>Why designed not to trigger</th>
                        <th style="text-align:right;">Flagged / Total</th>
                    </tr>
                </thead>
                <tbody>{hn_rows}</tbody>
            </table>
        </div>
        """,
        unsafe_allow_html=True,
    )

# Latency & honest methodology footnote
st.markdown(
    f"""
    <div style="font-size:13px;color:{COLORS['on_surface_variant']};margin-top:6px;">
        <strong>Scoring latency:</strong> {float(latency['ms_per_account']):.4f} ms/account
        ({float(latency['total_seconds_all_accounts']):.4f}s for all {format_int(latency['accounts_scored'])} accounts).
        &nbsp;·&nbsp;
        <strong>Split:</strong> {split['n_train_rings']} train rings ({format_int(split['n_train_accounts'])} accounts) /
        {split['n_test_rings']} unseen test rings ({format_int(split['n_test_accounts'])} accounts).
        &nbsp;·&nbsp;
        Evaluated once on a synthetic labelled dataset. Not real UPI data.
    </div>
    """,
    unsafe_allow_html=True,
)

render_footer()
