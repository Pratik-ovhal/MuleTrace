"""Explainable rule scoring engine and dampeners (PLAN.md Section 4.2).

Strictly uses computed features and transaction structure only — NEVER labels.
"""

from __future__ import annotations

from typing import Mapping, Tuple

import numpy as np
import pandas as pd

from muletrace import config

PAYROLL_WINDOW_MINUTES = 30.0
PAYROLL_MIN_OUT = 8
PAYROLL_MAX_IN = 2


def _linear_scale(values: pd.Series, lo: float, hi: float, max_pts: float) -> pd.Series:
    """Linearly map values from [lo, hi] to [0, max_pts], clipped."""
    arr = values.to_numpy(dtype=np.float64)
    if hi <= lo:
        scaled = np.where(arr >= hi, max_pts, 0.0)
    else:
        frac = np.clip((arr - lo) / (hi - lo), 0.0, 1.0)
        scaled = frac * max_pts
    return pd.Series(scaled, index=values.index, dtype="float64")


def _compute_payroll_mask(features: pd.DataFrame, transactions: pd.DataFrame) -> pd.Series:
    """True if out_count >= 8, all outgoing txns fit inside one 30-min window, and in_count is small."""
    idx = features.index
    if transactions.empty:
        return pd.Series(False, index=idx)

    out_span = (
        transactions.assign(from_account=transactions["from_account"].astype(str))
        .groupby("from_account")["timestamp"]
        .agg(["min", "max"])
    )
    span_min = (out_span["max"] - out_span["min"]).dt.total_seconds() / 60.0
    span_aligned = span_min.reindex(features["account_id"].astype(str)).to_numpy()
    span_ok = np.isfinite(span_aligned) & (span_aligned <= PAYROLL_WINDOW_MINUTES)

    out_ok = features["out_count"].to_numpy() >= PAYROLL_MIN_OUT
    in_ok = features["in_count"].to_numpy() <= PAYROLL_MAX_IN
    return pd.Series(out_ok & in_ok & span_ok, index=idx)


def _compute_signal_contributions(
    features: pd.DataFrame,
    neighbor_risk: pd.Series,
    weights: Mapping[str, float],
) -> pd.DataFrame:
    """Compute per-signal point contributions (before dampeners and cap)."""
    idx = features.index
    txn_total = features["in_count"] + features["out_count"]

    contrib = pd.DataFrame(index=idx)
    contrib["fast_forward_share"] = _linear_scale(
        features["fast_forward_share"], 0.2, 0.8, float(weights["fast_forward_share"])
    )
    contrib["max_senders_2h"] = _linear_scale(
        features["max_senders_2h"], 3.0, 10.0, float(weights["max_senders_2h"])
    )
    contrib["max_receivers_2h"] = _linear_scale(
        features["max_receivers_2h"], 3.0, 8.0, float(weights["max_receivers_2h"])
    )
    contrib["in_cycle"] = (
        (features["in_cycle"].to_numpy() > 0).astype(np.float64) * float(weights["in_cycle"])
    )
    contrib["chain_depth"] = _linear_scale(
        features["chain_depth"], 2.0, 4.0, float(weights["chain_depth"])
    )
    contrib["shared_device_accounts"] = _linear_scale(
        features["shared_device_accounts"], 1.0, 3.0, float(weights["shared_device_accounts"])
    )
    contrib["new_burst"] = (
        (features["new_burst"].to_numpy() > 0).astype(np.float64) * float(weights["new_burst"])
    )
    contrib["night_share"] = _linear_scale(
        features["night_share"], 0.05, 0.25, float(weights["night_share"])
    )
    round_raw = _linear_scale(
        features["round_share"], 0.3, 0.7, float(weights["round_share"])
    )
    contrib["round_share"] = np.where(txn_total >= 5, round_raw, 0.0)
    contrib["neighbor_risk"] = _linear_scale(
        neighbor_risk, 20.0, 60.0, float(weights["neighbor_risk"])
    )
    return contrib


def _apply_dampeners(
    raw_score: pd.Series,
    forward_ratio: pd.Series,
    payroll_mask: pd.Series,
) -> Tuple[pd.Series, pd.Series]:
    """Apply retention and payroll dampeners, then cap to [0, 100]."""
    mult = pd.Series(1.0, index=raw_score.index, dtype="float64")
    reason = pd.Series("", index=raw_score.index, dtype="object")

    ret_mask = forward_ratio < 0.4
    mult = mult.where(~ret_mask, mult * 0.4)
    reason = reason.where(~ret_mask, "retention_dampener")

    pay_mask = payroll_mask.astype(bool)
    mult = mult.where(~pay_mask, mult * 0.5)
    reason = reason.where(
        ~pay_mask,
        np.where(reason == "", "payroll_dampener", "retention+payroll_dampener"),
    )

    score = np.clip(raw_score * mult, 0.0, 100.0)
    return score, reason


def _compute_neighbor_risk(
    account_ids: pd.Series,
    pass1_scores: pd.Series,
    transactions: pd.DataFrame,
) -> pd.Series:
    """Mean first-pass rule score across each account's distinct counterparties."""
    idx = account_ids.index
    if transactions.empty:
        return pd.Series(0.0, index=idx, dtype="float64")

    score_map = pd.Series(
        pass1_scores.to_numpy(dtype=np.float64),
        index=account_ids.astype(str).to_numpy(),
    )

    u = transactions["from_account"].astype(str)
    v = transactions["to_account"].astype(str)
    edges_a = pd.DataFrame({"acc": u, "nbr": v})
    edges_b = pd.DataFrame({"acc": v, "nbr": u})
    edges = pd.concat([edges_a, edges_b], ignore_index=True)
    edges = edges[edges["acc"] != edges["nbr"]].drop_duplicates()

    edges["nbr_score"] = edges["nbr"].map(score_map).fillna(0.0)
    mean_nbr = edges.groupby("acc")["nbr_score"].mean()
    return mean_nbr.reindex(account_ids.astype(str)).fillna(0.0).set_axis(idx).astype("float64")


def compute_rule_scores(
    features: pd.DataFrame,
    transactions: pd.DataFrame,
    weights: Mapping[str, float] | None = None,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Run two-pass explainable rule scoring with dampeners.

    Returns:
        scores_df: account_id, neighbor_risk, rule_score_pass1, rule_score, dampener_applied
        contrib_df: account_id + per-signal contribution columns (10 signals)
    """
    w = dict(config.DEFAULT_RULE_WEIGHTS if weights is None else weights)
    feat = features.reset_index(drop=True).copy()
    feat["account_id"] = feat["account_id"].astype(str)

    payroll_mask = _compute_payroll_mask(feat, transactions)

    # First pass (neighbor_risk = 0)
    zero_nbr = pd.Series(0.0, index=feat.index, dtype="float64")
    contrib_p1 = _compute_signal_contributions(feat, zero_nbr, w)
    raw_p1 = contrib_p1.sum(axis=1)
    score_p1, _ = _apply_dampeners(raw_p1, feat["forward_ratio"], payroll_mask)

    # F14: neighbor_risk from first-pass rule scores only (never labels)
    neighbor_risk = _compute_neighbor_risk(feat["account_id"], score_p1, transactions)

    # Second pass
    contrib_p2 = _compute_signal_contributions(feat, neighbor_risk, w)
    raw_p2 = contrib_p2.sum(axis=1)
    score_p2, damp_reason = _apply_dampeners(raw_p2, feat["forward_ratio"], payroll_mask)

    scores_df = pd.DataFrame(
        {
            "account_id": feat["account_id"],
            "neighbor_risk": neighbor_risk.round(4),
            "rule_score_pass1": score_p1.round(2),
            "rule_score": score_p2.round(2),
            "dampener_applied": damp_reason,
        }
    )

    contrib_df = contrib_p2.round(2).copy()
    contrib_df.insert(0, "account_id", feat["account_id"])
    return scores_df, contrib_df
