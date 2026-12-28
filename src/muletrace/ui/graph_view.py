"""Interactive money trail network graph using pyvis (dark theme, offline inline resources).

Matches the new Stitch dark design (Step 2.11i) using theme token colors:
  - dark graph canvas (COLORS['surface_graph'])
  - victim node teal (COLORS['primary'])
  - risk colored nodes (COLORS['risk_high'], COLORS['risk_medium'], COLORS['risk_low'])
  - shared device node grey square (COLORS['surface_chip'] / COLORS['ink_subtle']) with dashed links
  - monospace edge labels (Geist Mono embedded woff2 with fallback stack)
  - physics off, hierarchical left to right layout, max 40 account nodes
"""

from __future__ import annotations

import base64
import json
import re
from pathlib import Path
from typing import Dict, List

from pyvis.network import Network

from muletrace.ui.formatting import display_label, format_inr, format_minutes, format_timestamp
from muletrace.ui.theme import COLORS

_FONTS_DIR = Path(__file__).resolve().parents[3] / "static" / "fonts"
_EMBEDDED_MONO_CSS_CACHE: str | None = None


def _get_embedded_mono_font_css() -> str:
    """Return cached @font-face CSS with base64 Geist Mono woff2 for the isolated iframe."""
    global _EMBEDDED_MONO_CSS_CACHE
    if _EMBEDDED_MONO_CSS_CACHE is not None:
        return _EMBEDDED_MONO_CSS_CACHE
    woff = _FONTS_DIR / "geist-mono-400.woff2"
    if woff.exists():
        b64 = base64.b64encode(woff.read_bytes()).decode("ascii")
        _EMBEDDED_MONO_CSS_CACHE = (
            "<style>"
            "@font-face{"
            'font-family:"Geist Mono";'
            f'src:url("data:font/woff2;base64,{b64}") format("woff2");'
            "font-weight:400;font-style:normal;font-display:swap;"
            "}"
            "</style>"
        )
    else:
        _EMBEDDED_MONO_CSS_CACHE = ""
    return _EMBEDDED_MONO_CSS_CACHE


def _node_style(node: Dict[str, object]) -> Dict[str, object]:
    """Return pyvis shape, dark-theme color, label, and plain text tooltip for a node."""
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
                "background": COLORS["primary"],
                "border": COLORS["accent_text"],
                "highlight": {"background": COLORS["accent_text"], "border": COLORS["ink_primary"]},
            },
            "font": {"color": COLORS["ink_primary"], "size": 12, "face": "Manrope, system-ui, sans-serif"},
            "borderWidth": 2.5,
            "size": 26,
            "title": f"{aid}\nVictim (complaint source)\nHop 0",
        }

    suffix = "\nEnd of trail" if end_of_trail else ""
    if band == "HIGH":
        border = COLORS["risk_high"]
    elif band == "MEDIUM":
        border = COLORS["risk_medium"]
    else:
        border = COLORS["risk_low"]

    risk_word = display_label(band)
    return {
        "label": f"{aid}\n{risk_word} · {score}{suffix}",
        "color": {
            "background": COLORS["surface_card"],
            "border": border,
            "highlight": {"background": COLORS["surface_raised"], "border": COLORS["ink_primary"]},
        },
        "font": {"color": COLORS["ink_primary"], "size": 12, "face": "Manrope, system-ui, sans-serif"},
        "borderWidth": 2.5 if band == "HIGH" else 2,
        "size": 24 if band == "HIGH" else 20,
        "title": (
            f"{aid}\n"
            f"Risk: {risk_word} ({score}/100)\n"
            f"Hop: {hop}\n"
            f"Status: {node.get('status_label', '')}"
        ),
    }


def build_trace_graph_html(trace_result: Dict[str, object], height_px: int = 440) -> str:
    """Build standalone inline dark-theme HTML for a traced money trail using pyvis."""
    net = Network(
        height=f"{height_px}px",
        width="100%",
        directed=True,
        bgcolor=COLORS["surface_graph"],
        font_color=COLORS["ink_primary"],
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
        ts = format_timestamp(edge["timestamp"])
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
            color={"color": COLORS["accent_text"] if is_seed else (COLORS["ink_secondary"] if gap <= 60 else COLORS["ink_subtle"])},
            width=2.5 if is_seed else (2 if gap <= 60 else 1.5),
            arrows="to",
            font={
                "size": 12,
                "color": COLORS["ink_primary"],
                "background": COLORS["surface_graph"],
                "strokeWidth": 0,
                "face": "Geist Mono, ui-monospace, monospace",
            },
        )

    # Shared device nodes (grey squares) with dashed links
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
                "background": COLORS["surface_chip"],
                "border": COLORS["ink_subtle"],
                "highlight": {"background": COLORS["surface_raised"], "border": COLORS["ink_primary"]},
            },
            font={"color": COLORS["ink_primary"], "size": 12, "face": "Geist Mono, ui-monospace, monospace"},
            borderWidth=1.5,
            title=f"Shared device: {dev_id}\nLinked accounts: {', '.join(accs)}",
        )
        for aid in accs:
            net.add_edge(
                dev_node_id,
                aid,
                dashes=True,
                arrows="",
                color={"color": COLORS["ink_subtle"]},
                width=1.5,
                title=f"Shared device link: {dev_id} ↔ {aid}",
            )

    options = {
        "layout": {
            "hierarchical": {
                "enabled": True,
                "direction": "LR",
                "sortMethod": "directed",
                "levelSeparation": 200,
                "nodeSpacing": 110,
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

    # Strip leftover Bootstrap CDN tags so rendering is 100% offline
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
    # Remove default white frame background inside iframe & inject base64 Geist Mono font
    iframe_style = (
        f"<style>body,html,#mynetwork{{background-color:{COLORS['surface_graph']};margin:0;padding:0;border:none;}}</style>"
    )
    mono_css = _get_embedded_mono_font_css()
    html_out = html_out.replace("</head>", f"{mono_css}{iframe_style}</head>", 1)
    return html_out
