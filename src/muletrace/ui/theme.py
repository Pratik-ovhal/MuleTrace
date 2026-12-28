"""MuleTrace dark design system tokens — single source of truth (Phase 2B).

Zero external network calls at runtime. Self-hosted Manrope & Geist Mono woff2
files are served from `static/fonts/` (`enableStaticServing = true`).
All colors, spacings, radii, fonts, and motion values live here as CSS variables.
"""

from __future__ import annotations

import base64
from pathlib import Path

import streamlit as st

_FONTS_DIR = Path(__file__).resolve().parents[3] / "static" / "fonts"


@st.cache_resource
def _build_font_face_css() -> str:
    """Read local woff2 fonts once and embed as base64 data URIs (works on Streamlit Cloud)."""
    specs = [
        ("Manrope", 400, "manrope-400.woff2"),
        ("Manrope", 500, "manrope-500.woff2"),
        ("Manrope", 600, "manrope-600.woff2"),
        ("Geist Mono", 400, "geist-mono-400.woff2"),
        ("Geist Mono", 500, "geist-mono-500.woff2"),
    ]
    blocks: list[str] = []
    for family, weight, filename in specs:
        font_path = _FONTS_DIR / filename
        if font_path.exists():
            b64 = base64.b64encode(font_path.read_bytes()).decode("ascii")
            src = f'url("data:font/woff2;base64,{b64}") format("woff2")'
        else:
            src = f'url("/app/static/fonts/{filename}") format("woff2")'
        blocks.append(
            f'@font-face {{\n'
            f'    font-family: "{family}";\n'
            f'    src: {src};\n'
            f'    font-weight: {weight};\n'
            f'    font-style: normal;\n'
            f'    font-display: swap;\n'
            f'}}'
        )
    return "\n".join(blocks)

# Canonical dark-theme hex tokens (flat colors only, zero gradients)
COLORS = {
    "primary": "#3AA6A0",
    "on_primary": "#000000",
    "accent_text": "#6CCFC8",
    "surface_sidebar": "#000000",
    "surface": "#181818",
    "surface_card": "#1F1F1F",
    "surface_raised": "#272727",
    "surface_chip": "#313131",
    "surface_graph": "#131209",
    "border_card": "#313131",
    "border_input": "#4A4A4A",
    "ink_primary": "#F5F5F5",
    "ink_secondary": "#C8C8C8",
    "ink_subtle": "#8F8F8F",
    "risk_high": "#FF6B6B",
    "risk_medium": "#F5B544",
    "risk_low": "#5FD3A0",
    # Compatibility aliases
    "navy": "#000000",
    "bg": "#181818",
    "bg_card": "#1F1F1F",
    "text_primary": "#F5F5F5",
    "text_secondary": "#C8C8C8",
    "text_muted": "#8F8F8F",
    "action_green": "#3AA6A0",
    "action_green_hover": "#6CCFC8",
    "safe_container": "#272727",
    "on_safe_container": "#5FD3A0",
    "risk_high_container": "#272727",
    "on_risk_high_container": "#FF6B6B",
    "risk_medium_container": "#272727",
    "on_risk_medium_container": "#F5B544",
    "hairline": "#313131",
    "hairline_strong": "#4A4A4A",
    "outline": "#8F8F8F",
    "outline_variant": "#313131",
    "victim_fill": "#3AA6A0",
    "victim_stroke": "#6CCFC8",
    "device_fill": "#313131",
    "device_stroke": "#8F8F8F",
}


def inject_theme() -> None:
    """Inject self-hosted @font-face rules, CSS tokens, named text styles, and dark base styles."""
    font_css = _build_font_face_css()
    css = (
        "<style>\n"
        "/* Self-hosted fonts embedded as cached base64 woff2 (zero external network requests) */\n"
        + font_css
        + """

    :root {
        --mt-primary: #3AA6A0;
        --mt-on-primary: #000000;
        --mt-accent-text: #6CCFC8;
        --mt-surface-sidebar: #000000;
        --mt-surface: #181818;
        --mt-surface-card: #1F1F1F;
        --mt-surface-raised: #272727;
        --mt-surface-chip: #313131;
        --mt-surface-graph: #131209;
        --mt-border-card: #313131;
        --mt-border-input: #4A4A4A;
        --mt-ink-primary: #F5F5F5;
        --mt-ink-secondary: #C8C8C8;
        --mt-ink-subtle: #8F8F8F;
        --mt-risk-high: #FF6B6B;
        --mt-risk-medium: #F5B544;
        --mt-risk-low: #5FD3A0;

        --s-0: 0px;
        --s-2: 2px;
        --s-4: 4px;
        --s-8: 8px;
        --s-12: 12px;
        --s-16: 16px;
        --s-24: 24px;
        --s-32: 32px;
        --s-40: 40px;
        --s-48: 48px;
        --s-64: 64px;
        --s-80: 80px;
        --s-96: 96px;

        --r-0: 0px;
        --r-2: 2px;
        --r-4: 4px;
        --r-6: 6px;
        --r-8: 8px;
        --r-12: 12px;
        --r-16: 16px;
        --r-24: 24px;
        --r-full: 9999px;

        --font-ui: "Manrope", system-ui, sans-serif;
        --font-mono: "Geist Mono", ui-monospace, monospace;
        --ease: cubic-bezier(0.22, 1, 0.36, 1);
    }

    /* Enforce Manrope across Streamlit DOM */
    html, body, .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"],
    [data-testid="stMarkdownContainer"],
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] div,
    [data-testid="stMarkdownContainer"] span,
    h1, h2, h3, h4, h5, h6, label, button, input, select, textarea {
        font-family: var(--font-ui) !important;
        font-style: normal;
        -webkit-font-smoothing: antialiased;
    }
    em, i {
        font-style: normal;
    }
    .stApp {
        background-color: var(--mt-surface);
        color: var(--mt-ink-primary);
    }

    /* Collapse Streamlit's fixed top chrome so top-right chip is never clipped */
    header[data-testid="stHeader"] {
        background-color: transparent !important;
        height: 0px !important;
        min-height: 0px !important;
        padding: 0px !important;
        overflow: visible !important;
    }
    [data-testid="stToolbar"] {
        display: none !important;
    }
    [data-testid="stDecoration"] {
        display: none !important;
    }

    /* Main content area centred cleanly beside the 256px sidebar */
    section[data-testid="stMain"] {
        margin-left: 0px !important;
    }
    .block-container,
    [data-testid="stMainBlockContainer"],
    [data-testid="stAppViewBlockContainer"] {
        width: 100% !important;
        max-width: 1184px !important;
        margin-left: auto !important;
        margin-right: auto !important;
        padding: 24px 32px 32px 32px !important;
    }
    code, .mt-mono {
        font-family: var(--font-mono) !important;
        font-variant-numeric: tabular-nums;
    }

    /* Named text styles (exact design sizes) */
    .heading-3 { font-size: 36px; line-height: 40px; font-weight: 600; margin: 0; text-wrap: balance; }
    .heading-5 { font-size: 24px; line-height: 32px; font-weight: 600; margin: 0; text-wrap: balance; }
    .heading-6 { font-size: 20px; line-height: 28px; font-weight: 600; margin: 0; text-wrap: balance; }
    .title-2   { font-size: 18px; line-height: 28px; font-weight: 500; margin: 0; }
    .title-3   { font-size: 16px; line-height: 24px; font-weight: 500; margin: 0; }
    .title-4   { font-size: 14px; line-height: 20px; font-weight: 500; margin: 0; }
    .body-4    { font-size: 14px; line-height: 20px; font-weight: 600; margin: 0; text-wrap: pretty; }
    .body-5    { font-size: 14px; line-height: 20px; font-weight: 500; margin: 0; text-wrap: pretty; }
    .body-6    { font-size: 14px; line-height: 20px; font-weight: 400; margin: 0; text-wrap: pretty; }
    .button-md { font-size: 16px; line-height: 24px; font-weight: 600; }
    .button-sm { font-size: 14px; line-height: 20px; font-weight: 600; }
    .caption-3 { font-size: 12px; line-height: 16px; font-weight: 600; }
    .caption-5 { font-size: 12px; line-height: 16px; font-weight: 400; }

    /* Sidebar rail: exact 256px, #000000, NO grey border on right edge */
    section[data-testid="stSidebar"] {
        background-color: var(--mt-surface-sidebar) !important;
        border: none !important;
        box-shadow: none !important;
        width: 256px !important;
        min-width: 256px !important;
        max-width: 256px !important;
    }
    section[data-testid="stSidebar"] > div:first-child {
        padding: 16px 16px 24px 16px !important;
        border: none !important;
    }
    [data-testid="stSidebarHeader"] {
        display: none !important;
        height: 0px !important;
        padding: 0px !important;
    }
    [data-testid="stSidebarContent"] {
        padding-top: 0px !important;
    }
    [data-testid="stSidebarUserContent"] {
        padding-top: 4px !important;
    }

    /* Sidebar nav links + inline SVG Phosphor icons via CSS mask */
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {
        border-radius: var(--r-8);
        margin: 2px 0px;
        padding: 8px 12px;
        min-height: 40px;
        display: flex;
        align-items: center;
        gap: 10px;
        transition: background-color 300ms var(--ease), color 300ms var(--ease);
    }
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]::before {
        content: "";
        width: 18px;
        height: 18px;
        flex-shrink: 0;
        background-color: var(--mt-ink-secondary);
        -webkit-mask-repeat: no-repeat;
        mask-repeat: no-repeat;
        -webkit-mask-size: 18px 18px;
        mask-size: 18px 18px;
        -webkit-mask-position: center;
        mask-position: center;
        transition: background-color 300ms var(--ease);
    }
    /* Alerts: exclamation circle (default first link, also matched by href) */
    section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"][href*="Alerts" i]::before,
    section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"][href="/" i]::before {
        -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='9'/%3E%3Cline x1='12' y1='8' x2='12' y2='12.5'/%3E%3Ccircle cx='12' cy='16' r='0.75' fill='black' stroke='none'/%3E%3C/svg%3E");
        mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='9'/%3E%3Cline x1='12' y1='8' x2='12' y2='12.5'/%3E%3Ccircle cx='12' cy='16' r='0.75' fill='black' stroke='none'/%3E%3C/svg%3E");
    }
    /* Trace a complaint: branch / git-branch */
    section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"][href*="Trace" i]::before {
        -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='6' cy='6' r='2.5'/%3E%3Ccircle cx='6' cy='18' r='2.5'/%3E%3Ccircle cx='18' cy='12' r='2.5'/%3E%3Cpath d='M6 8.5v7M8.5 6H12a3 3 0 0 1 3 3v.5'/%3E%3C/svg%3E");
        mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='6' cy='6' r='2.5'/%3E%3Ccircle cx='6' cy='18' r='2.5'/%3E%3Ccircle cx='18' cy='12' r='2.5'/%3E%3Cpath d='M6 8.5v7M8.5 6H12a3 3 0 0 1 3 3v.5'/%3E%3C/svg%3E");
    }
    /* Account review: user check */
    section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"][href*="Review" i]::before {
        -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='10' cy='8.5' r='3.5'/%3E%3Cpath d='M4 19c0-3.2 2.7-5.5 6-5.5s6 2.3 6 5.5'/%3E%3Cpath d='M16.5 11.5l1.8 1.8 3.2-3.3'/%3E%3C/svg%3E");
        mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='10' cy='8.5' r='3.5'/%3E%3Cpath d='M4 19c0-3.2 2.7-5.5 6-5.5s6 2.3 6 5.5'/%3E%3Cpath d='M16.5 11.5l1.8 1.8 3.2-3.3'/%3E%3C/svg%3E");
    }
    /* Model performance: chart line up */
    section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"][href*="Performance" i]::before {
        -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M4 4v16h16'/%3E%3Cpath d='M7 15l4-4 3 3 5-6'/%3E%3Cpath d='M16 8h3v3'/%3E%3C/svg%3E");
        mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M4 4v16h16'/%3E%3Cpath d='M7 15l4-4 3 3 5-6'/%3E%3Cpath d='M16 8h3v3'/%3E%3C/svg%3E");
    }

    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] span,
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p {
        color: var(--mt-ink-secondary) !important;
        font-family: var(--font-ui) !important;
        font-size: 14px !important;
        line-height: 20px !important;
        font-weight: 500 !important;
    }
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover {
        background-color: var(--mt-surface-card);
    }
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover::before {
        background-color: var(--mt-ink-primary);
    }
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover span,
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover p {
        color: var(--mt-ink-primary) !important;
    }
    section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"][aria-current="page"],
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"],
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][data-active="true"] {
        background-color: var(--mt-surface-raised) !important;
    }
    section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"][aria-current="page"]::before,
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"]::before,
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][data-active="true"]::before {
        background-color: var(--mt-accent-text) !important;
    }
    section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"][aria-current="page"] span,
    section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"][aria-current="page"] p,
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] span,
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] p,
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][data-active="true"] span,
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][data-active="true"] p {
        color: var(--mt-accent-text) !important;
    }
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:focus-visible {
        outline: 2px solid var(--mt-primary);
        outline-offset: 2px;
    }

    /* Brand lockup near top (~20px) */
    .mt-brand {
        display: flex;
        align-items: center;
        gap: var(--s-12);
        padding: 4px 4px 20px 4px;
    }
    .mt-brand-title {
        font-size: 16px;
        line-height: 24px;
        font-weight: 600;
        color: var(--mt-ink-primary);
    }
    .mt-brand-sub {
        font-size: 12px;
        line-height: 16px;
        font-weight: 400;
        color: var(--mt-ink-subtle);
    }

    /* Top bar chip — fully visible inside content width */
    .mt-topbar-meta {
        display: flex;
        justify-content: flex-end;
        align-items: center;
        width: 100%;
        min-height: 28px;
        margin: 0px 0px 8px 0px;
    }
    .mt-demo-chip {
        display: inline-flex;
        align-items: center;
        padding: 4px 12px;
        border-radius: var(--r-8);
        background-color: var(--mt-surface-chip);
        color: var(--mt-ink-secondary);
        font-size: 12px;
        line-height: 16px;
        font-weight: 500;
        white-space: nowrap;
    }

    /* Page heading (24/32 per design) */
    .mt-hero-wrap {
        max-width: 680px;
        margin: 0px 0px 24px 0px;
    }
    .mt-page-title {
        font-size: 24px !important;
        line-height: 32px !important;
        font-weight: 600 !important;
        color: var(--mt-ink-primary) !important;
        text-wrap: balance;
        margin: 0px 0px 4px 0px !important;
        padding: 0px !important;
    }
    .mt-page-sub {
        font-size: 14px;
        line-height: 20px;
        font-weight: 400;
        color: var(--mt-ink-subtle);
        text-wrap: pretty;
        margin: 0px;
    }

    /* Section head */
    .mt-section-head {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        margin: 32px 0px 12px 0px;
        gap: var(--s-12);
    }
    .mt-section-title {
        font-size: 16px;
        line-height: 24px;
        font-weight: 600;
        color: var(--mt-ink-primary);
    }
    .mt-section-meta {
        font-size: 12px;
        line-height: 16px;
        font-weight: 400;
        color: var(--mt-ink-subtle);
        font-variant-numeric: tabular-nums;
    }

    /* Flat cards (16px radius, 24px padding, full-perimeter 1px border) */
    .mt-card {
        background-color: var(--mt-surface-card);
        border: 1px solid var(--mt-border-card);
        border-radius: var(--r-16);
        padding: 24px;
        margin-bottom: 0px;
    }
    .mt-card-title {
        font-size: 16px;
        line-height: 24px;
        font-weight: 600;
        color: var(--mt-ink-primary);
        margin: 0px;
    }
    .mt-stat-card {
        background-color: var(--mt-surface-card);
        border: 1px solid var(--mt-border-card);
        border-radius: var(--r-16);
        padding: 24px;
        min-height: 112px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }
    .mt-stat-label {
        font-size: 14px;
        line-height: 20px;
        font-weight: 400;
        color: var(--mt-ink-secondary);
        margin-bottom: 8px;
    }
    .mt-stat-value {
        font-size: 36px;
        line-height: 40px;
        font-weight: 600;
        color: var(--mt-ink-primary);
        font-variant-numeric: tabular-nums;
        margin-bottom: 4px;
    }
    .mt-stat-sub {
        font-size: 12px;
        line-height: 16px;
        font-weight: 400;
        color: var(--mt-ink-subtle);
    }
    .mt-inner-tile {
        background-color: var(--mt-surface-raised);
        border: 1px solid var(--mt-border-card);
        border-radius: var(--r-8);
        padding: 12px;
    }

    /* Section spacing helper */
    .mt-spacer-32 { height: 32px; }
    .mt-spacer-16 { height: 16px; }

    /* Full 1px divider bar (never single-side card borders) */
    .mt-rule {
        height: 1px;
        width: 100%;
        background-color: var(--mt-border-card);
        margin: 0px;
    }
    .mt-rule-strong {
        height: 1px;
        width: 100%;
        background-color: var(--mt-border-input);
        margin: 0px;
    }

    /* Model performance equal-height 2-col grid */
    .mt-mp-grid {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 16px;
        align-items: stretch;
        margin-top: 32px;
    }
    @media (max-width: 900px) {
        .mt-mp-grid {
            grid-template-columns: 1fr;
        }
    }
    .mt-cm-grid {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 16px;
        flex: 1;
    }
    .mt-cm-cell {
        border-radius: var(--r-8);
        padding: 24px;
        display: flex;
        flex-direction: column;
        justify-content: center;
    }
    .mt-cm-chip {
        background-color: var(--mt-surface-chip);
    }
    .mt-cm-raised {
        background-color: var(--mt-surface-raised);
    }
    .mt-cm-label {
        font-size: 12px;
        line-height: 16px;
        font-weight: 400;
        color: var(--mt-ink-secondary);
        margin-bottom: 8px;
    }
    .mt-cm-val {
        font-family: var(--font-mono) !important;
        font-size: 36px;
        line-height: 40px;
        font-weight: 600;
        color: var(--mt-ink-primary);
        font-variant-numeric: tabular-nums;
    }

    /* Pure HTML vertical bar chart (Rules only vs rules plus ML) */
    .mt-bar-chart-wrap {
        display: flex;
        justify-content: space-around;
        align-items: flex-end;
        gap: 24px;
        height: 192px;
        padding: 24px 8px 0px 8px;
    }
    .mt-bar-group {
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 8px;
        flex: 1;
    }
    .mt-bar-pair {
        display: flex;
        align-items: flex-end;
        gap: 8px;
        height: 152px;
    }
    .mt-bar-col {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: flex-end;
        gap: 6px;
        height: 100%;
    }
    .mt-bar-val {
        font-family: var(--font-mono) !important;
        font-size: 12px;
        line-height: 16px;
        font-weight: 500;
        color: var(--mt-ink-secondary);
    }
    .mt-bar-val-accent {
        color: var(--mt-accent-text);
    }
    .mt-bar-rect {
        width: 36px;
        border-radius: 6px 6px 0px 0px;
    }
    .mt-bar-rect-rule {
        background-color: var(--mt-ink-subtle);
    }
    .mt-bar-rect-hyb {
        background-color: var(--mt-primary);
    }
    .mt-bar-xaxis-label {
        font-size: 12px;
        line-height: 16px;
        font-weight: 400;
        color: var(--mt-ink-secondary);
    }

    /* Risk badges (pill radius, icon + word, semantic color) */
    .mt-risk {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 12px;
        border-radius: var(--r-full);
        background-color: var(--mt-surface-raised);
        border: 1px solid var(--mt-border-card);
        font-size: 12px;
        line-height: 16px;
        font-weight: 600;
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
    }
    .mt-risk-high { color: var(--mt-risk-high); }
    .mt-risk-medium { color: var(--mt-risk-medium); }
    .mt-risk-low { color: var(--mt-risk-low); }

    /* Chips */
    .mt-chip {
        display: inline-flex;
        align-items: center;
        padding: 4px 12px;
        border-radius: var(--r-full);
        background-color: var(--mt-surface-chip);
        color: var(--mt-ink-secondary);
        font-size: 12px;
        line-height: 16px;
        font-weight: 400;
        white-space: nowrap;
    }

    /* Score bar */
    .mt-bar-wrap {
        display: flex;
        align-items: center;
        gap: 8px;
    }
    .mt-bar-track {
        width: 64px;
        height: 6px;
        border-radius: var(--r-full);
        background-color: var(--mt-surface-chip);
        overflow: hidden;
        flex-shrink: 0;
    }
    .mt-bar-fill {
        height: 100%;
        border-radius: var(--r-full);
    }

    /* Hint banner (full 1px border, filled icon square, NO left-only bar) */
    .mt-hint-banner {
        display: flex;
        align-items: center;
        gap: 16px;
        padding: 16px 24px;
        border-radius: var(--r-16);
        background-color: var(--mt-surface-card);
        margin: 0px 0px 16px 0px;
    }
    .mt-hint-info { border: 1px solid var(--mt-primary); }
    .mt-hint-success { border: 1px solid var(--mt-risk-low); }
    .mt-hint-icon {
        width: 40px;
        height: 40px;
        border-radius: var(--r-8);
        flex-shrink: 0;
        display: inline-flex;
        align-items: center;
        justify-content: center;
    }
    .mt-hint-icon-info { background-color: var(--mt-primary); }
    .mt-hint-icon-success { background-color: var(--mt-risk-low); }
    .mt-hint-title {
        font-size: 18px;
        line-height: 28px;
        font-weight: 600;
        margin: 0px;
        color: var(--mt-ink-primary);
    }
    .mt-hint-sub {
        font-size: 14px;
        line-height: 20px;
        font-weight: 400;
        margin: 0px;
        color: var(--mt-ink-secondary);
    }

    /* Reason list */
    .mt-reason-list {
        list-style: none;
        padding: 0px;
        margin: 0px;
        display: flex;
        flex-direction: column;
        gap: 12px;
    }
    .mt-reason-item {
        display: flex;
        align-items: flex-start;
        gap: 8px;
        font-size: 14px;
        line-height: 20px;
        font-weight: 400;
        color: var(--mt-ink-primary);
    }

    /* Footer */
    .mt-footer-wrap {
        margin-top: 32px;
    }
    .mt-footer {
        padding-top: 16px;
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: 8px;
        font-size: 12px;
        line-height: 16px;
        color: var(--mt-ink-subtle);
    }

    /* Native Streamlit inputs & buttons */
    div[data-testid="stTextInput"] input,
    div[data-testid="stNumberInput"] input,
    div[data-testid="stDateInput"] input {
        background-color: var(--mt-surface-raised);
        border: 1px solid var(--mt-border-input);
        border-radius: var(--r-8);
        color: var(--mt-ink-primary);
        font-family: var(--font-ui) !important;
        font-size: 14px;
        line-height: 20px;
        min-height: 40px;
        transition: border-color 300ms var(--ease);
    }
    div[data-testid="stTextInput"] input:focus,
    div[data-testid="stNumberInput"] input:focus,
    div[data-testid="stDateInput"] input:focus {
        border-color: var(--mt-primary);
        box-shadow: 0 0 0 2px var(--mt-primary);
    }
    div.stButton > button,
    div[data-testid="stDownloadButton"] > button,
    div[data-testid="stFormSubmitButton"] > button {
        border-radius: var(--r-8);
        font-family: var(--font-ui) !important;
        font-size: 14px;
        line-height: 20px;
        font-weight: 600;
        padding: 8px 12px;
        min-height: 40px;
        transition: background-color 300ms var(--ease),
                    border-color 300ms var(--ease),
                    transform 300ms var(--ease);
    }
    div.stButton > button:active,
    div[data-testid="stDownloadButton"] > button:active,
    div[data-testid="stFormSubmitButton"] > button:active {
        transform: scale(0.98);
    }
    div.stButton > button:focus-visible,
    div[data-testid="stDownloadButton"] > button:focus-visible,
    div[data-testid="stFormSubmitButton"] > button:focus-visible {
        outline: 2px solid var(--mt-accent-text);
        outline-offset: 2px;
    }
    div.stButton > button[kind="primary"],
    div[data-testid="stFormSubmitButton"] > button {
        background-color: var(--mt-primary);
        border: 1px solid var(--mt-primary);
        color: var(--mt-on-primary);
    }
    div.stButton > button[kind="primary"]:hover,
    div[data-testid="stFormSubmitButton"] > button:hover {
        background-color: var(--mt-accent-text);
        border-color: var(--mt-accent-text);
        color: var(--mt-on-primary);
    }
    div.stButton > button[kind="secondary"],
    div[data-testid="stDownloadButton"] > button {
        background-color: var(--mt-surface-card);
        border: 1px solid var(--mt-border-input);
        color: var(--mt-ink-primary);
    }
    div.stButton > button[kind="secondary"]:hover,
    div[data-testid="stDownloadButton"] > button:hover {
        background-color: var(--mt-surface-raised);
        border-color: var(--mt-ink-subtle);
    }
    div[data-testid="stForm"] {
        background-color: var(--mt-surface-card);
        border: 1px solid var(--mt-border-card);
        border-radius: var(--r-16);
        padding: 24px;
    }

    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
            transition-duration: 0.01ms !important;
            animation-duration: 0.01ms !important;
        }
    }
    </style>
    """
    )
    st.markdown(css, unsafe_allow_html=True)
