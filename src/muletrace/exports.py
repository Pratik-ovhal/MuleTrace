"""Pure template-based case summary and network export helpers (Phase 5).

Zero LLM calls, zero API keys, and zero access to labels.csv.
"""

from __future__ import annotations

import csv
import io
import xml.etree.ElementTree as ET
from typing import Any, Dict, List

from muletrace.ui.formatting import display_label, format_inr, format_minutes, format_timestamp


def filter_trace_by_step(trace_result: Dict[str, Any], step_count: int) -> Dict[str, Any]:
    """Return a copy of trace_result revealed up to the first `step_count` chronological transfers."""
    timeline: List[Dict[str, Any]] = list(trace_result.get("timeline", []))
    if not timeline:
        return dict(trace_result)

    clamped = max(1, min(int(step_count), len(timeline)))
    visible_timeline = timeline[:clamped]
    visible_txn_ids = {str(e["txn_id"]) for e in visible_timeline}

    visible_edges = [
        e for e in trace_result.get("edges", []) if str(e["txn_id"]) in visible_txn_ids
    ]

    seed_txn = dict(trace_result.get("seed_txn", {}))
    visible_node_ids = {str(seed_txn.get("from", "")), str(seed_txn.get("to", ""))}
    for edge in visible_timeline:
        visible_node_ids.add(str(edge["from"]))
        visible_node_ids.add(str(edge["to"]))
    visible_node_ids.discard("")

    visible_nodes = [
        n for n in trace_result.get("nodes", []) if str(n["id"]) in visible_node_ids
    ]

    visible_devices: List[Dict[str, Any]] = []
    for dev in trace_result.get("shared_devices", []):
        linked = [str(a) for a in dev.get("accounts", []) if str(a) in visible_node_ids]
        if len(linked) >= 2:
            visible_devices.append({"device_id": dev["device_id"], "accounts": linked})

    max_hop = max((int(n.get("hop", 0)) for n in visible_nodes), default=0)
    elapsed = float(visible_timeline[-1].get("gap_minutes", 0.0)) if visible_timeline else 0.0

    return {
        "seed_txn": seed_txn,
        "nodes": visible_nodes,
        "edges": visible_edges,
        "timeline": visible_timeline,
        "shared_devices": visible_devices,
        "total_elapsed_minutes": elapsed,
        "max_hop_reached": max_hop,
        "capped": bool(trace_result.get("capped", False)),
    }


def build_case_summary(
    trace_result: Dict[str, Any],
    reasons_map: Dict[str, Any],
    dispositions: Dict[str, str] | None = None,
) -> str:
    """Build a deterministic template-based investigator case summary (no LLM)."""
    dispositions = dispositions or {}
    seed = dict(trace_result.get("seed_txn", {}))
    nodes: List[Dict[str, Any]] = list(trace_result.get("nodes", []))
    timeline: List[Dict[str, Any]] = list(trace_result.get("timeline", []))
    shared_devices: List[Dict[str, Any]] = list(trace_result.get("shared_devices", []))

    seed_tid = str(seed.get("txn_id", "UNKNOWN"))
    seed_ts = format_timestamp(seed.get("timestamp", ""))
    seed_from = str(seed.get("from", ""))
    seed_to = str(seed.get("to", ""))
    seed_amt = format_inr(float(seed.get("amount_inr", 0.0)))
    seed_ch = str(seed.get("channel", "UPI"))

    elapsed_str = format_minutes(float(trace_result.get("total_elapsed_minutes", 0.0)))
    max_hop = int(trace_result.get("max_hop_reached", 0))

    lines: List[str] = [
        "MULETRACE INVESTIGATOR CASE SUMMARY (SYNTHETIC DATA)",
        "=" * 54,
        "",
        "1. SEED TRANSACTION",
        f"   Transaction ID : {seed_tid}",
        f"   Timestamp      : {seed_ts}",
        f"   Transfer       : {seed_from} -> {seed_to}",
        f"   Amount         : {seed_amt} ({seed_ch})",
        "",
        "2. TRAIL OVERVIEW",
        f"   Connected accounts : {len(nodes)}",
        f"   Traced transfers   : {len(timeline)}",
        f"   Max hop depth      : {max_hop}",
        f"   Total elapsed time : {elapsed_str}",
        f"   Shared devices     : {len(shared_devices)}",
        "",
        "3. KEY ACCOUNTS IN TRAIL",
    ]

    ranked_nodes = sorted(
        nodes,
        key=lambda n: (-int(n.get("final_score", 0)), int(n.get("hop", 0)), str(n.get("id", ""))),
    )
    for node in ranked_nodes[:8]:
        aid = str(node["id"])
        score = int(node.get("final_score", 0))
        band = display_label(str(node.get("band", "LOW")))
        role = str(node.get("role", "trail"))
        disp = dispositions.get(aid)
        disp_note = f" | Analyst status: {disp}" if disp else ""
        lines.append(f"   - {aid} (Hop {node.get('hop', 0)}, {role}): Score {score}/100 ({band}){disp_note}")
        acc_reasons = (reasons_map.get(aid, {}) or {}).get("reasons", [])
        for r in acc_reasons[:2]:
            lines.append(f"       * {r}")

    lines.append("")
    lines.append("4. CHRONOLOGICAL TRANSFER SEQUENCE")
    if not timeline:
        lines.append("   No onward transfers found beyond the receiving account.")
    else:
        for idx, edge in enumerate(timeline, start=1):
            ts_str = format_timestamp(edge.get("timestamp", ""))
            amt_str = format_inr(float(edge.get("amount_inr", 0.0)))
            gap_val = float(edge.get("gap_minutes", 0.0))
            gap_str = "+0m" if gap_val <= 0 else f"+{format_minutes(gap_val)}"
            ch = str(edge.get("channel", "UPI"))
            lines.append(
                f"   {idx:>2}. [{ts_str}] {edge['from']} -> {edge['to']} | "
                f"{amt_str} ({ch}) | {gap_str} | {edge['txn_id']}"
            )

    if shared_devices:
        lines.append("")
        lines.append("5. SHARED DEVICES DETECTED")
        for dev in shared_devices:
            accts = ", ".join(str(a) for a in dev.get("accounts", []))
            lines.append(f"   - {dev['device_id']}: {accts}")

    lines.extend(
        [
            "",
            "-" * 54,
            "Alerts indicate potential risk for human review, not proof of wrongdoing.",
        ]
    )
    return "\n".join(lines)


def build_trace_csv(trace_result: Dict[str, Any]) -> str:
    """Export traced network edges as a CSV string."""
    nodes_by_id = {str(n["id"]): n for n in trace_result.get("nodes", [])}
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "txn_id",
            "hop",
            "timestamp",
            "from_account",
            "to_account",
            "amount_inr",
            "channel",
            "gap_minutes",
            "from_score",
            "from_band",
            "to_score",
            "to_band",
        ]
    )
    for edge in trace_result.get("timeline", []):
        src = str(edge["from"])
        dst = str(edge["to"])
        src_node = nodes_by_id.get(src, {})
        dst_node = nodes_by_id.get(dst, {})
        writer.writerow(
            [
                str(edge["txn_id"]),
                int(edge.get("hop", 1)),
                str(edge.get("timestamp", "")),
                src,
                dst,
                round(float(edge.get("amount_inr", 0.0)), 2),
                str(edge.get("channel", "UPI")),
                round(float(edge.get("gap_minutes", 0.0)), 2),
                int(src_node.get("final_score", 0)),
                str(src_node.get("band", "LOW")),
                int(dst_node.get("final_score", 0)),
                str(dst_node.get("band", "LOW")),
            ]
        )
    return buf.getvalue()


def build_trace_graphml(trace_result: Dict[str, Any]) -> str:
    """Export the traced network (accounts, transfers, shared devices) as GraphML XML."""
    ns = "http://graphml.graphdrawing.org/xmlns"
    ET.register_namespace("", ns)
    root = ET.Element(f"{{{ns}}}graphml")

    key_specs = [
        ("d_node_type", "node", "node_type", "string"),
        ("d_role", "node", "role", "string"),
        ("d_hop", "node", "hop", "int"),
        ("d_score", "node", "final_score", "int"),
        ("d_band", "node", "band", "string"),
        ("d_edge_type", "edge", "edge_type", "string"),
        ("d_txn_id", "edge", "txn_id", "string"),
        ("d_amount", "edge", "amount_inr", "double"),
        ("d_ts", "edge", "timestamp", "string"),
        ("d_gap", "edge", "gap_minutes", "double"),
        ("d_channel", "edge", "channel", "string"),
    ]
    for kid, kfor, kname, ktype in key_specs:
        ET.SubElement(
            root,
            f"{{{ns}}}key",
            {"id": kid, "for": kfor, "attr.name": kname, "attr.type": ktype},
        )

    graph = ET.SubElement(root, f"{{{ns}}}graph", {"id": "muletrace_trail", "edgedefault": "directed"})

    def _add_data(parent: ET.Element, key: str, value: object) -> None:
        el = ET.SubElement(parent, f"{{{ns}}}data", {"key": key})
        el.text = str(value)

    for node in trace_result.get("nodes", []):
        nid = str(node["id"])
        nel = ET.SubElement(graph, f"{{{ns}}}node", {"id": nid})
        _add_data(nel, "d_node_type", "account")
        _add_data(nel, "d_role", node.get("role", "trail"))
        _add_data(nel, "d_hop", int(node.get("hop", 0)))
        _add_data(nel, "d_score", int(node.get("final_score", 0)))
        _add_data(nel, "d_band", node.get("band", "LOW"))

    for dev in trace_result.get("shared_devices", []):
        did = str(dev["device_id"])
        nel = ET.SubElement(graph, f"{{{ns}}}node", {"id": did})
        _add_data(nel, "d_node_type", "shared_device")
        _add_data(nel, "d_role", "device")

    for idx, edge in enumerate(trace_result.get("timeline", []), start=1):
        eel = ET.SubElement(
            graph,
            f"{{{ns}}}edge",
            {"id": f"e{idx}", "source": str(edge["from"]), "target": str(edge["to"])},
        )
        _add_data(eel, "d_edge_type", "transfer")
        _add_data(eel, "d_txn_id", edge.get("txn_id", ""))
        _add_data(eel, "d_amount", float(edge.get("amount_inr", 0.0)))
        _add_data(eel, "d_ts", edge.get("timestamp", ""))
        _add_data(eel, "d_gap", float(edge.get("gap_minutes", 0.0)))
        _add_data(eel, "d_channel", edge.get("channel", "UPI"))

    dev_idx = 0
    for dev in trace_result.get("shared_devices", []):
        did = str(dev["device_id"])
        for aid in dev.get("accounts", []):
            dev_idx += 1
            eel = ET.SubElement(
                graph,
                f"{{{ns}}}edge",
                {"id": f"d{dev_idx}", "source": str(aid), "target": did},
            )
            _add_data(eel, "d_edge_type", "shared_device")

    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode")
