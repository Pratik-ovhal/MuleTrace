"""Reactive forward money-trail tracing (PLAN.md Section 4.7).

Never reads labels.csv.
"""

from __future__ import annotations

from collections import deque
from typing import Dict, List, Optional, Tuple

import pandas as pd

from muletrace import config


def find_transaction(
    transactions: pd.DataFrame,
    txn_id: str | None = None,
    victim_account: str | None = None,
    amount_inr: float | None = None,
    timestamp: pd.Timestamp | str | None = None,
) -> Optional[pd.Series]:
    """Locate the seed complaint transaction by txn_id or victim+amount+time."""
    if transactions.empty:
        return None

    if txn_id:
        match = transactions[transactions["txn_id"].astype(str).str.strip().str.upper() == txn_id.strip().upper()]
        if not match.empty:
            return match.iloc[0]
        return None

    if not victim_account:
        return None

    cand = transactions[
        transactions["from_account"].astype(str).str.strip().str.upper()
        == victim_account.strip().upper()
    ].copy()
    if cand.empty:
        return None

    if amount_inr is not None and amount_inr > 0:
        cand["amt_diff"] = (cand["amount_inr"].astype(float) - float(amount_inr)).abs()
    else:
        cand["amt_diff"] = 0.0

    if timestamp is not None and str(timestamp).strip():
        target_ts = pd.to_datetime(timestamp)
        cand["ts_diff"] = (cand["timestamp"] - target_ts).abs().dt.total_seconds()
    else:
        cand["ts_diff"] = 0.0

    cand = cand.sort_values(["amt_diff", "ts_diff", "timestamp"])
    return cand.iloc[0]


def list_account_transactions(
    account_id: str,
    transactions: pd.DataFrame,
    scores: pd.DataFrame,
    date_from: Optional[object] = None,
    date_to: Optional[object] = None,
    min_amount: Optional[float] = None,
    max_amount: Optional[float] = None,
    direction: str = "All",
) -> pd.DataFrame:
    """List all transactions involving `account_id`, matching optional filters, newest first.

    Returns a DataFrame with columns:
      txn_id, timestamp, direction, counterparty, amount_inr, channel,
      counterparty_band, counterparty_score, to_account
    """
    out_cols = [
        "txn_id",
        "timestamp",
        "direction",
        "counterparty",
        "amount_inr",
        "channel",
        "counterparty_band",
        "counterparty_score",
        "to_account",
    ]
    acc = str(account_id).strip().upper()
    if not acc or transactions.empty:
        return pd.DataFrame(columns=out_cols)

    from_s = transactions["from_account"].astype(str).str.upper()
    to_s = transactions["to_account"].astype(str).str.upper()

    dir_norm = str(direction or "All").strip().capitalize()
    if dir_norm == "Sent":
        mask = from_s == acc
    elif dir_norm == "Received":
        mask = to_s == acc
    else:
        mask = (from_s == acc) | (to_s == acc)

    sub = transactions.loc[mask].copy()
    if sub.empty:
        return pd.DataFrame(columns=out_cols)

    if date_from is not None and str(date_from).strip():
        start_ts = pd.to_datetime(date_from).normalize()
        sub = sub[sub["timestamp"] >= start_ts]

    if date_to is not None and str(date_to).strip():
        end_ts = pd.to_datetime(date_to).normalize() + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)
        sub = sub[sub["timestamp"] <= end_ts]

    if min_amount is not None:
        sub = sub[sub["amount_inr"].astype(float) >= float(min_amount)]

    if max_amount is not None:
        sub = sub[sub["amount_inr"].astype(float) <= float(max_amount)]

    if sub.empty:
        return pd.DataFrame(columns=out_cols)

    sub = sub.sort_values(["timestamp", "txn_id"], ascending=[False, False]).reset_index(drop=True)

    is_sent = sub["from_account"].astype(str).str.upper() == acc
    sub["direction"] = is_sent.map({True: "Sent", False: "Received"})
    sub["counterparty"] = sub["to_account"].astype(str).where(is_sent, sub["from_account"].astype(str))

    scr = scores[["account_id", "band", "final_score"]].copy()
    scr["account_id"] = scr["account_id"].astype(str).str.upper()
    band_map = scr.set_index("account_id")["band"].astype(str).str.upper().to_dict()
    score_map = scr.set_index("account_id")["final_score"].astype(int).to_dict()

    cp_upper = sub["counterparty"].astype(str).str.upper()
    sub["counterparty_band"] = cp_upper.map(band_map).fillna("LOW")
    sub["counterparty_score"] = cp_upper.map(score_map).fillna(0).astype(int)

    return pd.DataFrame(
        {
            "txn_id": sub["txn_id"].astype(str),
            "timestamp": sub["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S"),
            "direction": sub["direction"].astype(str),
            "counterparty": sub["counterparty"].astype(str),
            "amount_inr": sub["amount_inr"].astype(float),
            "channel": sub["channel"].astype(str),
            "counterparty_band": sub["counterparty_band"].astype(str),
            "counterparty_score": sub["counterparty_score"].astype(int),
            "to_account": sub["to_account"].astype(str),
        }
    )


def trace_money_trail(
    seed_txn: pd.Series,
    transactions: pd.DataFrame,
    scores: pd.DataFrame,
    devices: pd.DataFrame | None = None,
    max_hops: int = config.TRACE_MAX_HOPS,
    window_hours: int = config.TRACE_WINDOW_HOURS,
    max_nodes: int = config.TRACE_MAX_NODES,
) -> Dict[str, object]:
    """Breadth-first forward trace from a seed transaction's recipient.

    Returns dict with keys:
      - seed_txn: dict
      - nodes: list of dicts (id, role, hop, final_score, band, flagged, end_of_trail, label)
      - edges: list of dicts (txn_id, from, to, amount_inr, timestamp, gap_minutes, hop, channel)
      - timeline: list of hop dicts sorted in chronological order
      - shared_devices: list of dicts (device_id, accounts) linking >=2 traced accounts
      - total_elapsed_minutes: float
      - max_hop_reached: int
      - capped: bool (True if node cap was hit)
    """
    victim_id = str(seed_txn["from_account"])
    first_mule = str(seed_txn["to_account"])
    seed_ts = pd.to_datetime(seed_txn["timestamp"])
    seed_amt = float(seed_txn["amount_inr"])
    seed_txn_id = str(seed_txn["txn_id"])
    seed_channel = str(seed_txn.get("channel", "UPI"))

    cutoff_ts = seed_ts + pd.Timedelta(hours=window_hours)

    # Pre-build score lookup
    scr = scores.copy()
    scr["account_id"] = scr["account_id"].astype(str)
    score_lookup = scr.set_index("account_id").to_dict(orient="index")

    # Pre-filter candidate window once for fast BFS
    win_tx = transactions[
        (transactions["timestamp"] >= seed_ts)
        & (transactions["timestamp"] <= cutoff_ts)
        & (transactions["txn_id"].astype(str) != seed_txn_id)
    ].copy()
    win_tx["from_account"] = win_tx["from_account"].astype(str)
    win_tx["to_account"] = win_tx["to_account"].astype(str)
    win_tx = win_tx.sort_values("amount_inr", ascending=False)

    out_by_acc: Dict[str, pd.DataFrame] = {
        acc: grp for acc, grp in win_tx.groupby("from_account", sort=False)
    }

    # Seed edge (Hop 0 -> Hop 1: victim -> first recipient)
    edges: List[Dict[str, object]] = [
        {
            "txn_id": seed_txn_id,
            "from": victim_id,
            "to": first_mule,
            "amount_inr": round(seed_amt, 2),
            "timestamp": seed_ts.strftime("%Y-%m-%d %H:%M:%S"),
            "gap_minutes": 0.0,
            "hop": 1,
            "channel": seed_channel,
        }
    ]

    node_hop: Dict[str, int] = {victim_id: 0, first_mule: 1}
    node_receipt_ts: Dict[str, pd.Timestamp] = {first_mule: seed_ts}
    has_onward: set[str] = {victim_id}
    visited_txns: set[str] = {seed_txn_id}
    capped = False

    # BFS queue stores (account_id, current_hop, receipt_timestamp)
    queue: deque[Tuple[str, int, pd.Timestamp]] = deque([(first_mule, 1, seed_ts)])
    expanded: set[str] = set()

    while queue:
        acc, hop, recv_ts = queue.popleft()
        if hop >= max_hops or acc in expanded:
            continue
        expanded.add(acc)

        out_df = out_by_acc.get(acc)
        if out_df is None or out_df.empty:
            continue

        # Forward transfers strictly after receipt (or same second)
        fwd = out_df[out_df["timestamp"] >= recv_ts]
        if fwd.empty:
            continue

        # Already sorted by amount_inr descending so we prioritize largest flows
        for row in fwd.itertuples(index=False):
            tid = str(row.txn_id)
            if tid in visited_txns:
                continue
            dst = str(row.to_account)
            if dst == acc:
                continue

            if dst not in node_hop:
                if len(node_hop) >= max_nodes:
                    capped = True
                    continue
                node_hop[dst] = hop + 1
                node_receipt_ts[dst] = row.timestamp
                queue.append((dst, hop + 1, row.timestamp))

            visited_txns.add(tid)
            has_onward.add(acc)
            gap_min = (row.timestamp - recv_ts).total_seconds() / 60.0
            edges.append(
                {
                    "txn_id": tid,
                    "from": acc,
                    "to": dst,
                    "amount_inr": round(float(row.amount_inr), 2),
                    "timestamp": row.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                    "gap_minutes": round(float(gap_min), 1),
                    "hop": hop + 1,
                    "channel": str(row.channel),
                }
            )

    # Build nodes list with scores & risk bands
    nodes: List[Dict[str, object]] = []
    for aid, hop in sorted(node_hop.items(), key=lambda kv: (kv[1], kv[0])):
        s_info = score_lookup.get(aid, {})
        fscore = int(s_info.get("final_score", 0))
        band = str(s_info.get("band", "LOW"))
        flagged = bool(int(s_info.get("flagged", 0)))
        if aid == victim_id:
            role = "victim"
            end_of_trail = False
        else:
            role = "account"
            end_of_trail = aid not in has_onward
        nodes.append(
            {
                "id": aid,
                "role": role,
                "hop": int(hop),
                "final_score": fscore,
                "band": band,
                "flagged": flagged,
                "end_of_trail": end_of_trail,
                "status_label": (
                    "Victim (complaint source)"
                    if role == "victim"
                    else ("holding / end of trail" if end_of_trail else f"Hop {hop}")
                ),
            }
        )

    # Timeline sorted chronologically
    timeline = sorted(edges, key=lambda e: (e["timestamp"], e["hop"], -float(e["amount_inr"])))
    if timeline:
        t_start = pd.to_datetime(timeline[0]["timestamp"])
        t_end = pd.to_datetime(timeline[-1]["timestamp"])
        total_elapsed = round((t_end - t_start).total_seconds() / 60.0, 1)
    else:
        total_elapsed = 0.0

    # Shared devices connecting >=2 accounts inside this trace
    shared_devices: List[Dict[str, object]] = []
    if devices is not None and not devices.empty:
        traced_ids = set(node_hop.keys())
        dev_sub = devices[devices["account_id"].astype(str).isin(traced_ids)].copy()
        dev_sub["account_id"] = dev_sub["account_id"].astype(str)
        dev_sub["device_id"] = dev_sub["device_id"].astype(str)
        for dev_id, grp in dev_sub.groupby("device_id"):
            accs = sorted(grp["account_id"].unique().tolist())
            if len(accs) >= 2:
                shared_devices.append({"device_id": str(dev_id), "accounts": accs})

    max_hop_reached = max((int(e["hop"]) for e in edges), default=0)

    return {
        "seed_txn": edges[0],
        "nodes": nodes,
        "edges": edges,
        "timeline": timeline,
        "shared_devices": shared_devices,
        "total_elapsed_minutes": total_elapsed,
        "max_hop_reached": max_hop_reached,
        "capped": capped,
    }
