"""Model Performance page — held-out TEST split metrics from artifacts/metrics.json."""

from __future__ import annotations

import html

import plotly.graph_objects as go
import streamlit as st

from muletrace.ui.components import (
    render_footer,
    render_page_header,
    render_section_head,
    render_top_bar,
    stat_card,
)
from muletrace.ui.data_cache import get_metrics
from muletrace.ui.formatting import format_int, format_pct
from muletrace.ui.theme import COLORS

render_top_bar()

metrics = get_metrics()
split = dict(metrics["split"])
cm = dict(metrics["confusion_matrix"])
baseline = dict(metrics["rule_only_baseline"])
latency = dict(metrics["latency"])
per_pattern = list(metrics["per_pattern_recall"])
hard_negs = list(metrics["hard_negatives"])
threshold = int(metrics["alert_threshold"])

render_page_header(
    "Model performance",
    f"Held-out test split: {format_int(split['n_test_accounts'])} accounts across "
    f"{split['n_test_rings']} unseen rings at threshold {threshold}",
)

# 4 quiet KPI cards (includes F1)
c1, c2, c3, c4 = st.columns(4)
with c1:
    stat_card("Precision", format_pct(float(metrics["precision"])), "Flagged accounts labelled mule")
with c2:
    stat_card("Recall", format_pct(float(metrics["recall"])), "Labelled mules flagged")
with c3:
    stat_card("False-alert rate", format_pct(float(metrics["false_alert_rate"])), "Normal accounts flagged")
with c4:
    stat_card("F1 score", f"{float(metrics['f1']):.4f}", f"PR-AUC {float(metrics['pr_auc']):.4f}")

st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

m_left, m_right = st.columns([5.2, 6.8], gap="medium")

with m_left:
    tp, fn, fp, tn = int(cm["tp"]), int(cm["fn"]), int(cm["fp"]), int(cm["tn"])
    cm_html = (
        f'<div class="mt-card" style="min-height:328px;">'
        f'<div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:16px;">'
        f'<span style="font-size:16px;line-height:24px;font-weight:500;color:{COLORS["text_primary"]};">Confusion matrix</span>'
        f'<span style="font-size:12px;line-height:16px;color:{COLORS["text_muted"]};">Predicted vs actual</span>'
        f'</div>'
        f'<div style="display:grid;grid-template-columns:96px 1fr 1fr;gap:8px;align-items:stretch;">'
        f'<div></div>'
        f'<div style="text-align:center;font-size:12px;line-height:16px;color:{COLORS["text_muted"]};padding:4px 0;">Flagged</div>'
        f'<div style="text-align:center;font-size:12px;line-height:16px;color:{COLORS["text_muted"]};padding:4px 0;">Cleared</div>'
        f'<div style="display:flex;align-items:center;font-size:12px;line-height:16px;color:{COLORS["text_muted"]};">Actual mule</div>'
        f'<div style="background:{COLORS["safe_container"]};border-radius:8px;padding:24px 12px;text-align:center;">'
        f'<div class="mt-mono" style="font-size:24px;line-height:32px;font-weight:600;color:{COLORS["on_safe_container"]};">{format_int(tp)}</div>'
        f'<div style="font-size:12px;line-height:16px;color:{COLORS["on_safe_container"]};margin-top:4px;">True mule</div>'
        f'</div>'
        f'<div style="background:{COLORS["risk_high_container"]};border-radius:8px;padding:24px 12px;text-align:center;">'
        f'<div class="mt-mono" style="font-size:24px;line-height:32px;font-weight:600;color:{COLORS["on_risk_high_container"]};">{format_int(fn)}</div>'
        f'<div style="font-size:12px;line-height:16px;color:{COLORS["on_risk_high_container"]};margin-top:4px;">Missed mule</div>'
        f'</div>'
        f'<div style="display:flex;align-items:center;font-size:12px;line-height:16px;color:{COLORS["text_muted"]};">Actual normal</div>'
        f'<div style="background:{COLORS["risk_medium_container"]};border-radius:8px;padding:24px 12px;text-align:center;">'
        f'<div class="mt-mono" style="font-size:24px;line-height:32px;font-weight:600;color:{COLORS["on_risk_medium_container"]};">{format_int(fp)}</div>'
        f'<div style="font-size:12px;line-height:16px;color:{COLORS["on_risk_medium_container"]};margin-top:4px;">False alert</div>'
        f'</div>'
        f'<div style="background:{COLORS["safe_container"]};border-radius:8px;padding:24px 12px;text-align:center;">'
        f'<div class="mt-mono" style="font-size:24px;line-height:32px;font-weight:600;color:{COLORS["on_safe_container"]};">{format_int(tn)}</div>'
        f'<div style="font-size:12px;line-height:16px;color:{COLORS["on_safe_container"]};margin-top:4px;">Correctly cleared</div>'
        f'</div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(cm_html, unsafe_allow_html=True)

with m_right:
    render_section_head("Rules only vs Rules + ML", "Same test split")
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
            name="Rules only",
            orientation="h",
            marker_color="#D4D4D4",
            text=[f"{v:.2f}%" for v in rule_vals],
            textposition="outside",
            textfont=dict(family="Geist Mono, Cascadia Mono, monospace", size=12, color=COLORS["text_muted"]),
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
            textfont=dict(family="Geist Mono, Cascadia Mono, monospace", size=12, color=COLORS["text_primary"]),
        )
    )
    fig.update_layout(
        barmode="group",
        height=284,
        margin=dict(l=8, r=52, t=24, b=8),
        plot_bgcolor=COLORS["surface"],
        paper_bgcolor=COLORS["surface"],
        xaxis=dict(range=[0, 114], showgrid=True, gridcolor="#EFEFEF", zeroline=False, tickfont=dict(family="Geist Mono, Cascadia Mono, monospace", size=12, color=COLORS["text_muted"])),
        yaxis=dict(title=None, tickfont=dict(size=14, color=COLORS["text_primary"])),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0, font=dict(size=12)),
        font=dict(family="Geist, Manrope, Segoe UI Variable, sans-serif", color=COLORS["text_primary"]),
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

b_left, b_right = st.columns([4.4, 7.6], gap="medium")

with b_left:
    rows_html = ""
    for item in per_pattern:
        pat_name = str(item["pattern_type"]).replace("_", " ").capitalize()
        caught = int(item["caught"])
        total = int(item["total"])
        rec_pct = format_pct(float(item["recall"]), decimals=1)
        rows_html += (
            f"<tr>"
            f"<td style='font-weight:500;'>{html.escape(pat_name)}</td>"
            f"<td class='mt-mono' style='text-align:right;color:{COLORS['text_secondary']};'>{caught} / {total}</td>"
            f"<td class='mt-mono' style='text-align:right;font-weight:500;'>{rec_pct}</td>"
            f"</tr>"
        )
    st.markdown(
        f"""
        <div class="mt-card">
            <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:12px;">
                <span style="font-size:15px;font-weight:500;color:{COLORS['text_primary']};">Per-pattern recall</span>
                <span style="font-size:12px;color:{COLORS['text_muted']};">Test split</span>
            </div>
            <table class="mt-table">
                <thead>
                    <tr>
                        <th>Pattern</th>
                        <th style="text-align:right;">Caught</th>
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
            f"<td style='font-weight:500;white-space:nowrap;'>{html.escape(label)}</td>"
            f"<td style='color:{COLORS['text_secondary']};'>{html.escape(desc)}</td>"
            f"<td class='mt-mono' style='text-align:right;white-space:nowrap;font-weight:500;'>{flagged} / {total}</td>"
            f"</tr>"
        )
    st.markdown(
        f"""
        <div class="mt-card">
            <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:12px;">
                <span style="font-size:15px;font-weight:500;color:{COLORS['text_primary']};">Hard cases</span>
                <span style="font-size:12px;color:{COLORS['text_muted']};">Benign high-volume patterns</span>
            </div>
            <table class="mt-table">
                <thead>
                    <tr>
                        <th>Category</th>
                        <th>Why benign</th>
                        <th style="text-align:right;">Flagged</th>
                    </tr>
                </thead>
                <tbody>{hn_rows}</tbody>
            </table>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown(
    f"""
    <div style="font-size:12px;color:{COLORS['text_muted']};margin-top:8px;">
        Scoring latency: <span class="mt-mono">{float(latency['ms_per_account']):.4f} ms</span> per account
        ({float(latency['total_seconds_all_accounts']):.4f}s for {format_int(latency['accounts_scored'])} accounts)
        &nbsp;·&nbsp;
        Split: {split['n_train_rings']} train rings / {split['n_test_rings']} unseen test rings
        &nbsp;·&nbsp;
        Evaluated once on a synthetic labelled dataset, not real UPI data
    </div>
    """,
    unsafe_allow_html=True,
)

render_footer()
