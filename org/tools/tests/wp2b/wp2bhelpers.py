"""Helpers and planted fixtures for the S0/WP2b tests (unit U1): the merge lock and the auditors' sample.

Everything here is a plant: a throwaway git repository with two linked worktrees, a lock file written by hand, a
register, worklog, limits file and scope files whose class counts are known. No test reads the real ops/ data.

The tool modules are U2's (org/tools/records_lock.py) and U3's (org/tools/records_sample.py). They do not exist when
these tests are written, so every behavioural test carries a PENDING marker: an expected failure (`xfail`, strict) for
as long as the module's file is absent. The marker lifts itself the moment the file exists, so U2 and U3 need not edit
a test to see it run; `strict` makes a test that passes with no module an error (it could not fail, so it is no test).
To see the real failures before the module exists, run `pytest --runxfail`.

Modules run as `python <module>` with the interpreter pytest itself runs under (the one `uv run pytest` made, so
PyYAML resolves as it does under `uv run python org/tools/...`); one test runs the documented `uv run python` form.
"""

import json
import math
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
TOOLS = ROOT / "org" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

LOCK_PY = TOOLS / "records_lock.py"
SAMPLE_PY = TOOLS / "records_sample.py"
LOCK_NAME = "glassbox-merge.lock"
LOCK_KEYS = {
    "token",
    "holder",
    "worktree",
    "pid",
    "host",
    "acquired_at",
    "expires_at",
}

PENDING_LOCK = pytest.mark.xfail(
    condition=not LOCK_PY.exists(),
    strict=True,
    reason="S0/WP2b-U1: tests first; org/tools/records_lock.py is U2's and is not built yet",
)
PENDING_SAMPLE = pytest.mark.xfail(
    condition=not SAMPLE_PY.exists(),
    strict=True,
    reason="S0/WP2b-U1: tests first; org/tools/records_sample.py is U3's and is not built yet",
)


# ---------------------------------------------------------------------------------------------------------- running


@dataclass
class Result:
    code: int
    out: str
    err: str
    seconds: float = 0.0

    @property
    def text(self):
        return self.out + self.err


def clean_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    return env


def need(script):
    assert script.exists(), (
        f"{script.relative_to(ROOT)} does not exist: it is not built yet (S0/WP2b)"
    )


def run_module(script, args, cwd, timeout=60):
    need(script)
    t0 = time.monotonic()
    r = subprocess.run(
        [sys.executable, str(script), *map(str, args)],
        cwd=str(cwd),
        env=clean_env(),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    return Result(r.returncode, r.stdout, r.stderr, time.monotonic() - t0)


def lock(args, cwd, timeout=60):
    return run_module(LOCK_PY, args, cwd, timeout)


def take(cwd, name="pm", *extra):
    return lock(["take", "--as", name, *extra], cwd)


def release(cwd, token):
    return lock(["release", "--token", token], cwd)


def status(cwd):
    return lock(["status"], cwd)


def taken(res):
    """The JSON document a successful `take` prints; fails with the output if it is not one."""
    assert res.code == 0, f"take exited {res.code}, expected 0:\n{res.text}"
    try:
        doc = json.loads(res.out)
    except ValueError:
        pytest.fail(f"take must print one JSON document on stdout, got:\n{res.out!r}")
    assert isinstance(doc, dict) and LOCK_KEYS <= set(doc), (
        f"take's JSON lacks {LOCK_KEYS - set(doc)}: {doc}"
    )
    return doc


# ------------------------------------------------------------------------------------------------------ repository


def git(cwd, *args):
    r = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        env=clean_env(),
        capture_output=True,
        text=True,
        check=True,
    )
    return r.stdout.strip()


@dataclass
class Repo:
    main: Path
    a: Path
    b: Path
    common: Path

    @property
    def lock_file(self):
        return self.common / LOCK_NAME

    @property
    def trees(self):
        return [self.main, self.a, self.b]


def make_repo(tmp_path):
    """A repository with one commit and two linked worktrees, `wt-a` and `wt-b`, beside the main checkout."""
    base = Path(tmp_path).resolve()
    main = base / "main"
    main.mkdir()
    git(main, "init", "-q", "-b", "main")
    git(main, "config", "user.name", "t")
    git(main, "config", "user.email", "t@example.invalid")
    git(main, "config", "commit.gpgsign", "false")
    (main / "README").write_text("planted\n", encoding="utf-8")
    git(main, "add", "-A")
    git(main, "commit", "-q", "-m", "base")
    a, b = base / "wt-a", base / "wt-b"
    git(main, "worktree", "add", "-q", "-b", "unit-a", str(a))
    git(main, "worktree", "add", "-q", "-b", "unit-b", str(b))
    return Repo(main, a, b, main / ".git")


def utc(dt):
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_utc(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)


def dead_pid():
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    return p.pid


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def plant_lock(
    repo,
    *,
    holder="crashed-pm",
    age_minutes=1.0,
    pid=None,
    host=None,
    worktree=None,
    token=None,
    ttl_minutes=10,
):
    """Write a lock file by hand, as `take` would have: the JSON document of `take`'s output, acquired `age` ago.

    `expires_at` is the holder's own ttl added to `acquired_at`; staleness is decided by the taker's ttl against the
    age (S0/WP2b-R3), which is what the `--ttl` and limits tests pin.
    """
    got = datetime.now(UTC) - timedelta(minutes=age_minutes)
    doc = {
        "token": token or f"planted-{holder}-{int(age_minutes * 60)}",
        "holder": holder,
        "worktree": str(worktree or repo.main),
        "pid": os.getpid() if pid is None else pid,
        "host": host or socket.gethostname(),
        "acquired_at": utc(got),
        "expires_at": utc(got + timedelta(minutes=ttl_minutes)),
    }
    repo.lock_file.write_text(json.dumps(doc), encoding="utf-8")
    return doc


def put_limits(tree, ttl_minutes):
    p = Path(tree) / "ops" / "limits.yaml"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        f"time_boxes:\n  merge_lock_ttl_minutes: {ttl_minutes}\n", encoding="utf-8"
    )
    return p


def common_listing(repo):
    # the lock helper's local wait measure (S0/WP22-R5) is not part of what these tests pin
    return sorted(
        p.name
        for p in repo.common.iterdir()
        if p.name != "glassbox-merge.lock.waits.jsonl"
    )


# The start barrier: each child imports what a lock tool imports, says it is ready, waits for the parent to create
# the `go` file, then runs the module as `__main__`. The release is a file appearing, polled every half millisecond.
_BOOT = """
import argparse, datetime, errno, hashlib, json, os, pathlib, runpy, secrets, shutil, socket, subprocess, sys, time, uuid
try:
    import yaml
except ImportError:
    pass
ready, go, script = sys.argv[1:4]
open(ready, "w").close()
while not os.path.exists(go):
    time.sleep(0.0005)
sys.argv = [script] + sys.argv[4:]
runpy.run_path(script, run_name="__main__")
"""


def race(script, jobs, timeout=60):
    """Run `jobs`, a list of (cwd, args), as simultaneous processes released together; return their Results in order."""
    need(script)
    ctl = Path(tempfile.mkdtemp(prefix="wp2b-barrier-"))
    try:
        go = ctl / "go"
        procs = []
        for i, (cwd, args) in enumerate(jobs):
            ready = ctl / f"ready-{i}"
            procs.append(
                (
                    ready,
                    subprocess.Popen(
                        [
                            sys.executable,
                            "-c",
                            _BOOT,
                            str(ready),
                            str(go),
                            str(script),
                            *map(str, args),
                        ],
                        cwd=str(cwd),
                        env=clean_env(),
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                    ),
                )
            )
        deadline = time.monotonic() + timeout
        while not all(r.exists() for r, _ in procs):
            assert time.monotonic() < deadline, "a racer never reached the barrier"
            time.sleep(0.001)
        go.touch()
        out = []
        for _, p in procs:
            o, e = p.communicate(timeout=timeout)
            out.append(Result(p.returncode, o, e))
        return out
    finally:
        shutil.rmtree(ctl, ignore_errors=True)


# ------------------------------------------------------------------------------------------------ planted sampling

DAY = "2026-12-20"
PREV = "2026-12-19"
NEXT = "2026-12-21"
SEEDS = list(range(1, 31))
REG_RATE = 0.3
UNIT_RATE = 0.25
ACE_RATE = 0.2

# scope files of the plant: package -> (type, boundaries); S4/WP1 has no scope file at all
SCOPES = {
    "S1/WP1": ("T7", []),
    "S2/WP1": ("T4", ["B3"]),
    "S3/WP1": ("T4", []),
}

# class names the truth table uses
TRUST, SELFAPP, BOTH = "trust", "selfapp", "trust+selfapp"
CONTRACT, SCOPE, OTHER = "contract", "scope", "other"
AUDITOR, OTHERDAY = "auditor", "otherday"


def ceil_exact(rate, n):
    """ceil(rate x n) with the product taken exactly, so 0.3 x 10 is 3 and not 4.000000000000001."""
    from fractions import Fraction

    return math.ceil(Fraction(str(rate)) * n)


class Reg:
    """A planted register: entries that pass register.schema.yaml, each tagged by a unique `note` and a known class."""

    def __init__(self, day=DAY):
        self.day = day
        self.entries = []
        self.truth = {}
        self._n = 0

    def add(
        self,
        note,
        cls,
        decision,
        *,
        by="ACE",
        package="S3/WP1",
        reviewers=("code-reviewer",),
        evidence=("ops/work-packages/S3/WP1-scope-of-work.md",),
        ts=None,
        **extra,
    ):
        self._n += 1
        if ts is None:
            ts = f"{self.day}T{10 + self._n // 60:02d}:{self._n % 60:02d}:00Z"
        e = {
            "ts": ts,
            "subsystem": package.split("/")[0] if package else "S0",
            "package": package,
            "decision": decision,
            "by": by,
            "reviewers": list(reviewers),
            "evidence": list(evidence),
            "note": note,
        }
        if decision == "call":
            e["not_escalated_because"] = f"nb:{note}"
        if decision in ("overturned", "audit-exception", "audit-held"):
            e["corrects"] = "2026-12-01T00:00Z"
        if decision == "accepted" and package:
            e["record"] = f"ops/records/{package}.yaml"
        if decision == "returned" and package:
            e["gate"] = "approval"
        e.update(extra)
        self.entries.append(e)
        self.truth[note] = cls
        return e

    def notes(self, *classes):
        return {n for n, c in self.truth.items() if c in classes}

    def lines(self):
        return [json.dumps(e) for e in self.entries]


def planted_register():
    """The auditors' plant for DAY. Class sizes of the non-trust, non-self-approval entries: contract 7, scope 9, other
    11 (so ceil(0.3 x n) is 3, 3, 4 and ceil(0.25 x 6 units) is 2, none of them an exact product); trust 8 (one of them
    also a PM self-approval), self-approval alone 3, entries of `by: auditor` 3, entries of other days 5."""
    r = Reg()
    # always-trust: by reviewer, by a T7 scope, by a listed boundary; the package-less and the scope-less package
    r.add("trust:reviewer-tr", TRUST, "approved", reviewers=["trust-reviewer"])
    r.add(
        "trust:reviewer-ta",
        TRUST,
        "accepted",
        package="S4/WP1",
        reviewers=["trust-auditor"],
    )
    r.add("trust:t7", TRUST, "approved", package="S1/WP1")
    r.add(
        "trust:boundary",
        TRUST,
        "team-addition",
        by="office",
        package="S2/WP1",
        reviewers=[],
    )
    r.add("trust:contract-t7", TRUST, "contract-decided", package="S1/WP1")
    r.add("trust:call-reviewer", TRUST, "call", reviewers=["trust-reviewer"])
    r.add(
        "trust:null-pkg-reviewer",
        TRUST,
        "returned",
        package=None,
        reviewers=["trust-reviewer"],
        gate="approval",
    )
    r.add(
        "selfapp+trust:boundary",
        BOTH,
        "approved",
        by="PM",
        package="S2/WP1",
        reviewers=[],
    )
    # PM self-approvals alone
    r.add("selfapp:s3", SELFAPP, "approved", by="PM")
    r.add("selfapp:s4", SELFAPP, "approved", by="PM", package="S4/WP1")
    r.add("selfapp:s3b", SELFAPP, "approved", by="PM", reviewers=[])
    # contract: 7 (one without a package, one in a package with no scope file)
    for i in range(1, 6):
        r.add(
            f"contract:{i}",
            CONTRACT,
            "contract-decided",
            by="ACE" if i % 2 else "office",
            reviewers=["architecture-reviewer"],
        )
    r.add("contract:6", CONTRACT, "contract-decided", package="S4/WP1", reviewers=[])
    r.add("contract:7", CONTRACT, "contract-decided", package=None, reviewers=[])
    # scope: 9 (approved, scope-revised, team-addition; one on a T4 scope without boundary, one with no scope file)
    r.add(
        "scope:t4-no-boundary",
        SCOPE,
        "approved",
        ts=f"{DAY}T00:00:00Z",
    )
    r.add("scope:no-scope-file", SCOPE, "approved", by="office", package="S4/WP1")
    for i in range(3, 6):
        r.add(f"scope:{i}", SCOPE, "scope-revised")
    for i in range(6, 10):
        r.add(f"scope:{i}", SCOPE, "team-addition", by="office")
    # other: 11
    r.add("other:accepted-1", OTHER, "accepted")
    r.add("other:accepted-2", OTHER, "accepted", package="S4/WP1")
    r.add("other:returned-1", OTHER, "returned")
    r.add("other:returned-2", OTHER, "returned", package=None)
    r.add("other:dropped-1", OTHER, "dropped")
    r.add("other:dropped-2", OTHER, "dropped", by="office")
    r.add("other:overturned-1", OTHER, "overturned")
    r.add("other:overturned-2", OTHER, "overturned")
    r.add("other:call-1", OTHER, "call")
    r.add("other:call-2", OTHER, "call", evidence=["ops/limits.yaml"])
    r.add(
        "other:audit-exception",
        OTHER,
        "audit-exception",
        by="office",
        ts=f"{DAY}T23:59:59Z",
    )
    # the audits themselves: by auditor, never in the sample (one of them would be trust on its reviewer)
    r.add("auditor:1", AUDITOR, "accepted", by="auditor")
    r.add("auditor:2", AUDITOR, "returned", by="auditor")
    r.add("auditor:held", AUDITOR, "audit-held", by="auditor")
    r.add(
        "auditor:trust-looking",
        AUDITOR,
        "dropped",
        by="auditor",
        package="S1/WP1",
        reviewers=["trust-auditor"],
    )
    # other days, at the edges of the UTC day
    r.add(
        "otherday:trust",
        OTHERDAY,
        "approved",
        reviewers=["trust-reviewer"],
        ts=f"{NEXT}T00:00:00Z",
    )
    r.add("otherday:selfapp", OTHERDAY, "approved", by="PM", ts=f"{PREV}T23:59:59Z")
    r.add("otherday:contract", OTHERDAY, "contract-decided", ts=f"{PREV}T12:00:00Z")
    r.add("otherday:scope", OTHERDAY, "approved", ts=f"{NEXT}T12:00:00Z")
    r.add("otherday:other", OTHERDAY, "dropped", ts=f"{PREV}T00:00:00Z")
    return r


MERGED_UNITS = [f"S3/WP1-U{i}" for i in range(1, 7)]


def planted_worklog():
    """Six units merged (`done`, with a unit) on DAY, and the lines that are not: other days at the edges, no unit,
    other events."""

    def line(ts, unit, event, **kw):
        base = {
            "ts": ts,
            "subsystem": "S3",
            "package": "S3/WP1",
            "unit": unit,
            "type": "T4",
            "event": event,
            "est": None,
            "realized": None,
            "actor": "S3-rust-developer-1",
            "note": "",
        }
        base.update(kw)
        return base

    out = []
    for i, u in enumerate(MERGED_UNITS):
        ts = f"{DAY}T{9 + i:02d}:00:00Z"
        if i == 0:
            ts = f"{DAY}T00:00:00Z"
        if i == 5:
            ts = f"{DAY}T23:59:59Z"
        out.append(line(f"{PREV}T08:00:00Z", u, "planned", est=3))
        out.append(line(ts, u, "done", realized=3))
    out += [
        line(f"{DAY}T12:00:00Z", "", "done", note="no unit"),
        line(f"{PREV}T23:59:59Z", "S3/WP2-U1", "done", realized=2),
        line(f"{NEXT}T00:00:00Z", "S3/WP2-U2", "done", realized=2),
        line(f"{DAY}T13:00:00Z", "S3/WP3-U1", "started"),
        line(f"{DAY}T13:30:00Z", "S3/WP3-U2", "delivered"),
        line(f"{DAY}T14:00:00Z", "S3/WP3-U3", "dropped"),
        line(f"{DAY}T14:30:00Z", "S3/WP3-U4", "planned", est=2),
    ]
    return out


def limits_text(register=REG_RATE, unit=UNIT_RATE, ace=ACE_RATE, **raw):
    """A planted limits file. A keyword in `raw` replaces a key's value by its YAML text; `None` drops the key."""
    vals = {
        "register_sample_rate": register,
        "merged_unit_sample_rate": unit,
        "ace_call_sample_rate": ace,
    }
    vals.update(raw)
    rows = "".join(f"  {k}: {v}\n" for k, v in vals.items() if v is not None)
    return (
        "concurrency:\n  agents_per_subsystem: 4\n"
        "time_boxes:\n  merge_lock_ttl_minutes: 10\n"
        f"audit:\n{rows}"
        "history: []\n"
    )


def write_scopes(directory):
    directory = Path(directory)
    for pkg, (typ, bounds) in SCOPES.items():
        sub, wp = pkg.split("/")
        p = directory / sub / f"{wp}-scope-of-work.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(
            f"---\nid: {pkg}\ntitle: planted\ntype: {typ}\nsubsystem: {sub}\nstatus: approved\n"
            f"factoring:\n  boundaries: [{', '.join(bounds)}]\n  capabilities_touched: []\n---\n\n# {pkg}\n",
            encoding="utf-8",
        )
    return directory


def jl(rows):
    return "".join(json.dumps(r) + "\n" for r in rows)


@dataclass
class Plant:
    root: Path
    reg: Reg
    register: Path
    worklog: Path
    scopes: Path
    limits: Path

    def limits_file(self, name=None, **kw):
        text = limits_text(**kw)
        p = (
            self.root / f"limits-{abs(hash(text))}.yaml"
            if name is None
            else self.root / name
        )
        p.write_text(text, encoding="utf-8")
        return p


def make_plant(root, reg=None, worklog=None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    reg = reg or planted_register()
    (root / "register.jsonl").write_text(jl(reg.entries), encoding="utf-8")
    (root / "worklog.jsonl").write_text(
        jl(planted_worklog() if worklog is None else worklog), encoding="utf-8"
    )
    write_scopes(root / "scopes")
    (root / "limits.yaml").write_text(limits_text(), encoding="utf-8")
    return Plant(
        root,
        reg,
        root / "register.jsonl",
        root / "worklog.jsonl",
        root / "scopes",
        root / "limits.yaml",
    )


# ---------------------------------------------------------------------------------------------------- sample runner

_CACHE = {}


def sample(args, cwd):
    """Run `records_sample.py` once per distinct argument list in a process; the plant is read only, so it is safe."""
    key = (tuple(map(str, args)), str(cwd))
    if key not in _CACHE:
        _CACHE[key] = run_module(SAMPLE_PY, args, cwd)
    return _CACHE[key]


def auditors_args(
    p,
    *,
    seed=1,
    day=DAY,
    limits=None,
    register=None,
    worklog=None,
    scopes=None,
):
    a = ["auditors"]
    if day is not None:
        a += ["--day", day]
    if seed is not None:
        a += ["--seed", seed]
    a += [
        "--register",
        register or p.register,
        "--worklog",
        worklog or p.worklog,
        "--limits",
        limits or p.limits,
        "--scopes-dir",
        scopes or p.scopes,
    ]
    return a


def ace_args(p, *, seed=1, since=None, days=None, limits=None, register=None):
    a = ["ace-calls"]
    if since is not None:
        a += ["--since", since]
    if days is not None:
        a += ["--days", days]
    if seed is not None:
        a += ["--seed", seed]
    a += [
        "--register",
        register or p.register,
        "--worklog",
        p.worklog,
        "--limits",
        limits or p.limits,
        "--scopes-dir",
        p.scopes,
    ]
    return a


def doc(res):
    """The JSON document a successful sample prints; fails with the output if it is not one."""
    assert res.code == 0, f"sample exited {res.code}, expected 0:\n{res.text}"
    try:
        d = json.loads(res.out)
    except ValueError:
        pytest.fail(f"sample must print one JSON document on stdout, got:\n{res.out!r}")
    assert isinstance(d, dict), f"sample's document is not an object: {d!r}"
    assert isinstance(d.get("items"), list), (
        f"sample's document has no `items` list: {list(d)}"
    )
    return d


REASONS = (
    "always-trust",
    "always-self-approval",
    "sampled",
    "merged-unit",
    "always-rule-change",
)


def why(item):
    """The reasons an item states, as a set, whether `why` is one string or a list."""
    w = item.get("why")
    assert w, f"an item states no `why`: {item}"
    if isinstance(w, list):
        return set(w)
    return {r for r in REASONS if r in str(w)} or {str(w)}


def note_of(item):
    return (item.get("entry") or {}).get("note")


def unit_of(item):
    return item.get("unit") or (item.get("entry") or {}).get("unit")


def entries(d):
    """The register items of a document: those carrying an entry that is not a worklog line."""
    return [i for i in d["items"] if note_of(i) is not None]


def units(d):
    return [i for i in d["items"] if "merged-unit" in why(i)]


def by_reason(d, reason):
    return sorted(note_of(i) for i in entries(d) if reason in why(i))


def sampled_by_class(d, truth):
    out = {}
    for i in entries(d):
        if why(i) == {"sampled"}:
            out.setdefault(truth[note_of(i)], []).append(note_of(i))
    return out


def stripped(text):
    """The document without the register line numbers, which a shuffle of the file's lines must change."""
    d = json.loads(text)
    for i in d["items"]:
        i.pop("line", None)
    return json.dumps(d, sort_keys=True, indent=1)


# every decision the register schema allows, with the class an entry of it (by the ACE or the office, in a package
# that is not trust-touching) falls in; test_wp2b_fixtures checks the table against the schema
DECISION_CLASS = {
    "approved": SCOPE,
    "scope-revised": SCOPE,
    "team-addition": SCOPE,
    "contract-decided": CONTRACT,
    "accepted": OTHER,
    "returned": OTHER,
    "dropped": OTHER,
    "overturned": OTHER,
    "call": OTHER,
    "audit-exception": OTHER,
    "audit-held": AUDITOR,  # only an auditor writes it, and auditor lines are never in the sample
}


def fractional_literals(src):
    """(line, value) of every numeric literal strictly between 0 and 1, and every string that is one, in Python source."""
    import ast
    import re

    out = []
    for n in ast.walk(ast.parse(src)):
        if not isinstance(n, ast.Constant) or isinstance(n.value, bool):
            continue
        if (
            isinstance(n.value, float)
            and 0 < n.value < 1
            or isinstance(n.value, str)
            and re.fullmatch(r"\s*[0-9]*\.[0-9]+\s*", n.value)
        ):
            out.append((n.lineno, n.value))
    return out
