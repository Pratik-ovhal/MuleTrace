"""Unit tests for Phase 5 bonus features: fund-flow replay, case summary, CSV & GraphML exports."""

from __future__ import annotations

import csv
import io
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from muletrace.data_loader import load_devices, load_transactions
from muletrace.exports import (
    build_case_summary,
    build_trace_csv,
    build_trace_graphml,
    filter_trace_by_step,
)
from muletrace.trace import find_transaction, trace_money_trail


def _sample_trace() -> tuple[dict, dict]:
    txns = load_transactions()
    devices = load_devices()
    import pandas as pd

    scores = pd.read_csv("artifacts/scores.csv")
    reasons = json.loads(Path("artifacts/reasons.json").read_text(encoding="utf-8"))
    seed = find_transaction(txns, txn_id="TXN000093898")
    assert seed is not None
    trace_result = trace_money_trail(seed, txns, scores, devices=devices)
    return trace_result, reasons


def test_filter_trace_by_step_reveals_in_order() -> None:
    trace_result, _ = _sample_trace()
    total = len(trace_result["timeline"])
    assert total >= 2

    step1 = filter_trace_by_step(trace_result, 1)
    assert len(step1["timeline"]) == 1
    assert len(step1["edges"]) == 1
    assert len(step1["nodes"]) == 2
    assert step1["timeline"][0]["txn_id"] == trace_result["timeline"][0]["txn_id"]

    full = filter_trace_by_step(trace_result, total)
    assert len(full["timeline"]) == total
    assert len(full["edges"]) == len(trace_result["edges"])
    assert len(full["nodes"]) == len(trace_result["nodes"])


def test_build_case_summary_contains_required_sections() -> None:
    trace_result, reasons = _sample_trace()
    summary = build_case_summary(trace_result, reasons, dispositions={"ACC002209": "investigation"})
    assert "TXN000093898" in summary
    assert "ACC005273" in summary
    assert "ACC002209" in summary
    assert "Analyst status: investigation" in summary
    assert "Alerts indicate potential risk for human review, not proof of wrongdoing." in summary
    for forbidden in ("fraudster", "criminal", "guilty"):
        assert forbidden not in summary.lower()


def test_build_trace_csv_and_graphml_valid() -> None:
    trace_result, _ = _sample_trace()

    csv_str = build_trace_csv(trace_result)
    rows = list(csv.DictReader(io.StringIO(csv_str)))
    assert len(rows) == len(trace_result["timeline"])
    assert rows[0]["txn_id"] == "TXN000093898"
    assert rows[0]["from_account"] == "ACC005273"

    graphml_str = build_trace_graphml(trace_result)
    root = ET.fromstring(graphml_str)
    ns = {"g": "http://graphml.graphdrawing.org/xmlns"}
    xml_nodes = root.findall(".//g:node", ns)
    xml_edges = root.findall(".//g:edge", ns)
    expected_nodes = len(trace_result["nodes"]) + len(trace_result["shared_devices"])
    assert len(xml_nodes) == expected_nodes
    assert len(xml_edges) >= len(trace_result["timeline"])


def test_phase5_money_trail_panel_renders_replay_and_exports() -> None:
    from streamlit.testing.v1 import AppTest

    script = (
        "import sys\n"
        "from pathlib import Path\n"
        "sys.path.insert(0, str(Path('src').resolve()))\n"
        "import streamlit as st\n"
        "st.session_state.setdefault('dispositions', {})\n"
        "from muletrace.ui.transaction_trail import render_money_trail_panel\n"
        "render_money_trail_panel('TXN000093898', 'trace')\n"
    )
    at = AppTest.from_string(script, default_timeout=15).run()
    assert not at.exception, at.exception
    assert len(at.slider) == 1
    assert at.slider[0].max >= 2
    at.slider[0].set_value(1).run()
    assert not at.exception, at.exception
    assert any("Showing transfer 1 of" in str(m.value) for m in at.markdown)

