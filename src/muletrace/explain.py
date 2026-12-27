"""Plain-language explanation generator (PLAN.md Section 4.3).

Turns each account's top 3 rule signal contributions into natural sentences
containing real feature numbers. Never reads labels.csv and avoids forbidden words.
"""

from __future__ import annotations

from typing import Dict, List

import pandas as pd

SIGNAL_TO_PATTERN = {
    "fast_forward_share": "Rapid pass-through",
    "max_senders_2h": "Fan-in",
    "max_receivers_2h": "Fan-out",
    "in_cycle": "Ring",
    "chain_depth": "Layering",
    "shared_device_accounts": "Shared device",
    "new_burst": "New account burst",
    "night_share": "Night activity",
    "round_share": "Round amounts",
    "neighbor_risk": "Linked high-risk peers",
}

SIGNAL_COLUMNS = list(SIGNAL_TO_PATTERN.keys())


def _format_signal_sentence(signal: str, row: pd.Series) -> str:
    """Format a single signal contribution into a plain-language sentence with real numbers."""
    if signal == "fast_forward_share":
        pct = int(round(float(row["fast_forward_share"]) * 100))
        return f"Forwarded {pct}% of incoming money within 30 minutes"
    if signal == "max_senders_2h":
        cnt = int(row["max_senders_2h"])
        return f"Received money from {cnt} different senders within 2 hours"
    if signal == "max_receivers_2h":
        cnt = int(row["max_receivers_2h"])
        return f"Sent money to {cnt} different accounts within 2 hours"
    if signal == "in_cycle":
        return "Part of a circular money loop (3–4 accounts, transfers ≥ ₹2,000)"
    if signal == "chain_depth":
        depth = int(row["chain_depth"])
        return f"Part of a {depth}-hop rapid pass-through chain"
    if signal == "shared_device_accounts":
        cnt = int(row["shared_device_accounts"])
        noun = "account" if cnt == 1 else "accounts"
        return f"Shares a device with {cnt} other {noun}"
    if signal == "new_burst":
        days = int(round(float(row["account_age_days"])))
        txns = int(row["in_count"] + row["out_count"])
        return f"Account created {days} days before first activity with {txns} transactions"
    if signal == "night_share":
        pct = int(round(float(row["night_share"]) * 100))
        return f"Active heavily at night ({pct}% of transactions between midnight and 5 AM)"
    if signal == "round_share":
        pct = int(round(float(row["round_share"]) * 100))
        return f"{pct}% of transactions are exact multiples of ₹100"
    if signal == "neighbor_risk":
        nbr = int(round(float(row["neighbor_risk"])))
        return f"Connected to counterparties with mean risk score {nbr}/100"
    return f"Elevated signal: {signal}"


def _low_risk_reassurance(row: pd.Series) -> str:
    """Return a single reassuring sentence for a LOW-risk account."""
    fwd = float(row["forward_ratio"])
    med_min = float(row["passthrough_median_min"])
    if row["in_count"] > 0 and fwd < 0.4:
        kept_pct = int(round(max(0.0, 1.0 - fwd) * 100))
        return f"Retains {kept_pct}% of incoming money with no rapid pass-through pattern"
    if med_min >= 1440.0 and med_min < 99999.0:
        days = med_min / 1440.0
        return f"Normal holding pattern (median {days:.1f} days before outgoing transfer)"
    if row["shared_device_accounts"] == 0 and row["in_cycle"] == 0:
        return "Slow, regular payment activity with no shared devices or loops detected"
    return "Activity stays within typical patterns; no strong mule-like signals detected"


def generate_reasons(
    features: pd.DataFrame,
    scores: pd.DataFrame,
    contributions: pd.DataFrame,
    band_col: str = "band",
    top_k: int = 3,
) -> Dict[str, Dict[str, object]]:
    """Build JSON-serializable explanations keyed by account_id.

    Each entry contains:
      - "top_pattern": detected top signal label (never hidden ground-truth label)
      - "reasons": list of up to `top_k` plain-language sentences
    """
    feat = features.set_index(features["account_id"].astype(str))
    scr = scores.set_index(scores["account_id"].astype(str))
    ctr = contributions.set_index(contributions["account_id"].astype(str))

    explanations: Dict[str, Dict[str, object]] = {}
    for acc_id in scr.index:
        s_row = scr.loc[acc_id]
        f_row = feat.loc[acc_id]
        c_row = ctr.loc[acc_id]

        # Ensure neighbor_risk is accessible on f_row copy
        merged_row = f_row.copy()
        if "neighbor_risk" in s_row.index:
            merged_row["neighbor_risk"] = s_row["neighbor_risk"]

        # Sort positive contributions descending
        ranked = [
            (sig, float(c_row[sig]))
            for sig in SIGNAL_COLUMNS
            if sig in c_row.index and float(c_row[sig]) > 0.0
        ]
        ranked.sort(key=lambda item: item[1], reverse=True)

        band = str(s_row[band_col]) if band_col in s_row.index else (
            "HIGH" if float(s_row.get("rule_score", 0.0)) >= 70
            else ("MEDIUM" if float(s_row.get("rule_score", 0.0)) >= 40 else "LOW")
        )

        if band == "LOW":
            top_pattern = (
                SIGNAL_TO_PATTERN[ranked[0][0]] if ranked else "Normal activity"
            )
            reasons: List[str] = [_low_risk_reassurance(merged_row)]
        else:
            top_pattern = (
                SIGNAL_TO_PATTERN[ranked[0][0]] if ranked else "Elevated activity"
            )
            reasons = [_format_signal_sentence(sig, merged_row) for sig, _ in ranked[:top_k]]
            if not reasons:
                reasons = ["Combined activity slightly above baseline; review recommended"]

        explanations[str(acc_id)] = {
            "top_pattern": top_pattern,
            "reasons": reasons,
        }

    return explanations
