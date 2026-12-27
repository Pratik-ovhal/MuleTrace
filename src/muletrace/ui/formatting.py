"""Display formatting helpers for MuleTrace (INR, dates, and hyphen-free labels)."""

from __future__ import annotations

import pandas as pd

# Single internal-value -> display-label mapping (no hyphens in visible UI text).
DISPLAY_LABELS: dict[str, str] = {
    "rapid_pass_through": "Rapid pass through",
    "rapid pass-through": "Rapid pass through",
    "fan_in": "Fan in",
    "fan-in": "Fan in",
    "fan_out": "Fan out",
    "fan-out": "Fan out",
    "ring": "Money loop",
    "money_loop": "Money loop",
    "layering": "Layering",
    "shared_device": "Shared device",
    "new_account_burst": "New account burst",
    "night_activity": "Night activity",
    "round_amounts": "Round amounts",
    "linked high-risk peers": "Linked high risk peers",
    "linked_high_risk_peers": "Linked high risk peers",
    "normal_activity": "Normal activity",
    "elevated_activity": "Elevated activity",
    "hard_negative_busy_shop": "Busy shops",
    "hard_negative_payroll": "Employers paying many salaries",
    "hard_negative_landlord_forward": "Landlords forwarding rent",
    "hard_negative_family_device": "Family shared devices",
    "false-alert rate": "False alert rate",
    "false_alert_rate": "False alert rate",
    "pr-auc": "PR AUC",
    "pr_auc": "PR AUC",
    "high": "High",
    "medium": "Medium",
    "low": "Low",
}


def display_label(value: object) -> str:
    """Map an internal pattern, metric, or status key to a clean display label (no hyphens)."""
    raw = str(value or "").strip()
    if not raw:
        return ""
    key = raw.lower()
    if key in DISPLAY_LABELS:
        return DISPLAY_LABELS[key]
    return raw.replace("_", " ").replace("-", " ")


def format_timestamp(value: object, include_time: bool = True) -> str:
    """Format a timestamp string or datetime as '18 Feb 2025, 13:42' (display only)."""
    if value is None or str(value).strip() == "":
        return "—"
    try:
        dt = pd.to_datetime(value)
        if pd.isna(dt):
            return "—"
        if include_time:
            return dt.strftime("%d %b %Y, %H:%M")
        return dt.strftime("%d %b %Y")
    except Exception:
        return str(value)


def format_inr(amount: float | int, show_decimals: bool = False) -> str:
    """Format a number using Indian rupee grouping (e.g. 1485000 -> ₹14,85,000)."""
    val = float(amount)
    neg = val < 0
    val = abs(val)
    if show_decimals:
        whole_str, frac_str = f"{val:.2f}".split(".")
    else:
        whole_str = f"{int(round(val))}"
        frac_str = ""

    if len(whole_str) > 3:
        last3 = whole_str[-3:]
        rest = whole_str[:-3]
        groups = []
        while len(rest) > 2:
            groups.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.append(rest)
        grouped = ",".join(reversed(groups)) + "," + last3
    else:
        grouped = whole_str

    prefix = "-₹" if neg else "₹"
    return f"{prefix}{grouped}.{frac_str}" if show_decimals else f"{prefix}{grouped}"


def format_int(n: float | int) -> str:
    """Format integer with standard comma grouping."""
    return f"{int(n):,}"


def format_pct(value: float, decimals: int = 2) -> str:
    """Format a 0..1 ratio as a percentage string (e.g. 0.8966 -> 89.66%)."""
    return f"{float(value) * 100:.{decimals}f}%"


def format_minutes(minutes: float) -> str:
    """Human readable duration for holding time or hop gap."""
    m = float(minutes)
    if m >= 99999:
        return "—"
    if m < 60:
        return f"{int(round(m))} min"
    if m < 1440:
        return f"{m / 60:.1f} hr"
    return f"{m / 1440:.1f} d"
