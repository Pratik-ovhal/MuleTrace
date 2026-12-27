"""ML model training, ring-grouped train/test split, and OOF threshold selection.

Label isolation rule: `model.py` is one of the two modules permitted to call
`data_loader.load_labels()` (the other is `evaluate.py`).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score
from sklearn.model_selection import GroupKFold, train_test_split

from muletrace import config
from muletrace.data_loader import load_labels
from muletrace.scoring import blend_scores


def make_random_forest(random_state: int = config.RANDOM_STATE) -> RandomForestClassifier:
    """Create the fixed RandomForestClassifier specified in PLAN.md Section 2."""
    return RandomForestClassifier(
        n_estimators=300,
        class_weight="balanced_subsample",
        min_samples_leaf=3,
        random_state=random_state,
        n_jobs=-1,
    )


def create_group_split(
    labels: pd.DataFrame,
    test_ring_count: int = 6,
    normal_test_size: float = 0.30,
    random_state: int = config.RANDOM_STATE,
) -> Tuple[pd.Index, pd.Index, Dict[str, object]]:
    """Split accounts into train and test with zero ring leakage (PLAN.md Section 4.5).

    - Mule rings: split by ring_id (default 14 rings train, 6 rings test).
    - Normal accounts (including hard negatives): stratified 70/30 random split
      on pattern_type so every hard-negative type appears in both splits.
    """
    lbl = labels.copy()
    lbl["account_id"] = lbl["account_id"].astype(str)
    lbl["ring_id"] = lbl["ring_id"].fillna("").astype(str)
    lbl["pattern_type"] = lbl["pattern_type"].fillna("normal").astype(str)

    rng = np.random.default_rng(random_state)

    mule_mask = lbl["is_mule"] == 1
    mules = lbl[mule_mask]
    normals = lbl[~mule_mask]

    all_rings = sorted(mules["ring_id"].unique().tolist())
    shuffled_rings = list(all_rings)
    rng.shuffle(shuffled_rings)

    test_rings = sorted(shuffled_rings[:test_ring_count])
    train_rings = sorted(shuffled_rings[test_ring_count:])

    train_mules = mules.loc[mules["ring_id"].isin(train_rings), "account_id"]
    test_mules = mules.loc[mules["ring_id"].isin(test_rings), "account_id"]

    # Stratify normal + hard-negative accounts on pattern_type
    strat_col = normals["pattern_type"]
    train_norm, test_norm = train_test_split(
        normals["account_id"],
        test_size=normal_test_size,
        random_state=random_state,
        stratify=strat_col,
    )

    train_ids = pd.Index(pd.concat([train_mules, train_norm], ignore_index=True))
    test_ids = pd.Index(pd.concat([test_mules, test_norm], ignore_index=True))

    split_info: Dict[str, object] = {
        "train_rings": train_rings,
        "test_rings": test_rings,
        "n_train_rings": len(train_rings),
        "n_test_rings": len(test_rings),
        "n_train_accounts": int(len(train_ids)),
        "n_test_accounts": int(len(test_ids)),
        "n_train_mules": int(len(train_mules)),
        "n_test_mules": int(len(test_mules)),
        "n_train_normal": int(len(train_norm)),
        "n_test_normal": int(len(test_norm)),
    }
    return train_ids, test_ids, split_info


def select_threshold_from_oof(
    y_true: np.ndarray,
    oof_final_score: np.ndarray,
    max_false_alert_rate: float = 0.01,
) -> Dict[str, float | int]:
    """Select the lowest threshold with OOF false-alert rate <= 1% maximizing F1."""
    y = np.asarray(y_true, dtype=np.int64)
    scores = np.asarray(oof_final_score, dtype=np.int64)
    n_neg = int((y == 0).sum())

    best_thresh = 100
    best_f1 = -1.0
    best_far = 1.0

    for thresh in range(0, 101):
        pred = (scores >= thresh).astype(np.int64)
        fp = int(((pred == 1) & (y == 0)).sum())
        far = fp / n_neg if n_neg > 0 else 0.0
        if far <= max_false_alert_rate:
            f1 = float(f1_score(y, pred, zero_division=0))
            if f1 > best_f1:
                best_f1 = f1
                best_thresh = thresh
                best_far = far

    return {
        "alert_threshold": int(best_thresh),
        "oof_f1_at_threshold": round(best_f1, 4),
        "oof_far_at_threshold": round(best_far, 6),
    }


def train_and_freeze(
    features: pd.DataFrame,
    rule_scores_df: pd.DataFrame,
    labels: pd.DataFrame | None = None,
    rule_weights: Dict[str, float] | None = None,
    save_artifacts: bool = True,
) -> Tuple[RandomForestClassifier, Dict[str, object], pd.DataFrame]:
    """Run group split, 5-fold GroupKFold OOF threshold selection, fit final RF, and freeze config.

    Returns:
        (final_model, config_dict, oof_predictions_df)
    """
    lbl = load_labels() if labels is None else labels.copy()
    lbl["account_id"] = lbl["account_id"].astype(str)
    lbl["ring_id"] = lbl["ring_id"].fillna("").astype(str)

    # Merge features + F14 neighbor_risk + rule_score + labels (only inside model.py!)
    feat_df = features.copy()
    feat_df["account_id"] = feat_df["account_id"].astype(str)
    rs_df = rule_scores_df[["account_id", "neighbor_risk", "rule_score"]].copy()
    rs_df["account_id"] = rs_df["account_id"].astype(str)

    full = feat_df.merge(rs_df, on="account_id", how="left")
    full = full.merge(lbl[["account_id", "is_mule", "ring_id", "pattern_type"]], on="account_id", how="inner")

    feature_cols = list(config.FEATURE_COLUMNS)
    train_ids, test_ids, split_info = create_group_split(lbl, random_state=config.RANDOM_STATE)

    train_df = full[full["account_id"].isin(train_ids)].reset_index(drop=True)
    X_train = train_df[feature_cols].to_numpy(dtype=np.float64)
    y_train = train_df["is_mule"].to_numpy(dtype=np.int64)
    rs_train = train_df["rule_score"].to_numpy(dtype=np.float64)

    # Assign GroupKFold groups: mules grouped by ring_id; each normal account gets a random group
    rng = np.random.default_rng(config.RANDOM_STATE)
    n_splits = 5
    groups = np.empty(len(train_df), dtype=object)
    is_mule_train = y_train == 1
    groups[is_mule_train] = train_df.loc[is_mule_train, "ring_id"].to_numpy()
    n_norm_train = int((~is_mule_train).sum())
    groups[~is_mule_train] = [f"NORM_G{g}" for g in rng.integers(0, n_splits, size=n_norm_train)]

    gkf = GroupKFold(n_splits=n_splits)
    oof_ml_prob = np.zeros(len(train_df), dtype=np.float64)

    for fold_idx, (tr_idx, val_idx) in enumerate(gkf.split(X_train, y_train, groups=groups)):
        clf_fold = make_random_forest(random_state=config.RANDOM_STATE + fold_idx)
        clf_fold.fit(X_train[tr_idx], y_train[tr_idx])
        oof_ml_prob[val_idx] = clf_fold.predict_proba(X_train[val_idx])[:, 1]

    oof_final_score = blend_scores(rs_train, oof_ml_prob)
    thresh_info = select_threshold_from_oof(y_train, oof_final_score, max_false_alert_rate=0.01)

    # Fit final model on ALL training data (never touching test split)
    final_model = make_random_forest(random_state=config.RANDOM_STATE)
    final_model.fit(X_train, y_train)

    frozen_weights = dict(config.DEFAULT_RULE_WEIGHTS if rule_weights is None else rule_weights)
    config_dict: Dict[str, object] = {
        "alert_threshold": int(thresh_info["alert_threshold"]),
        "oof_f1_at_threshold": float(thresh_info["oof_f1_at_threshold"]),
        "oof_far_at_threshold": float(thresh_info["oof_far_at_threshold"]),
        "max_oof_false_alert_rate": 0.01,
        "rule_blend_weight": config.RULE_BLEND_WEIGHT,
        "ml_blend_weight": config.ML_BLEND_WEIGHT,
        "high_risk_min": config.HIGH_RISK_MIN,
        "medium_risk_min": config.MEDIUM_RISK_MIN,
        "feature_columns": feature_cols,
        "frozen_rule_weights": frozen_weights,
        "random_state": config.RANDOM_STATE,
        "cv_strategy": "GroupKFold(n_splits=5) on train split (by ring_id; normals randomly grouped)",
        "split": split_info,
    }

    if save_artifacts:
        config.ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
        joblib.dump(final_model, config.MODEL_PATH)
        Path(config.CONFIG_PATH).write_text(json.dumps(config_dict, indent=2), encoding="utf-8")

    oof_df = pd.DataFrame(
        {
            "account_id": train_df["account_id"],
            "is_mule": y_train,
            "rule_score": rs_train,
            "oof_ml_prob": oof_ml_prob,
            "oof_final_score": oof_final_score,
        }
    )
    return final_model, config_dict, oof_df
