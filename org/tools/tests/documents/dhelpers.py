"""Helpers for the prose-document rule tests (S0/WP2a unit U6): a tree with the catalogue and the documents under test."""

import io
import shutil
import sys
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
TOOLS = ROOT / "org" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

NOW = "2027-01-05T12:00:00Z"
ALLOW = "org/tools/prose-allow.yaml"


def make_tree(tmp_path, files=None):
    """The real catalogue and schemas, plus `files` (relative path to text)."""
    shutil.copy(ROOT / "org" / "records.yaml", _mk(tmp_path / "org" / "records.yaml"))
    shutil.copytree(ROOT / "org" / "schemas", tmp_path / "org" / "schemas")
    for rel, text in (files or {}).items():
        _mk(tmp_path / rel).write_text(text, encoding="utf-8")
    return tmp_path


def _mk(p):
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def allow_text(*entries):
    """An allow-list file; each entry is (path, reason, phase)."""
    rows = "".join(
        f"- {{path: {p}, reason: {r!r}, phase: {ph!r}}}\n" for p, r, ph in entries
    )
    return f"allow:\n{rows}" if rows else "allow: []\n"


def check(tree, now=NOW):
    """Run `check` in process at a fixed clock; return (exit code, finding lines)."""
    from recordslib.cli import main

    buf = io.StringIO()
    with redirect_stdout(buf):
        code = main(["check", "--root", str(tree), "--now", now])
    return code, buf.getvalue().splitlines()


def rule(lines, rule_id):
    return [ln for ln in lines if ln.startswith(rule_id + " ")]
