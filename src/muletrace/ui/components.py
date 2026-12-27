"""Shared UI components for MuleTrace — calm ledger craft."""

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
    """Render tabular numeric risk score paired with a hairline progress bar."""
    s_int = max(0, min(100, int(round(float(score)))))
    color = risk_color(band)
    return (
        f'<div class="mt-bar-wrap">'
        f'<span class="mt-mono" style="width:24px;font-size:13px;font-weight:500;text-align:right;">{s_int}</span>'
        f'<div class="mt-bar-track"><div class="mt-bar-fill" style="width:{s_int}%;background:{color};"></div></div>'
        f'</div>'
    )


def stat_card(label: str, value: str, subtitle: str, accent_color: str | None = None) -> None:
    """Render a quiet numbers-only KPI card (sentence case, no decorative icons/dots)."""
    _ = accent_color  # intentionally unused — chrome stays quiet
    st.markdown(
        f"""
        <div class="mt-stat-card">
            <div class="mt-stat-label">{html.escape(label)}</div>
            <div class="mt-stat-value">{html.escape(value)}</div>
            <div class="mt-stat-sub">{html.escape(subtitle)}</div>
        </div>
        """,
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
        '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">'
        '<line x1="6" y1="16" x2="12" y2="8" stroke="#9099AD" stroke-width="1.6" stroke-linecap="round"/>'
        '<line x1="12" y1="8" x2="18" y2="14" stroke="#9099AD" stroke-width="1.6" stroke-linecap="round"/>'
        '<circle cx="6" cy="16" r="2.6" fill="#EEF1F6"/>'
        '<circle cx="12" cy="8" r="2.6" fill="#EEF1F6"/>'
        '<circle cx="18" cy="14" r="2.6" fill="#1A7346"/>'
        '</svg>'
    )
    with st.sidebar:
        st.markdown(
            f"""
            <div class="mt-brand">
                {logo_svg}
                <div>
                    <div class="mt-brand-title">MuleTrace</div>
                    <div class="mt-brand-sub">Fraud operations</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_sidebar_footer(open_alerts_count: int | None = None) -> None:
    """Render quiet open-alert tally and team metadata in the sidebar footer."""
    with st.sidebar:
        count_html = (
            f'<div class="mt-sidebar-count"><span>Open alerts</span>'
            f'<strong>{open_alerts_count:,}</strong></div>'
            if open_alerts_count is not None
            else ""
        )
        st.markdown(
            f"""
            <div class="mt-sidebar-footer">
                {count_html}
                <div>Team HyperNode</div>
                <div>INCURSION 2027 · FZ-2</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_top_bar(search_key: str = "global_account_search") -> str:
    """Render quiet top search bar and aligned synthetic-data status text."""
    col_search, col_spacer, col_meta = st.columns([4, 3, 2], vertical_alignment="center")
    with col_search:
        query = st.text_input(
            "Search account ID",
            placeholder="Search account ID",
            label_visibility="collapsed",
            key=search_key,
        )
    with col_meta:
        st.markdown(
            f'<div class="mt-topbar-meta"><span class="mt-status-dot"></span>'
            f'<span>{html.escape(config.SYNTHETIC_BADGE_TEXT)}</span></div>',
            unsafe_allow_html=True,
        )
    return query.strip()


def render_page_header(title: str, subtitle: str) -> None:
    st.markdown(
        f'<h1 class="mt-page-title">{html.escape(title)}</h1>'
        f'<p class="mt-page-sub">{html.escape(subtitle)}</p>',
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
        f"""
        <div class="mt-footer">
            <span>{html.escape(config.FOOTER_TEXT)}</span>
            <span>Synthetic dataset · Amounts in INR (₹)</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
