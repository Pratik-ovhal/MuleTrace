"""Unit tests for muletrace.features (F01-F11)."""

import sys
from pathlib import Path

import pandas as pd
import pytest

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from muletrace.features import (  # noqa: E402
    NO_PASSTHROUGH_MINUTES,
    compute_base_features,
    compute_graph_features,
)


def test_tiny_six_transaction_example():
    accounts = pd.DataFrame(
        {
            "account_id": ["HUB", "S1", "S2", "S3", "R1", "R2"],
            "account_type": ["savings"] * 6,
            "created_date": pd.to_datetime(
                [
                    "2025-01-01",
                    "2023-01-01",
                    "2023-01-01",
                    "2023-01-01",
                    "2024-01-01",
                    "2024-01-01",
                ]
            ),
            "city": ["Mumbai"] * 6,
        }
    )
    # HUB receives from S1, S2, S3 inside a 2-hour window (total_in = 10000)
    # HUB forwards 8000 (within 10 min of S1, 5 min of S2) + 1000 (after 3 hours)
    txns = pd.DataFrame(
        {
            "txn_id": ["T1", "T2", "T3", "T4", "T5", "T6"],
            "from_account": ["S1", "S2", "S3", "HUB", "HUB", "HUB"],
            "to_account": ["HUB", "HUB", "HUB", "R1", "R2", "R1"],
            "amount_inr": [4000.0, 3000.0, 3000.0, 5000.0, 3000.0, 1000.0],
            "timestamp": pd.to_datetime(
                [
                    "2025-01-05 10:00:00",  # S1 -> HUB (next out at 10:10 -> 10 min)
                    "2025-01-05 10:20:00",  # S2 -> HUB (next out at 10:25 -> 5 min)
                    "2025-01-05 11:00:00",  # S3 -> HUB (next out at 14:00 -> 180 min)
                    "2025-01-05 10:10:00",  # HUB -> R1
                    "2025-01-05 10:25:00",  # HUB -> R2
                    "2025-01-05 14:00:00",  # HUB -> R1
                ]
            ),
            "channel": ["UPI"] * 6,
        }
    )
    devices = pd.DataFrame(
        {
            "account_id": ["HUB", "R1", "S1"],
            "device_id": ["DEV_SHARED", "DEV_SHARED", "DEV_S1"],
        }
    )

    feat = compute_base_features(accounts, txns, devices).set_index("account_id")
    hub = feat.loc["HUB"]

    assert hub["in_count"] == 3
    assert hub["out_count"] == 3
    assert hub["unique_senders"] == 3
    assert hub["unique_receivers"] == 2
    assert hub["total_in"] == pytest.approx(10000.0)
    assert hub["total_out"] == pytest.approx(9000.0)
    assert hub["forward_ratio"] == pytest.approx(0.9)
    # Median of [10 min, 5 min, 180 min] = 10 min
    assert hub["passthrough_median_min"] == pytest.approx(10.0)
    # All 3 senders arrive between 10:00 and 11:00 (within 2h)
    assert hub["max_senders_2h"] == 3
    assert hub["max_receivers_2h"] == 2
    # S1 (4000 -> 5000 in 10m >= 2800) + S2 (3000 -> 3000 in 5m >= 2100) = 7000 / 10000 = 0.7
    assert hub["fast_forward_share"] == pytest.approx(0.7)
    assert hub["shared_device_accounts"] == 1
    assert hub["account_age_days"] == pytest.approx(4.0 + 10.0 / 24.0)
    assert hub["is_new"] == 1
    assert hub["new_burst"] == 0  # only 6 txns (< 15)

    # S1 has no inflow -> forward_ratio=0, passthrough=99999
    assert feat.loc["S1", "forward_ratio"] == 0.0
    assert feat.loc["S1", "passthrough_median_min"] == NO_PASSTHROUGH_MINUTES
    assert feat.loc["S1", "shared_device_accounts"] == 0


def test_three_account_cycle():
    accounts = pd.DataFrame({"account_id": ["A", "B", "C", "X"]})
    txns = pd.DataFrame(
        {
            "txn_id": ["T1", "T2", "T3", "T4"],
            "from_account": ["A", "B", "C", "X"],
            "to_account": ["B", "C", "A", "A"],
            "amount_inr": [5000.0, 4800.0, 4500.0, 500.0],
            "timestamp": pd.to_datetime(
                [
                    "2025-01-05 10:00:00",
                    "2025-01-05 10:15:00",
                    "2025-01-05 10:30:00",
                    "2025-01-05 11:00:00",
                ]
            ),
            "channel": ["UPI"] * 4,
        }
    )
    gf = compute_graph_features(accounts, txns).set_index("account_id")
    assert gf.loc["A", "in_cycle"] == 1
    assert gf.loc["B", "in_cycle"] == 1
    assert gf.loc["C", "in_cycle"] == 1
    assert gf.loc["X", "in_cycle"] == 0


def test_four_hop_passthrough_chain():
    accounts = pd.DataFrame({"account_id": ["A", "B", "C", "D", "E", "Z"]})
    # A -> B -> C -> D -> E, each hop forwards >=70% within 60 min (4 hops)
    txns = pd.DataFrame(
        {
            "txn_id": ["T1", "T2", "T3", "T4", "T5"],
            "from_account": ["A", "B", "C", "D", "Z"],
            "to_account": ["B", "C", "D", "E", "Z"],
            "amount_inr": [10000.0, 9500.0, 9000.0, 8500.0, 500.0],
            "timestamp": pd.to_datetime(
                [
                    "2025-01-05 10:00:00",
                    "2025-01-05 10:10:00",
                    "2025-01-05 10:20:00",
                    "2025-01-05 10:30:00",
                    "2025-01-05 12:00:00",
                ]
            ),
            "channel": ["UPI"] * 5,
        }
    )
    gf = compute_graph_features(accounts, txns).set_index("account_id")
    for acc in ["A", "B", "C", "D", "E"]:
        assert gf.loc[acc, "chain_depth"] == 4
    assert gf.loc["Z", "chain_depth"] == 0
