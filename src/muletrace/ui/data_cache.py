"""Cached loaders for UI pages. Never loads labels.csv."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

import pandas as pd
import streamlit as st

from muletrace import config
from muletrace.data_loader import load_accounts, load_devices, load_transactions


@st.cache_data(show_spinner=False)
def get_accounts() -> pd.DataFrame:
    return load_accounts()


@st.cache_data(show_spinner=False)
def get_transactions() -> pd.DataFrame:
    return load_transactions()


@st.cache_data(show_spinner=False)
def get_devices() -> pd.DataFrame:
    return load_devices()


@st.cache_data(show_spinner=False)
def get_features() -> pd.DataFrame:
    df = pd.read_csv(config.FEATURES_PATH, dtype={"account_id": "string"})
    if "last_activity" in df.columns:
        df["last_activity"] = df["last_activity"].fillna("").astype(str)
    return df


@st.cache_data(show_spinner=False)
def get_scores() -> pd.DataFrame:
    return pd.read_csv(
        config.SCORES_PATH,
        dtype={"account_id": "string", "band": "string"},
    )


@st.cache_data(show_spinner=False)
def get_reasons() -> Dict[str, Dict[str, object]]:
    return json.loads(Path(config.REASONS_PATH).read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def get_metrics() -> Dict[str, object]:
    return json.loads(Path(config.METRICS_PATH).read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def get_frozen_config() -> Dict[str, object]:
    return json.loads(Path(config.CONFIG_PATH).read_text(encoding="utf-8"))
