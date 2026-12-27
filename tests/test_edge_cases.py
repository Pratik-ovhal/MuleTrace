"""Edge-case tests for features, rules, scoring, explain, and trace."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from muletrace.explain import generate_reasons  # noqa: E402
from muletrace.features import (  # noqa: E402
    NO_PASSTHROUGH_MINUTES,
    compute_base_features,
    compute_graph_features,
)
from muletrace.rules import compute_rule_scores  # noqa: E402
from muletrace.scoring import assign_risk_band, blend_scores  # noqa: E402
from muletrace.trace import find_transaction, trace_money_trail  # noqa: E402
from muletrace.ui.formatting import format_inr  # noqa: E402


def test_zero_transactions_account_features():
    accounts = pd.DataFrame(
        {
            "account_id": ["IDLE1"],
            "account_type": ["salaried"],
            "created_date": pd.to_datetime(["2024-01-01"]),
            "city": ["Pune"],
        }
    )
    txns = pd.DataFrame(
        columns=["txn_id", "from_account", "to_account", "amount_inr", "timestamp", "channel"]
    )
    devices = pd.DataFrame(columns=["account_id", "device_id"])

    base = compute_base_features(accounts, txns, devices).iloc[0]
    assert base["in_count"] == 0
    assert base["out_count"] == 0
    assert base["forward_ratio"] == 0.0
    assert base["passthrough_median_min"] == NO_PASSTHROUGH_MINUTES
    assert base["fast_forward_share"] == 0.0
    assert base["shared_device_accounts"] == 0
    assert base["new_burst"] == 0
    assert pd.isna(base["account_age_days"])

    gf = compute_graph_features(accounts, txns).iloc[0]
    assert gf["in_cycle"] == 0
    assert gf["chain_depth"] == 0


def test_forward_ratio_capped_at_1_5():
    accounts = pd.DataFrame(
        {
            "account_id": ["A", "B", "C"],
            "account_type": ["savings"] * 3,
            "created_date": pd.to_datetime(["2024-01-01"] * 3),
            "city": ["Mumbai"] * 3,
        }
    )
    txns = pd.DataFrame(
        {
            "txn_id": ["T1", "T2"],
            "from_account": ["A", "B"],
            "to_account": ["B", "C"],
            "amount_inr": [100.0, 5000.0],
            "timestamp": pd.to_datetime(["2025-01-10 10:00:00", "2025-01-10 10:05:00"]),
            "channel": ["UPI", "UPI"],
        }
    )
    devices = pd.DataFrame(columns=["account_id", "device_id"])
    f = compute_base_features(accounts, txns, devices).set_index("account_id")
    assert f.loc["B", "forward_ratio"] == 1.5


def test_blend_and_risk_bands():
    blended = blend_scores(np.array([100.0, 50.0, 0.0]), np.array([1.0, 0.5, 0.0]))
    assert list(blended) == [100, 50, 0]
    assert assign_risk_band(70) == "HIGH"
    assert assign_risk_band(69) == "MEDIUM"
    assert assign_risk_band(40) == "MEDIUM"
    assert assign_risk_band(39) == "LOW"


def test_cycle_ignores_small_transfers_under_2000():
    accounts = pd.DataFrame({"account_id": ["A", "B", "C"]})
    txns = pd.DataFrame(
        {
            "txn_id": ["T1", "T2", "T3"],
            "from_account": ["A", "B", "C"],
            "to_account": ["B", "C", "A"],
            "amount_inr": [1500.0, 1500.0, 1500.0],
            "timestamp": pd.to_datetime(
                ["2025-01-05 10:00:00", "2025-01-05 10:10:00", "2025-01-05 10:20:00"]
            ),
            "channel": ["UPI"] * 3,
        }
    )
    gf = compute_graph_features(accounts, txns).set_index("account_id")
    assert (gf["in_cycle"] == 0).all()


def test_find_transaction_by_victim_and_amount():
    txns = pd.DataFrame(
        {
            "txn_id": ["T1", "T2"],
            "from_account": ["VIC", "VIC"],
            "to_account": ["M1", "M2"],
            "amount_inr": [1000.0, 25000.0],
            "timestamp": pd.to_datetime(["2025-01-10 09:00:00", "2025-01-10 10:00:00"]),
            "channel": ["UPI", "IMPS"],
        }
    )
    row = find_transaction(txns, victim_account="VIC", amount_inr=25000.0, timestamp="2025-01-10 10:02:00")
    assert row is not None
    assert row["txn_id"] == "T2"
    assert find_transaction(txns, txn_id="MISSING") is None


def test_low_risk_explanation_and_indian_format():
    assert format_inr(100000) == "₹1,00,000"
    assert format_inr(12345678) == "₹1,23,45,678"
    features = pd.DataFrame(
        [
            {
                "account_id": "LOW1",
                "in_count": 20,
                "out_count": 2,
                "unique_senders": 15,
                "unique_receivers": 2,
                "total_in": 50000.0,
                "total_out": 5000.0,
                "forward_ratio": 0.1,
                "passthrough_median_min": 2000.0,
                "fast_forward_share": 0.0,
                "max_senders_2h": 2,
                "max_receivers_2h": 1,
                "night_share": 0.0,
                "round_share": 0.1,
                "account_age_days": 400.0,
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
    scores["band"] = "LOW"
    reasons = generate_reasons(features, scores, contrib, band_col="band")
    assert len(reasons["LOW1"]["reasons"]) == 1
    assert "Retains" in reasons["LOW1"]["reasons"][0]
