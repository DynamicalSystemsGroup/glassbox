"""Helpers for the clock rule tests (S0/WP2c R8): a tree with the real catalogue and schemas, `check` run in process."""

import io
import shutil
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
TOOLS = ROOT / "org" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

WORKLOG = "ops/logs/worklog.jsonl"
NOW = "2027-01-05T12:00:00Z"


def build_tree(tmp_path, rel, text):
    (tmp_path / "org").mkdir(parents=True)
    shutil.copy(ROOT / "org" / "records.yaml", tmp_path / "org" / "records.yaml")
    shutil.copytree(ROOT / "org" / "schemas", tmp_path / "org" / "schemas")
    log = tmp_path / rel
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(text, encoding="utf-8")
    return tmp_path


def check(tree, now=NOW):
    from recordslib.cli import main

    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(["check", "--root", str(tree), "--now", now])
    return code, out.getvalue().splitlines()
