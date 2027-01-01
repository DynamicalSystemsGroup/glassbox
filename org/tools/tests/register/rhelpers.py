"""Helpers for the register, alarm and inbox rule tests (S0/WP2a unit U4): a tree with the data the rules read."""

import io
import json
import re
import shutil
import sys
from contextlib import redirect_stdout
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
TOOLS = ROOT / "org" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

NOW = "2027-01-05T12:00:00Z"
DATA = ("org/records.yaml", "org/gates.yaml", "org/signals.yaml", "ops/limits.yaml")


def audit_hours(root=ROOT):
    """N of `cadence.register_audit: every N hours` in the real ops/limits.yaml."""
    import yaml

    limits = yaml.safe_load((root / "ops/limits.yaml").read_text(encoding="utf-8"))
    return int(
        re.fullmatch(r"every (\d+) hours?", limits["cadence"]["register_audit"]).group(
            1
        )
    )


def before_now(hours, now=NOW):
    """A timestamp `hours` before `now`, in the register's form."""
    t = datetime.strptime(now, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=hours)
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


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


def check(tree, now=NOW):
    """Run `check` in process at a fixed clock; return (exit code, finding lines)."""
    from recordslib.cli import main

    buf = io.StringIO()
    with redirect_stdout(buf):
        code = main(["check", "--root", str(tree), "--now", now])
    return code, buf.getvalue().splitlines()


def rule(lines, rule_id):
    # a clock rule's finding is printed `warning <rule> ...` (S0/WP24-R5)
    return [
        ln for ln in lines if ln.startswith((rule_id + " ", "warning " + rule_id + " "))
    ]


def reg(**kw):
    e = {
        "ts": "2027-01-04T10:00:00Z",
        "subsystem": "S3",
        "package": "S3/WP1",
        "decision": "approved",
        "by": "office",
        "reviewers": [],
        "evidence": [],
        "note": "",
    }
    e.update(kw)
    return e


def plan(subsystem, *wps):
    """A plan.yaml text; each wp is (id, type, phase)."""
    rows = "".join(
        f"- {{id: {i}, type: {t}, purpose: p, state: approved, phase: {ph}}}\n"
        for i, t, ph in wps
    )
    return f"subsystem: {subsystem}\nwork_packages:\n{rows}"


def alarm(**kw):
    e = {
        "ts": "2027-01-04T10:00:00Z",
        "id": "A-S3-1",
        "raised_by": "S3",
        "trigger": "dev-red",
        "scope": "S3",
        "text": "t",
        "state": "open",
    }
    e.update(kw)
    return e


def close(alarm_id, by="ACE", ts="2027-01-04T11:00:00Z", cid="A-ACE-1"):
    return {
        "ts": ts,
        "id": cid,
        "raised_by": by,
        "scope": "S3",
        "text": "t",
        "state": "closed",
        "closes": alarm_id,
    }


def inbox(*items):
    rows = ""
    for it in items:
        rows += (
            f"- {{id: {it['id']}, ts: '{it['ts']}', source: S0, kind: {it['kind']}, "
            f"text: t, refs: {json.dumps(it['refs'])}, pile: {it['pile']}, state: open}}\n"
        )
    return f"owner: ACE\nitems:\n{rows}" if rows else "owner: ACE\nitems: []\n"
