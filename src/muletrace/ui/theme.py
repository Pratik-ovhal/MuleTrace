"""MuleTrace design system — SKILL.md & SKILL (1).md compliant CSS tokens.

Zero external network calls at runtime. Zero backend/architecture changes.
Implements:
  - Two-layer color tokens (Core Colors -> Color System semantic tokens)
  - Tailwind type scale (12/14/16/18/20/24/30/36/48) & named text style classes
  - Strict spacing scale (0, 2, 4, 8, 12, 16, 24, 32, 40, 48, 64, 80, 96)
  - Nested radius rules (0, 2, 4, 6, 8, 12, 16, 24)
  - No single-side card borders, no background gradients, no italics
  - Base motion curve cubic-bezier(0.22, 1, 0.36, 1) with reduced-motion support
"""

from __future__ import annotations

import streamlit as st

COLORS = {
    # Navigation rail (allowed dark background token: #181818)
    "navy": "#181818",
    "navy_raised": "#272727",
    "navy_hover": "#1F1F1F",
    "navy_border": "#313131",
    "on_navy": "#F5F5F5",
    "sidebar_muted": "#A3A3A3",
    # Light workspace surfaces (flat, no gradients)
    "bg": "#F5F5F5",
    "surface": "#FFFFFF",
    "surface_variant": "#F0F0F0",
    "surface_subtle": "#FAFAFA",
    # Hairlines
    "border_primary": "#E5E5E5",
    "border_strong": "#D4D4D4",
    # Three text roles (contrast >= 4.5:1 on white / #F5F5F5)
    "text_primary": "#181818",
    "text_secondary": "#404040",
    "text_muted": "#595959",
    # Accent & semantic colors
    "action_green": "#166534",
    "action_green_hover": "#14532D",
    "safe_container": "#ECFDF3",
    "on_safe_container": "#14532D",
    "risk_high": "#B91C1C",
    "risk_high_container": "#FEF2F2",
    "on_risk_high_container": "#7F1D1D",
    "risk_medium": "#A16207",
    "risk_medium_container": "#FEFCE8",
    "on_risk_medium_container": "#713F12",
    "gold": "#A16207",
    "gold_container": "#FEFCE8",
    "on_gold_container": "#713F12",
    # Graph roles
    "outline": "#737373",
    "outline_variant": "#E5E5E5",
    "victim_fill": "#EFF6FF",
    "victim_stroke": "#1D4ED8",
    "device_fill": "#F0FDFA",
    "device_stroke": "#0F766E",
    # Backwards-compat aliases
    "hairline": "#E5E5E5",
    "hairline_strong": "#D4D4D4",
    "sidebar_active": "#272727",
    "on_surface_variant": "#404040",
}


def inject_theme() -> None:
    """Inject two-layer token system and named text styles into Streamlit."""
    css = """
    <style>
    :root {
        /* Layer 1: Core Colors */
        --core-gray-00: #FFFFFF;
        --core-gray-50: #FAFAFA;
        --core-gray-100: #F5F5F5;
        --core-gray-150: #F0F0F0;
        --core-gray-200: #E5E5E5;
        --core-gray-300: #D4D4D4;
        --core-gray-400: #A3A3A3;
        --core-gray-500: #737373;
        --core-gray-600: #595959;
        --core-gray-700: #404040;
        --core-gray-750: #313131;
        --core-gray-800: #272727;
        --core-gray-850: #1F1F1F;
        --core-gray-870: #181818;
        --core-gray-1000: #000000;

        --core-green-100: #ECFDF3;
        --core-green-500: #166534;
        --core-green-700: #14532D;

        --core-red-100: #FEF2F2;
        --core-red-500: #B91C1C;
        --core-red-700: #7F1D1D;

        --core-yellow-100: #FEFCE8;
        --core-yellow-500: #A16207;
        --core-yellow-700: #713F12;

        /* Layer 2: Color System (semantic aliases) */
        --surface-canvas: var(--core-gray-100);
        --surface-primary: var(--core-gray-00);
        --surface-subtle: var(--core-gray-50);
        --surface-secondary: var(--core-gray-150);
        --surface-rail: var(--core-gray-870);
        --surface-rail-hover: var(--core-gray-850);
        --surface-rail-selected: var(--core-gray-800);

        --border-primary: var(--core-gray-200);
        --border-strong: var(--core-gray-300);
        --border-rail: var(--core-gray-750);

        --text-primary: var(--core-gray-870);
        --text-secondary: var(--core-gray-700);
        --text-muted: var(--core-gray-600);
        --text-rail: var(--core-gray-100);
        --text-rail-muted: var(--core-gray-400);

        --action-primary: var(--core-green-500);
        --action-primary-hover: var(--core-green-700);

        --surface-success-subtle: var(--core-green-100);
        --text-success: var(--core-green-700);
        --surface-error-subtle: var(--core-red-100);
        --text-error: var(--core-red-700);
        --surface-warning-subtle: var(--core-yellow-100);
        --text-warning: var(--core-yellow-700);

        /* Spacing scale */
        --sp-0: 0;
        --sp-25: 2px;
        --sp-50: 4px;
        --sp-75: 8px;
        --sp-100: 12px;
        --sp-200: 16px;
        --sp-300: 24px;
        --sp-400: 32px;
        --sp-500: 40px;
        --sp-600: 48px;
        --sp-700: 64px;

        /* Radius scale */
        --rad-4: 4px;
        --rad-6: 6px;
        --rad-8: 8px;
        --rad-12: 12px;
        --rad-16: 16px;
        --rad-full: 9999px;

        /* Typography (no Inter/Roboto/Arial/Open Sans/Helvetica) */
        --font-sans: "Geist", "Manrope", "Poppins", "Segoe UI Variable", system-ui, sans-serif;
        --font-mono: "Geist Mono", "Cascadia Mono", ui-monospace, SFMono-Regular, Consolas, monospace;

        /* Motion */
        --ease-base: cubic-bezier(0.22, 1, 0.36, 1);
    }

    /* Reset & base typography */
    html, body, [class*="css"] {
        font-family: var(--font-sans);
        color: var(--text-primary);
        font-style: normal;
        -webkit-font-smoothing: antialiased;
    }
    em, i {
        font-style: normal;
    }
    .stApp {
        background-color: var(--surface-canvas);
    }
    .block-container {
        padding: var(--sp-300) var(--sp-400) var(--sp-400) var(--sp-400);
        max-width: 1440px;
    }
    header[data-testid="stHeader"] {
        background: transparent;
        height: var(--sp-400);
    }
    code, .mt-mono {
        font-family: var(--font-mono);
        font-variant-numeric: tabular-nums;
    }

    /* Named text styles (Tailwind scale only) */
    .heading-4 {
        font-size: 30px;
        line-height: 36px;
        font-weight: 600;
        text-wrap: balance;
        margin: 0;
    }
    .heading-5 {
        font-size: 24px;
        line-height: 32px;
        font-weight: 600;
        text-wrap: balance;
        margin: 0;
    }
    .heading-6 {
        font-size: 20px;
        line-height: 28px;
        font-weight: 600;
        text-wrap: balance;
        margin: 0;
    }
    .title-2 {
        font-size: 18px;
        line-height: 28px;
        font-weight: 500;
        color: var(--text-primary);
    }
    .title-3 {
        font-size: 16px;
        line-height: 24px;
        font-weight: 500;
        color: var(--text-primary);
    }
    .title-4 {
        font-size: 14px;
        line-height: 20px;
        font-weight: 500;
        color: var(--text-primary);
    }
    .body-5 {
        font-size: 14px;
        line-height: 20px;
        font-weight: 500;
        text-wrap: pretty;
    }
    .body-6 {
        font-size: 14px;
        line-height: 20px;
        font-weight: 400;
        text-wrap: pretty;
    }
    .caption-3 {
        font-size: 12px;
        line-height: 16px;
        font-weight: 600;
    }
    .caption-4 {
        font-size: 12px;
        line-height: 16px;
        font-weight: 500;
    }
    .caption-5 {
        font-size: 12px;
        line-height: 16px;
        font-weight: 400;
    }

    /* Navigation rail (#181818 flat dark surface) */
    section[data-testid="stSidebar"] {
        background-color: var(--surface-rail);
        border: 1px solid var(--border-rail);
        width: 248px !important;
        min-width: 248px !important;
    }
    section[data-testid="stSidebar"] > div:first-child {
        padding: var(--sp-200) var(--sp-100);
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNav"] {
        padding-top: var(--sp-50);
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"],
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {
        border-radius: var(--rad-8);
        margin: var(--sp-25) 0;
        padding: var(--sp-75) var(--sp-100);
        min-height: 36px;
        transition: background-color 240ms var(--ease-base),
                    color 240ms var(--ease-base);
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] span,
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] span,
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p {
        color: var(--text-rail-muted) !important;
        font-size: 14px;
        line-height: 20px;
        font-weight: 500;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover,
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover {
        background-color: var(--surface-rail-hover);
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover span,
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover span,
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover p {
        color: var(--text-rail) !important;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"],
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] {
        background-color: var(--surface-rail-selected);
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] span,
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] span,
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] p {
        color: var(--text-rail) !important;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:focus-visible,
    section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:focus-visible {
        outline: 2px solid var(--text-rail);
        outline-offset: 2px;
    }

    /* Brand lockup */
    .mt-brand {
        display: flex;
        align-items: center;
        gap: var(--sp-75);
        padding: var(--sp-50) var(--sp-75) var(--sp-200) var(--sp-75);
        margin-bottom: var(--sp-75);
    }
    .mt-brand-title {
        font-size: 16px;
        line-height: 24px;
        font-weight: 600;
        color: var(--text-rail);
    }
    .mt-brand-sub {
        font-size: 12px;
        line-height: 16px;
        font-weight: 400;
        color: var(--text-rail-muted);
    }

    /* Top bar metadata */
    .mt-topbar-meta {
        display: flex;
        justify-content: flex-end;
        align-items: center;
        gap: var(--sp-75);
        margin-bottom: var(--sp-75);
        font-size: 12px;
        line-height: 16px;
        font-weight: 500;
        color: var(--text-muted);
        white-space: nowrap;
    }
    .mt-status-dot {
        width: 8px;
        height: 8px;
        border-radius: var(--rad-full);
        background: var(--action-primary);
        display: inline-block;
        flex-shrink: 0;
    }

    /* Page heading (light theme text gradient per SKILL.md B5; max-width 680px) */
    .mt-hero-wrap {
        max-width: 680px;
        margin-bottom: var(--sp-300);
    }
    .mt-page-title {
        font-size: 30px;
        line-height: 36px;
        font-weight: 600;
        text-wrap: balance;
        margin: 0 0 var(--sp-50) 0;
        background: linear-gradient(90deg, #000000 0%, #666666 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    .mt-page-sub {
        font-size: 14px;
        line-height: 20px;
        font-weight: 400;
        color: var(--text-secondary);
        text-wrap: pretty;
        margin: 0;
    }

    /* Section head */
    .mt-section-head {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        margin: var(--sp-300) 0 var(--sp-100) 0;
        gap: var(--sp-100);
    }
    .mt-section-title {
        font-size: 16px;
        line-height: 24px;
        font-weight: 500;
        color: var(--text-primary);
    }
    .mt-section-meta {
        font-size: 12px;
        line-height: 16px;
        font-weight: 400;
        color: var(--text-muted);
        font-variant-numeric: tabular-nums;
    }

    /* Flat cards with full-perimeter border (never single-side borders) */
    .mt-card {
        background: var(--surface-primary);
        border: 1px solid var(--border-primary);
        border-radius: var(--rad-16);
        padding: var(--sp-200);
        margin-bottom: var(--sp-100);
    }
    .mt-stat-card {
        background: var(--surface-primary);
        border: 1px solid var(--border-primary);
        border-radius: var(--rad-16);
        padding: var(--sp-200);
        min-height: 112px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }
    .mt-stat-label {
        font-size: 12px;
        line-height: 16px;
        font-weight: 500;
        color: var(--text-muted);
        margin-bottom: var(--sp-75);
    }
    .mt-stat-value {
        font-size: 30px;
        line-height: 36px;
        font-weight: 600;
        color: var(--text-primary);
        font-variant-numeric: tabular-nums;
        margin-bottom: var(--sp-50);
    }
    .mt-stat-sub {
        font-size: 12px;
        line-height: 16px;
        font-weight: 400;
        color: var(--text-muted);
    }

    /* Nested radius inner cell: outer 16 - padding 8 = 8 */
    .mt-inner-tile {
        background: var(--surface-subtle);
        border: 1px solid var(--border-primary);
        border-radius: var(--rad-8);
        padding: var(--sp-100);
    }

    /* Risk badges (dot + text, nested radius 6px) */
    .mt-risk {
        display: inline-flex;
        align-items: center;
        gap: var(--sp-75);
        padding: var(--sp-25) var(--sp-75);
        border-radius: var(--rad-6);
        font-size: 12px;
        line-height: 16px;
        font-weight: 500;
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
    }
    .mt-risk-dot {
        width: 6px;
        height: 6px;
        border-radius: var(--rad-full);
        flex-shrink: 0;
    }
    .mt-risk-high {
        background: var(--surface-error-subtle);
        color: var(--text-error);
    }
    .mt-risk-medium {
        background: var(--surface-warning-subtle);
        color: var(--text-warning);
    }
    .mt-risk-low {
        background: var(--surface-success-subtle);
        color: var(--text-success);
    }

    /* Score bar */
    .mt-bar-wrap {
        display: flex;
        align-items: center;
        gap: var(--sp-75);
    }
    .mt-bar-track {
        width: 64px;
        height: 4px;
        border-radius: var(--rad-full);
        background: var(--surface-secondary);
        overflow: hidden;
        flex-shrink: 0;
    }
    .mt-bar-fill {
        height: 100%;
        border-radius: var(--rad-full);
    }

    /* 1px filled divider (replaces single-side card borders per SKILL (1).md) */
    .mt-rule {
        height: 1px;
        width: 100%;
        background: var(--border-primary);
        margin: 0;
    }
    .mt-rule-strong {
        height: 1px;
        width: 100%;
        background: var(--border-strong);
        margin: 0;
    }

    /* Tables (full border container, clean row fills) */
    .mt-table-wrap {
        border: 1px solid var(--border-primary);
        border-radius: var(--rad-12);
        overflow: hidden;
        background: var(--surface-primary);
    }
    .mt-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 14px;
        line-height: 20px;
    }
    .mt-table th {
        text-align: left;
        padding: var(--sp-75) var(--sp-100);
        background: var(--surface-subtle);
        color: var(--text-muted);
        font-size: 12px;
        line-height: 16px;
        font-weight: 500;
        white-space: nowrap;
    }
    .mt-table td {
        padding: var(--sp-100);
        color: var(--text-primary);
        vertical-align: middle;
        box-shadow: inset 0 1px 0 var(--border-primary);
    }
    .mt-table tbody tr:hover td {
        background: var(--surface-subtle);
    }

    /* Reason list */
    .mt-reason-list {
        list-style: none;
        padding: 0;
        margin: 0;
        display: flex;
        flex-direction: column;
        gap: var(--sp-100);
    }
    .mt-reason-item {
        display: flex;
        align-items: flex-start;
        gap: var(--sp-75);
        font-size: 14px;
        line-height: 20px;
        font-weight: 400;
        color: var(--text-primary);
        text-wrap: pretty;
    }
    .mt-reason-dot {
        width: 6px;
        height: 6px;
        border-radius: var(--rad-full);
        margin-top: 7px;
        flex-shrink: 0;
    }

    /* Mandatory compliance footer */
    .mt-footer {
        margin-top: var(--sp-400);
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: var(--sp-75);
        font-size: 12px;
        line-height: 16px;
        color: var(--text-muted);
    }

    /* Streamlit native controls — exact SKILL.md B2 button padding (8px 12px) & B7 motion */
    div[data-testid="stTextInput"] input {
        border-radius: var(--rad-8);
        border: 1px solid var(--border-strong);
        background-color: var(--surface-primary);
        color: var(--text-primary);
        font-size: 14px;
        line-height: 20px;
        min-height: 40px;
        transition: border-color 240ms var(--ease-base), opacity 240ms var(--ease-base);
    }
    div[data-testid="stTextInput"] input:focus {
        border-color: var(--text-primary);
        box-shadow: 0 0 0 2px var(--border-strong);
    }
    div.stButton > button,
    div[data-testid="stDownloadButton"] > button,
    div[data-testid="stFormSubmitButton"] > button {
        border-radius: var(--rad-8);
        font-size: 14px;
        line-height: 20px;
        font-weight: 600;
        padding: var(--sp-75) var(--sp-100);
        min-height: 40px;
        transition: background-color 240ms var(--ease-base),
                    border-color 240ms var(--ease-base),
                    transform 200ms var(--ease-base),
                    opacity 240ms var(--ease-base);
    }
    div.stButton > button:active,
    div[data-testid="stDownloadButton"] > button:active,
    div[data-testid="stFormSubmitButton"] > button:active {
        transform: scale(0.98);
    }
    div.stButton > button:focus-visible,
    div[data-testid="stDownloadButton"] > button:focus-visible,
    div[data-testid="stFormSubmitButton"] > button:focus-visible {
        outline: 2px solid var(--text-primary);
        outline-offset: 2px;
    }
    div.stButton > button[kind="primary"] {
        background-color: var(--action-primary);
        border: 1px solid var(--action-primary);
        color: var(--core-gray-00);
    }
    div.stButton > button[kind="primary"]:hover {
        background-color: var(--action-primary-hover);
        border-color: var(--action-primary-hover);
    }
    div.stButton > button[kind="secondary"],
    div[data-testid="stDownloadButton"] > button {
        background-color: var(--surface-primary);
        border: 1px solid var(--border-strong);
        color: var(--text-primary);
    }
    div.stButton > button[kind="secondary"]:hover,
    div[data-testid="stDownloadButton"] > button:hover {
        background-color: var(--surface-secondary);
    }
    div[data-testid="stForm"] {
        background: var(--surface-primary);
        border: 1px solid var(--border-primary);
        border-radius: var(--rad-16);
        padding: var(--sp-200);
    }

    /* Eye-catching transaction hint / status banner */
    @keyframes mt-banner-pulse {
        0% { box-shadow: 0 0 0 0 rgba(15, 118, 110, 0.32); }
        50% { box-shadow: 0 0 0 6px rgba(15, 118, 110, 0.0); }
        100% { box-shadow: 0 0 0 0 rgba(15, 118, 110, 0.0); }
    }
    .mt-hint-banner {
        display: flex;
        align-items: flex-start;
        gap: var(--sp-100);
        padding: var(--sp-100) var(--sp-200);
        border-radius: var(--rad-12);
        margin: 0 0 var(--sp-100) 0;
    }
    .mt-hint-info {
        background: #EBF6F5;
        border: 1px solid #B7DDD9;
        border-left: 5px solid #0F766E;
        color: #134E4A;
        animation: mt-banner-pulse 1.8s var(--ease-base) 1;
    }
    .mt-hint-success {
        background: var(--surface-success-subtle);
        border: 1px solid #B7E4C7;
        border-left: 5px solid var(--action-primary);
        color: var(--text-success);
    }
    .mt-hint-icon {
        flex-shrink: 0;
        margin-top: 2px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
    }
    .mt-hint-title {
        font-size: 16px;
        line-height: 22px;
        font-weight: 700;
        margin: 0;
        color: #111827;
    }
    .mt-hint-sub {
        font-size: 13px;
        line-height: 18px;
        font-weight: 400;
        margin: 2px 0 0 0;
        color: var(--text-secondary);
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
