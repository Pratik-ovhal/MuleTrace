"""Label isolation and wording compliance tests (PLAN.md Rules 7 & 9)."""

from __future__ import annotations

import ast
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Only model.py and evaluate.py may call load_labels() or read labels.csv.
# config.py defines LABELS_PATH and data_loader.py defines load_labels().
ALLOWED_LABEL_FILES = {
    "src/muletrace/model.py",
    "src/muletrace/evaluate.py",
    "src/muletrace/data_loader.py",
    "src/muletrace/config.py",
}


def _iter_project_python_files() -> list[Path]:
    files: list[Path] = []
    app_file = PROJECT_ROOT / "app.py"
    if app_file.exists():
        files.append(app_file)
    for folder in ("pages", "src", "scripts"):
        root = PROJECT_ROOT / folder
        if root.exists():
            files.extend(sorted(root.rglob("*.py")))
    return files


def _code_calls_or_imports_labels(path: Path) -> list[str]:
    """Return violations found via AST inspection (skips module/function/class docstrings)."""
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(path))
    violations: list[str] = []

    docstring_nodes: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant):
                docstring_nodes.add(id(node.body[0].value))

    for node in ast.walk(tree):
        # String literals containing 'labels.csv' (skip docstrings)
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstring_nodes:
            val = node.value
            if "labels.csv" in val:
                violations.append(f"string literal references labels.csv: {val!r}")
        # Imports of load_labels or LABELS_PATH
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name in ("load_labels", "LABELS_PATH"):
                    violations.append(f"imports {alias.name}")
        # Direct attribute/name access to load_labels or LABELS_PATH
        elif isinstance(node, ast.Name) and node.id in ("load_labels", "LABELS_PATH"):
            violations.append(f"uses name {node.id}")
        elif isinstance(node, ast.Attribute) and node.attr in ("load_labels", "LABELS_PATH"):
            violations.append(f"uses attribute {node.attr}")

    return violations


def test_label_isolation_enforced():
    """Fail if any module outside model.py/evaluate.py references labels.csv or load_labels."""
    offenders: dict[str, list[str]] = {}
    for path in _iter_project_python_files():
        rel = path.relative_to(PROJECT_ROOT).as_posix()
        if rel in ALLOWED_LABEL_FILES:
            continue
        issues = _code_calls_or_imports_labels(path)
        if issues:
            offenders[rel] = sorted(set(issues))

    assert not offenders, f"Label isolation violated in: {offenders}"


def test_no_forbidden_wording_in_ui_and_src():
    """Rule 7: UI and source code must never use 'fraudster', 'criminal', or 'guilty'."""
    forbidden = ("fraudster", "criminal", "guilty")
    hits: list[str] = []
    for path in _iter_project_python_files():
        rel = path.relative_to(PROJECT_ROOT).as_posix()
        txt = path.read_text(encoding="utf-8").lower()
        for word in forbidden:
            if re.search(r"\b" + word + r"\b", txt):
                hits.append(f"{rel}: '{word}'")
    assert not hits, f"Forbidden wording found: {hits}"
