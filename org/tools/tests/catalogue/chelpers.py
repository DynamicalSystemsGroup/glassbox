"""Helpers for the catalogue and cross-reference rule tests (S0/WP2a unit U5): a tree with the data the rules read."""

import io
import json
import shutil
import sys
from contextlib import redirect_stdout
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
    "org/missions/1/mission.yaml",
    "ops/limits.yaml",
    ".gitattributes",
)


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


def edit(tree, rel, old, new):
    """Replace `old` by `new` in a file of the tree; the old text must be there (a test of the test)."""
    p = tree / rel
    text = p.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {rel}"
    p.write_text(text.replace(old, new, 1), encoding="utf-8")


def jl(*objs):
    return "".join(json.dumps(o) + "\n" for o in objs)


def run_cli(tree, *extra, now=NOW):
    from recordslib.cli import main

    buf = io.StringIO()
    with redirect_stdout(buf):
        code = main(["check", "--root", str(tree), "--now", now, *extra])
    return code, buf.getvalue().splitlines()


def check(tree, now=NOW):
    """Run `check` in process at a fixed clock; return (exit code, finding lines)."""
    return run_cli(tree, now=now)


def rule(lines, rule_id):
    return [ln for ln in lines if ln.startswith(rule_id + " ")]


def wp_scope(
    sub, n, *, traces=("R-1",), serves=("MG1",), blast=("src/x/**",), extra="", ids=None
):
    """Front matter of a work package scope; `ids` overrides the requirement id (default `<S>/WP<n>-R1`)."""
    pkg = f"{sub}/WP{n}"
    rid = ids or f"{pkg}-R1"
    return (
        "---\n"
        f"id: {pkg}\ntitle: t\ntype: T4\nsubsystem: {sub}\nstatus: draft\n"
        f"goals:\n  - {{id: {pkg}-G1, text: g}}\nnon_goals: []\n"
        f"deliverables:\n  - {{id: {pkg}-D1, path: src/x/a.rs, serves: {json.dumps(list(serves))}}}\n"
        f"requirements:\n  - id: {rid}\n    text: r\n    traces_to: {json.dumps(list(traces))}\n"
        "    verified_by: v\n    validated_by: null\n"
        f"blast_zone: {json.dumps(list(blast))}\n"
        "factoring: {capabilities_touched: []}\n"
        "team: [{role: rust-developer}]\n"
        f"{extra}---\nbody\n"
    )


def sub_scope(sub, files=("src/x/**",), reqs=("R-1",)):
    rs = "".join(
        f"  - {{id: {sub}-R{i}, text: r, traces_to: [R-1], verified_by: v, validated_by: null}}\n"
        for i, _ in enumerate(reqs, 1)
    )
    return (
        "---\n"
        f"subsystem: {sub}\nname: n\nstatus: draft\ncapabilities: [c]\n"
        f"files: {json.dumps(list(files))}\ncontracts: {{}}\n"
        f"deliverables:\n  - {{id: {sub}-D1, path: src/x/a.rs, serves: [{sub}-R1]}}\n"
        f"requirements:\n{rs}first_work_packages: []\n"
        "---\nbody\n"
    )


def plan(subsystem, *rows):
    """A plan.yaml text; each row is (id, state, depends_on list)."""
    out = ""
    for i, state, deps in rows:
        out += (
            f"- {{id: {i}, type: T4, purpose: p, state: {state}, phase: 1, "
            f"depends_on: {json.dumps(list(deps))}}}\n"
        )
    return f"subsystem: {subsystem}\nwork_packages:\n{out}"


def board(*rows):
    """A board.yaml text; each row is (id, state, depends_on list)."""
    if not rows:
        return "[]\n"
    out = ""
    for i, state, deps in rows:
        out += (
            f"- {{id: {i}, type: T4, state: {state}, blast_zone: [], "
            f"depends_on: {json.dumps(list(deps))}, waits_on: []}}\n"
        )
    return out
