"""Shared helpers for the core tests (S0/WP2a unit U2): a small tree built from the real catalogue and schemas."""

import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
TOOLS = ROOT / "org" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

WORKLOG_LINE = {
    "ts": "2027-01-04T15:12:00Z",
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


# FLAGGED, not fixed (S0/WP2a-U2 report): the merged worklog holds a `planned` line with est 4, which the schema's point
# scale (1, 2, 3, 5, 8) refuses. It is a real defect in a record, outside this unit's blast zone; the tests below
# tolerate exactly this one finding until the ACE decides, and `test_real_tree_exits_zero` (xfail, strict) fails the day
# the tree is clean so that this allowance is then removed.
KNOWN_DEFECT = "schema ops/logs/worklog.jsonl:56: /est: 4 is not one of [1, 2, 3, 5, 8]"


def real_tree_findings(*extra):
    """`check` on the merged tree, without the one flagged defect."""
    code, lines = run_check(ROOT, *extra)
    return code, [l for l in lines if l != KNOWN_DEFECT]


@pytest.fixture
def root():
    return ROOT


@pytest.fixture
def tree(tmp_path):
    """A copy of org/records.yaml and org/schemas, with an empty ops/ and no other record."""
    (tmp_path / "org").mkdir()
    shutil.copy(ROOT / "org" / "records.yaml", tmp_path / "org" / "records.yaml")
    shutil.copytree(ROOT / "org" / "schemas", tmp_path / "org" / "schemas")
    (tmp_path / "ops").mkdir()
    return tmp_path


def put(tree, rel, text):
    p = tree / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def jl(*objs):
    return "".join(json.dumps(o) + "\n" for o in objs)


def run_check(tree, *extra):
    """Run `check` in process; return (exit code, finding lines)."""
    import io
    from contextlib import redirect_stdout

    from recordslib.cli import main

    buf = io.StringIO()
    with redirect_stdout(buf):
        code = main(["check", "--root", str(tree), *extra])
    return code, buf.getvalue().splitlines()
