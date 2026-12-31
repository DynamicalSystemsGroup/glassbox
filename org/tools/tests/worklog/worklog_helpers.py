"""Helpers for the worklog rule tests (S0/WP2a, unit U3): a tree with the real catalogue, schemas and lifecycle."""

import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
TOOLS = ROOT / "org" / "tools"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

WORKLOG = "ops/logs/worklog.jsonl"
_FINDING = re.compile(r"^(\S+) (\S+?)(?::(\d+))?: ")


def build_tree(tmp_path, worklog_text, lifecycle=True):
    """`lifecycle`: True copies the real file, None leaves it out, a string is written in its place."""
    (tmp_path / "org").mkdir(parents=True)
    shutil.copy(ROOT / "org" / "records.yaml", tmp_path / "org" / "records.yaml")
    if lifecycle is True:
        shutil.copy(
            ROOT / "org" / "lifecycle.yaml", tmp_path / "org" / "lifecycle.yaml"
        )
    elif lifecycle is not None:
        (tmp_path / "org" / "lifecycle.yaml").write_text(lifecycle, encoding="utf-8")
    shutil.copytree(ROOT / "org" / "schemas", tmp_path / "org" / "schemas")
    if worklog_text is not None:
        log = tmp_path / WORKLOG
        log.parent.mkdir(parents=True)
        log.write_text(worklog_text, encoding="utf-8")
    return tmp_path


def check_worklog(tmp_path, worklog_text, *extra, lifecycle=True):
    """Run `check` in process on a tree holding only this worklog; return (exit code, all findings, the worklog-* ones).

    A finding is (rule, line)."""
    import io
    from contextlib import redirect_stdout

    from recordslib.cli import main

    tree = build_tree(tmp_path, worklog_text, lifecycle)
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = main(["check", "--root", str(tree), *extra])
    found = []
    for text in buf.getvalue().splitlines():
        m = _FINDING.match(text)
        if m and m.group(2) == WORKLOG:
            found.append((m.group(1), int(m.group(3)) if m.group(3) else None))
    return code, found, [f for f in found if f[0].startswith("worklog-")]
