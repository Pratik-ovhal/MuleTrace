"""MuleTrace dark design system tokens — single source of truth (Phase 2B, Step 2.11b).

Zero external network calls at runtime. Self-hosted Manrope & Geist Mono woff2
files are served from `static/fonts/` (`enableStaticServing = true`).
All colors, spacings, radii, fonts, and motion values live here as CSS variables.
"""

from __future__ import annotations

import streamlit as st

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
    # Compatibility aliases for existing pages until Steps 2.11c-2.11i migrate them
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
    css = """
    <style>
    /* Self-hosted fonts (zero Google Fonts network requests at runtime) */
    @font-face {
        font-family: "Manrope";
        src: url("/app/static/fonts/manrope-400.woff2") format("woff2");
        font-weight: 400;
        font-style: normal;
        font-display: swap;
    }
    @font-face {
        font-family: "Manrope";
        src: url("/app/static/fonts/manrope-500.woff2") format("woff2");
        font-weight: 500;
        font-style: normal;
        font-display: swap;
    }
    @font-face {
        font-family: "Manrope";
        src: url("/app/static/fonts/manrope-600.woff2") format("woff2");
        font-weight: 600;
        font-style: normal;
        font-display: swap;
    }
    @font-face {
        font-family: "Geist Mono";
        src: url("/app/static/fonts/geist-mono-400.woff2") format("woff2");
        font-weight: 400;
        font-style: normal;
        font-display: swap;
    }
    @font-face {
        font-family: "Geist Mono";
        src: url("/app/static/fonts/geist-mono-500.woff2") format("woff2");
        font-weight: 500;
        font-style: normal;
        font-display: swap;
    }

    :root {
        /* Colors (strictly flat dark theme) */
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

        /* Spacing scale (strict: 0, 2, 4, 8, 12, 16, 24, 32, 40, 48, 64, 80, 96) */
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

        /* Corner radius (Tailwind scale only) */
        --r-0: 0px;
        --r-2: 2px;
        --r-4: 4px;
        --r-6: 6px;
        --r-8: 8px;
        --r-12: 12px;
        --r-16: 16px;
        --r-24: 24px;
        --r-full: 9999px;

        /* Typography */
        --font-ui: "Manrope", system-ui, sans-serif;
        --font-mono: "Geist Mono", ui-monospace, monospace;

        /* Motion */
        --ease: cubic-bezier(0.22, 1, 0.36, 1);
    }

    /* Base typography & canvas */
    html, body, [class*="css"] {
        font-family: var(--font-ui);
        color: var(--mt-ink-primary);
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
    .block-container {
        padding: var(--s-24) var(--s-32) var(--s-32) var(--s-32);
        max-width: 1440px;
    }
    header[data-testid="stHeader"] {
        background-color: var(--mt-surface);
        height: var(--s-32);
    }
    code, .mt-mono {
        font-family: var(--font-mono);
        font-variant-numeric: tabular-nums;
    }

    /* Named text styles (exact DESIGN_NOTES.md scale, weight <= 600) */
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

    /* Sidebar rail (#000000, 256px, full-perimeter border) */
    section[data-testid="stSidebar"] {
        background-color: var(--mt-surface-sidebar);
        border: 1px solid var(--mt-border-card);
        width: 256px !important;
        min-width: 256px !important;
    }
    section[data-testid="stSidebar"] > div:first-child {
        padding: var(--s-24) var(--s-16);
    }
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {
        border-radius: var(--r-8);
        margin: var(--s-2) var(--s-0);
        padding: var(--s-8) var(--s-12);
        min-height: 40px;
        transition: background-color 300ms var(--ease), color 300ms var(--ease);
    }
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] span,
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p {
        color: var(--mt-ink-secondary) !important;
        font-family: var(--font-ui);
        font-size: 14px;
        line-height: 20px;
        font-weight: 500;
    }
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover {
        background-color: var(--mt-surface-card);
    }
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover span,
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover p {
        color: var(--mt-ink-primary) !important;
    }
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] {
        background-color: var(--mt-surface-raised);
    }
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] span,
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] p {
        color: var(--mt-accent-text) !important;
    }
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:focus-visible {
        outline: 2px solid var(--mt-primary);
        outline-offset: 2px;
    }

    /* Brand lockup */
    .mt-brand {
        display: flex;
        align-items: center;
        gap: var(--s-12);
        padding: var(--s-4) var(--s-8) var(--s-24) var(--s-8);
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

    /* Top bar chip */
    .mt-topbar-meta {
        display: flex;
        justify-content: flex-end;
        align-items: center;
        margin-bottom: var(--s-16);
    }
    .mt-demo-chip {
        display: inline-flex;
        align-items: center;
        padding: var(--s-4) var(--s-12);
        border-radius: var(--r-8);
        background-color: var(--mt-surface-chip);
        color: var(--mt-ink-secondary);
        font-size: 12px;
        line-height: 16px;
        font-weight: 400;
    }

    /* Page heading */
    .mt-hero-wrap {
        max-width: 680px;
        margin-bottom: var(--s-24);
    }
    .mt-page-title {
        font-size: 36px;
        line-height: 40px;
        font-weight: 600;
        color: var(--mt-ink-primary);
        text-wrap: balance;
        margin: var(--s-0) var(--s-0) var(--s-4) var(--s-0);
    }
    .mt-page-sub {
        font-size: 14px;
        line-height: 20px;
        font-weight: 400;
        color: var(--mt-ink-subtle);
        text-wrap: pretty;
        margin: var(--s-0);
    }

    /* Section head */
    .mt-section-head {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        margin: var(--s-24) var(--s-0) var(--s-12) var(--s-0);
        gap: var(--s-12);
    }
    .mt-section-title {
        font-size: 20px;
        line-height: 28px;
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
        padding: var(--s-24);
        margin-bottom: var(--s-16);
    }
    .mt-stat-card {
        background-color: var(--mt-surface-card);
        border: 1px solid var(--mt-border-card);
        border-radius: var(--r-16);
        padding: var(--s-24);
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
        margin-bottom: var(--s-8);
    }
    .mt-stat-value {
        font-size: 36px;
        line-height: 40px;
        font-weight: 600;
        color: var(--mt-ink-primary);
        font-variant-numeric: tabular-nums;
        margin-bottom: var(--s-4);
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
        padding: var(--s-12);
    }

    /* Full 1px divider bar (never single-side card borders) */
    .mt-rule {
        height: 1px;
        width: 100%;
        background-color: var(--mt-border-card);
        margin: var(--s-0);
    }
    .mt-rule-strong {
        height: 1px;
        width: 100%;
        background-color: var(--mt-border-input);
        margin: var(--s-0);
    }

    /* Risk badges (pill radius, icon + word, semantic color) */
    .mt-risk {
        display: inline-flex;
        align-items: center;
        gap: var(--s-4);
        padding: var(--s-4) var(--s-12);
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
        padding: var(--s-4) var(--s-12);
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
        gap: var(--s-8);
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
        gap: var(--s-16);
        padding: var(--s-16) var(--s-24);
        border-radius: var(--r-16);
        background-color: var(--mt-surface-card);
        margin: var(--s-0) var(--s-0) var(--s-16) var(--s-0);
    }
    .mt-hint-info {
        border: 1px solid var(--mt-primary);
    }
    .mt-hint-success {
        border: 1px solid var(--mt-risk-low);
    }
    .mt-hint-icon {
        width: 40px;
        height: 40px;
        border-radius: var(--r-8);
        flex-shrink: 0;
        display: inline-flex;
        align-items: center;
        justify-content: center;
    }
    .mt-hint-icon-info {
        background-color: var(--mt-primary);
    }
    .mt-hint-icon-success {
        background-color: var(--mt-risk-low);
    }
    .mt-hint-title {
        font-size: 18px;
        line-height: 28px;
        font-weight: 600;
        margin: var(--s-0);
        color: var(--mt-ink-primary);
    }
    .mt-hint-sub {
        font-size: 14px;
        line-height: 20px;
        font-weight: 400;
        margin: var(--s-0);
        color: var(--mt-ink-secondary);
    }

    /* Reason list */
    .mt-reason-list {
        list-style: none;
        padding: var(--s-0);
        margin: var(--s-0);
        display: flex;
        flex-direction: column;
        gap: var(--s-12);
    }
    .mt-reason-item {
        display: flex;
        align-items: flex-start;
        gap: var(--s-8);
        font-size: 14px;
        line-height: 20px;
        font-weight: 400;
        color: var(--mt-ink-primary);
    }

    /* Footer */
    .mt-footer {
        margin-top: var(--s-32);
        padding-top: var(--s-16);
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: var(--s-8);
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
        font-family: var(--font-ui);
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
        font-family: var(--font-ui);
        font-size: 14px;
        line-height: 20px;
        font-weight: 600;
        padding: var(--s-8) var(--s-12);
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
        padding: var(--s-24);
    }

    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
            transition-duration: 0.01ms !important;
            animation-duration: 0.01ms !important;
        }
    }
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)
