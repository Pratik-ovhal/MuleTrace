"""MuleTrace UI theme — calm, forensic ledger palette (zero external CDN calls).

Neutral Ink ramp with quiet hairline borders (8% ink), 4px spacing grid,
weights 400/500/600 only, tabular figures, and one easing curve.
"""

from __future__ import annotations

import streamlit as st

COLORS = {
    # Navigation rail (deep slate-ink)
    "navy": "#101522",
    "navy_raised": "#1A2133",
    "on_navy": "#EEF1F6",
    "sidebar_muted": "#9099AD",
    "sidebar_hairline": "rgba(238, 241, 246, 0.08)",
    # Neutral light canvas & surfaces
    "bg": "#F6F7F8",
    "surface": "#FFFFFF",
    "surface_variant": "#F0F2F5",
    "hairline": "rgba(16, 21, 34, 0.08)",
    "hairline_strong": "rgba(16, 21, 34, 0.14)",
    # Three text roles
    "text_primary": "#111827",
    "text_secondary": "#4B5565",
    "text_muted": "#6B7487",
    # Brand accent & toned semantic colors
    "action_green": "#1A7346",
    "safe_container": "#ECF5F0",
    "on_safe_container": "#145334",
    "gold": "#9A7418",
    "gold_container": "#FBF5E6",
    "on_gold_container": "#61480B",
    "risk_high": "#B9382C",
    "risk_high_container": "#FBEFED",
    "on_risk_high_container": "#7A2018",
    "risk_medium": "#B87514",
    "risk_medium_container": "#FDF5E7",
    "on_risk_medium_container": "#6E450A",
    # Graph roles
    "outline": "#7A8396",
    "outline_variant": "#E3E6EC",
    "victim_fill": "#EBF2FC",
    "victim_stroke": "#2C5FB8",
    "device_fill": "#E9F6F5",
    "device_stroke": "#167A73",
    # Backwards-compat aliases used across modules
    "on_navy_alias": "#FFFFFF",
    "sidebar_active": "#1A2133",
    "on_surface_variant": "#4B5565",
}


def inject_theme() -> None:
    """Inject refined, calm CSS into Streamlit."""
    css = f"""
    <style>
    /* Global reset & typography */
    html, body, [class*="css"] {{
        font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        color: {COLORS["text_primary"]};
        -webkit-font-smoothing: antialiased;
    }}
    .stApp {{
        background-color: {COLORS["bg"]};
    }}
    .block-container {{
        padding: 20px 28px 28px 28px;
        max-width: 1480px;
    }}
    header[data-testid="stHeader"] {{
        background: transparent;
        height: 36px;
    }}
    code, .mt-mono {{
        font-family: "Source Code Pro", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
        font-variant-numeric: tabular-nums;
    }}

    /* Quiet deep slate-ink sidebar */
    section[data-testid="stSidebar"] {{
        background-color: {COLORS["navy"]};
        border-right: 1px solid {COLORS["sidebar_hairline"]};
        width: 248px !important;
        min-width: 248px !important;
    }}
    section[data-testid="stSidebar"] > div:first-child {{
        padding: 16px 12px;
    }}
    section[data-testid="stSidebar"] [data-testid="stSidebarNav"] {{
        padding-top: 4px;
    }}
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {{
        border-radius: 8px;
        margin: 2px 0;
        padding: 8px 12px;
        min-height: 36px;
        transition: background-color 140ms cubic-bezier(0.22, 1, 0.36, 1),
                    color 140ms cubic-bezier(0.22, 1, 0.36, 1);
    }}
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] span {{
        color: {COLORS["sidebar_muted"]} !important;
        font-weight: 500;
        font-size: 14px;
        line-height: 20px;
    }}
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] svg {{
        color: {COLORS["sidebar_muted"]} !important;
        width: 16px;
        height: 16px;
    }}
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover {{
        background-color: rgba(238, 241, 246, 0.05);
    }}
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover span {{
        color: {COLORS["on_navy"]} !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {{
        background-color: {COLORS["navy_raised"]};
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.06);
    }}
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] span,
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] svg {{
        color: {COLORS["on_navy"]} !important;
    }}
    section[data-testid="stSidebar"] hr {{
        border-color: {COLORS["sidebar_hairline"]};
    }}

    /* Brand lockup */
    .mt-brand {{
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 4px 8px 16px 8px;
        border-bottom: 1px solid {COLORS["sidebar_hairline"]};
        margin-bottom: 12px;
    }}
    .mt-brand-title {{
        font-size: 16px;
        font-weight: 600;
        line-height: 1.15;
        letter-spacing: -0.01em;
        color: {COLORS["on_navy"]};
    }}
    .mt-brand-sub {{
        font-size: 12px;
        font-weight: 400;
        color: {COLORS["sidebar_muted"]};
        line-height: 16px;
    }}
    .mt-sidebar-footer {{
        margin-top: 24px;
        padding: 16px 8px 0 8px;
        border-top: 1px solid {COLORS["sidebar_hairline"]};
        font-size: 12px;
        line-height: 18px;
        color: {COLORS["sidebar_muted"]};
    }}
    .mt-sidebar-count {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 8px 0 12px 0;
        margin-bottom: 8px;
        border-bottom: 1px solid {COLORS["sidebar_hairline"]};
        font-size: 12px;
        color: {COLORS["sidebar_muted"]};
    }}
    .mt-sidebar-count strong {{
        font-family: "Source Code Pro", ui-monospace, monospace;
        font-weight: 500;
        font-variant-numeric: tabular-nums;
        color: {COLORS["on_navy"]};
    }}

    /* Quiet top bar metadata */
    .mt-topbar-meta {{
        display: flex;
        justify-content: flex-end;
        align-items: center;
        gap: 8px;
        margin-bottom: 4px;
        font-size: 12px;
        color: {COLORS["text_muted"]};
        white-space: nowrap;
    }}
    .mt-status-dot {{
        width: 6px;
        height: 6px;
        border-radius: 9999px;
        background: {COLORS["action_green"]};
        display: inline-block;
        flex-shrink: 0;
    }}

    /* Page headings — hierarchy by size & color, not heavy bold */
    .mt-page-title {{
        font-size: 28px;
        font-weight: 500;
        line-height: 1.2;
        letter-spacing: -0.02em;
        color: {COLORS["text_primary"]};
        margin: 8px 0 4px 0;
    }}
    .mt-page-sub {{
        font-size: 14px;
        font-weight: 400;
        line-height: 20px;
        color: {COLORS["text_secondary"]};
        margin: 0 0 20px 0;
    }}
    .mt-section-head {{
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        margin: 20px 0 12px 0;
        gap: 12px;
    }}
    .mt-section-title {{
        font-size: 16px;
        font-weight: 500;
        line-height: 22px;
        color: {COLORS["text_primary"]};
    }}
    .mt-section-meta {{
        font-size: 12px;
        font-weight: 400;
        color: {COLORS["text_muted"]};
        font-variant-numeric: tabular-nums;
    }}

    /* Surfaces — quiet hairline border, tiny neutral shadow */
    .mt-card {{
        background: {COLORS["surface"]};
        border: 1px solid {COLORS["hairline"]};
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 1px 2px rgba(16, 21, 34, 0.04);
        margin-bottom: 12px;
    }}
    .mt-stat-card {{
        background: {COLORS["surface"]};
        border: 1px solid {COLORS["hairline"]};
        border-radius: 12px;
        padding: 16px 20px;
        box-shadow: 0 1px 2px rgba(16, 21, 34, 0.03);
        min-height: 108px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }}
    .mt-stat-label {{
        font-size: 12px;
        font-weight: 500;
        line-height: 16px;
        color: {COLORS["text_muted"]};
        margin-bottom: 8px;
    }}
    .mt-stat-value {{
        font-size: 28px;
        font-weight: 500;
        line-height: 1.1;
        letter-spacing: -0.02em;
        color: {COLORS["text_primary"]};
        font-variant-numeric: tabular-nums;
        margin-bottom: 4px;
    }}
    .mt-stat-sub {{
        font-size: 12px;
        font-weight: 400;
        line-height: 16px;
        color: {COLORS["text_muted"]};
    }}

    /* Quiet semantic tags — dot + text, no thick borders */
    .mt-risk {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 12px;
        font-weight: 500;
        line-height: 18px;
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
    }}
    .mt-risk-dot {{
        width: 6px;
        height: 6px;
        border-radius: 9999px;
        flex-shrink: 0;
    }}
    .mt-risk-high {{
        background: {COLORS["risk_high_container"]};
        color: {COLORS["on_risk_high_container"]};
    }}
    .mt-risk-medium {{
        background: {COLORS["risk_medium_container"]};
        color: {COLORS["on_risk_medium_container"]};
    }}
    .mt-risk-low {{
        background: {COLORS["safe_container"]};
        color: {COLORS["on_safe_container"]};
    }}
    .mt-tag-muted {{
        display: inline-flex;
        align-items: center;
        padding: 2px 8px;
        border-radius: 6px;
        background: {COLORS["surface_variant"]};
        color: {COLORS["text_secondary"]};
        font-size: 12px;
        font-weight: 500;
        line-height: 18px;
        white-space: nowrap;
    }}

    /* Horizontal score bar */
    .mt-bar-wrap {{
        display: flex;
        align-items: center;
        gap: 8px;
    }}
    .mt-bar-track {{
        width: 64px;
        height: 4px;
        border-radius: 9999px;
        background: {COLORS["surface_variant"]};
        overflow: hidden;
        flex-shrink: 0;
    }}
    .mt-bar-fill {{
        height: 100%;
        border-radius: 9999px;
    }}

    /* Crisp ledger tables */
    .mt-table {{
        width: 100%;
        border-collapse: collapse;
        font-size: 13px;
    }}
    .mt-table th {{
        text-align: left;
        padding: 8px 12px;
        color: {COLORS["text_muted"]};
        font-size: 12px;
        font-weight: 500;
        border-bottom: 1px solid {COLORS["hairline_strong"]};
        white-space: nowrap;
    }}
    .mt-table td {{
        padding: 12px 12px;
        border-bottom: 1px solid {COLORS["hairline"]};
        color: {COLORS["text_primary"]};
        vertical-align: middle;
    }}
    .mt-table tbody tr:last-child td {{
        border-bottom: none;
    }}
    .mt-table tbody tr:hover td {{
        background: {COLORS["bg"]};
    }}

    /* Reason list */
    .mt-reason-list {{
        list-style: none;
        padding: 0;
        margin: 0;
        display: flex;
        flex-direction: column;
        gap: 12px;
    }}
    .mt-reason-item {{
        display: flex;
        align-items: flex-start;
        gap: 10px;
        font-size: 13px;
        line-height: 20px;
        color: {COLORS["text_primary"]};
    }}
    .mt-reason-dot {{
        width: 6px;
        height: 6px;
        border-radius: 9999px;
        margin-top: 7px;
        flex-shrink: 0;
    }}

    /* Ledger row separator */
    .mt-rule {{
        height: 1px;
        background: {COLORS["hairline"]};
        margin: 0;
    }}

    /* Mandatory compliance footer */
    .mt-footer {{
        margin-top: 32px;
        padding: 16px 0 0 0;
        border-top: 1px solid {COLORS["hairline"]};
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: 8px;
        font-size: 12px;
        color: {COLORS["text_muted"]};
    }}

    /* Streamlit native controls polish */
    div[data-testid="stTextInput"] input {{
        border-radius: 8px;
        border-color: {COLORS["hairline_strong"]};
        background-color: {COLORS["surface"]};
        font-size: 13px;
        min-height: 36px;
    }}
    div[data-testid="stTextInput"] input:focus {{
        border-color: {COLORS["navy"]};
        box-shadow: 0 0 0 1px {COLORS["navy"]};
    }}
    div.stButton > button {{
        border-radius: 8px;
        font-size: 13px;
        font-weight: 500;
        min-height: 36px;
        padding: 0 14px;
        transition: background-color 140ms cubic-bezier(0.22, 1, 0.36, 1),
                    border-color 140ms cubic-bezier(0.22, 1, 0.36, 1),
                    transform 120ms cubic-bezier(0.22, 1, 0.36, 1);
    }}
    div.stButton > button:active {{
        transform: scale(0.98);
    }}
    div.stButton > button[kind="primary"] {{
        background-color: {COLORS["navy"]};
        border-color: {COLORS["navy"]};
        color: #FFFFFF;
    }}
    div.stButton > button[kind="primary"]:hover {{
        background-color: #1E273B;
        border-color: #1E273B;
    }}
    div.stButton > button[kind="secondary"] {{
        background-color: {COLORS["surface"]};
        border-color: {COLORS["hairline_strong"]};
        color: {COLORS["text_primary"]};
    }}
    div.stButton > button[kind="secondary"]:hover {{
        background-color: {COLORS["surface_variant"]};
    }}
    div[data-testid="stDownloadButton"] > button {{
        border-radius: 8px;
        font-size: 13px;
        font-weight: 500;
        min-height: 36px;
        background-color: {COLORS["surface"]};
        border-color: {COLORS["hairline_strong"]};
        color: {COLORS["text_primary"]};
    }}
    div[data-testid="stDownloadButton"] > button:hover {{
        background-color: {COLORS["surface_variant"]};
    }}
    div[data-testid="stForm"] {{
        background: {COLORS["surface"]};
        border: 1px solid {COLORS["hairline"]};
        border-radius: 12px;
        padding: 16px;
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)
