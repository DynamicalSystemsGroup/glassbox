"""Helpers for the append tests (S0/WP2a unit U8): a copied tree with the catalogue, schemas and signals, never the real files."""

import io
import json
import shutil
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
TOOLS = ROOT / "org" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

NOW = "2027-01-05T12:00:00Z"
DATA = (
    "org/records.yaml",
    "org/gates.yaml",
    "org/signals.yaml",
    "org/lifecycle.yaml",
    "ops/limits.yaml",
)

WORKLOG = "ops/logs/worklog.jsonl"
REGISTER = "ops/logs/register.jsonl"
ALARMS = "ops/logs/alarms.jsonl"
CHANNEL = "ops/logs/channel.jsonl"

WORKLOG_LINE = {
    "subsystem": "S3",
    "package": "S3/WP2",
    "unit": "S3/WP2-U4",
    "type": "T4",
    "event": "planned",
    "est": 3,
    "realized": None,
    "actor": "rust-developer",
    "note": "",
}


def make_tree(tmp_path):
    for rel in DATA:
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, dst)
    shutil.copytree(ROOT / "org" / "schemas", tmp_path / "org" / "schemas")
    return tmp_path


def put(tree, rel, text):
    p = tree / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def jl(*objs):
    return "".join(json.dumps(o) + "\n" for o in objs)


def run(tree, record, line, writer, *extra, now=NOW):
    """Run `append` in process; return (exit code, stdout, stderr). `line` is a dict (dumped) or a string."""
    from recordslib.cli import main

    text = line if isinstance(line, str) else json.dumps(line)
    out, err = io.StringIO(), io.StringIO()
    argv = ["append", record, text, "--as", writer, "--root", str(tree)]
    if now:
        argv += ["--now", now]
    with redirect_stdout(out), redirect_stderr(err):
        code = main([*argv, *extra])
    return code, out.getvalue(), err.getvalue()


def check(tree):
    from recordslib.cli import main

    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(["check", "--root", str(tree), "--now", NOW])
    return code, out.getvalue().splitlines()
