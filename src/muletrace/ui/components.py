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
    """Render flat geometric MuleTrace mark (two linked hops) and wordmark."""
    logo_svg = (
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">'
        '<line x1="5" y1="17" x2="12" y2="7" stroke="#A3A3A3" stroke-width="1.75" stroke-linecap="round"/>'
        '<line x1="12" y1="7" x2="19" y2="15" stroke="#A3A3A3" stroke-width="1.75" stroke-linecap="round"/>'
        '<circle cx="5" cy="17" r="2.75" fill="#F5F5F5"/>'
        '<circle cx="12" cy="7" r="2.75" fill="#F5F5F5"/>'
        '<circle cx="19" cy="15" r="2.75" fill="#166534"/>'
        '</svg>'
    )
    with st.sidebar:
        st.markdown(
            f'<div class="mt-brand">{logo_svg}'
            f'<div><div class="mt-brand-title">MuleTrace</div>'
            f'<div class="mt-brand-sub">Fraud operations</div></div></div>'
            f'<div class="mt-divider-rail"></div>',
            unsafe_allow_html=True,
        )


def render_sidebar_footer(open_alerts_count: int | None = None) -> None:
    """Render quiet open alert tally and team metadata in the sidebar footer."""
    with st.sidebar:
        count_html = (
            f'<div class="mt-sidebar-count"><span>Open alerts</span>'
            f'<strong>{open_alerts_count:,}</strong></div>'
            if open_alerts_count is not None
            else ""
        )
        st.markdown(
            f'<div class="mt-sidebar-footer">'
            f'<div class="mt-divider-rail"></div>'
            f'{count_html}'
            f'<div>Team HyperNode</div>'
            f'<div>INCURSION 2027 · FZ-2</div>'
            f'</div>',
            unsafe_allow_html=True,
        )


def render_top_bar() -> None:
    """Render minimal top bar with right-aligned synthetic data status indicator."""
    st.markdown(
        f'<div class="mt-topbar-meta"><span class="mt-status-dot"></span>'
        f'<span>{html.escape(config.SYNTHETIC_BADGE_TEXT)}</span></div>',
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str) -> None:
    """Render hero/page heading capped at 680px with light gradient text per SKILL.md B5."""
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
