"""Central configuration and constants for MuleTrace."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"

# Data paths (NOTE: LABELS_PATH must only be read via data_loader.load_labels()
# by model.py and evaluate.py).
ACCOUNTS_PATH = DATA_DIR / "accounts.csv"
TRANSACTIONS_PATH = DATA_DIR / "transactions.csv"
DEVICES_PATH = DATA_DIR / "devices.csv"
LABELS_PATH = DATA_DIR / "labels.csv"

# Artifact paths
FEATURES_PATH = ARTIFACTS_DIR / "features.csv"
SCORES_PATH = ARTIFACTS_DIR / "scores.csv"
REASONS_PATH = ARTIFACTS_DIR / "reasons.json"
METRICS_PATH = ARTIFACTS_DIR / "metrics.json"
CONFIG_PATH = ARTIFACTS_DIR / "config.json"
MODEL_PATH = ARTIFACTS_DIR / "model.joblib"

# Reproducibility
RANDOM_STATE = 42

# Blending & risk bands (PLAN.md Section 4.4)
RULE_BLEND_WEIGHT = 0.6
ML_BLEND_WEIGHT = 0.4
HIGH_RISK_MIN = 70
MEDIUM_RISK_MIN = 40

# Reactive tracing parameters (PLAN.md Section 4.7)
TRACE_MAX_HOPS = 5
TRACE_WINDOW_HOURS = 72
TRACE_MAX_NODES = 40

# Model feature columns (F01-F14)
FEATURE_COLUMNS = [
    "in_count",
    "out_count",
    "unique_senders",
    "unique_receivers",
    "total_in",
    "total_out",
    "forward_ratio",
    "passthrough_median_min",
    "fast_forward_share",
    "max_senders_2h",
    "max_receivers_2h",
    "night_share",
    "round_share",
    "account_age_days",
    "is_new",
    "new_burst",
    "shared_device_accounts",
    "in_cycle",
    "chain_depth",
    "neighbor_risk",
]

# Default starting rule weights (PLAN.md Section 4.2).
# Tuned on the training split only and frozen in artifacts/config.json before evaluation.
DEFAULT_RULE_WEIGHTS = {
    "fast_forward_share": 30.0,
    "max_senders_2h": 20.0,
    "max_receivers_2h": 15.0,
    "in_cycle": 20.0,
    "chain_depth": 15.0,
    "shared_device_accounts": 15.0,
    "new_burst": 15.0,
    "night_share": 8.0,
    "round_share": 8.0,
    "neighbor_risk": 10.0,
}

# Compliance wording (PLAN.md Rule 7)
FOOTER_TEXT = "Alerts indicate potential risk for human review, not proof of wrongdoing."
SYNTHETIC_BADGE_TEXT = "Demo: synthetic data"
