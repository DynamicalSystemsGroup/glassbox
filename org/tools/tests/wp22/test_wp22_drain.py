"""S0/WP22-U2 (R3, R4): the merge gate drains the spool under its own lock, as a commit of its own, after the merges.

Every test runs on a throwaway repository (a bare origin and a clone) and a HOME under `tmp_path`, so the spool is
`<tmp>/home/.glassbox/spool`; the real lock, spool, heartbeat and logs are never touched. The five real checks are never
run: each test hands the gate a `--checks-file` of stubs, as the WP2b gate tests do.
"""

import glob
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

TOOLS = Path(__file__).resolve().parents[2]
ROOT = TOOLS.parents[1]
MG = TOOLS / "merge_gate.py"
WATCHDOG = TOOLS / "scheduled" / "watchdog.py"
SPOOL_PY = TOOLS / "recordslib" / "spool.py"
CE = "ops/inbox/chief-engineer.yaml"
ACE = "ops/inbox/ACE.yaml"
MSG = "S0/WP22-U2: merge the units"
# every check of the real map (ops/limits.yaml, copied into these worlds), in CHECKS' order (S0/WP24-R1)
NAMES = [
    "uv-lock",
    "ruff-check",
    "ruff-format",
    "pin-check",
    "pin-tests",
    "pytest",
    "design-tests",
    "scheduled-pytest",
    "records-check",
    "link-check",
]


def load_spool():
    spec = importlib.util.spec_from_file_location("glassbox_spool_drain", SPOOL_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def validator():
    from jsonschema import Draft202012Validator
    from referencing import Registry, Resource
    from referencing.jsonschema import DRAFT202012

    schemas, reg = {}, Registry()
    for f in glob.glob(str(ROOT / "org" / "schemas" / "*.yaml")):
        d = yaml.safe_load(Path(f).read_text())
        schemas[os.path.basename(f)] = d
        reg = reg.with_resource(
            os.path.basename(f), Resource.from_contents(d, DRAFT202012)
        )
    return Draft202012Validator(schemas["inbox.schema.yaml"], registry=reg)


class World:
    def __init__(self, base):
        self.base = base
        self.home = base / "home"
        self.spool = self.home / ".glassbox" / "spool"
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(
            HOME=str(self.home), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null"
        )
        self.env.pop("GLASSBOX_SPOOL_DIR", None)
        # A clean runner writes bytecode; a developer's shell may set this. The fixture must not depend on it.
        self.env.pop("PYTHONDONTWRITEBYTECODE", None)
        self.home.mkdir()
        # The real watchdog also reads CI with `gh` (S0/WP24-R3); a throwaway repository has no remote, so a stub answers.
        stub = base / "wp24u4-ghbin"
        stub.mkdir()
        (stub / "gh").write_text("#!/bin/sh\necho '[]'\n")
        (stub / "gh").chmod(0o755)
        self.env["PATH"] = str(stub) + os.pathsep + self.env["PATH"]
        self.origin = base / "origin.git"
        self.work = base / "work"
        self.log = base / "checks.log"
        self.log.write_text("")
        self.sp = load_spool()
        subprocess.run(
            ["git", "init", "-q", "--bare", "-b", "dev", str(self.origin)],
            check=True,
            env=self.env,
        )
        self.work.mkdir()
        self.git(self.work, "init", "-q", "-b", "dev")
        self.git(self.work, "config", "user.name", "t")
        self.git(self.work, "config", "user.email", "t@example.invalid")
        self.git(self.work, "config", "commit.gpgsign", "false")
        for rel in (
            "org/tools/scheduled/watchdog.py",
            "org/tools/recordslib/spool.py",
            "org/tools/redact.py",
        ):
            (self.work / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, self.work / rel)
        (self.work / "ops" / "inbox").mkdir(parents=True)
        (self.work / CE).write_text("# fixture\nowner: chief-engineer\nitems: []\n")
        (self.work / ACE).write_text("owner: ACE\nitems: []\n")
        (self.work / "README").write_text("planted\n")
        # as the real repository's .gitignore: the bytecode the watchdog's run writes is ignored, not a dirty tree
        (self.work / ".gitignore").write_text("__pycache__/\n")
        self.git(self.work, "add", "-A")
        self.git(self.work, "commit", "-q", "-m", "base")
        self.git(self.work, "remote", "add", "origin", str(self.origin))
        self.git(self.work, "push", "-q", "-u", "origin", "dev")
        for n in ("unit-a", "unit-b"):
            self.git(self.work, "checkout", "-q", "-b", n, "dev")
            (self.work / (n + ".txt")).write_text(n + "\n")
            self.git(self.work, "add", "-A")
            self.git(self.work, "commit", "-q", "-m", "work on " + n)
            self.git(self.work, "checkout", "-q", "dev")

    def git(self, cwd, *args):
        r = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            env=self.env,
            capture_output=True,
            text=True,
            check=True,
        )
        return r.stdout.strip()

    @property
    def lock_file(self):
        return self.work / ".git" / "glassbox-merge.lock"

    def origin_dev(self):
        return self.git(self.origin, "rev-parse", "dev")

    def origin_file(self, rel, ref="dev"):
        return yaml.safe_load(self.git(self.origin, "show", f"{ref}:{rel}"))

    def request(self, check, ts, count=1, file=CE, ref=None, text=None, drop=()):
        ref = ref or "watchdog:" + check
        item = {
            "source": "watchdog",
            "kind": "escalation",
            "text": text or f"watchdog {check}: detail; age 5.0 h; count {count}",
            "refs": [ref],
            "state": "open",
        }
        if file == ACE:
            item.update(kind="audit-exception", pile="queue")
        for k in drop:
            item.pop(k)
        return self.sp.write(
            self.spool,
            "watchdog-entry",
            check,
            ts,
            {"file": file, "ref": ref, "count": count, "item": item},
        )

    def stub(self, name, code=0):
        src = "import sys; open(sys.argv[1], 'a').write(sys.argv[2] + '\\n'); sys.exit(int(sys.argv[3]))"
        return {
            "name": name,
            "argv": [sys.executable, "-c", src, str(self.log), name, str(code)],
        }

    def checks(self, red=None):
        out = [self.stub(n, 1 if n == red else 0) for n in NAMES]
        p = self.base / "checks.json"
        p.write_text(json.dumps(out))
        return p

    def gate(self, *branches, red=None, timeout=120):
        r = subprocess.run(
            [
                sys.executable,
                str(MG),
                "--checks-file",
                str(self.checks(red)),
                "--message",
                MSG,
                *branches,
            ],
            cwd=str(self.work),
            env=self.env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return r

    def spool_bytes(self):
        if not self.spool.exists():
            return {}
        return {
            str(p.relative_to(self.spool)): p.read_bytes()
            for p in sorted(self.spool.rglob("*"))
            if p.is_file()
        }

    def drain_cli(self, root=None):
        r = subprocess.run(
            [
                sys.executable,
                str(WATCHDOG),
                "--drain-spool",
                "--root",
                str(root or self.work),
            ],
            env=self.env,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


def ids(items):
    return [i["id"] for i in items]


# ---- the drain in a gate run --------------------------------------------------------------------------------------------
def test_the_drain_writes_no_bytecode_into_the_tree(world):
    world.request("inbox-stale", "2027-01-10T12:00:00Z")
    assert world.gate("unit-a").returncode == 0
    assert glob.glob(str(world.work / "**" / "__pycache__"), recursive=True) == []


def test_a_planted_request_is_in_the_pushed_commit_and_its_file_is_deleted_after_the_push(
    world,
):
    world.request("inbox-stale", "2027-01-10T12:00:00Z")
    r = world.gate("unit-a")
    assert r.returncode == 0, r.stderr
    dev = world.origin_dev()
    assert r.stdout.strip() == dev
    doc = world.origin_file(CE)
    assert len(doc["items"]) == 1
    item = doc["items"][0]
    assert item["id"] == "IN-CE-1" and item["ts"] == "2027-01-10T12:00:00Z"
    assert item["refs"] == ["watchdog:inbox-stale"] and item["source"] == "watchdog"
    assert list(validator().iter_errors(doc)) == []
    assert world.spool_bytes() == {}
    assert not world.lock_file.exists()
    # the drain is a commit of its own, on the merge commit, touching only the inbox file the request names
    assert world.git(world.origin, "log", "-1", "--format=%s", "dev").startswith(
        "S0/records:"
    )
    parent = world.git(world.origin, "rev-parse", "dev~1")
    assert (
        len(world.git(world.origin, "rev-list", "--parents", "-n1", parent).split())
        == 3
    )  # the merge
    assert world.git(
        world.origin, "show", "--name-only", "--format=", "dev"
    ).split() == [CE]
    assert (
        world.git(world.origin, "log", "-1", "--format=%an", "dev")
        == "glassbox-watchdog"
    )


def test_the_checks_run_on_the_tree_that_is_pushed_the_drain_included(world):
    world.request("inbox-stale", "2027-01-10T12:00:00Z")
    checks = world.checks()
    src = (
        "import subprocess,sys;"
        "out=subprocess.run(['git','show','HEAD:"
        + CE
        + "'],capture_output=True,text=True).stdout;"
        "sys.exit(0 if 'watchdog:inbox-stale' in out else 1)"
    )
    spec = json.loads(checks.read_text())
    spec[0] = {"name": "sees-the-drain", "argv": [sys.executable, "-c", src]}
    checks.write_text(json.dumps(spec))
    r = subprocess.run(
        [
            sys.executable,
            str(MG),
            "--checks-file",
            str(checks),
            "--message",
            MSG,
            "unit-a",
        ],
        cwd=str(world.work),
        env=world.env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert r.returncode == 0, r.stderr


def test_two_drains_are_one_entry(world):
    world.request("inbox-stale", "2027-01-10T12:00:00Z")
    one = world.drain_cli()
    two = world.drain_cli()
    assert one["applied"] == two["applied"] and len(one["applied"]) == 1
    doc = yaml.safe_load((world.work / CE).read_text())
    assert len(doc["items"]) == 1
    assert two["changed"] == []  # the second drain changes nothing


def test_a_run_killed_between_the_push_and_the_deletion_and_replayed_changes_nothing(
    world,
):
    path = world.request("inbox-stale", "2027-01-10T12:00:00Z")
    saved = path.read_bytes()
    assert world.gate("unit-a").returncode == 0
    path.write_bytes(saved)  # the files of the applied request were not deleted
    before = world.origin_dev()
    r = world.gate("unit-b")
    assert r.returncode == 0, r.stderr
    doc = world.origin_file(CE)
    assert len(doc["items"]) == 1
    # the second run's tip is its merge commit: there was nothing to commit for the drain
    assert world.git(world.origin, "log", "-1", "--format=%s", "dev") == MSG
    assert world.origin_dev() != before
    assert world.spool_bytes() == {}  # and the replayed file is deleted now


def test_requests_are_applied_oldest_first_whatever_the_order_they_were_written(world):
    world.request("audit-missed", "2027-01-10T15:00:00Z")
    world.request("alarm-stale", "2027-01-10T09:00:00Z")
    world.request("inbox-stale", "2027-01-10T12:00:00Z")
    assert world.gate("unit-a").returncode == 0
    by_ref = {i["refs"][0]: i["id"] for i in world.origin_file(CE)["items"]}
    assert by_ref == {
        "watchdog:alarm-stale": "IN-CE-1",
        "watchdog:inbox-stale": "IN-CE-2",
        "watchdog:audit-missed": "IN-CE-3",
    }


def test_an_escalation_updates_the_open_item_in_place_and_never_adds_a_second(world):
    world.request("inbox-stale", "2027-01-10T12:00:00Z")
    assert world.gate("unit-a").returncode == 0
    first = world.origin_file(CE)["items"][0]
    world.request("inbox-stale", "2027-01-10T18:00:00Z", count=2)
    assert world.gate("unit-b").returncode == 0
    items = world.origin_file(CE)["items"]
    assert len(items) == 1
    assert items[0]["id"] == first["id"] and items[0]["ts"] == first["ts"]
    assert "count 2" in items[0]["text"]
    # a request with a count that is not greater changes nothing
    world.request("inbox-stale", "2027-01-10T20:00:00Z", count=2)
    assert world.drain_cli()["changed"] == []


def test_a_request_for_the_ace_inbox_writes_that_file_only(world):
    world.request(
        "audit-exception-x",
        "2027-01-10T12:00:00Z",
        file=ACE,
        ref="ops/logs/register.jsonl@x",
    )
    assert world.gate("unit-a").returncode == 0
    doc = world.origin_file(ACE)
    assert doc["items"][0]["id"] == "IN-ACE-1" and doc["items"][0]["pile"] == "queue"
    assert list(validator().iter_errors(doc)) == []
    assert world.git(
        world.origin, "show", "--name-only", "--format=", "dev"
    ).split() == [ACE]


def test_a_red_check_pushes_nothing_and_leaves_the_spool_byte_equal(world):
    world.request("inbox-stale", "2027-01-10T12:00:00Z")
    world.request("alarm-stale", "2027-01-10T13:00:00Z")
    before, origin = world.spool_bytes(), world.origin_dev()
    r = world.gate("unit-a", red="pytest")
    assert r.returncode == 5, r.stderr
    assert world.origin_dev() == origin
    assert world.spool_bytes() == before
    assert not world.lock_file.exists()


def test_a_refused_push_leaves_the_spool(world):
    world.request("inbox-stale", "2027-01-10T12:00:00Z")
    hook = world.origin / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)
    before = world.spool_bytes()
    assert world.gate("unit-a").returncode == 6
    assert world.spool_bytes() == before


def test_a_malformed_file_and_an_unknown_kind_do_not_change_the_merge_exit_status(
    world,
):
    world.spool.mkdir(parents=True)
    (world.spool / "junk.json").write_text("{not json")
    world.sp.write(world.spool, "mystery", "m", "2027-01-10T12:00:00Z", {})
    world.request("inbox-stale", "2027-01-10T13:00:00Z")
    r = world.gate("unit-a")
    assert r.returncode == 0, r.stderr
    assert "junk.json" in r.stderr and "mystery" in r.stderr  # reported
    assert (world.spool / "rejected" / "junk.json").exists()
    assert list((world.spool / "rejected").glob("junk.json.reason"))
    left = sorted(p.name for p in world.spool.glob("*.json"))
    assert len(left) == 1 and "mystery" in left[0]  # unknown kind: left in place
    assert len(world.origin_file(CE)["items"]) == 1


def test_a_request_the_inbox_cannot_take_is_rejected_and_the_merge_goes_on(world):
    world.request("inbox-stale", "2027-01-10T12:00:00Z", drop=("text",))
    r = world.gate("unit-a")
    assert r.returncode == 0, r.stderr
    assert list((world.spool / "rejected").glob("*.json"))
    assert world.origin_file(CE)["items"] == []


def test_the_drain_commit_is_the_watchdogs_so_it_is_not_gate_pm_activity(world):
    world.request(
        "audit-exception-x",
        "2027-01-10T12:00:00Z",
        file=ACE,
        ref="ops/logs/register.jsonl@x",
    )
    assert world.gate("unit-a").returncode == 0
    assert (
        world.git(world.origin, "log", "-1", "--format=%an", "--", ACE)
        == "glassbox-watchdog"
    )


def load_gate():
    spec = importlib.util.spec_from_file_location("merge_gate_drain_under_test", MG)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["merge_gate_drain_under_test"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_a_drain_past_its_bound_does_not_stop_the_merge_and_leaves_the_spool(
    world, monkeypatch
):
    world.request("inbox-stale", "2027-01-10T12:00:00Z")
    (world.work / "org/tools/scheduled/watchdog.py").write_text(
        "import time\ntime.sleep(60)\n"
    )
    world.git(world.work, "add", "-A")
    world.git(world.work, "commit", "-q", "-m", "a slow watchdog")
    world.git(world.work, "push", "-q", "origin", "dev")
    mg = load_gate()
    assert mg.DRAIN_TIMEOUT == 60  # the bound
    monkeypatch.setattr(mg, "DRAIN_TIMEOUT", 1)
    for k, v in world.env.items():
        monkeypatch.setenv(k, v)
    monkeypatch.chdir(world.work)
    before = world.spool_bytes()
    code = mg.main(["--checks-file", str(world.checks()), "--message", MSG, "unit-a"])
    assert code == 0
    assert world.spool_bytes() == before
    assert world.git(world.origin, "log", "-1", "--format=%s", "dev") == MSG
    assert world.git(world.work, "status", "--porcelain") == ""


def test_a_tree_without_the_watchdog_merges_as_before(world):
    world.git(world.work, "rm", "-q", "-r", "org")
    world.git(world.work, "commit", "-q", "-m", "no tools in this tree")
    world.git(world.work, "push", "-q", "origin", "dev")
    world.request("inbox-stale", "2027-01-10T12:00:00Z")
    assert world.gate("unit-a").returncode == 0
    assert len(world.spool_bytes()) == 1


def test_no_gate_run_no_drain_the_spool_is_only_read_by_the_gate_and_the_watchdog():
    # S0/WP22-U3: the lock helper now finds its per-user directory by the spool's own setting (it names the spool and never
    # reads or applies a request), so the test says what it meant: neither tool drains
    for rel in ("recordslib/append.py", "records_lock.py"):
        text = (TOOLS / rel).read_text().lower()
        assert "drain" not in text, rel
        for used in (
            "spool.read_all",
            "spool.drain",
            "spool.delete",
            "spool.reject",
            "spool.write",
            "import spool",
        ):
            assert used not in text, (rel, used)
    # the lock helper finds its per-user directory through the spool module's one function
    assert "resolve_dir" in (TOOLS / "records_lock.py").read_text()


# ---- the whole flow ------------------------------------------------------------------------------------------------------
def test_an_entry_raised_while_the_lock_is_busy_reaches_dev_in_the_next_merge_once(
    world,
):
    (world.work / "ops").mkdir(exist_ok=True)
    shutil.copy(ROOT / "ops" / "limits.yaml", world.work / "ops" / "limits.yaml")
    (world.work / ACE).write_text(
        "owner: ACE\nitems:\n- id: IN-ACE-1\n  ts: '2027-01-01T00:00:00Z'\n  source: S0\n  kind: other\n  text: old\n"
        "  refs: []\n  pile: queue\n  state: open\n"
    )
    for n in ("worklog", "alarms", "register", "channel"):
        (world.work / "ops" / "logs").mkdir(exist_ok=True)
        (world.work / "ops" / "logs" / (n + ".jsonl")).write_text("")
    world.git(world.work, "add", "-A")
    world.git(world.work, "commit", "-q", "-m", "S0/records: ace inbox")
    world.git(world.work, "push", "-q", "origin", "dev")
    stub = world.base / "notify.sh"
    stub.write_text(
        '#!/bin/sh\necho "$1" >> "' + str(world.base / "notified.log") + '"\n'
    )
    stub.chmod(0o755)
    # another taker holds the merge lock the whole time
    took = subprocess.run(
        [sys.executable, str(TOOLS / "records_lock.py"), "take", "--as", "a-gate"],
        cwd=str(world.work),
        env=world.env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert took.returncode == 0, took.stderr
    token = json.loads(took.stdout)["token"]
    run = subprocess.run(
        [
            sys.executable,
            str(WATCHDOG),
            "--root",
            str(world.work),
            "--now",
            "2027-01-10T12:00:00Z",
            "--notify-cmd",
            str(stub),
            "--state-file",
            str(world.home / ".glassbox" / "watchdog-last-run"),
            "--sync",
            "--commit",
            "--push",
        ],
        env=world.env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert run.returncode == 0, run.stderr
    assert (
        world.home / ".glassbox" / "watchdog-last-run"
    ).read_text().strip() == "2027-01-10T12:00:00Z"
    assert (world.base / "notified.log").exists()
    assert len(list(world.spool.glob("*.json"))) == 1
    assert world.origin_file(CE)["items"] == []  # nothing in the repository yet
    subprocess.run(
        [sys.executable, str(TOOLS / "records_lock.py"), "release", "--token", token],
        cwd=str(world.work),
        env=world.env,
        check=True,
        capture_output=True,
    )
    assert world.gate("unit-a").returncode == 0
    items = world.origin_file(CE)["items"]
    assert len(items) == 1 and items[0]["ts"] == "2027-01-10T12:00:00Z"
    assert items[0]["refs"] == ["watchdog:inbox-stale"]
    assert world.spool_bytes() == {}
    assert world.gate("unit-b").returncode == 0  # however often it runs: once
    assert len(world.origin_file(CE)["items"]) == 1


def test_a_drain_whose_output_is_not_text_does_not_stop_the_merge(world):
    world.request("inbox-stale", "2027-01-10T12:00:00Z")
    (world.work / "org/tools/scheduled/watchdog.py").write_text(
        "import sys\nsys.stdout.buffer.write(b'\\xff\\xfe')\n"
    )
    world.git(world.work, "add", "-A")
    world.git(world.work, "commit", "-q", "-m", "a watchdog that prints bytes")
    world.git(world.work, "push", "-q", "origin", "dev")
    before = world.spool_bytes()
    r = world.gate("unit-a")
    assert r.returncode == 0, r.stderr
    assert "Traceback" not in r.stderr
    assert world.spool_bytes() == before
    assert world.git(world.work, "status", "--porcelain") == ""
