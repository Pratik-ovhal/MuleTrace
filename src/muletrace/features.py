"""Account-level feature engineering (F01-F11) for MuleTrace.

Strictly uses accounts, transactions, and devices only — NEVER labels.
"""

from __future__ import annotations

from collections import Counter

import numpy as np
import pandas as pd

NO_PASSTHROUGH_MINUTES = 99999.0
TWO_HOURS_NS = np.int64(2 * 3600 * 1_000_000_000)
THIRTY_MIN_NS = np.int64(30 * 60 * 1_000_000_000)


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
    tx["is_night"] = (tx["timestamp"].dt.hour < 5).astype(np.int64)
    tx["is_round"] = np.isclose(tx["amount_inr"] % 100.0, 0.0, atol=1e-6).astype(np.int64)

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
    first_ts = in_first.combine(out_first, lambda a, b: min(a, b) if pd.notna(a) and pd.notna(b) else (a if pd.notna(a) else b))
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
