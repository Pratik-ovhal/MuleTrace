"""Model and rule evaluation on the held-out TEST split (PLAN.md Section 4.6).

Label isolation rule: `evaluate.py` is one of the two modules permitted to call
`data_loader.load_labels()` (the other is `model.py`).
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Dict, List

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, confusion_matrix, f1_score, precision_score, recall_score

from muletrace import config
from muletrace.data_loader import load_labels
from muletrace.scoring import blend_scores

HARD_NEGATIVE_LABELS = {
    "hard_negative_busy_shop": "Busy shops",
    "hard_negative_payroll": "Payroll employers",
    "hard_negative_landlord_forward": "Landlords forwarding rent",
    "hard_negative_family_device": "Family shared devices",
}

HARD_NEGATIVE_DESCRIPTIONS = {
    "hard_negative_busy_shop": "Many small UPI inflows retained and settled to regular suppliers slowly.",
    "hard_negative_payroll": "Predictable fan-out to recurring employee salary accounts inside a short window.",
    "hard_negative_landlord_forward": "Recurring transfers between established long-tenure accounts.",
    "hard_negative_family_device": "Shared handset among household accounts with normal holding times.",
}


def _binary_metrics(y_true: np.ndarray, y_pred: np.ndarray, y_score: np.ndarray) -> Dict[str, object]:
    """Compute precision, recall, false-alert rate, F1, PR-AUC, and confusion matrix."""
    y = np.asarray(y_true, dtype=np.int64)
    p = np.asarray(y_pred, dtype=np.int64)
    s = np.asarray(y_score, dtype=np.float64)

    tn, fp, fn, tp = [int(x) for x in confusion_matrix(y, p, labels=[0, 1]).ravel()]
    n_neg = tn + fp
    far = fp / n_neg if n_neg > 0 else 0.0

    return {
        "precision": round(float(precision_score(y, p, zero_division=0)), 4),
        "recall": round(float(recall_score(y, p, zero_division=0)), 4),
        "false_alert_rate": round(float(far), 6),
        "f1": round(float(f1_score(y, p, zero_division=0)), 4),
        "pr_auc": round(float(average_precision_score(y, s)), 4) if y.sum() > 0 else 0.0,
        "confusion_matrix": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
    }


def evaluate_model(
    features: pd.DataFrame,
    rule_scores_df: pd.DataFrame,
    model=None,
    cfg: Dict[str, object] | None = None,
    labels: pd.DataFrame | None = None,
    save_path: Path | None = config.METRICS_PATH,
) -> Dict[str, object]:
    """Evaluate frozen model + rules on the held-out TEST split and save metrics.json."""
    cfg_data = (
        json.loads(Path(config.CONFIG_PATH).read_text(encoding="utf-8"))
        if cfg is None
        else cfg
    )
    clf = joblib.load(config.MODEL_PATH) if model is None else model
    lbl = load_labels() if labels is None else labels.copy()

    lbl["account_id"] = lbl["account_id"].astype(str)
    lbl["pattern_type"] = lbl["pattern_type"].fillna("normal").astype(str)

    feat_df = features.copy()
    feat_df["account_id"] = feat_df["account_id"].astype(str)
    rs_df = rule_scores_df[["account_id", "neighbor_risk", "rule_score"]].copy()
    rs_df["account_id"] = rs_df["account_id"].astype(str)

    full = feat_df.merge(rs_df, on="account_id", how="left")
    full = full.merge(lbl[["account_id", "is_mule", "ring_id", "pattern_type"]], on="account_id", how="inner")

    feature_cols = list(cfg_data["feature_columns"])
    threshold = int(cfg_data["alert_threshold"])
    split_info = dict(cfg_data["split"])
    test_rings = set(split_info["test_rings"])

    # Measure scoring latency across all 8,000 accounts (ML inference + blend)
    X_all = full[feature_cols].to_numpy(dtype=np.float64)
    rs_all = full["rule_score"].to_numpy(dtype=np.float64)
    t0 = time.perf_counter()
    ml_prob_all = clf.predict_proba(X_all)[:, 1]
    final_score_all = blend_scores(rs_all, ml_prob_all)
    total_sec = time.perf_counter() - t0
    ms_per_account = (total_sec * 1000.0) / max(len(full), 1)

    full["ml_prob"] = ml_prob_all
    full["final_score"] = final_score_all
    full["pred_hybrid"] = (full["final_score"] >= threshold).astype(np.int64)
    full["pred_rule_only"] = (full["rule_score"] >= threshold).astype(np.int64)

    # Reconstruct exact test split from frozen config split metadata
    # (uses test_rings for mules; matches the 70/30 stratified normal split deterministically)
    from muletrace.model import create_group_split

    _, test_ids, _ = create_group_split(lbl, random_state=int(cfg_data.get("random_state", 42)))
    test_df = full[full["account_id"].isin(test_ids)].copy()

    # Safety check: verify zero ring overlap
    actual_test_rings = set(test_df.loc[test_df["is_mule"] == 1, "ring_id"].astype(str).unique())
    assert actual_test_rings == test_rings, "Test split rings do not match frozen config!"

    y_test = test_df["is_mule"].to_numpy(dtype=np.int64)
    hybrid_metrics = _binary_metrics(
        y_test,
        test_df["pred_hybrid"].to_numpy(),
        test_df["final_score"].to_numpy(),
    )
    rule_only_metrics = _binary_metrics(
        y_test,
        test_df["pred_rule_only"].to_numpy(),
        test_df["rule_score"].to_numpy(),
    )

    # Per-pattern recall on TEST split (mule patterns only)
    mule_test = test_df[test_df["is_mule"] == 1]
    per_pattern: List[Dict[str, object]] = []
    for pat, grp in mule_test.groupby("pattern_type"):
        total = int(len(grp))
        caught = int(grp["pred_hybrid"].sum())
        per_pattern.append(
            {
                "pattern_type": str(pat),
                "caught": caught,
                "total": total,
                "recall": round(caught / total, 4) if total > 0 else 0.0,
            }
        )
    per_pattern.sort(key=lambda r: str(r["pattern_type"]))

    # Hard-negative table on TEST split
    hard_negatives: List[Dict[str, object]] = []
    for hn_key, hn_label in HARD_NEGATIVE_LABELS.items():
        grp = test_df[test_df["pattern_type"] == hn_key]
        total = int(len(grp))
        flagged = int(grp["pred_hybrid"].sum())
        hard_negatives.append(
            {
                "pattern_type": hn_key,
                "label": hn_label,
                "description": HARD_NEGATIVE_DESCRIPTIONS[hn_key],
                "flagged": flagged,
                "total": total,
            }
        )

    # Clearly labelled whole-dataset summary (includes training data)
    all_summary = {
        "note": "all accounts (includes training data)",
        "total_accounts": int(len(full)),
        "flagged_accounts": int(full["pred_hybrid"].sum()),
        "high_risk_accounts": int((full["final_score"] >= config.HIGH_RISK_MIN).sum()),
        "medium_risk_accounts": int(
            ((full["final_score"] >= config.MEDIUM_RISK_MIN) & (full["final_score"] < config.HIGH_RISK_MIN)).sum()
        ),
        "low_risk_accounts": int((full["final_score"] < config.MEDIUM_RISK_MIN).sum()),
    }

    metrics: Dict[str, object] = {
        "evaluated_on": "TEST split (held-out unseen rings)",
        "alert_threshold": threshold,
        "precision": hybrid_metrics["precision"],
        "recall": hybrid_metrics["recall"],
        "false_alert_rate": hybrid_metrics["false_alert_rate"],
        "f1": hybrid_metrics["f1"],
        "pr_auc": hybrid_metrics["pr_auc"],
        "confusion_matrix": hybrid_metrics["confusion_matrix"],
        "rule_only_baseline": rule_only_metrics,
        "per_pattern_recall": per_pattern,
        "hard_negatives": hard_negatives,
        "latency": {
            "ms_per_account": round(ms_per_account, 4),
            "total_seconds_all_accounts": round(total_sec, 4),
            "accounts_scored": int(len(full)),
        },
        "split": split_info,
        "all_accounts_summary": all_summary,
    }

    if save_path is not None:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        Path(save_path).write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    return metrics
