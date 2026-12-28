"""Model performance page — dark theme matching Stitch design (artifacts/metrics.json only)."""

from __future__ import annotations

import html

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

CANONICAL_PATTERNS = [
    "fan_in",
    "fan_out",
    "rapid_pass_through",
    "layering",
    "ring",
    "shared_device",
    "new_account_burst",
]

render_top_bar()

metrics = get_metrics()
split = dict(metrics["split"])
cm = dict(metrics["confusion_matrix"])
baseline = dict(metrics["rule_only_baseline"])
latency = dict(metrics["latency"])
per_pattern_list = list(metrics["per_pattern_recall"])
hard_negs = list(metrics["hard_negatives"])
threshold = int(metrics["alert_threshold"])
pr_auc_val = float(metrics["pr_auc"])

render_page_header(
    "Model performance",
    "Measured on accounts the model never saw during training.",
)

# 4 KPI cards (16px horizontal gap)
c1, c2, c3, c4 = st.columns(4, gap="medium")
with c1:
    stat_card("Precision", f"{float(metrics['precision']):.2f}")
with c2:
    stat_card("Recall", f"{float(metrics['recall']):.2f}")
with c3:
    stat_card("False alert rate", format_pct(float(metrics["false_alert_rate"]), decimals=2))
with c4:
    stat_card("F1 score", f"{float(metrics['f1']):.2f}")

# Equal-height Confusion matrix + pure HTML Rules only vs rules plus ML bar chart (32px top gap)
tp, fn, fp, tn = int(cm["tp"]), int(cm["fn"]), int(cm["fp"]), int(cm["tn"])

metric_groups = [
    ("Precision", float(baseline["precision"]), float(metrics["precision"])),
    ("Recall", float(baseline["recall"]), float(metrics["recall"])),
    ("F1 score", float(baseline["f1"]), float(metrics["f1"])),
]
bar_groups_html = ""
for label, r_val, h_val in metric_groups:
    r_pct = max(4, min(100, int(round(r_val * 100))))
    h_pct = max(4, min(100, int(round(h_val * 100))))
    bar_groups_html += (
        f'<div class="mt-bar-group">'
        f'<div class="mt-bar-pair">'
        f'<div class="mt-bar-col">'
        f'<span class="mt-bar-val">{r_val:.2f}</span>'
        f'<div class="mt-bar-rect mt-bar-rect-rule" style="height:{r_pct}%;"></div>'
        f'</div>'
        f'<div class="mt-bar-col">'
        f'<span class="mt-bar-val mt-bar-val-accent">{h_val:.2f}</span>'
        f'<div class="mt-bar-rect mt-bar-rect-hyb" style="height:{h_pct}%;"></div>'
        f'</div>'
        f'</div>'
        f'</div>'
    )

xaxis_html = "".join(
    f'<div class="mt-bar-xaxis-label" style="flex:1;text-align:center;">{lbl}</div>'
    for lbl, _, _ in metric_groups
)

middle_html = (
    f'<div class="mt-mp-grid">'
    f'<div class="mt-card" style="display:flex;flex-direction:column;">'
    f'<div class="mt-card-title" style="margin-bottom:16px;">Confusion matrix</div>'
    f'<div class="mt-cm-grid">'
    f'<div class="mt-cm-cell mt-cm-chip"><div class="mt-cm-label">True mule</div><div class="mt-cm-val">{format_int(tp)}</div></div>'
    f'<div class="mt-cm-cell mt-cm-raised"><div class="mt-cm-label">Missed mule</div><div class="mt-cm-val">{format_int(fn)}</div></div>'
    f'<div class="mt-cm-cell mt-cm-raised"><div class="mt-cm-label">False alert</div><div class="mt-cm-val">{format_int(fp)}</div></div>'
    f'<div class="mt-cm-cell mt-cm-chip"><div class="mt-cm-label">Correctly cleared</div><div class="mt-cm-val">{format_int(tn)}</div></div>'
    f'</div>'
    f'</div>'
    f'<div class="mt-card" style="display:flex;flex-direction:column;justify-content:space-between;">'
    f'<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;">'
    f'<div class="mt-card-title">Rules only vs rules plus ML</div>'
    f'<div style="display:flex;align-items:center;gap:16px;">'
    f'<span class="caption-5" style="color:var(--mt-ink-secondary);display:inline-flex;align-items:center;gap:6px;">'
    f'<span style="width:8px;height:8px;border-radius:9999px;background-color:var(--mt-ink-subtle);display:inline-block;"></span>Rules only</span>'
    f'<span class="caption-5" style="color:var(--mt-ink-secondary);display:inline-flex;align-items:center;gap:6px;">'
    f'<span style="width:8px;height:8px;border-radius:9999px;background-color:var(--mt-primary);display:inline-block;"></span>Rules plus ML</span>'
    f'</div>'
    f'</div>'
    f'<div>'
    f'<div class="mt-bar-chart-wrap">{bar_groups_html}</div>'
    f'<div class="mt-rule"></div>'
    f'<div style="display:flex;justify-content:space-around;gap:24px;padding:12px 8px 0px 8px;">{xaxis_html}</div>'
    f'</div>'
    f'<div class="caption-5" style="color:var(--mt-ink-subtle);margin-top:16px;">'
    f'Threshold {threshold} · PR AUC on the test split: <span class="mt-mono">{pr_auc_val:.2f}</span>'
    f'</div>'
    f'</div>'
    f'</div>'
)
st.markdown(middle_html, unsafe_allow_html=True)

# Recall by pattern — show all 7 canonical patterns; mark those absent from test split honestly
per_pattern_map = {str(item["pattern_type"]): item for item in per_pattern_list}
pat_rows_html = ""
for key in CANONICAL_PATTERNS:
    pat_name = display_label(key)
    item = per_pattern_map.get(key)
    if item is not None:
        rec = float(item["recall"])
        pct_w = max(0, min(100, int(round(rec * 100))))
        pat_rows_html += (
            f'<div style="display:flex;align-items:center;gap:16px;min-height:32px;">'
            f'<span class="body-6" style="width:180px;flex-shrink:0;color:var(--mt-ink-secondary);">{html.escape(pat_name)}</span>'
            f'<div style="flex:1;height:6px;border-radius:9999px;background-color:var(--mt-surface-chip);overflow:hidden;">'
            f'<div style="height:100%;width:{pct_w}%;border-radius:9999px;background-color:var(--mt-primary);"></div>'
            f'</div>'
            f'<span class="mt-mono body-5" style="width:52px;text-align:right;color:var(--mt-ink-primary);">{rec:.2f}</span>'
            f'</div>'
        )
    else:
        pat_rows_html += (
            f'<div style="display:flex;align-items:center;gap:16px;min-height:32px;">'
            f'<span class="body-6" style="width:180px;flex-shrink:0;color:var(--mt-ink-subtle);">{html.escape(pat_name)}</span>'
            f'<div style="flex:1;font-size:12px;line-height:16px;color:var(--mt-ink-subtle);">Not in test split</div>'
            f'<span class="mt-mono caption-5" style="width:52px;text-align:right;color:var(--mt-ink-subtle);">—</span>'
            f'</div>'
        )

st.markdown(
    f'<div class="mt-spacer-32"></div>'
    f'<div class="mt-card">'
    f'<div class="mt-card-title" style="margin-bottom:16px;">Recall by pattern</div>'
    f'<div style="display:flex;flex-direction:column;gap:8px;">{pat_rows_html}</div>'
    f'</div>',
    unsafe_allow_html=True,
)

# Hard cases handled correctly table (48px rows, left-aligned Result column)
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
        f'<div class="mt-rule"></div>'
        f'<div style="display:grid;grid-template-columns:2.4fr 0.8fr 0.8fr 1.2fr;gap:16px;align-items:center;min-height:48px;">'
        f'<span class="body-5" style="color:var(--mt-ink-primary);">{html.escape(label)}</span>'
        f'<span class="mt-mono body-6" style="color:var(--mt-ink-secondary);">{flagged}</span>'
        f'<span class="mt-mono body-6" style="color:var(--mt-ink-secondary);">{total}</span>'
        f'<div style="text-align:left;">{cleared_badge}</div>'
        f'</div>'
    )

st.markdown(
    f'<div class="mt-spacer-32"></div>'
    f'<div class="mt-card">'
    f'<div class="mt-card-title" style="margin-bottom:12px;">Hard cases handled correctly</div>'
    f'<div style="display:grid;grid-template-columns:2.4fr 0.8fr 0.8fr 1.2fr;gap:16px;align-items:center;min-height:40px;">'
    f'<span class="caption-5" style="color:var(--mt-ink-subtle);">Type</span>'
    f'<span class="caption-5" style="color:var(--mt-ink-subtle);">Flagged</span>'
    f'<span class="caption-5" style="color:var(--mt-ink-subtle);">Total</span>'
    f'<span class="caption-5" style="color:var(--mt-ink-subtle);text-align:left;">Result</span>'
    f'</div>'
    f'{hn_rows_html}'
    f'</div>',
    unsafe_allow_html=True,
)

st.markdown(
    f'<div class="caption-5" style="color:var(--mt-ink-subtle);margin-top:16px;">'
    f'Evaluated on a synthetic labelled test split ({format_int(split["n_test_accounts"])} accounts across {split["n_test_rings"]} unseen rings). '
    f'Scoring latency: <span class="mt-mono">{float(latency["ms_per_account"]):.4f} ms</span> per account. Not real UPI data.'
    f'</div>',
    unsafe_allow_html=True,
)

render_footer()
