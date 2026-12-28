"""Shared UI components — SKILL.md & SKILL (1).md compliant."""

from __future__ import annotations

import html
from typing import Iterable

import streamlit as st

from muletrace import config
from muletrace.ui.theme import COLORS


def risk_color(band: str) -> str:
    b = str(band).upper()
    if b == "HIGH":
        return COLORS["risk_high"]
    if b == "MEDIUM":
        return COLORS["risk_medium"]
    return COLORS["action_green"]


def risk_badge_html(band: str, score: int | float | None = None, prefix_score: bool = False) -> str:
    """Render an accessible semantic label pairing a quiet dot, text, and optional score."""
    b = str(band).upper()
    css_cls = "mt-risk-high" if b == "HIGH" else ("mt-risk-medium" if b == "MEDIUM" else "mt-risk-low")
    dot_col = risk_color(b)
    label = b.capitalize()
    if score is None:
        text = label
    else:
        s_int = int(round(float(score)))
        text = f"{s_int}/100 · {label}" if prefix_score else f"{label} · {s_int}"
    return (
        f'<span class="mt-risk {css_cls}">'
        f'<span class="mt-risk-dot" style="background:{dot_col};"></span>'
        f'{html.escape(text)}'
        f'</span>'
    )


def score_bar_html(score: int | float, band: str) -> str:
    """Render tabular numeric risk score paired with a clean progress bar."""
    s_int = max(0, min(100, int(round(float(score)))))
    color = risk_color(band)
    return (
        f'<div class="mt-bar-wrap">'
        f'<span class="mt-mono" style="width:24px;font-size:14px;line-height:20px;font-weight:500;text-align:right;">{s_int}</span>'
        f'<div class="mt-bar-track"><div class="mt-bar-fill" style="width:{s_int}%;background:{color};"></div></div>'
        f'</div>'
    )


def stat_card(label: str, value: str, subtitle: str, accent_color: str | None = None) -> None:
    """Render a flat numbers-only KPI card using spacing and type tokens."""
    _ = accent_color
    st.markdown(
        f'<div class="mt-stat-card">'
        f'<div class="mt-stat-label">{html.escape(label)}</div>'
        f'<div class="mt-stat-value">{html.escape(value)}</div>'
        f'<div class="mt-stat-sub">{html.escape(subtitle)}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_reason_list(reasons: Iterable[str], band: str = "HIGH") -> None:
    """Render plain-language bulleted reasons with quiet semantic dots."""
    dot_color = risk_color(band)
    items_html = "".join(
        f'<li class="mt-reason-item">'
        f'<span class="mt-reason-dot" style="background:{dot_color};"></span>'
        f'<span>{html.escape(str(r))}</span>'
        f'</li>'
        for r in reasons
    )
    st.markdown(f'<ul class="mt-reason-list">{items_html}</ul>', unsafe_allow_html=True)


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
    """Return HTML for an accessible callout banner (icon + bold title + optional subtitle)."""
    is_success = str(kind).lower() == "success"
    cls = "mt-hint-success" if is_success else "mt-hint-info"
    if is_success:
        icon_svg = (
            '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">'
            '<circle cx="12" cy="12" r="9" stroke="#166534" stroke-width="2" fill="#FFFFFF"/>'
            '<path d="M8 12.5l2.5 2.5L16 9.5" stroke="#166534" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
            '</svg>'
        )
    else:
        icon_svg = (
            '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">'
            '<rect x="3" y="3" width="18" height="18" rx="4" stroke="#0F766E" stroke-width="2" fill="#FFFFFF"/>'
            '<path d="M7.5 12.2l3 3 6-6.2" stroke="#0F766E" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
            '</svg>'
        )
    sub_html = f'<p class="mt-hint-sub">{html.escape(subtitle)}</p>' if subtitle else ""
    return (
        f'<div class="mt-hint-banner {cls}" role="status">'
        f'<span class="mt-hint-icon">{icon_svg}</span>'
        f'<div><p class="mt-hint-title">{html.escape(title)}</p>{sub_html}</div>'
        f'</div>'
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
        f'<div class="mt-rule"></div>'
        f'<div class="mt-footer">'
        f'<span>{html.escape(config.FOOTER_TEXT)}</span>'
        f'<span>Synthetic dataset · Amounts in INR (₹)</span>'
        f'</div>',
        unsafe_allow_html=True,
    )
