"""Stitch-aligned CSS theme injection for MuleTrace (PLAN.md Section 2 & DESIGN_NOTES.md).

Uses local system font stacks so the app makes zero external network calls at runtime.
"""

from __future__ import annotations

import streamlit as st

COLORS = {
    "navy": "#12172B",
    "on_navy": "#FFFFFF",
    "sidebar_active": "#2B2F45",
    "sidebar_muted": "#A6AAC4",
    "action_green": "#1F8A3F",
    "safe_container": "#E6F5EA",
    "on_safe_container": "#003913",
    "gold": "#C9A227",
    "gold_container": "#FFEFCE",
    "on_gold_container": "#3D2E00",
    "risk_high": "#D9402B",
    "risk_high_container": "#FFEDEA",
    "on_risk_high_container": "#690005",
    "risk_medium": "#E8A33D",
    "risk_medium_container": "#FFF4DF",
    "on_risk_medium_container": "#3D2E00",
    "bg": "#F4F5F8",
    "surface": "#FFFFFF",
    "surface_variant": "#F0F1F4",
    "on_surface_variant": "#44474A",
    "outline": "#75777A",
    "outline_variant": "#E1E2E5",
    "victim_fill": "#DBEAFE",
    "victim_stroke": "#2563EB",
    "device_fill": "#CCFBF1",
    "device_stroke": "#0D9488",
}


def inject_theme() -> None:
    """Inject custom CSS matching the Google Stitch MuleTrace design system."""
    css = f"""
    <style>
    /* Global canvas & typography */
    html, body, [class*="css"] {{
        font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        color: {COLORS["navy"]};
    }}
    .stApp {{
        background-color: {COLORS["bg"]};
    }}
    .block-container {{
        padding-top: 1.25rem;
        padding-bottom: 1.5rem;
        padding-left: 1.75rem;
        padding-right: 1.75rem;
        max-width: 1440px;
    }}
    header[data-testid="stHeader"] {{
        background: transparent;
        height: 2.2rem;
    }}
    code, .mt-mono {{
        font-family: "Source Code Pro", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
        font-variant-numeric: tabular-nums;
    }}

    /* Persistent deep navy sidebar */
    section[data-testid="stSidebar"] {{
        background-color: {COLORS["navy"]};
        border-right: 1px solid {COLORS["sidebar_active"]};
        width: 250px !important;
        min-width: 250px !important;
    }}
    section[data-testid="stSidebar"] * {{
        color: {COLORS["on_navy"]};
    }}
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {{
        border-radius: 8px;
        margin: 2px 8px;
        padding: 8px 12px;
        color: {COLORS["sidebar_muted"]} !important;
        transition: background-color 100ms ease-out;
    }}
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] span {{
        color: {COLORS["sidebar_muted"]} !important;
        font-weight: 600;
        font-size: 14px;
    }}
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover {{
        background-color: {COLORS["sidebar_active"]};
    }}
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {{
        background-color: {COLORS["sidebar_active"]};
    }}
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] span {{
        color: {COLORS["on_navy"]} !important;
    }}
    section[data-testid="stSidebar"] hr {{
        border-color: {COLORS["sidebar_active"]};
    }}

    /* Sidebar brand block */
    .mt-brand {{
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 6px 8px 14px 8px;
        border-bottom: 1px solid {COLORS["sidebar_active"]};
        margin-bottom: 10px;
    }}
    .mt-brand-icon {{
        width: 34px;
        height: 34px;
        border-radius: 8px;
        background: {COLORS["sidebar_active"]};
        color: {COLORS["gold"]} !important;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-weight: 700;
        font-size: 16px;
        flex-shrink: 0;
    }}
    .mt-brand-title {{
        font-size: 18px;
        font-weight: 700;
        line-height: 1.15;
        color: {COLORS["on_navy"]};
    }}
    .mt-brand-sub {{
        font-size: 12px;
        font-weight: 500;
        color: {COLORS["sidebar_muted"]} !important;
    }}
    .mt-sidebar-footer {{
        margin-top: 24px;
        padding: 12px 8px 0 8px;
        border-top: 1px solid {COLORS["sidebar_active"]};
        font-size: 12px;
        line-height: 1.45;
    }}
    .mt-sidebar-footer .muted {{
        color: {COLORS["sidebar_muted"]} !important;
    }}

    /* Top bar pill */
    .mt-synth-pill {{
        display: inline-flex;
        align-items: center;
        gap: 7px;
        background: {COLORS["surface_variant"]};
        border: 1px solid {COLORS["outline_variant"]};
        border-radius: 9999px;
        padding: 5px 12px;
        font-size: 12px;
        font-weight: 600;
        color: {COLORS["on_surface_variant"]};
        white-space: nowrap;
        float: right;
        margin-top: 4px;
    }}
    .mt-dot-green {{
        width: 8px;
        height: 8px;
        border-radius: 9999px;
        background: {COLORS["action_green"]};
        display: inline-block;
    }}

    /* Headings */
    .mt-page-title {{
        font-size: 26px;
        font-weight: 700;
        letter-spacing: -0.3px;
        color: {COLORS["navy"]};
        margin: 0 0 2px 0;
    }}
    .mt-page-sub {{
        font-size: 14px;
        color: {COLORS["on_surface_variant"]};
        margin: 0 0 14px 0;
    }}

    /* Cards */
    .mt-card {{
        background: {COLORS["surface"]};
        border: 1px solid {COLORS["outline_variant"]};
        border-radius: 8px;
        padding: 16px;
        box-shadow: 0 1px 2px rgba(18, 23, 43, 0.04);
        margin-bottom: 12px;
    }}
    .mt-stat-label {{
        font-size: 12px;
        font-weight: 600;
        color: {COLORS["on_surface_variant"]};
        text-transform: uppercase;
        letter-spacing: 0.4px;
        margin-bottom: 6px;
    }}
    .mt-stat-value {{
        font-size: 32px;
        font-weight: 700;
        line-height: 1.15;
        color: {COLORS["navy"]};
        font-variant-numeric: tabular-nums;
        margin-bottom: 4px;
    }}
    .mt-stat-sub {{
        font-size: 13px;
        color: {COLORS["on_surface_variant"]};
    }}

    /* Risk badges (color + text + optional score) */
    .mt-badge {{
        display: inline-flex;
        align-items: center;
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 12px;
        font-weight: 600;
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
        border: 1px solid transparent;
    }}
    .mt-badge-high {{
        background: {COLORS["risk_high_container"]};
        color: {COLORS["on_risk_high_container"]};
        border-color: {COLORS["risk_high"]};
    }}
    .mt-badge-medium {{
        background: {COLORS["risk_medium_container"]};
        color: {COLORS["on_risk_medium_container"]};
        border-color: {COLORS["risk_medium"]};
    }}
    .mt-badge-low {{
        background: {COLORS["safe_container"]};
        color: {COLORS["on_safe_container"]};
        border-color: {COLORS["action_green"]};
    }}
    .mt-badge-neutral {{
        background: {COLORS["surface_variant"]};
        color: {COLORS["navy"]};
        border-color: {COLORS["outline_variant"]};
        border-radius: 9999px;
    }}
    .mt-badge-gold {{
        background: {COLORS["gold_container"]};
        color: {COLORS["on_gold_container"]};
        border-color: {COLORS["gold"]};
        border-radius: 9999px;
    }}

    /* Horizontal score bar */
    .mt-bar-wrap {{
        display: flex;
        align-items: center;
        gap: 8px;
    }}
    .mt-bar-track {{
        width: 72px;
        height: 8px;
        border-radius: 9999px;
        background: {COLORS["surface_variant"]};
        overflow: hidden;
        flex-shrink: 0;
    }}
    .mt-bar-fill {{
        height: 100%;
        border-radius: 9999px;
    }}

    /* Clean alert/review tables */
    .mt-table {{
        width: 100%;
        border-collapse: collapse;
        font-size: 13px;
    }}
    .mt-table th {{
        text-align: left;
        padding: 10px 12px;
        background: {COLORS["surface_variant"]};
        color: {COLORS["on_surface_variant"]};
        font-size: 12px;
        font-weight: 600;
        border-bottom: 1px solid {COLORS["outline_variant"]};
        white-space: nowrap;
    }}
    .mt-table td {{
        padding: 10px 12px;
        border-bottom: 1px solid {COLORS["outline_variant"]};
        color: {COLORS["navy"]};
        vertical-align: middle;
    }}
    .mt-table tr:hover td {{
        background: #F8F9FB;
    }}

    /* Reason list */
    .mt-reason-list {{
        list-style: none;
        padding: 0;
        margin: 0;
        display: flex;
        flex-direction: column;
        gap: 10px;
    }}
    .mt-reason-item {{
        display: flex;
        align-items: flex-start;
        gap: 8px;
        font-size: 13.5px;
        line-height: 1.4;
        color: {COLORS["navy"]};
    }}
    .mt-reason-dot {{
        width: 8px;
        height: 8px;
        border-radius: 9999px;
        margin-top: 5px;
        flex-shrink: 0;
    }}

    /* Mandatory footer */
    .mt-footer {{
        margin-top: 28px;
        padding: 12px 16px;
        background: {COLORS["surface"]};
        border-top: 1px solid {COLORS["outline_variant"]};
        border-radius: 0 0 8px 8px;
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: 8px;
        font-size: 12.5px;
        color: {COLORS["on_surface_variant"]};
    }}

    /* Primary action button styling */
    div.stButton > button[kind="primary"] {{
        background-color: {COLORS["action_green"]};
        border-color: {COLORS["action_green"]};
        color: #FFFFFF;
        font-weight: 600;
        border-radius: 8px;
    }}
    div.stButton > button[kind="secondary"] {{
        border-radius: 8px;
        border-color: {COLORS["outline_variant"]};
        font-weight: 600;
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)
