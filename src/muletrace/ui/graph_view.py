"""Interactive money trail network graph using pyvis (offline, cdn_resources='in_line').

Configured for PLAN.md Step 2.3:
  - physics off
  - hierarchical left-to-right layout
  - max 40 account nodes (enforced by trace.py)
  - colors matching DESIGN_NOTES.md / Google Stitch export
"""

from __future__ import annotations

import json
import re
from typing import Dict, List

from pyvis.network import Network

from muletrace.ui.formatting import format_inr, format_minutes
from muletrace.ui.theme import COLORS


def _node_style(node: Dict[str, object]) -> Dict[str, object]:
    """Return pyvis shape, color, and label for an account node."""
    aid = str(node["id"])
    role = str(node["role"])
    band = str(node["band"]).upper()
    score = int(node["final_score"])
    hop = int(node["hop"])
    end_of_trail = bool(node.get("end_of_trail", False))

    if role == "victim":
        return {
            "label": f"Victim\n{aid}",
            "color": {
                "background": COLORS["victim_fill"],
                "border": COLORS["victim_stroke"],
                "highlight": {"background": "#DCE9FB", "border": "#1D4D9C"},
            },
            "font": {"color": "#1E3A6E", "size": 12, "face": "Geist, Manrope, Segoe UI Variable, system-ui, sans-serif"},
            "borderWidth": 2.5,
            "size": 26,
            "title": f"{aid}\nVictim (complaint source)\nHop 0",
        }

    suffix = "\nEnd of trail" if end_of_trail else ""
    if band == "HIGH":
        bg, border, fg = COLORS["risk_high_container"], COLORS["risk_high"], COLORS["on_risk_high_container"]
    elif band == "MEDIUM":
        bg, border, fg = COLORS["risk_medium_container"], COLORS["risk_medium"], COLORS["on_risk_medium_container"]
    else:
        bg, border, fg = COLORS["surface_variant"], COLORS["outline"], COLORS["text_primary"]

    return {
        "label": f"{aid}\n{band.capitalize()} · {score}{suffix}",
        "color": {
            "background": bg,
            "border": border,
            "highlight": {"background": bg, "border": COLORS["navy"]},
        },
        "font": {"color": fg, "size": 12, "face": "Geist, Manrope, Segoe UI Variable, system-ui, sans-serif"},
        "borderWidth": 2 if band == "HIGH" else 1.5,
        "size": 24 if band == "HIGH" else 20,
        "title": (
            f"{aid}\n"
            f"Risk: {band.capitalize()} ({score}/100)\n"
            f"Hop: {hop}\n"
            f"Status: {node.get('status_label', '')}"
        ),
    }


def build_trace_graph_html(trace_result: Dict[str, object], height_px: int = 440) -> str:
    """Build standalone inline HTML for a traced money trail using pyvis."""
    net = Network(
        height=f"{height_px}px",
        width="100%",
        directed=True,
        bgcolor=COLORS["surface"],
        font_color=COLORS["text_primary"],
        cdn_resources="in_line",
    )

    nodes: List[Dict[str, object]] = list(trace_result.get("nodes", []))
    edges: List[Dict[str, object]] = list(trace_result.get("edges", []))
    shared_devices: List[Dict[str, object]] = list(trace_result.get("shared_devices", []))

    for node in nodes:
        style = _node_style(node)
        hop = int(node["hop"])
        net.add_node(
            str(node["id"]),
            shape="dot",
            level=hop,
            label=style["label"],
            color=style["color"],
            font=style["font"],
            borderWidth=style["borderWidth"],
            size=style["size"],
            title=style["title"],
        )

    for edge in edges:
        src = str(edge["from"])
        dst = str(edge["to"])
        amt = float(edge["amount_inr"])
        gap = float(edge["gap_minutes"])
        ts = str(edge["timestamp"])
        tid = str(edge["txn_id"])
        channel = str(edge.get("channel", "UPI"))

        amt_str = format_inr(amt)
        gap_str = "+0m" if gap <= 0 else f"+{format_minutes(gap)}"
        is_seed = int(edge.get("hop", 1)) == 1

        net.add_edge(
            src,
            dst,
            label=f"{amt_str}\n{gap_str}",
            title=f"{tid} ({channel})\n{src} → {dst}\nAmount: {amt_str}\nTime: {ts} ({gap_str})",
            color={"color": COLORS["navy"] if is_seed or gap <= 60 else COLORS["outline"]},
            width=3 if is_seed else (2 if gap <= 60 else 1.5),
            arrows="to",
            font={"size": 12, "color": COLORS["text_primary"], "background": "#FFFFFF", "strokeWidth": 0},
        )

    # Shared device nodes (teal squares) + dashed links
    node_hop_map = {str(n["id"]): int(n["hop"]) for n in nodes}
    for sd in shared_devices:
        dev_id = str(sd["device_id"])
        accs = [str(a) for a in sd["accounts"] if str(a) in node_hop_map]
        if len(accs) < 2:
            continue
        dev_node_id = f"DEV::{dev_id}"
        avg_level = min(node_hop_map[a] for a in accs)
        net.add_node(
            dev_node_id,
            shape="box",
            level=avg_level,
            label=f"DEV\n{dev_id}",
            color={
                "background": COLORS["device_fill"],
                "border": COLORS["device_stroke"],
                "highlight": {"background": "#99F6E4", "border": "#0F766E"},
            },
            font={"color": "#115E59", "size": 12, "face": "Geist Mono, Cascadia Mono, ui-monospace, monospace", "bold": True},
            borderWidth=2,
            title=f"Shared Device: {dev_id}\nLinked accounts: {', '.join(accs)}",
        )
        for aid in accs:
            net.add_edge(
                dev_node_id,
                aid,
                dashes=True,
                arrows="",
                color={"color": COLORS["device_stroke"]},
                width=2,
                title=f"Shared device link: {dev_id} ↔ {aid}",
            )

    options = {
        "layout": {
            "hierarchical": {
                "enabled": True,
                "direction": "LR",
                "sortMethod": "directed",
                "levelSeparation": 195,
                "nodeSpacing": 105,
                "treeSpacing": 120,
                "blockShifting": True,
                "edgeMinimization": True,
                "parentCentralization": True,
            }
        },
        "physics": {"enabled": False},
        "interaction": {
            "hover": True,
            "navigationButtons": True,
            "keyboard": True,
            "zoomView": True,
            "dragView": True,
        },
        "edges": {
            "smooth": {
                "enabled": True,
                "type": "cubicBezier",
                "forceDirection": "horizontal",
                "roundness": 0.4,
            }
        },
    }
    net.set_options(json.dumps(options))
    html_out = net.generate_html(notebook=False)
    # Strip leftover Bootstrap CDN tags from pyvis 0.3.2 template so rendering is 100% offline
    html_out = re.sub(
        r'<link[^>]*href="https://cdn\.jsdelivr\.net/[^"]*"[^>]*>',
        "",
        html_out,
        flags=re.IGNORECASE,
    )
    html_out = re.sub(
        r'<script[^>]*src="https://cdn\.jsdelivr\.net/[^"]*"[^>]*>\s*</script>',
        "",
        html_out,
        flags=re.IGNORECASE,
    )
    return html_out
