"""Tests for muletrace.data_loader and load performance."""

import sys
import time
from pathlib import Path

import pandas as pd
import pytest

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from muletrace import data_loader  # noqa: E402


def test_load_accounts_valid():
    accounts = data_loader.load_accounts()
    assert len(accounts) == 8000
    assert list(accounts.columns) == ["account_id", "account_type", "created_date", "city"]
    assert pd.api.types.is_datetime64_any_dtype(accounts["created_date"])
    assert accounts["account_id"].isna().sum() == 0
    assert accounts["account_id"].is_unique


def test_load_transactions_valid_and_fast():
    t0 = time.perf_counter()
    txns = data_loader.load_transactions()
    elapsed = time.perf_counter() - t0

    assert len(txns) > 100000
    assert list(txns.columns) == [
        "txn_id",
        "from_account",
        "to_account",
        "amount_inr",
        "timestamp",
        "channel",
    ]
    assert pd.api.types.is_datetime64_any_dtype(txns["timestamp"])
    assert pd.api.types.is_float_dtype(txns["amount_inr"])
    assert txns[["txn_id", "from_account", "to_account", "amount_inr", "timestamp"]].isna().sum().sum() == 0
    assert (txns["amount_inr"] >= 0).all()
    assert elapsed < 2.0, f"Loading transactions took {elapsed:.3f}s (limit: 2.0s)"


def test_load_devices_valid():
    devices = data_loader.load_devices()
    assert len(devices) > 0
    assert list(devices.columns) == ["account_id", "device_id"]
    assert devices.isna().sum().sum() == 0


def test_load_data_returns_three_frames():
    accounts, txns, devices = data_loader.load_data()
    assert len(accounts) == 8000
    assert len(txns) > 100000
    assert len(devices) > 0


def test_validation_error_on_missing_column(tmp_path: Path):
    bad_csv = tmp_path / "bad_accounts.csv"
    bad_csv.write_text("account_id,account_type\nACC1,salaried\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing required columns"):
        data_loader.load_accounts(bad_csv)


def test_file_not_found_raises(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        data_loader.load_transactions(tmp_path / "does_not_exist.csv")
