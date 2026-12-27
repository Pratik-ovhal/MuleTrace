"""Indian financial and metric formatting helpers for MuleTrace."""

from __future__ import annotations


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
    """Human-readable duration for holding time / hop gap."""
    m = float(minutes)
    if m >= 99999:
        return "—"
    if m < 60:
        return f"{int(round(m))} min"
    if m < 1440:
        return f"{m / 60:.1f} hr"
    return f"{m / 1440:.1f} d"
