"""Shared UI components — dark theme design system (Phase 2B, Step 2.11d).

All colors come from `muletrace.ui.theme.COLORS` (zero hardcoded hexes here).
Risk badges always pair a Phosphor-style inline SVG icon with explicit text.
Zero gradients, zero italics, zero font weights above 600, zero hyphens in UI labels.
"""

from __future__ import annotations

import html
from typing import Iterable, Sequence

import streamlit as st

from muletrace import config
from muletrace.ui.formatting import display_label
from muletrace.ui.theme import COLORS


def risk_color(band: str) -> str:
    b = str(band).upper()
    if b == "HIGH":
        return COLORS["risk_high"]
    if b == "MEDIUM":
        return COLORS["risk_medium"]
    return COLORS["risk_low"]


def _risk_icon_svg(band: str, size: int = 14) -> str:
    """Phosphor-style inline SVG icons (stroke width 1.5) for High, Medium, Low risk."""
    col = risk_color(band)
    b = str(band).upper()
    if b == "HIGH":
        return (
            f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" aria-hidden="true">'
            f'<path d="M12 4L3.5 19.5h17L12 4z" stroke="{col}" stroke-width="1.5" stroke-linejoin="round"/>'
            f'<line x1="12" y1="10" x2="12" y2="14" stroke="{col}" stroke-width="1.5" stroke-linecap="round"/>'
            f'<circle cx="12" cy="17" r="0.9" fill="{col}"/>'
            f'</svg>'
        )
    if b == "MEDIUM":
        return (
            f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" aria-hidden="true">'
            f'<circle cx="12" cy="12" r="8.5" stroke="{col}" stroke-width="1.5"/>'
            f'<line x1="8.5" y1="12" x2="15.5" y2="12" stroke="{col}" stroke-width="1.5" stroke-linecap="round"/>'
            f'</svg>'
        )
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" aria-hidden="true">'
        f'<circle cx="12" cy="12" r="8.5" stroke="{col}" stroke-width="1.5"/>'
        f'<path d="M8.5 12.2l2.3 2.3 4.7-4.8" stroke="{col}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
        f'</svg>'
    )


def risk_badge_html(band: str, score: int | float | None = None, prefix_score: bool = False) -> str:
    """Render an accessible risk pill pairing a Phosphor SVG icon, word, and optional score."""
    b = str(band).upper()
    css_cls = "mt-risk-high" if b == "HIGH" else ("mt-risk-medium" if b == "MEDIUM" else "mt-risk-low")
    label = display_label(b)
    if score is None:
        text = label
    else:
        s_int = int(round(float(score)))
        text = f"{s_int}/100 · {label}" if prefix_score else f"{label} · {s_int}"
    return (
        f'<span class="mt-risk {css_cls}">'
        f'{_risk_icon_svg(b, size=14)}'
        f'<span>{html.escape(text)}</span>'
        f'</span>'
    )


def score_bar_html(score: int | float, band: str) -> str:
    """Render integer 0 to 100 risk score in Geist Mono paired with a flat bar."""
    s_int = max(0, min(100, int(round(float(score)))))
    color = risk_color(band)
    return (
        f'<div class="mt-bar-wrap">'
        f'<div class="mt-bar-track"><div class="mt-bar-fill" style="width:{s_int}%;background-color:{color};"></div></div>'
        f'<span class="mt-mono body-5" style="min-width:24px;text-align:right;color:var(--mt-ink-primary);">{s_int}</span>'
        f'</div>'
    )


def stat_card(label: str, value: str, subtitle: str = "", accent_color: str | None = None) -> None:
    """Render a flat numbers-only KPI card using theme tokens."""
    _ = accent_color
    sub_html = f'<div class="mt-stat-sub">{html.escape(subtitle)}</div>' if subtitle else ""
    st.markdown(
        f'<div class="mt-stat-card">'
        f'<div class="mt-stat-label">{html.escape(label)}</div>'
        f'<div class="mt-stat-value">{html.escape(value)}</div>'
        f'{sub_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_reason_list(reasons: Iterable[str], band: str = "HIGH") -> None:
    """Render plain language reasons inside subtle flat tiles with Phosphor dot/icon."""
    col = risk_color(band)
    items_html = "".join(
        f'<li class="mt-reason-item">'
        f'<svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true" style="flex-shrink:0;margin-top:2px;">'
        f'<circle cx="12" cy="12" r="4" fill="{col}"/>'
        f'</svg>'
        f'<span>{html.escape(str(r))}</span>'
        f'</li>'
        for r in reasons
    )
    st.markdown(f'<ul class="mt-reason-list">{items_html}</ul>', unsafe_allow_html=True)


def render_reason_tiles(reasons: Sequence[str], band: str = "HIGH") -> None:
    """Render up to 3 reasons side by side as flat inner tiles (Account review design)."""
    col = risk_color(band)
    tiles = list(reasons)[:3]
    if not tiles:
        return
    cols_html = "".join(
        f'<div class="mt-inner-tile" style="flex:1;min-width:192px;display:flex;align-items:flex-start;gap:12px;">'
        f'<svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true" style="flex-shrink:0;margin-top:2px;">'
        f'<circle cx="12" cy="12" r="4" fill="{col}"/>'
        f'</svg>'
        f'<span class="body-6" style="color:var(--mt-ink-primary);">{html.escape(str(r))}</span>'
        f'</div>'
        for r in tiles
    )
    st.markdown(
        f'<div style="display:flex;flex-wrap:wrap;gap:12px;margin-top:8px;">{cols_html}</div>',
        unsafe_allow_html=True,
    )


def render_sidebar_brand() -> None:
    """Render flat geometric MuleTrace mark (two linked hops) and wordmark at top of sidebar."""
    logo_svg = (
        f'<svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">'
        f'<line x1="6" y1="16" x2="12" y2="8" stroke="{COLORS["accent_text"]}" stroke-width="1.5" stroke-linecap="round"/>'
        f'<line x1="12" y1="8" x2="18" y2="14" stroke="{COLORS["accent_text"]}" stroke-width="1.5" stroke-linecap="round"/>'
        f'<circle cx="6" cy="16" r="2.5" stroke="{COLORS["ink_primary"]}" stroke-width="1.5" fill="none"/>'
        f'<circle cx="12" cy="8" r="2.5" stroke="{COLORS["ink_primary"]}" stroke-width="1.5" fill="none"/>'
        f'<circle cx="18" cy="14" r="2.5" fill="{COLORS["primary"]}"/>'
        f'</svg>'
    )
    with st.sidebar:
        st.markdown(
            f'<div class="mt-brand">'
            f'<div class="mt-inner-tile" style="width:40px;height:40px;padding:0;display:inline-flex;align-items:center;justify-content:center;flex-shrink:0;">{logo_svg}</div>'
            f'<div><div class="mt-brand-title">MuleTrace</div>'
            f'<div class="mt-brand-sub">Fraud operations</div></div></div>',
            unsafe_allow_html=True,
        )


def hint_banner(kind: str, title: str, subtitle: str = "") -> str:
    """Return HTML for a flat dark callout banner (full 1px border, filled icon square, NO left bar)."""
    is_success = str(kind).lower() == "success"
    cls = "mt-hint-success" if is_success else "mt-hint-info"
    icon_cls = "mt-hint-icon-success" if is_success else "mt-hint-icon-info"
    on_fill = COLORS["on_primary"]
    if is_success:
        icon_svg = (
            f'<svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">'
            f'<path d="M5 12.5l4.5 4.5L19 7.5" stroke="{on_fill}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
            f'</svg>'
        )
    else:
        icon_svg = (
            f'<svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">'
            f'<rect x="4" y="4" width="16" height="16" rx="3" stroke="{on_fill}" stroke-width="1.7"/>'
            f'<path d="M8 12.2l2.6 2.6L16 9.4" stroke="{on_fill}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>'
            f'</svg>'
        )
    sub_html = f'<p class="mt-hint-sub">{html.escape(subtitle)}</p>' if subtitle else ""
    return (
        f'<div class="mt-hint-banner {cls}" role="status">'
        f'<span class="mt-hint-icon {icon_cls}">{icon_svg}</span>'
        f'<div><p class="mt-hint-title">{html.escape(title)}</p>{sub_html}</div>'
        f'</div>'
    )


def render_empty_state(
    title: str,
    subtitle: str,
    icon: str = "trace",
    steps: Sequence[str] | None = None,
) -> None:
    """Render a calm composed empty state card with Phosphor icon and optional step chips."""
    col = COLORS["accent_text"]
    if icon == "account":
        svg = (
            f'<svg width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">'
            f'<circle cx="10" cy="8.5" r="3.5" stroke="{col}" stroke-width="1.5"/>'
            f'<path d="M4 19c0-3.2 2.7-5.5 6-5.5s6 2.3 6 5.5" stroke="{col}" stroke-width="1.5" stroke-linecap="round"/>'
            f'<path d="M16.5 11.5l1.8 1.8 3.2-3.3" stroke="{col}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
            f'</svg>'
        )
    else:
        svg = (
            f'<svg width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">'
            f'<circle cx="6" cy="17" r="2.5" stroke="{col}" stroke-width="1.5"/>'
            f'<circle cx="12" cy="7" r="2.5" stroke="{col}" stroke-width="1.5"/>'
            f'<circle cx="18" cy="15" r="2.5" stroke="{col}" stroke-width="1.5"/>'
            f'<line x1="7.5" y1="15" x2="10.5" y2="9" stroke="{col}" stroke-width="1.5"/>'
            f'<line x1="13.5" y1="9" x2="16.5" y2="13" stroke="{col}" stroke-width="1.5"/>'
            f'</svg>'
        )
    steps_html = ""
    if steps:
        chips = "".join(f'<span class="mt-chip">{html.escape(s)}</span>' for s in steps)
        steps_html = f'<div style="display:flex;flex-wrap:wrap;justify-content:center;gap:8px;margin-top:16px;">{chips}</div>'
    st.markdown(
        f'<div class="mt-card" style="padding:48px 24px;text-align:center;">'
        f'<div class="mt-inner-tile" style="width:48px;height:48px;padding:0;margin:0 auto 16px auto;display:inline-flex;align-items:center;justify-content:center;">{svg}</div>'
        f'<div class="heading-6" style="color:var(--mt-ink-primary);margin-bottom:8px;">{html.escape(title)}</div>'
        f'<div class="body-6" style="color:var(--mt-ink-secondary);max-width:480px;margin:0 auto;">{html.escape(subtitle)}</div>'
        f'{steps_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_inline_error(message: str) -> None:
    """Render a calm inline error message matching account_review_not_found."""
    col = COLORS["risk_high"]
    svg = (
        f'<svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true" style="flex-shrink:0;">'
        f'<path d="M12 4L3.5 19.5h17L12 4z" stroke="{col}" stroke-width="1.5" stroke-linejoin="round"/>'
        f'<line x1="12" y1="10" x2="12" y2="14" stroke="{col}" stroke-width="1.5" stroke-linecap="round"/>'
        f'<circle cx="12" cy="17" r="0.9" fill="{col}"/>'
        f'</svg>'
    )
    st.markdown(
        f'<div class="mt-card" role="alert" style="border-color:var(--mt-risk-high);padding:12px 16px;display:flex;align-items:center;gap:8px;">'
        f'{svg}'
        f'<span class="body-5" style="color:var(--mt-risk-high);">{html.escape(message)}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_alerts_skeleton(rows: int = 6) -> str:
    """Return HTML skeleton matching alerts_loading/screen.png (flat raised blocks)."""
    kpi_cards = "".join(
        '<div class="mt-stat-card" style="flex:1;min-width:160px;">'
        '<div style="height:16px;width:60%;border-radius:4px;background-color:var(--mt-surface-raised);margin-bottom:12px;"></div>'
        '<div style="height:32px;width:40%;border-radius:8px;background-color:var(--mt-surface-raised);"></div>'
        '</div>'
        for _ in range(4)
    )
    table_rows = "".join(
        '<div style="display:flex;gap:16px;padding:16px;align-items:center;">'
        '<div style="height:16px;width:14%;border-radius:4px;background-color:var(--mt-surface-raised);"></div>'
        '<div style="height:16px;width:14%;border-radius:4px;background-color:var(--mt-surface-raised);"></div>'
        '<div style="height:16px;width:12%;border-radius:9999px;background-color:var(--mt-surface-raised);"></div>'
        '<div style="height:16px;width:36%;border-radius:4px;background-color:var(--mt-surface-raised);"></div>'
        '<div style="height:24px;width:12%;border-radius:8px;background-color:var(--mt-surface-raised);"></div>'
        '</div>'
        for _ in range(rows)
    )
    return (
        f'<div style="display:flex;flex-wrap:wrap;gap:16px;margin-bottom:24px;">{kpi_cards}</div>'
        f'<div class="mt-card" style="padding:0;overflow:hidden;">{table_rows}</div>'
    )


def render_top_bar() -> None:
    """Render minimal top bar with right-aligned synthetic data chip only."""
    st.markdown(
        f'<div class="mt-topbar-meta">'
        f'<span class="mt-demo-chip">{html.escape(config.SYNTHETIC_BADGE_TEXT)}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str) -> None:
    """Render flat dark-theme page heading and subtitle."""
    st.markdown(
        f'<div class="mt-hero-wrap">'
        f'<h1 class="mt-page-title">{html.escape(title)}</h1>'
        f'<p class="mt-page-sub">{html.escape(subtitle)}</p>'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_section_head(title: str, meta: str = "") -> None:
    meta_html = f'<span class="mt-section-meta">{html.escape(meta)}</span>' if meta else ""
    st.markdown(
        f'<div class="mt-section-head">'
        f'<span class="mt-section-title">{html.escape(title)}</span>'
        f'{meta_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_footer() -> None:
    """Mandatory compliance footer shown on every page (PLAN.md Rule 7)."""
    st.markdown(
        f'<div class="mt-footer-wrap">'
        f'<div class="mt-rule"></div>'
        f'<div class="mt-footer">'
        f'<span>{html.escape(config.FOOTER_TEXT)}</span>'
        f'<span>Synthetic dataset · Amounts in INR (₹)</span>'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
