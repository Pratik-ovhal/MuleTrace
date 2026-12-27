"""Unit tests for muletrace.trace (reactive BFS money-trail tracing)."""

import sys
from pathlib import Path

import pandas as pd

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from muletrace.trace import find_transaction, list_account_transactions, trace_money_trail  # noqa: E402


def test_trace_mule_chain_in_time_order_with_gaps():
    txns = pd.DataFrame(
        {
            "txn_id": ["T0", "T1", "T2", "T3", "T_LATE"],
            "from_account": ["VICTIM", "M1", "M1", "M2", "M3"],
            "to_account": ["M1", "M2", "M3", "OUT", "TOO_LATE"],
            "amount_inr": [100000.0, 60000.0, 35000.0, 58000.0, 30000.0],
            "timestamp": pd.to_datetime(
                [
                    "2025-01-10 10:00:00",
                    "2025-01-10 10:08:00",  # +8 min from M1 receipt
                    "2025-01-10 10:15:00",  # +15 min from M1 receipt
                    "2025-01-10 10:25:00",  # +17 min from M2 receipt
                    "2025-01-15 10:00:00",  # >72h after seed -> excluded
                ]
            ),
            "channel": ["UPI"] * 5,
        }
    )
    scores = pd.DataFrame(
        {
            "account_id": ["VICTIM", "M1", "M2", "M3", "OUT", "TOO_LATE"],
            "final_score": [5, 92, 85, 74, 60, 10],
            "band": ["LOW", "HIGH", "HIGH", "HIGH", "MEDIUM", "LOW"],
            "flagged": [0, 1, 1, 1, 1, 0],
        }
    )
    devices = pd.DataFrame(
        {
            "account_id": ["M1", "M2", "VICTIM"],
            "device_id": ["DEV_SHARED", "DEV_SHARED", "DEV_V"],
        }
    )

    seed = find_transaction(txns, txn_id="T0")
    assert seed is not None
    result = trace_money_trail(seed, txns, scores, devices=devices)

    node_ids = {n["id"] for n in result["nodes"]}
    assert node_ids == {"VICTIM", "M1", "M2", "M3", "OUT"}
    assert "TOO_LATE" not in node_ids

    # Timeline in chronological order
    timestamps = [e["timestamp"] for e in result["timeline"]]
    assert timestamps == sorted(timestamps)

    # Gap minutes verified
    gaps = {e["txn_id"]: e["gap_minutes"] for e in result["edges"]}
    assert gaps["T0"] == 0.0
    assert gaps["T1"] == 8.0
    assert gaps["T2"] == 15.0
    assert gaps["T3"] == 17.0

    # End-of-trail accounts marked
    nodes_by_id = {n["id"]: n for n in result["nodes"]}
    assert nodes_by_id["OUT"]["end_of_trail"] is True
    assert nodes_by_id["OUT"]["status_label"] == "holding / end of trail"
    assert nodes_by_id["M1"]["end_of_trail"] is False

    # Shared device detected
    assert len(result["shared_devices"]) == 1
    assert result["shared_devices"][0]["device_id"] == "DEV_SHARED"


def test_trace_caps_at_40_nodes():
    rows = [
        {
            "txn_id": "SEED",
            "from_account": "VICTIM",
            "to_account": "HUB",
            "amount_inr": 500000.0,
            "timestamp": pd.Timestamp("2025-01-10 10:00:00"),
            "channel": "UPI",
        }
    ]
    for i in range(60):
        rows.append(
            {
                "txn_id": f"OUT{i}",
                "from_account": "HUB",
                "to_account": f"DST{i:02d}",
                "amount_inr": float(1000 + i * 100),  # DST59 largest
                "timestamp": pd.Timestamp("2025-01-10 10:10:00") + pd.Timedelta(seconds=i),
                "channel": "IMPS",
            }
        )
    txns = pd.DataFrame(rows)
    scores = pd.DataFrame(
        {
            "account_id": ["VICTIM", "HUB"] + [f"DST{i:02d}" for i in range(60)],
            "final_score": [5, 90] + [20] * 60,
            "band": ["LOW", "HIGH"] + ["LOW"] * 60,
            "flagged": [0, 1] + [0] * 60,
        }
    )
    seed = find_transaction(txns, txn_id="SEED")
    result = trace_money_trail(seed, txns, scores, max_nodes=40)

    assert len(result["nodes"]) == 40
    assert result["capped"] is True
    node_ids = {n["id"] for n in result["nodes"]}
    assert "DST59" in node_ids  # largest amount retained


def test_list_account_transactions_filters_and_sorting():
    txns = pd.DataFrame(
        {
            "txn_id": ["T1", "T2", "T3", "T4"],
            "from_account": ["ACC1", "ACC2", "ACC1", "ACC1"],
            "to_account": ["ACC2", "ACC1", "ACC3", "ACC4"],
            "amount_inr": [500.0, 2000.0, 15000.0, 3000.0],
            "timestamp": pd.to_datetime(
                [
                    "2025-01-10 09:00:00",
                    "2025-01-11 10:00:00",
                    "2025-01-12 11:00:00",
                    "2025-01-13 12:00:00",
                ]
            ),
            "channel": ["UPI", "UPI", "IMPS", "UPI"],
        }
    )
    scores = pd.DataFrame(
        {
            "account_id": ["ACC1", "ACC2", "ACC3", "ACC4"],
            "final_score": [10, 82, 55, 12],
            "band": ["LOW", "HIGH", "MEDIUM", "LOW"],
            "flagged": [0, 1, 1, 0],
        }
    )

    all_df = list_account_transactions("acc1", txns, scores)
    assert list(all_df["txn_id"]) == ["T4", "T3", "T2", "T1"]  # newest first
    assert all_df.loc[all_df["txn_id"] == "T2", "direction"].iloc[0] == "Received"
    assert all_df.loc[all_df["txn_id"] == "T2", "counterparty_band"].iloc[0] == "HIGH"

    sent_df = list_account_transactions("ACC1", txns, scores, direction="Sent")
    assert list(sent_df["txn_id"]) == ["T4", "T3", "T1"]

    amt_df = list_account_transactions("ACC1", txns, scores, min_amount=2500.0, max_amount=16000.0)
    assert list(amt_df["txn_id"]) == ["T4", "T3"]

    date_df = list_account_transactions("ACC1", txns, scores, date_from="2025-01-11", date_to="2025-01-12")
    assert list(date_df["txn_id"]) == ["T3", "T2"]

    empty_df = list_account_transactions("UNKNOWN", txns, scores)
    assert empty_df.empty


def test_two_transactions_same_account_give_different_graphs():
    txns = pd.DataFrame(
        {
            "txn_id": ["S1", "S2", "O1", "O2"],
            "from_account": ["VIC", "VIC", "A", "B"],
            "to_account": ["A", "B", "A_NEXT", "B_NEXT"],
            "amount_inr": [10000.0, 12000.0, 9000.0, 11000.0],
            "timestamp": pd.to_datetime(
                [
                    "2025-01-10 10:00:00",
                    "2025-01-10 10:05:00",
                    "2025-01-10 10:15:00",
                    "2025-01-10 10:20:00",
                ]
            ),
            "channel": ["UPI"] * 4,
        }
    )
    scores = pd.DataFrame(
        {
            "account_id": ["VIC", "A", "B", "A_NEXT", "B_NEXT"],
            "final_score": [5, 80, 75, 45, 50],
            "band": ["LOW", "HIGH", "HIGH", "MEDIUM", "MEDIUM"],
            "flagged": [0, 1, 1, 1, 1],
        }
    )

    seed1 = find_transaction(txns, txn_id="S1")
    seed2 = find_transaction(txns, txn_id="S2")
    g1 = trace_money_trail(seed1, txns, scores)
    g2 = trace_money_trail(seed2, txns, scores)

    nodes1 = {n["id"] for n in g1["nodes"]}
    nodes2 = {n["id"] for n in g2["nodes"]}
    assert nodes1 == {"VIC", "A", "A_NEXT"}
    assert nodes2 == {"VIC", "B", "B_NEXT"}
    assert nodes1 != nodes2
