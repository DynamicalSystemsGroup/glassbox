"""The planted-defect corpus runner (S0/WP2a R15): manifests of cases, a small tree built for each, `check` run on it.

A manifest is `org/tools/tests/**/cases.yaml` (a corpus area writes `corpus/<area>/cases.yaml`; the prose rules' own
`documents/cases.yaml` is read the same way). Its shape:

    defaults: {data: all}      # optional; merged under every case of the manifest
    clean: [<case>, ...]       # trees that pass: exit 0 and no finding at all (a single mapping is read as a list of one)
    cases: [<case>, ...]       # planted defects

A case is a mapping with `id`; a defect has `rule`, `exit` and `message` (the exact finding line). Keys that build the tree,
applied in this order to a fresh directory:

    data      `all` (the catalogue, the gates, signals, lifecycle and limits files, the mission and .gitattributes), or a
              list of paths copied from the real repository; default: org/records.yaml only. org/schemas is always copied
    copy      {path in the tree: path in the real repository}
    edits     [{path, old, new}], a text replacement in a file of the tree; `old` must be there
    tree      {path: text}; a list value is written as JSON lines for a `.jsonl` path, as YAML for another path, and a mapping
              for a `.md` path as its front matter
    remove    [paths] deleted from the tree (a directory goes whole)
    git       a list of steps {message, copy, edits, tree, remove}: the tree above is committed first, then each step on top
    clone_depth  with `git`: check a shallow clone of the result
    limits    {dotted key: value} set in the tree's ops/limits.yaml, to pin a value a case's times depend on
    args      extra `check` arguments; `{base}` stands for the first commit of a `git` case
    now       the clock for `check` (default NOW below)
    real      the real repository, checked as it stands (no other key applies)
"""

import io
import json
import os
import shutil
import subprocess
import sys
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[4]
TOOLS = ROOT / "org" / "tools"
TESTS = TOOLS / "tests"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

NOW = "2027-01-05T12:00:00Z"
ALL_DATA = (
    "org/records.yaml",
    "org/gates.yaml",
    "org/signals.yaml",
    "org/lifecycle.yaml",
    "org/missions/1/mission.yaml",
    "ops/limits.yaml",
    ".gitattributes",
)


def load_manifest(path):
    from recordslib.yamlio import load_yaml

    return load_yaml(Path(path).read_text(encoding="utf-8")) or {}


def load_cases(tests_dir=TESTS):
    """Every case of every manifest under `tests_dir`, each with its `area`, `name` (area/id) and `defect` (a bool)."""
    out = []
    for path in sorted(Path(tests_dir).glob("**/cases.yaml")):
        area = path.parent.name
        doc = load_manifest(path)
        defaults = doc.get("defaults") or {}
        clean = doc.get("clean") or []
        if isinstance(clean, dict):
            clean = [dict({"id": "clean"}, **clean)]
        for kind, rows in (("clean", clean), ("defect", doc.get("cases") or [])):
            for row in rows:
                case = dict(defaults)
                case.update(row)
                case.update(
                    area=area,
                    name=f"{area}/{row['id']}",
                    defect=kind == "defect",
                    manifest=str(path.relative_to(tests_dir)),
                )
                out.append(case)
    return out


# ---- building a tree


def _text(rel, value):
    if isinstance(value, str):
        return value
    if str(rel).endswith(".jsonl"):
        return "".join(json.dumps(o) + "\n" for o in value)
    body = yaml.safe_dump(value, sort_keys=False)
    if str(rel).endswith(".md"):
        return f"---\n{body}---\nbody\n"
    return body


def _put(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _apply(root, step, first):
    if first:
        data = step.get("data", ["org/records.yaml"])
        for rel in ALL_DATA if data == "all" else data:
            dst = Path(root) / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, dst)
        shutil.copytree(ROOT / "org" / "schemas", Path(root) / "org" / "schemas")
    for dst, src in (step.get("copy") or {}).items():
        d = Path(root) / dst
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / src, d)
    for e in step.get("edits") or []:
        p = Path(root) / e["path"]
        text = p.read_text(encoding="utf-8")
        assert e["old"] in text, f"{e['old']!r} is not in {e['path']}"
        p.write_text(text.replace(e["old"], e["new"], 1), encoding="utf-8")
    for key, value in (step.get("limits") or {}).items():
        p = Path(root) / "ops" / "limits.yaml"
        doc = yaml.safe_load(p.read_text(encoding="utf-8"))
        *path, last = key.split(".")
        node = doc
        for part in path:
            node = node[part]
        node[last] = value
        p.write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
    for rel, value in (step.get("tree") or {}).items():
        _put(root, rel, _text(rel, value))
    for rel in step.get("remove") or []:
        p = Path(root) / rel
        shutil.rmtree(p) if p.is_dir() else p.unlink()


def git(repo, *args):
    """git in `repo` with the GIT_* variables removed and no user configuration, so no real repository is touched."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_SYSTEM=os.devnull,
        GIT_AUTHOR_NAME="t",
        GIT_AUTHOR_EMAIL="t@example.invalid",
        GIT_COMMITTER_NAME="t",
        GIT_COMMITTER_EMAIL="t@example.invalid",
    )
    r = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    return r.stdout.strip()


def _commit(repo, message):
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--allow-empty", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def build(case, tmp_path):
    """Make the case's tree under `tmp_path`; return (the root to check, the `check` arguments, the commit ids by name)."""
    if case.get("real"):
        return ROOT, list(case.get("args") or []), {}
    root = Path(tmp_path) / "tree"
    root.mkdir(parents=True)
    shas = {}
    if "git" in case:
        git(root, "init", "-q", "-b", "main")
    _apply(root, case, first=True)
    if "git" in case:
        shas["base"] = _commit(root, "base")
        for n, step in enumerate(case["git"] or [], 1):
            _apply(root, step, first=False)
            shas[f"c{n}"] = _commit(root, step.get("message", "step"))
        if case.get("clone_depth"):
            dst = Path(tmp_path) / "clone"
            git(
                Path(tmp_path),
                "clone",
                "-q",
                "--depth",
                str(case["clone_depth"]),
                f"file://{root}",
                str(dst),
            )
            root = dst
    return root, [fill(a, shas) for a in case.get("args") or []], shas


def fill(text, shas):
    """`{base}` is the first commit of a `git` case and `{c1}`, `{c2}`... the commits of its steps, in `args` and messages;
    `{c1:7}` is the first seven characters."""
    for name, sha in shas.items():
        text = text.replace("{" + name + "}", sha).replace("{" + name + ":7}", sha[:7])
    return text


# ---- running it


def execute(case, tmp_path):
    """Run `check` on the case's tree; return (exit code, the finding lines, standard error, the commit ids)."""
    from recordslib.cli import main

    root, args, shas = build(case, tmp_path)
    argv = ["check", "--root", str(root), *args]
    if not case.get("real") or case.get("now"):
        argv += ["--now", case.get("now", NOW)]
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue().splitlines(), err.getvalue(), shas


def run_case(case, tmp_path):
    """Assert what the case claims; an AssertionError says what broke."""
    code, lines, _, shas = execute(case, tmp_path)
    if not case["defect"]:
        assert (code, lines) == (0, []), f"{case['name']}: the clean tree is not clean"
        return
    assert code == case["exit"], (
        f"{case['name']}: exit {code}, expected {case['exit']}; findings: {lines}"
    )
    message = fill(case["message"], shas)
    assert message in lines, (
        f"{case['name']}: the finding is not raised\n  expected: {message}\n  got: {lines}"
    )


# ---- the manifest's own consistency, as functions so that the tests can be tried on made-up cases


def rules_without_case(cases, rule_ids):
    have = {c["rule"] for c in cases if c["defect"]}
    return sorted(set(rule_ids) - have)


def cases_of_unknown_rule(cases, rule_ids):
    return sorted(c["name"] for c in cases if c["defect"] and c["rule"] not in rule_ids)


def malformed_cases(cases):
    """Names of the cases that are not the form the manifest states."""
    bad = []
    ids = set()
    for c in cases:
        if c["name"] in ids:
            bad.append(f"{c['name']}: the id is used twice in the area")
        ids.add(c["name"])
        if not c["defect"]:
            continue
        for key in ("rule", "exit", "message"):
            if key not in c:
                bad.append(f"{c['name']}: no `{key}`")
        if (
            "rule" in c
            and "message" in c
            and not str(c["message"])
            .removeprefix("warning ")
            .startswith(c["rule"] + " ")
        ):  # a clock rule's finding is a warning line: `warning <rule> ...` (S0/WP24-R5)
            bad.append(f"{c['name']}: the message does not start `{c['rule']} `")
    return bad


# ---- a rule disabled, for the mutation check


def _without(rule_id, gen):
    def run(*a, **k):
        return (f for f in gen(*a, **k) if f.rule != rule_id)

    return run


@contextmanager
def rule_disabled(rule_id):
    """`check` with one rule id switched off: its module, or the core's validation, runs but its findings are dropped."""
    import recordslib.check as chk

    real_discover = chk.discover_rules

    def discover(rules_dir=None):
        return [
            SimpleNamespace(
                __name__=m.__name__,
                RULES=m.RULES,
                CLOCK_RULES=getattr(m, "CLOCK_RULES", {}),
                run=_without(rule_id, m.run),
            )
            for m in real_discover(rules_dir)
        ]

    real_find = chk.find_records

    def find(root, catalogue):
        records, unknown = real_find(root, catalogue)
        return records, ([] if rule_id == "record-unknown" else unknown)

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(chk, "discover_rules", discover)
        mp.setattr(chk, "find_records", find)
        mp.setattr(chk, "validate_catalogue", _without(rule_id, chk.validate_catalogue))
        mp.setattr(chk, "validate_record", _without(rule_id, chk.validate_record))
        yield
