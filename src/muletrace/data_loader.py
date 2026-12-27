"""Data loading and validation for MuleTrace CSV datasets.

Label isolation rule:
    `load_labels()` may ONLY be called by `model.py` and `evaluate.py`.
    Feature code, rule code, tracing code, and UI pages must never read labels.
"""

from pathlib import Path
from typing import Tuple

import pandas as pd

from muletrace import config

ACCOUNTS_COLUMNS = ("account_id", "account_type", "created_date", "city")
TRANSACTIONS_COLUMNS = (
    "txn_id",
    "from_account",
    "to_account",
    "amount_inr",
    "timestamp",
    "channel",
)
DEVICES_COLUMNS = ("account_id", "device_id")
LABELS_COLUMNS = ("account_id", "is_mule", "ring_id", "pattern_type")


def _validate_file_and_columns(df: pd.DataFrame, required: tuple[str, ...], name: str) -> None:
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValueError(f"{name} is missing required columns: {missing}")


def load_accounts(path: Path | None = None) -> pd.DataFrame:
    """Load and validate accounts.csv."""
    csv_path = Path(path) if path is not None else config.ACCOUNTS_PATH
    if not csv_path.exists():
        raise FileNotFoundError(f"Accounts file not found: {csv_path}")

    df = pd.read_csv(
        csv_path,
        dtype={
            "account_id": "string",
            "account_type": "string",
            "city": "string",
        },
    )
    _validate_file_and_columns(df, ACCOUNTS_COLUMNS, "accounts.csv")
    df["created_date"] = pd.to_datetime(df["created_date"], format="%Y-%m-%d", errors="raise")
    return df


def load_transactions(path: Path | None = None) -> pd.DataFrame:
    """Load and validate transactions.csv with fast timestamp parsing."""
    csv_path = Path(path) if path is not None else config.TRANSACTIONS_PATH
    if not csv_path.exists():
        raise FileNotFoundError(f"Transactions file not found: {csv_path}")

    df = pd.read_csv(
        csv_path,
        dtype={
            "txn_id": "string",
            "from_account": "string",
            "to_account": "string",
            "amount_inr": "float64",
            "channel": "string",
        },
    )
    _validate_file_and_columns(df, TRANSACTIONS_COLUMNS, "transactions.csv")
    df["timestamp"] = pd.to_datetime(
        df["timestamp"], format="%Y-%m-%d %H:%M:%S", errors="raise"
    )
    if (df["amount_inr"] < 0).any():
        raise ValueError("transactions.csv contains negative amount_inr values")
    return df


def load_devices(path: Path | None = None) -> pd.DataFrame:
    """Load and validate devices.csv."""
    csv_path = Path(path) if path is not None else config.DEVICES_PATH
    if not csv_path.exists():
        raise FileNotFoundError(f"Devices file not found: {csv_path}")

    df = pd.read_csv(
        csv_path,
        dtype={
            "account_id": "string",
            "device_id": "string",
        },
    )
    _validate_file_and_columns(df, DEVICES_COLUMNS, "devices.csv")
    return df


def load_data() -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load the three non-label CSV datasets: (accounts, transactions, devices)."""
    return load_accounts(), load_transactions(), load_devices()


def load_labels(path: Path | None = None) -> pd.DataFrame:
    """Load labels.csv. ONLY for use by model training (model.py) and evaluation (evaluate.py)."""
    csv_path = Path(path) if path is not None else config.LABELS_PATH
    if not csv_path.exists():
        raise FileNotFoundError(f"Labels file not found: {csv_path}")

    df = pd.read_csv(
        csv_path,
        dtype={
            "account_id": "string",
            "is_mule": "int64",
            "ring_id": "string",
            "pattern_type": "string",
        },
    )
    _validate_file_and_columns(df, LABELS_COLUMNS, "labels.csv")
    df["ring_id"] = df["ring_id"].fillna("")
    return df
