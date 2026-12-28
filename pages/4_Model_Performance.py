"""Model performance page — dark theme reading strictly from artifacts/metrics.json (Step 2.11h)."""

from __future__ import annotations

import html

import plotly.graph_objects as go
import streamlit as st

from muletrace.ui.components import (
    render_footer,
    render_page_header,
    render_top_bar,
    stat_card,
)
from muletrace.ui.data_cache import get_metrics
from muletrace.ui.formatting import display_label, format_int, format_pct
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
    "Measured on accounts the model never saw during training.",
)

# Exactly 4 KPI cards (Precision, Recall, False alert rate, F1 score)
c1, c2, c3, c4 = st.columns(4)
with c1:
    stat_card("Precision", f"{float(metrics['precision']):.2f}")
with c2:
    stat_card("Recall", f"{float(metrics['recall']):.2f}")
with c3:
    stat_card("False alert rate", format_pct(float(metrics["false_alert_rate"]), decimals=2))
with c4:
    stat_card("F1 score", f"{float(metrics['f1']):.2f}")

st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

m_left, m_right = st.columns([5.5, 6.5], gap="medium")

with m_left:
    tp, fn, fp, tn = int(cm["tp"]), int(cm["fn"]), int(cm["fp"]), int(cm["tn"])
    cm_html = (
        f'<div class="mt-card" style="min-height:312px;">'
        f'<div class="title-3" style="color:var(--mt-ink-primary);margin-bottom:16px;">Confusion matrix</div>'
        f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">'
        f'<div class="mt-inner-tile" style="padding:20px;">'
        f'<div class="caption-5" style="color:var(--mt-ink-secondary);margin-bottom:4px;">True mule</div>'
        f'<div class="mt-mono heading-5" style="color:var(--mt-ink-primary);">{format_int(tp)}</div>'
        f'</div>'
        f'<div class="mt-inner-tile" style="padding:20px;">'
        f'<div class="caption-5" style="color:var(--mt-ink-secondary);margin-bottom:4px;">Missed mule</div>'
        f'<div class="mt-mono heading-5" style="color:var(--mt-ink-primary);">{format_int(fn)}</div>'
        f'</div>'
        f'<div class="mt-inner-tile" style="padding:20px;">'
        f'<div class="caption-5" style="color:var(--mt-ink-secondary);margin-bottom:4px;">False alert</div>'
        f'<div class="mt-mono heading-5" style="color:var(--mt-ink-primary);">{format_int(fp)}</div>'
        f'</div>'
        f'<div class="mt-inner-tile" style="padding:20px;">'
        f'<div class="caption-5" style="color:var(--mt-ink-secondary);margin-bottom:4px;">Correctly cleared</div>'
        f'<div class="mt-mono heading-5" style="color:var(--mt-ink-primary);">{format_int(tn)}</div>'
        f'</div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(cm_html, unsafe_allow_html=True)

with m_right:
    pr_auc_val = float(metrics["pr_auc"])
    st.markdown(
        f'<div class="mt-card" style="padding:24px 24px 12px 24px;min-height:312px;">'
        f'<div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:4px;">'
        f'<span class="title-3" style="color:var(--mt-ink-primary);">Rules only vs rules plus ML</span>'
        f'<span class="caption-5" style="color:var(--mt-ink-subtle);">Threshold {threshold}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )
    metric_labels = ["Precision", "Recall", "F1 score"]
    rule_vals = [float(baseline["precision"]), float(baseline["recall"]), float(baseline["f1"])]
    hyb_vals = [float(metrics["precision"]), float(metrics["recall"]), float(metrics["f1"])]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=metric_labels,
            y=rule_vals,
            name="Rules only",
            marker_color=COLORS["ink_subtle"],
            text=[f"{v:.2f}" for v in rule_vals],
            textposition="outside",
            textfont=dict(family="Geist Mono, ui-monospace, monospace", size=12, color=COLORS["ink_secondary"]),
            width=0.28,
        )
    )
    fig.add_trace(
        go.Bar(
            x=metric_labels,
            y=hyb_vals,
            name="Rules plus ML",
            marker_color=COLORS["primary"],
            text=[f"{v:.2f}" for v in hyb_vals],
            textposition="outside",
            textfont=dict(family="Geist Mono, ui-monospace, monospace", size=12, color=COLORS["accent_text"]),
            width=0.28,
        )
    )
    fig.update_layout(
        barmode="group",
        height=216,
        margin=dict(l=8, r=8, t=24, b=8),
        plot_bgcolor=COLORS["surface_card"],
        paper_bgcolor=COLORS["surface_card"],
        yaxis=dict(range=[0, 1.18], showgrid=False, showticklabels=False, zeroline=True, zerolinecolor=COLORS["border_card"]),
        xaxis=dict(title=None, tickfont=dict(size=14, color=COLORS["ink_secondary"])),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0, font=dict(size=12, color=COLORS["ink_secondary"])),
        font=dict(family="Manrope, system-ui, sans-serif", color=COLORS["ink_primary"]),
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.markdown(
        f'<div class="caption-5" style="color:var(--mt-ink-subtle);margin-top:4px;">'
        f'PR AUC on the test split: <span class="mt-mono">{pr_auc_val:.2f}</span>'
        f'</div></div>',
        unsafe_allow_html=True,
    )

# Recall by pattern card (flat teal progress bars)
pat_rows_html = ""
for item in per_pattern:
    pat_name = display_label(item["pattern_type"])
    rec = float(item["recall"])
    pct_w = max(0, min(100, int(round(rec * 100))))
    pat_rows_html += (
        f'<div style="display:flex;align-items:center;gap:16px;padding:8px 0;">'
        f'<span class="body-6" style="width:180px;flex-shrink:0;color:var(--mt-ink-secondary);">{html.escape(pat_name)}</span>'
        f'<div style="flex:1;height:6px;border-radius:9999px;background-color:var(--mt-surface-chip);overflow:hidden;">'
        f'<div style="height:100%;width:{pct_w}%;border-radius:9999px;background-color:var(--mt-primary);"></div>'
        f'</div>'
        f'<span class="mt-mono body-5" style="width:48px;text-align:right;color:var(--mt-ink-primary);">{rec:.2f}</span>'
        f'</div>'
    )

st.markdown(
    f'<div class="mt-card">'
    f'<div class="title-3" style="color:var(--mt-ink-primary);margin-bottom:12px;">Recall by pattern</div>'
    f'{pat_rows_html}'
    f'</div>',
    unsafe_allow_html=True,
)

# Hard cases handled correctly table
hn_rows_html = ""
for item in hard_negs:
    label = display_label(item["pattern_type"])
    flagged = int(item["flagged"])
    total = int(item["total"])
    cleared_pct = ((total - flagged) / total * 100.0) if total > 0 else 100.0
    cleared_badge = (
        f'<span class="mt-risk mt-risk-low">'
        f'<svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">'
        f'<circle cx="12" cy="12" r="8.5" stroke="{COLORS["risk_low"]}" stroke-width="1.5"/>'
        f'<path d="M8.5 12.2l2.3 2.3 4.7-4.8" stroke="{COLORS["risk_low"]}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
        f'</svg>'
        f'<span>{cleared_pct:.1f}% cleared</span>'
        f'</span>'
    )
    hn_rows_html += (
        f'<div style="display:grid;grid-template-columns:2.4fr 0.8fr 0.8fr 1.2fr;gap:12px;align-items:center;padding:12px 0;">'
        f'<span class="body-5" style="color:var(--mt-ink-primary);">{html.escape(label)}</span>'
        f'<span class="mt-mono body-6" style="color:var(--mt-ink-secondary);">{flagged}</span>'
        f'<span class="mt-mono body-6" style="color:var(--mt-ink-secondary);">{total}</span>'
        f'<div style="text-align:right;">{cleared_badge}</div>'
        f'</div>'
        f'<div class="mt-rule"></div>'
    )

st.markdown(
    f'<div class="mt-card">'
    f'<div class="title-3" style="color:var(--mt-ink-primary);margin-bottom:12px;">Hard cases handled correctly</div>'
    f'<div style="display:grid;grid-template-columns:2.4fr 0.8fr 0.8fr 1.2fr;gap:12px;padding:8px 0;">'
    f'<span class="caption-5" style="color:var(--mt-ink-subtle);">Type</span>'
    f'<span class="caption-5" style="color:var(--mt-ink-subtle);">Flagged</span>'
    f'<span class="caption-5" style="color:var(--mt-ink-subtle);">Total</span>'
    f'<span class="caption-5" style="color:var(--mt-ink-subtle);text-align:right;">Result</span>'
    f'</div>'
    f'<div class="mt-rule-strong"></div>'
    f'{hn_rows_html}'
    f'</div>',
    unsafe_allow_html=True,
)

st.markdown(
    f'<div class="caption-5" style="color:var(--mt-ink-subtle);margin-top:8px;">'
    f'Evaluated on a synthetic labelled test split ({format_int(split["n_test_accounts"])} accounts across {split["n_test_rings"]} unseen rings). '
    f'Scoring latency: <span class="mt-mono">{float(latency["ms_per_account"]):.4f} ms</span> per account. Not real UPI data.'
    f'</div>',
    unsafe_allow_html=True,
)

render_footer()
