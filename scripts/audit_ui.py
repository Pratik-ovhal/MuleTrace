"""Automated UI design QA audit for MuleTrace (PLAN.md Step 2.11j).

Checks `app.py`, `pages/*.py`, and `src/muletrace/ui/*.py` for:
  - gradients (linear/radial/conic)
  - one-sided borders (border-left/right/top/bottom)
  - italics
  - font weights above 600
  - banned fonts (Inter, Roboto, Arial, Helvetica, Open Sans)
  - Material icons
  - hardcoded hex colors outside `src/muletrace/ui/theme.py`
  - hyphens inside DISPLAY_LABELS values in `formatting.py`

Exits non-zero if any finding is detected.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
THEME_FILE = (PROJECT_ROOT / "src" / "muletrace" / "ui" / "theme.py").resolve()


def _ui_files() -> list[Path]:
    files = [PROJECT_ROOT / "app.py"]
    files.extend(sorted((PROJECT_ROOT / "pages").glob("*.py")))
    files.extend(sorted((PROJECT_ROOT / "src" / "muletrace" / "ui").glob("*.py")))
    return [f for f in files if f.exists()]


def audit() -> list[str]:
    findings: list[str] = []

    rules = [
        ("gradient", re.compile(r"\b(?:linear|radial|conic)-gradient\s*\(", re.I)),
        ("one_sided_border", re.compile(r"\bborder-(?:left|right|top|bottom)\s*:", re.I)),
        ("italic", re.compile(r"font-style\s*:\s*italic", re.I)),
        ("weight_gt_600", re.compile(r"font-weight\s*:\s*(?:700|800|900|bold|bolder)\b", re.I)),
        ("banned_font", re.compile(r"\b(?:Inter|Roboto|Arial|Helvetica|Open Sans)\b")),
        ("material_icon", re.compile(r"material[-_ ](?:symbols|icons)|:material/", re.I)),
    ]
    hex_re = re.compile(r"#[0-9a-fA-F]{6}\b")

    for path in _ui_files():
        rel = path.relative_to(PROJECT_ROOT).as_posix()
        is_theme = path.resolve() == THEME_FILE
        lines = path.read_text(encoding="utf-8").splitlines()

        for line_no, line in enumerate(lines, start=1):
            # Ignore pure Python comments
            stripped = line.lstrip()
            if stripped.startswith("#"):
                continue

            for rule_name, regex in rules:
                if regex.search(line):
                    findings.append(f"{rel}:{line_no} [{rule_name}] {stripped[:100]}")

            if not is_theme:
                for m in hex_re.finditer(line):
                    findings.append(f"{rel}:{line_no} [hardcoded_hex:{m.group(0)}] {stripped[:100]}")

    # Check DISPLAY_LABELS values contain no hyphens
    sys.path.insert(0, str(PROJECT_ROOT / "src"))
    from muletrace.ui.formatting import DISPLAY_LABELS

    for key, label in DISPLAY_LABELS.items():
        if "-" in label:
            findings.append(f"src/muletrace/ui/formatting.py [label_hyphen] {key!r} -> {label!r}")

    return findings


def main() -> int:
    findings = audit()
    if findings:
        print(f"UI AUDIT FAILED: {len(findings)} finding(s):")
        for item in findings:
            print(f"  - {item}")
        return 1
    print("UI AUDIT PASSED: 0 findings.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
