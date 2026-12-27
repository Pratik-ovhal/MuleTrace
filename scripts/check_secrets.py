"""Repository secret scanner for MuleTrace (PLAN.md Section 6).

Scans tracked/workspace text files for common API key and private-key patterns.
Never prints the matched secret value — only file path, line number, and rule name.
Exits non-zero if any potential secret is found.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    "node_modules",
    ".ipynb_checkpoints",
}

BINARY_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".ico",
    ".joblib",
    ".pkl",
    ".pyc",
    ".pyd",
    ".exe",
    ".dll",
    ".zip",
    ".pdf",
}

PATTERNS = [
    ("google_api_key", re.compile(r"AIza[0-9A-Za-z_\-]{35}")),
    ("openai_like_key", re.compile(r"sk-[A-Za-z0-9]{20,}")),
    ("github_pat", re.compile(r"ghp_[A-Za-z0-9]{30,}")),
    ("private_key_header", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("hardcoded_api_key_assignment", re.compile(r"(?i)api[_-]?key\s*=\s*['\"][^'\"]+['\"]")),
]


def scan_repo(root: Path = PROJECT_ROOT) -> list[tuple[str, int, str]]:
    """Return list of (relative_path, line_number, rule_name) findings."""
    findings: list[tuple[str, int, str]] = []
    this_file = Path(__file__).resolve()

    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix.lower() in BINARY_EXTENSIONS:
            continue
        if path.resolve() == this_file:
            continue
        # Skip documentation that legitimately quotes the regex definitions
        if path.name == "PLAN.md":
            continue

        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        rel = path.relative_to(root).as_posix()
        for line_no, line in enumerate(text.splitlines(), start=1):
            for rule_name, regex in PATTERNS:
                if regex.search(line):
                    findings.append((rel, line_no, rule_name))

    return findings


def main() -> int:
    findings = scan_repo()
    if findings:
        print(f"SECRET SCAN FAILED: {len(findings)} potential finding(s):")
        for rel, line_no, rule_name in findings:
            print(f"  - {rel}:{line_no} [{rule_name}]")
        return 1

    print("SECRET SCAN PASSED: 0 findings.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
