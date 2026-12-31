"""Helpers for the history rule tests (S0/WP2a unit U7): git repositories built in temporary directories.

Every repository is made under pytest's tmp_path with its own user.name and user.email, and every git call runs with
the GIT_* variables removed, so nothing here can touch the real repository's history or refs.
"""

import io
import json
import os
import shutil
import subprocess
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
    ".gitattributes",
)


def git(repo, *args):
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


def put(repo, rel, text):
    p = Path(repo) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def jl(*objs):
    return "".join(json.dumps(o) + "\n" for o in objs)


def new_repo(tmp_path, name="repo"):
    """A repository holding the real catalogue, schemas and the data the rules read, in one commit; returns it."""
    repo = Path(tmp_path) / name
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.name", "t")
    git(repo, "config", "user.email", "t@example.invalid")
    for rel in DATA:
        dst = repo / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, dst)
    shutil.copytree(ROOT / "org" / "schemas", repo / "org" / "schemas")
    commit(repo, "base")
    return repo


def commit(repo, message="c"):
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--allow-empty", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def clone(src, dst, depth=None):
    args = ["clone", "-q"]
    if depth:
        args += ["--depth", str(depth)]
    args += [f"file://{src}", str(dst)]
    git(Path(dst).parent, *args)
    return Path(dst)


def check(tree, *extra, now=NOW):
    """Run `check` in process; return (exit code, finding lines, standard error)."""
    from recordslib.cli import main

    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(["check", "--root", str(tree), "--now", now, *extra])
    return code, out.getvalue().splitlines(), err.getvalue()


def rule(lines, rule_id):
    return [ln for ln in lines if ln.startswith(rule_id + " ")]


def reg(**kw):
    e = {
        "ts": "2027-01-04T10:00:00Z",
        "subsystem": "S0",
        "package": None,
        "decision": "call",
        "by": "ACE",
        "reviewers": [],
        "evidence": [],
        "note": "",
        "not_escalated_because": "within the ACE's own remit",
    }
    e.update(kw)
    return e


CARD = "# card\n"
TRIGGERS = (
    "- card: TC-1\n  fail_line: f\n  changes: c\n  decider: ACE\n  days_to_decide: 2\n"
)
