"""Precompute all MuleTrace artifacts end to end.

Outputs written to artifacts/:
  - features.csv     (account_id + F01..F14 + latest activity timestamp + connected count)
  - scores.csv       (account_id, rule_score, ml_prob, final_score, band, flagged)
  - reasons.json     (plain-language top reasons and detected pattern per account)
  - metrics.json     (held-out TEST split evaluation metrics)
  - config.json      (frozen rule weights, OOF alert threshold, split metadata)
  - model.joblib     (fitted RandomForestClassifier)

Label isolation: this script never reads labels.csv directly; only
`model.py` and `evaluate.py` read labels.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from muletrace import config  # noqa: E402
from muletrace.data_loader import load_data  # noqa: E402
from muletrace.evaluate import evaluate_model  # noqa: E402
from muletrace.explain import generate_reasons  # noqa: E402
from muletrace.features import compute_all_features  # noqa: E402
from muletrace.model import train_and_freeze  # noqa: E402
from muletrace.rules import compute_rule_scores  # noqa: E402
from muletrace.scoring import build_scores_table  # noqa: E402


def _add_activity_metadata(features_df, transactions_df):
    """Attach last_activity timestamp and distinct counterparty count for UI display."""
    tx = transactions_df[["from_account", "to_account", "timestamp"]].copy()
    tx["from_account"] = tx["from_account"].astype(str)
    tx["to_account"] = tx["to_account"].astype(str)

    # Latest timestamp touching each account
    last_out = tx.groupby("from_account")["timestamp"].max()
    last_in = tx.groupby("to_account")["timestamp"].max()
    all_ids = features_df["account_id"].astype(str)
    lo = last_out.reindex(all_ids)
    li = last_in.reindex(all_ids)
    last_ts = lo.combine(li, lambda a, b: max(a, b) if a is not None and b is not None and str(a) != "NaT" and str(b) != "NaT" else (a if str(a) != "NaT" else b))

    # Distinct connected accounts (unique union of senders & receivers)
    pairs_a = tx[["from_account", "to_account"]].rename(columns={"from_account": "acc", "to_account": "nbr"})
    pairs_b = tx[["to_account", "from_account"]].rename(columns={"to_account": "acc", "from_account": "nbr"})
    pairs = pd.concat([pairs_a, pairs_b], ignore_index=True)
    pairs = pairs[pairs["acc"] != pairs["nbr"]].drop_duplicates()
    conn_cnt = pairs.groupby("acc")["nbr"].count()

    out = features_df.copy()
    out["last_activity"] = last_ts.dt.strftime("%Y-%m-%d %H:%M:%S").fillna("").to_numpy()
    out["connected_accounts"] = conn_cnt.reindex(all_ids).fillna(0).astype(int).to_numpy()
    return out


def main() -> None:
    config.ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    timings = {}
    t_all = time.perf_counter()

    t0 = time.perf_counter()
    accounts, transactions, devices = load_data()
    timings["load_data"] = time.perf_counter() - t0
    print(f"[1/6] Loaded data ({len(accounts):,} accounts, {len(transactions):,} txns, {len(devices):,} devices) in {timings['load_data']:.2f}s")

    t0 = time.perf_counter()
    features_df = compute_all_features(accounts, transactions, devices)
    timings["features_F01_F13"] = time.perf_counter() - t0
    print(f"[2/6] Computed F01-F13 ({features_df.shape}) in {timings['features_F01_F13']:.2f}s")

    t0 = time.perf_counter()
    rule_scores_df, contrib_df = compute_rule_scores(features_df, transactions)
    features_full = features_df.merge(
        rule_scores_df[["account_id", "neighbor_risk"]], on="account_id", how="left"
    )
    features_full = _add_activity_metadata(features_full, transactions)
    timings["rules_and_F14"] = time.perf_counter() - t0
    print(f"[3/6] Computed rule scores + F14 neighbor_risk in {timings['rules_and_F14']:.2f}s")

    t0 = time.perf_counter()
    final_model, cfg, _ = train_and_freeze(
        features_df, rule_scores_df, save_artifacts=True
    )
    timings["train_and_oof_threshold"] = time.perf_counter() - t0
    print(
        f"[4/6] Trained RF + OOF threshold={cfg['alert_threshold']} "
        f"(OOF F1={cfg['oof_f1_at_threshold']}, OOF FAR={cfg['oof_far_at_threshold']:.4%}) "
        f"in {timings['train_and_oof_threshold']:.2f}s"
    )

    t0 = time.perf_counter()
    metrics = evaluate_model(
        features_df, rule_scores_df, model=final_model, cfg=cfg, save_path=config.METRICS_PATH
    )
    timings["evaluate_test"] = time.perf_counter() - t0
    print(
        f"[5/6] Evaluated TEST split: P={metrics['precision']:.2%}, R={metrics['recall']:.2%}, "
        f"FAR={metrics['false_alert_rate']:.2%}, F1={metrics['f1']:.4f} "
        f"in {timings['evaluate_test']:.2f}s"
    )

    t0 = time.perf_counter()
    feature_cols = list(cfg["feature_columns"])
    X_all = features_full[feature_cols].to_numpy(dtype=np.float64)
    ml_prob_all = final_model.predict_proba(X_all)[:, 1]
    scores_df = build_scores_table(
        account_ids=features_full["account_id"],
        rule_score=rule_scores_df["rule_score"],
        ml_prob=ml_prob_all,
        alert_threshold=int(cfg["alert_threshold"]),
    )

    # Generate plain-language reasons using final blended risk band + rule contributions
    scores_for_reasons = scores_df.merge(
        rule_scores_df[["account_id", "neighbor_risk"]], on="account_id", how="left"
    )
    reasons = generate_reasons(features_full, scores_for_reasons, contrib_df, band_col="band")

    # Persist CSV and JSON artifacts
    features_full.to_csv(config.FEATURES_PATH, index=False)
    scores_df.to_csv(config.SCORES_PATH, index=False)
    Path(config.REASONS_PATH).write_text(json.dumps(reasons, indent=2), encoding="utf-8")
    timings["score_explain_write"] = time.perf_counter() - t0
    timings["total"] = time.perf_counter() - t_all
    print(f"[6/6] Wrote features.csv, scores.csv, reasons.json in {timings['score_explain_write']:.2f}s")

    print("\n--- Timing Summary ---")
    for step, sec in timings.items():
        print(f"  {step:26s}: {sec:6.2f}s")

    print("\n--- Artifact Summary ---")
    for path in (
        config.FEATURES_PATH,
        config.SCORES_PATH,
        config.REASONS_PATH,
        config.METRICS_PATH,
        config.CONFIG_PATH,
        config.MODEL_PATH,
    ):
        size_kb = path.stat().st_size / 1024.0
        print(f"  {path.name:16s}: {size_kb:8.1f} KB")

    print(
        f"\nAll accounts (includes training data): "
        f"{int(scores_df['flagged'].sum())} flagged | "
        f"HIGH={int((scores_df['band'] == 'HIGH').sum())}, "
        f"MEDIUM={int((scores_df['band'] == 'MEDIUM').sum())}, "
        f"LOW={int((scores_df['band'] == 'LOW').sum())}"
    )


if __name__ == "__main__":
    main()
