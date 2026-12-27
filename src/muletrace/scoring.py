"""Score blending, risk banding, and threshold application (PLAN.md Section 4.4).

Never reads labels.csv.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from muletrace import config


def blend_scores(
    rule_score: np.ndarray | pd.Series,
    ml_prob: np.ndarray | pd.Series,
    rule_weight: float = config.RULE_BLEND_WEIGHT,
    ml_weight: float = config.ML_BLEND_WEIGHT,
) -> np.ndarray:
    """Compute final_score = round(0.6 * rule_score + 0.4 * 100 * ml_prob), clipped to [0, 100]."""
    rs = np.asarray(rule_score, dtype=np.float64)
    mp = np.asarray(ml_prob, dtype=np.float64)
    blended = np.round(rule_weight * rs + ml_weight * 100.0 * mp)
    return np.clip(blended, 0, 100).astype(np.int64)


def assign_risk_band(score: float | int) -> str:
    """Map numeric score (0-100) to HIGH (>=70), MEDIUM (40-69), or LOW (<40)."""
    if score >= config.HIGH_RISK_MIN:
        return "HIGH"
    if score >= config.MEDIUM_RISK_MIN:
        return "MEDIUM"
    return "LOW"


def assign_risk_bands(scores: np.ndarray | pd.Series) -> pd.Series:
    """Vectorized risk band assignment."""
    arr = np.asarray(scores, dtype=np.float64)
    bands = np.where(
        arr >= config.HIGH_RISK_MIN,
        "HIGH",
        np.where(arr >= config.MEDIUM_RISK_MIN, "MEDIUM", "LOW"),
    )
    if isinstance(scores, pd.Series):
        return pd.Series(bands, index=scores.index, name="band")
    return pd.Series(bands, name="band")


def build_scores_table(
    account_ids: pd.Series,
    rule_score: pd.Series | np.ndarray,
    ml_prob: pd.Series | np.ndarray,
    alert_threshold: int,
) -> pd.DataFrame:
    """Build the canonical scores dataframe persisted to artifacts/scores.csv."""
    rs = np.asarray(rule_score, dtype=np.float64)
    mp = np.asarray(ml_prob, dtype=np.float64)
    final_score = blend_scores(rs, mp)
    bands = assign_risk_bands(final_score).to_numpy()
    flagged = (final_score >= int(alert_threshold)).astype(np.int64)

    return pd.DataFrame(
        {
            "account_id": account_ids.astype(str).to_numpy(),
            "rule_score": np.round(rs, 2),
            "ml_prob": np.round(mp, 6),
            "final_score": final_score,
            "band": bands,
            "flagged": flagged,
        }
    )
