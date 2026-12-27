"""Account-level feature engineering (F01-F11) for MuleTrace.

Strictly uses accounts, transactions, and devices only — NEVER labels.
"""

from __future__ import annotations

from collections import Counter

import networkx as nx
import numpy as np
import pandas as pd

NO_PASSTHROUGH_MINUTES = 99999.0
TWO_HOURS_NS = np.int64(2 * 3600 * 1_000_000_000)
THIRTY_MIN_NS = np.int64(30 * 60 * 1_000_000_000)
SIXTY_MIN_NS = np.int64(60 * 60 * 1_000_000_000)
CYCLE_MIN_AMOUNT = 2000.0
MAX_CHAIN_DEPTH = 6


def _max_distinct_in_window(
    df: pd.DataFrame, account_col: str, party_col: str, window_ns: int
) -> pd.Series:
    """Compute max distinct counterparties inside any sliding window per account.

    Vectorized sorting + fast integer-coded numpy two-pointer sweep over groups.
    """
    if df.empty:
        return pd.Series(dtype="int64")

    work = df[[account_col, party_col, "timestamp"]].copy()
    ts_ns = work["timestamp"].astype("datetime64[ns]").astype("int64").to_numpy()
    acc_codes, acc_uniques = pd.factorize(work[account_col], sort=False)
    party_codes, _ = pd.factorize(work[party_col], sort=False)

    order = np.lexsort((ts_ns, acc_codes))
    acc_s = acc_codes[order]
    ts_s = ts_ns[order]
    party_s = party_codes[order]

    # Find boundaries of each account slice
    boundaries = np.flatnonzero(np.diff(acc_s)) + 1
    starts = np.concatenate(([0], boundaries))
    ends = np.concatenate((boundaries, [len(acc_s)]))

    result = np.zeros(len(acc_uniques), dtype=np.int64)
    for start, end in zip(starts, ends):
        if end - start == 1:
            result[acc_s[start]] = 1
            continue
        t = ts_s[start:end]
        p = party_s[start:end]
        counts: Counter[int] = Counter()
        left = 0
        best = 0
        for right in range(len(t)):
            rp = int(p[right])
            counts[rp] += 1
            tr = t[right]
            while tr - t[left] > window_ns:
                lp = int(p[left])
                if counts[lp] == 1:
                    del counts[lp]
                else:
                    counts[lp] -= 1
                left += 1
            cur = len(counts)
            if cur > best:
                best = cur
        result[acc_s[start]] = best

    return pd.Series(result, index=pd.Index(acc_uniques, name="account_id"))


def _compute_fast_forward_share(
    inbound: pd.DataFrame, outbound: pd.DataFrame
) -> pd.Series:
    """Share of incoming value where >=70% is sent out within 30 minutes of receipt."""
    if inbound.empty or outbound.empty:
        return pd.Series(dtype="float64")

    in_df = inbound[["to_account", "amount_inr", "timestamp"]].rename(
        columns={"to_account": "account_id"}
    )
    out_df = outbound[["from_account", "amount_inr", "timestamp"]].rename(
        columns={"from_account": "account_id"}
    )

    in_ts = in_df["timestamp"].astype("datetime64[ns]").astype("int64").to_numpy()
    in_amt = in_df["amount_inr"].to_numpy(dtype=np.float64)
    in_acc = in_df["account_id"].to_numpy()

    out_ts = out_df["timestamp"].astype("datetime64[ns]").astype("int64").to_numpy()
    out_amt = out_df["amount_inr"].to_numpy(dtype=np.float64)
    out_acc = out_df["account_id"].to_numpy()

    # Map accounts that appear in both inbound and outbound
    in_order = np.lexsort((in_ts, pd.factorize(in_acc, sort=False)[0]))
    in_acc_s = pd.Series(in_acc[in_order])
    in_codes, in_uniques = pd.factorize(in_acc_s, sort=False)
    in_ts_s = in_ts[in_order]
    in_amt_s = in_amt[in_order]

    out_acc_series = pd.Series(out_acc)
    out_map = pd.Index(in_uniques).get_indexer(out_acc_series)
    valid_out = out_map >= 0

    out_valid_codes = out_map[valid_out]
    out_valid_ts = out_ts[valid_out]
    out_valid_amt = out_amt[valid_out]

    out_order = np.lexsort((out_valid_ts, out_valid_codes))
    out_codes_s = out_valid_codes[out_order]
    out_ts_s = out_valid_ts[out_order]
    out_amt_s = out_valid_amt[out_order]

    # Build lookup slices for outbound
    out_slices: dict[int, tuple[np.ndarray, np.ndarray]] = {}
    if len(out_codes_s) > 0:
        b = np.flatnonzero(np.diff(out_codes_s)) + 1
        starts = np.concatenate(([0], b))
        ends = np.concatenate((b, [len(out_codes_s)]))
        for s, e in zip(starts, ends):
            code = int(out_codes_s[s])
            csum = np.concatenate(([0.0], np.cumsum(out_amt_s[s:e])))
            out_slices[code] = (out_ts_s[s:e], csum)

    # Sweep inbound slices
    shares = np.zeros(len(in_uniques), dtype=np.float64)
    b_in = np.flatnonzero(np.diff(in_codes)) + 1
    in_starts = np.concatenate(([0], b_in))
    in_ends = np.concatenate((b_in, [len(in_codes)]))

    for s, e in zip(in_starts, in_ends):
        code = int(in_codes[s])
        sl = out_slices.get(code)
        if sl is None:
            continue
        ot, ocsum = sl
        it = in_ts_s[s:e]
        ia = in_amt_s[s:e]
        total_in = float(ia.sum())
        if total_in <= 0.0:
            continue
        idx_lo = np.searchsorted(ot, it, side="left")
        idx_hi = np.searchsorted(ot, it + THIRTY_MIN_NS, side="right")
        fwd_amt = ocsum[idx_hi] - ocsum[idx_lo]
        fast_mask = fwd_amt >= (0.70 * ia)
        shares[code] = float(ia[fast_mask].sum() / total_in)

    return pd.Series(shares, index=pd.Index(in_uniques, name="account_id"))


def _compute_passthrough_median_min(
    inbound: pd.DataFrame, outbound: pd.DataFrame
) -> pd.Series:
    """For each incoming txn, minutes until the account's next outgoing txn; median per account."""
    if inbound.empty or outbound.empty:
        return pd.Series(dtype="float64")

    in_df = inbound[["to_account", "timestamp"]].rename(
        columns={"to_account": "account_id", "timestamp": "in_ts"}
    )
    out_df = outbound[["from_account", "timestamp"]].rename(
        columns={"from_account": "account_id", "timestamp": "out_ts"}
    )
    # Cast account_id to object/string for merge_asof compatibility
    in_df["account_id"] = in_df["account_id"].astype(str)
    out_df["account_id"] = out_df["account_id"].astype(str)
    in_df = in_df.sort_values("in_ts")
    out_df = out_df.sort_values("out_ts")

    merged = pd.merge_asof(
        in_df,
        out_df,
        left_on="in_ts",
        right_on="out_ts",
        by="account_id",
        direction="forward",
    )
    valid = merged.dropna(subset=["out_ts"]).copy()
    if valid.empty:
        return pd.Series(dtype="float64")

    valid["gap_min"] = (valid["out_ts"] - valid["in_ts"]).dt.total_seconds() / 60.0
    return valid.groupby("account_id")["gap_min"].median()


def compute_base_features(
    accounts: pd.DataFrame,
    transactions: pd.DataFrame,
    devices: pd.DataFrame,
) -> pd.DataFrame:
    """Compute F01-F11 per account (returns one row per account_id)."""
    base = pd.DataFrame({"account_id": accounts["account_id"].astype(str).values})
    created_map = pd.Series(
        accounts["created_date"].values,
        index=accounts["account_id"].astype(str).values,
    )

    tx = transactions.copy()
    tx["from_account"] = tx["from_account"].astype(str)
    tx["to_account"] = tx["to_account"].astype(str)
    tx["timestamp"] = pd.to_datetime(tx["timestamp"])
    tx["is_night"] = (tx["timestamp"].dt.hour < 5).astype(np.int64)
    tx["is_round"] = np.isclose(tx["amount_inr"].astype(float) % 100.0, 0.0, atol=1e-6).astype(np.int64)

    # F01, F02, F03: incoming and outgoing aggregates
    in_agg = tx.groupby("to_account", sort=False).agg(
        in_count=("txn_id", "count"),
        unique_senders=("from_account", "nunique"),
        total_in=("amount_inr", "sum"),
        in_night=("is_night", "sum"),
        in_round=("is_round", "sum"),
        in_first_ts=("timestamp", "min"),
    )
    out_agg = tx.groupby("from_account", sort=False).agg(
        out_count=("txn_id", "count"),
        unique_receivers=("to_account", "nunique"),
        total_out=("amount_inr", "sum"),
        out_night=("is_night", "sum"),
        out_round=("is_round", "sum"),
        out_first_ts=("timestamp", "min"),
    )

    idx = pd.Index(base["account_id"], name="account_id")
    feat = pd.DataFrame(index=idx)

    feat["in_count"] = in_agg["in_count"].reindex(idx, fill_value=0).astype("int64")
    feat["out_count"] = out_agg["out_count"].reindex(idx, fill_value=0).astype("int64")
    feat["unique_senders"] = in_agg["unique_senders"].reindex(idx, fill_value=0).astype("int64")
    feat["unique_receivers"] = out_agg["unique_receivers"].reindex(idx, fill_value=0).astype("int64")
    feat["total_in"] = in_agg["total_in"].reindex(idx, fill_value=0.0).astype("float64")
    feat["total_out"] = out_agg["total_out"].reindex(idx, fill_value=0.0).astype("float64")

    # F03: forward_ratio capped at 1.5; 0 if no inflow
    feat["forward_ratio"] = np.where(
        feat["total_in"] > 0.0,
        np.minimum(feat["total_out"] / feat["total_in"], 1.5),
        0.0,
    )

    # F04: passthrough_median_min
    pt_med = _compute_passthrough_median_min(tx, tx)
    feat["passthrough_median_min"] = pt_med.reindex(idx, fill_value=NO_PASSTHROUGH_MINUTES).astype("float64")

    # F05: fast_forward_share
    ff_share = _compute_fast_forward_share(tx, tx)
    feat["fast_forward_share"] = ff_share.reindex(idx, fill_value=0.0).astype("float64")

    # F06: max_senders_2h, max_receivers_2h
    max_s = _max_distinct_in_window(tx, "to_account", "from_account", TWO_HOURS_NS)
    max_r = _max_distinct_in_window(tx, "from_account", "to_account", TWO_HOURS_NS)
    feat["max_senders_2h"] = max_s.reindex(idx, fill_value=0).astype("int64")
    feat["max_receivers_2h"] = max_r.reindex(idx, fill_value=0).astype("int64")

    # F07 & F08: night_share, round_share (over all txns touching the account)
    txn_total = feat["in_count"] + feat["out_count"]
    night_total = in_agg["in_night"].reindex(idx, fill_value=0) + out_agg["out_night"].reindex(idx, fill_value=0)
    round_total = in_agg["in_round"].reindex(idx, fill_value=0) + out_agg["out_round"].reindex(idx, fill_value=0)
    feat["night_share"] = np.where(txn_total > 0, night_total / txn_total, 0.0)
    feat["round_share"] = np.where(txn_total > 0, round_total / txn_total, 0.0)

    # F09: account_age_days, is_new
    in_first = in_agg["in_first_ts"].reindex(idx)
    out_first = out_agg["out_first_ts"].reindex(idx)
    first_ts = pd.to_datetime(
        in_first.combine(out_first, lambda a, b: min(a, b) if pd.notna(a) and pd.notna(b) else (a if pd.notna(a) else b))
    )
    created_dt = pd.to_datetime(created_map.reindex(idx))
    age_days = (first_ts - created_dt).dt.total_seconds() / 86400.0
    # Accounts with zero transactions have NaN account_age_days (documented); clip active accounts >= 0
    feat["account_age_days"] = age_days.clip(lower=0.0)
    feat["is_new"] = ((feat["account_age_days"] < 30.0) & feat["account_age_days"].notna()).astype("int64")

    # F10: new_burst (1 if age < 14 days at first activity and txn count >= 15)
    feat["new_burst"] = (
        (feat["account_age_days"] < 14.0)
        & feat["account_age_days"].notna()
        & (txn_total >= 15)
    ).astype("int64")

    # F11: shared_device_accounts (count of OTHER accounts sharing >=1 device)
    dev = devices[["account_id", "device_id"]].drop_duplicates().copy()
    dev["account_id"] = dev["account_id"].astype(str)
    dev["device_id"] = dev["device_id"].astype(str)
    dev_counts = dev.groupby("device_id")["account_id"].transform("count")
    shared_dev = dev[dev_counts > 1]
    if not shared_dev.empty:
        pairs = shared_dev.merge(shared_dev, on="device_id", suffixes=("_a", "_b"))
        pairs = pairs[pairs["account_id_a"] != pairs["account_id_b"]]
        shared_cnt = pairs.groupby("account_id_a")["account_id_b"].nunique()
        feat["shared_device_accounts"] = shared_cnt.reindex(idx, fill_value=0).astype("int64")
    else:
        feat["shared_device_accounts"] = np.int64(0)

    return feat.reset_index()


def compute_graph_features(
    accounts: pd.DataFrame,
    transactions: pd.DataFrame,
) -> pd.DataFrame:
    """Compute F12 (in_cycle) and F13 (chain_depth) using networkx.

    - in_cycle: 1 if the account lies on a directed cycle of length 3 or 4
      among transfers >= INR 2,000.
    - chain_depth: longest chain (max 6) of pass-through hops, where hop A -> B
      counts if B forwards >= 70% of that amount within 60 minutes.
    """
    all_ids = accounts["account_id"].astype(str).tolist()
    idx = pd.Index(all_ids, name="account_id")

    if transactions.empty:
        return pd.DataFrame(
            {"in_cycle": 0, "chain_depth": 0}, index=idx, dtype="int64"
        ).reset_index()

    tx = transactions[["from_account", "to_account", "amount_inr", "timestamp"]].copy()
    tx["from_account"] = tx["from_account"].astype(str)
    tx["to_account"] = tx["to_account"].astype(str)
    tx = tx[tx["from_account"] != tx["to_account"]]

    # --- F12: in_cycle (directed cycles of length 3 or 4 on transfers >= 2000) ---
    cycle_nodes: set[str] = set()
    big_edges = tx.loc[tx["amount_inr"] >= CYCLE_MIN_AMOUNT, ["from_account", "to_account"]].drop_duplicates()
    if not big_edges.empty:
        g_cycle = nx.DiGraph()
        g_cycle.add_edges_from(big_edges.itertuples(index=False, name=None))
        # Only nodes in SCCs of size >= 3 can lie on a cycle of length 3 or 4
        for scc in nx.strongly_connected_components(g_cycle):
            if len(scc) < 3:
                continue
            sub = g_cycle.subgraph(scc)
            for cycle in nx.simple_cycles(sub, length_bound=4):
                if 3 <= len(cycle) <= 4:
                    cycle_nodes.update(cycle)

    in_cycle = pd.Series(
        [1 if aid in cycle_nodes else 0 for aid in all_ids],
        index=idx,
        dtype="int64",
    )

    # --- F13: chain_depth (longest pass-through chain, max 6) ---
    # Build pass-through directed graph H: if incoming u->v has v forwarding >=70%
    # within 60 min, include (u->v) and each forwarding leg (v->w) in that window.
    ts_ns = tx["timestamp"].astype("datetime64[ns]").astype("int64").to_numpy()
    amt_arr = tx["amount_inr"].to_numpy(dtype=np.float64)
    from_arr = tx["from_account"].to_numpy()
    to_arr = tx["to_account"].to_numpy()

    # Group outbound txns sorted by timestamp per account for fast window lookup
    out_order = np.lexsort((ts_ns, pd.factorize(from_arr, sort=False)[0]))
    out_from_s = from_arr[out_order]
    out_to_s = to_arr[out_order]
    out_ts_s = ts_ns[out_order]
    out_amt_s = amt_arr[out_order]

    out_lookup: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
    if len(out_from_s) > 0:
        # Factorize preserves contiguous runs after lexsort by factorized codes
        # Use pandas diff on strings safely via unique index change
        change = np.empty(len(out_from_s), dtype=bool)
        change[0] = True
        change[1:] = out_from_s[1:] != out_from_s[:-1]
        starts = np.flatnonzero(change)
        ends = np.concatenate((starts[1:], [len(out_from_s)]))
        for s, e in zip(starts, ends):
            acc = str(out_from_s[s])
            csum = np.concatenate(([0.0], np.cumsum(out_amt_s[s:e])))
            out_lookup[acc] = (out_ts_s[s:e], csum, out_to_s[s:e])

    h_edges: set[tuple[str, str]] = set()
    for u, v, a, t in zip(from_arr, to_arr, amt_arr, ts_ns):
        sl = out_lookup.get(str(v))
        if sl is None:
            continue
        ot, ocsum, otargets = sl
        lo = int(np.searchsorted(ot, t, side="left"))
        hi = int(np.searchsorted(ot, t + SIXTY_MIN_NS, side="right"))
        if hi <= lo:
            continue
        fwd_amt = ocsum[hi] - ocsum[lo]
        if fwd_amt >= 0.70 * a:
            su, sv = str(u), str(v)
            h_edges.add((su, sv))
            # Add forwarding legs (avoid huge fan-out explosion while keeping real hops)
            for idx_w in range(lo, min(hi, lo + 25)):
                sw = str(otargets[idx_w])
                if sw != sv:
                    h_edges.add((sv, sw))

    depth_map: dict[str, int] = {}
    if h_edges:
        # Bounded longest-path DP (6 rounds, capped at MAX_CHAIN_DEPTH=6)
        # Tracks max incoming hop distance ending at each node, and also assigns
        # each node in a simple chain the length of the chain (max 6).
        h_graph = nx.DiGraph()
        h_graph.add_edges_from(h_edges)

        # In-direction longest path (capped at 6)
        in_dist = {n: 0 for n in h_graph.nodes()}
        for _ in range(MAX_CHAIN_DEPTH):
            updated = False
            next_dist = in_dist.copy()
            for u, v in h_graph.edges():
                cand = min(in_dist[u] + 1, MAX_CHAIN_DEPTH)
                if cand > next_dist[v]:
                    next_dist[v] = cand
                    updated = True
            in_dist = next_dist
            if not updated:
                break

        # Out-direction longest path (capped at 6)
        out_dist = {n: 0 for n in h_graph.nodes()}
        for _ in range(MAX_CHAIN_DEPTH):
            updated = False
            next_dist = out_dist.copy()
            for u, v in h_graph.edges():
                cand = min(out_dist[v] + 1, MAX_CHAIN_DEPTH)
                if cand > next_dist[u]:
                    next_dist[u] = cand
                    updated = True
            out_dist = next_dist
            if not updated:
                break

        for n in h_graph.nodes():
            depth_map[n] = min(in_dist[n] + out_dist[n], MAX_CHAIN_DEPTH)

    chain_depth = pd.Series(
        [int(depth_map.get(aid, 0)) for aid in all_ids],
        index=idx,
        dtype="int64",
    )

    return pd.DataFrame(
        {"in_cycle": in_cycle, "chain_depth": chain_depth}, index=idx
    ).reset_index()


def compute_all_features(
    accounts: pd.DataFrame,
    transactions: pd.DataFrame,
    devices: pd.DataFrame,
) -> pd.DataFrame:
    """Compute F01-F13 (base + graph features) per account."""
    base = compute_base_features(accounts, transactions, devices)
    graph = compute_graph_features(accounts, transactions)
    return base.merge(graph, on="account_id", how="left")
