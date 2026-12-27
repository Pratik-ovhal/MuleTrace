"""Shared UI components for MuleTrace (Stitch design parity)."""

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
    """Render an accessible risk badge combining color AND explicit text."""
    b = str(band).upper()
    css_cls = "mt-badge-high" if b == "HIGH" else ("mt-badge-medium" if b == "MEDIUM" else "mt-badge-low")
    if score is None:
        text = b
    else:
        s_int = int(round(float(score)))
        text = f"{s_int}/100 · {b}" if prefix_score else f"{b} · {s_int}/100"
    return f'<span class="mt-badge {css_cls}">{html.escape(text)}</span>'


def score_bar_html(score: int | float, band: str) -> str:
    """Render numeric risk score paired with a horizontal bar."""
    s_int = max(0, min(100, int(round(float(score)))))
    color = risk_color(band)
    return (
        f'<div class="mt-bar-wrap">'
        f'<span class="mt-mono" style="width:26px;font-weight:600;">{s_int}</span>'
        f'<div class="mt-bar-track"><div class="mt-bar-fill" style="width:{s_int}%;background:{color};"></div></div>'
        f'</div>'
    )


def stat_card(label: str, value: str, subtitle: str, accent_color: str | None = None) -> None:
    """Render a Stitch-style KPI stat card."""
    dot = (
        f'<span style="width:9px;height:9px;border-radius:9999px;background:{accent_color};display:inline-block;"></span>'
        if accent_color
        else ""
    )
    st.markdown(
        f"""
        <div class="mt-card" style="min-height:118px;">
            <div style="display:flex;justify-content:space-between;align-items:center;">
                <div class="mt-stat-label">{html.escape(label)}</div>
                {dot}
            </div>
            <div class="mt-stat-value">{html.escape(value)}</div>
            <div class="mt-stat-sub">{html.escape(subtitle)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_reason_list(reasons: Iterable[str], band: str = "HIGH") -> None:
    """Render plain-language bulleted reasons with risk-colored dot indicators."""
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
    """Render MuleTrace brand mark in the navy sidebar."""
    with st.sidebar:
        st.markdown(
            """
            <div class="mt-brand">
                <span class="mt-brand-icon">MT</span>
                <div>
                    <div class="mt-brand-title">MuleTrace</div>
                    <div class="mt-brand-sub">Fraud Operations</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_sidebar_footer(open_alerts_count: int | None = None) -> None:
    """Render bottom sidebar metadata (Team HyperNode · Demo Desk)."""
    with st.sidebar:
        count_html = (
            f'<div style="margin-bottom:10px;"><span class="mt-badge mt-badge-gold">'
            f'{open_alerts_count:,} open alerts</span></div>'
            if open_alerts_count is not None
            else ""
        )
        st.markdown(
            f"""
            <div class="mt-sidebar-footer">
                {count_html}
                <div class="muted">Team HyperNode · Demo Desk</div>
                <div style="font-weight:600;">INCURSION 2027 · FZ-2</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_top_bar(search_key: str = "global_account_search") -> str:
    """Render top search bar and 'Demo: synthetic data' pill."""
    col_search, col_spacer, col_badge = st.columns([4, 3, 2])
    with col_search:
        query = st.text_input(
            "Search Account ID",
            placeholder="Search Account ID (e.g. ACC005217)",
            label_visibility="collapsed",
            key=search_key,
        )
    with col_badge:
        st.markdown(
            f'<div class="mt-synth-pill"><span class="mt-dot-green"></span>'
            f'{html.escape(config.SYNTHETIC_BADGE_TEXT)}</div>',
            unsafe_allow_html=True,
        )
    return query.strip()


def render_page_header(title: str, subtitle: str) -> None:
    st.markdown(
        f'<h1 class="mt-page-title">{html.escape(title)}</h1>'
        f'<p class="mt-page-sub">{html.escape(subtitle)}</p>',
        unsafe_allow_html=True,
    )


def render_footer() -> None:
    """Mandatory compliance footer shown on every page (PLAN.md Rule 7)."""
    st.markdown(
        f"""
        <div class="mt-footer">
            <span>{html.escape(config.FOOTER_TEXT)}</span>
            <span><strong>Synthetic dataset</strong> · Amounts in INR (₹)</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
