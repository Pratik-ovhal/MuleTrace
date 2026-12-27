"""Unit tests for muletrace.rules (scoring, neighbor_risk, dampeners)."""

import sys
from pathlib import Path

import pandas as pd

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from muletrace.rules import compute_rule_scores  # noqa: E402


def test_busy_shop_scores_low_with_retention_dampener():
    features = pd.DataFrame(
        [
            {
                "account_id": "SHOP",
                "in_count": 40,
                "out_count": 5,
                "unique_senders": 35,
                "unique_receivers": 3,
                "total_in": 100000.0,
                "total_out": 20000.0,
                "forward_ratio": 0.20,  # retains 80% -> dampener x0.4
                "passthrough_median_min": 600.0,
                "fast_forward_share": 0.05,
                "max_senders_2h": 12,
                "max_receivers_2h": 2,
                "night_share": 0.0,
                "round_share": 0.5,
                "account_age_days": 900.0,
                "is_new": 0,
                "new_burst": 0,
                "shared_device_accounts": 0,
                "in_cycle": 0,
                "chain_depth": 0,
            }
        ]
    )
    txns = pd.DataFrame(columns=["txn_id", "from_account", "to_account", "amount_inr", "timestamp"])
    scores, contrib = compute_rule_scores(features, txns)

    assert scores.loc[0, "rule_score"] < 40.0  # LOW band
    assert scores.loc[0, "dampener_applied"] == "retention_dampener"
    assert "fast_forward_share" in contrib.columns
    assert "neighbor_risk" in contrib.columns


def test_fast_passthrough_chain_scores_high():
    features = pd.DataFrame(
        [
            {
                "account_id": "M1",
                "in_count": 12,
                "out_count": 12,
                "unique_senders": 11,
                "unique_receivers": 8,
                "total_in": 200000.0,
                "total_out": 190000.0,
                "forward_ratio": 0.95,
                "passthrough_median_min": 6.0,
                "fast_forward_share": 0.92,
                "max_senders_2h": 10,
                "max_receivers_2h": 7,
                "night_share": 0.25,
                "round_share": 0.80,
                "account_age_days": 5.0,
                "is_new": 1,
                "new_burst": 1,
                "shared_device_accounts": 3,
                "in_cycle": 1,
                "chain_depth": 4,
            },
            {
                "account_id": "M2",
                "in_count": 10,
                "out_count": 10,
                "unique_senders": 9,
                "unique_receivers": 7,
                "total_in": 180000.0,
                "total_out": 170000.0,
                "forward_ratio": 0.94,
                "passthrough_median_min": 8.0,
                "fast_forward_share": 0.88,
                "max_senders_2h": 8,
                "max_receivers_2h": 6,
                "night_share": 0.20,
                "round_share": 0.70,
                "account_age_days": 6.0,
                "is_new": 1,
                "new_burst": 1,
                "shared_device_accounts": 2,
                "in_cycle": 1,
                "chain_depth": 4,
            },
        ]
    )
    txns = pd.DataFrame(
        {
            "txn_id": ["T1"],
            "from_account": ["M1"],
            "to_account": ["M2"],
            "amount_inr": [50000.0],
            "timestamp": pd.to_datetime(["2025-01-10 02:00:00"]),
        }
    )
    scores, _ = compute_rule_scores(features, txns)

    assert scores.loc[0, "rule_score"] >= 70.0  # HIGH band
    assert scores.loc[1, "rule_score"] >= 70.0  # HIGH band
    assert scores.loc[0, "neighbor_risk"] > 50.0  # picked up M2's pass-1 score


def test_payroll_dampener_applies():
    features = pd.DataFrame(
        [
            {
                "account_id": "EMPLOYER",
                "in_count": 1,
                "out_count": 10,
                "unique_senders": 1,
                "unique_receivers": 10,
                "total_in": 500000.0,
                "total_out": 480000.0,
                "forward_ratio": 0.96,
                "passthrough_median_min": 15.0,
                "fast_forward_share": 0.90,
                "max_senders_2h": 1,
                "max_receivers_2h": 10,
                "night_share": 0.0,
                "round_share": 0.80,
                "account_age_days": 1200.0,
                "is_new": 0,
                "new_burst": 0,
                "shared_device_accounts": 0,
                "in_cycle": 0,
                "chain_depth": 0,
            }
        ]
    )
    txns = pd.DataFrame(
        {
            "txn_id": [f"P{i}" for i in range(10)],
            "from_account": ["EMPLOYER"] * 10,
            "to_account": [f"EMP{i}" for i in range(10)],
            "amount_inr": [48000.0] * 10,
            "timestamp": pd.date_range("2025-02-01 10:00:00", periods=10, freq="2min"),
        }
    )
    scores, _ = compute_rule_scores(features, txns)
    assert scores.loc[0, "dampener_applied"] == "payroll_dampener"
    assert scores.loc[0, "rule_score"] < 40.0  # dampened from ~53 to ~26.5
