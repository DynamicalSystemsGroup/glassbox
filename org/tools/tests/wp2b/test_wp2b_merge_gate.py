"""S0/WP2b-U7 (R11): the merge gate script, `org/tools/merge_gate.py`.

Every test runs the script on a throwaway repository: a bare origin, a clone of it, unit branches in the clone. The
lock is the clone's own `glassbox-merge.lock` (in the clone's git common dir); the real repository and its lock are
never touched. The five real checks are never run here: each test hands the script a `--checks-file` of fast stubs
(the option exists for these tests; its name is the guard against setting it by accident).
"""

import importlib.util
import json
import os
import signal
import subprocess
import sys
import time

import pytest
from wp2bhelpers import (
    LOCK_NAME,
    ROOT,
    TOOLS,
    Repo,
    Result,
    alive,
    clean_env,
    git,
    need,
    plant_lock,
)

MG = TOOLS / "merge_gate.py"
MSG = "S0/WP2b-U7: merge the units"
NAMES = ["ruff-check", "ruff-format", "pytest", "scheduled-pytest", "records-check"]
REAL_NAMES = [  # CHECKS as S0/WP24-R1 has it: the steps of ci.yml the gate runs, in the gate's order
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


# ------------------------------------------------------------------------------------------------------------ world


class World:
    def __init__(self, base):
        self.base = base
        self.origin = base / "origin.git"
        self.work = base / "work"
        self.log = base / "checks.log"
        self.log.write_text("", encoding="utf-8")
        subprocess.run(
            ["git", "init", "-q", "--bare", "-b", "dev", str(self.origin)],
            check=True,
            env=clean_env(),
        )
        self.work.mkdir()
        git(self.work, "init", "-q", "-b", "dev")
        git(self.work, "config", "user.name", "t")
        git(self.work, "config", "user.email", "t@example.invalid")
        git(self.work, "config", "commit.gpgsign", "false")
        (self.work / "README").write_text("planted\n", encoding="utf-8")
        git(self.work, "add", "-A")
        git(self.work, "commit", "-q", "-m", "base")
        git(self.work, "remote", "add", "origin", str(self.origin))
        git(self.work, "push", "-q", "-u", "origin", "dev")

    @property
    def repo(self):
        # plant_lock wants a Repo; the clone is its own common dir holder
        return Repo(self.work, self.work, self.work, self.work / ".git")

    @property
    def lock_file(self):
        return self.work / ".git" / LOCK_NAME

    def branch(self, name, files):
        git(self.work, "checkout", "-q", "-b", name, "dev")
        for f, text in files.items():
            (self.work / f).write_text(text, encoding="utf-8")
        git(self.work, "add", "-A")
        git(self.work, "commit", "-q", "-m", f"work on {name}")
        git(self.work, "checkout", "-q", "dev")

    def origin_dev(self):
        return git(self.origin, "rev-parse", "dev")

    def head(self):
        return git(self.work, "rev-parse", "HEAD")

    def stub(self, name, code=0, say=""):
        """A check that logs its name, prints `say` and exits `code`."""
        src = (
            "import sys; open(sys.argv[1], 'a').write(sys.argv[2] + '\\n'); "
            "print(sys.argv[3]); sys.exit(int(sys.argv[4]))"
        )
        return {
            "name": name,
            "argv": [sys.executable, "-c", src, str(self.log), name, say, str(code)],
        }

    def checks(self, **overrides):
        """Five green stubs; `overrides` maps a check name to a replacement dict."""
        out = [overrides.get(n) or self.stub(n) for n in NAMES]
        p = self.base / "checks.json"
        p.write_text(json.dumps(out), encoding="utf-8")
        return p

    def logged(self):
        return self.log.read_text(encoding="utf-8").split()

    def run(self, checks, *branches, extra=(), timeout=60, message=MSG):
        msg = [] if message is None else ["--message", message]
        r = subprocess.run(
            [
                sys.executable,
                str(MG),
                "--checks-file",
                str(checks),
                *msg,
                *extra,
                *branches,
            ],
            cwd=str(self.work),
            env=clean_env(),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return Result(r.returncode, r.stdout, r.stderr)


@pytest.fixture
def world(tmp_path):
    need(MG)
    w = World(tmp_path)
    w.branch("unit-a", {"a.txt": "a\n"})
    w.branch("unit-b", {"b.txt": "b\n"})
    return w


# ------------------------------------------------------------------------------------------------------- the push


def test_all_green_pushes_and_releases(world):
    before = world.origin_dev()
    r = world.run(world.checks(), "unit-a", "unit-b")
    assert r.code == 0, r.text
    after = world.origin_dev()
    assert after != before
    assert after in r.out, "exit 0 prints the new head"
    assert world.head() == after
    assert git(world.origin, "show", "dev:a.txt") == "a"
    assert git(world.origin, "show", "dev:b.txt") == "b"
    # two --no-ff merges: the head and its first parent are merge commits
    assert len(git(world.origin, "rev-list", "--parents", "-n1", "dev").split()) == 3
    assert len(git(world.origin, "rev-list", "--parents", "-n1", "dev~1").split()) == 3
    assert world.logged() == NAMES, "the five run, in order"
    assert not world.lock_file.exists(), "the lock is released"


def test_a_check_that_says_failed_but_exits_zero_is_green(world):
    before = world.origin_dev()
    chk = world.checks(pytest=world.stub("pytest", 0, "3 failed, 1 error"))
    r = world.run(chk, "unit-a")
    assert r.code == 0, r.text
    assert world.origin_dev() != before
    assert not world.lock_file.exists()


@pytest.mark.parametrize("index", range(5))
@pytest.mark.parametrize("status", [1, 2, 5, 127])
def test_each_check_red_leaves_origin_and_releases(world, index, status):
    before = world.origin_dev()
    name = NAMES[index]
    chk = world.checks(**{name: world.stub(name, status, "the-last-line")})
    r = world.run(chk, "unit-a")
    assert r.code == 5, r.text
    assert name in r.text, "the failing check is named"
    assert "the-last-line" in r.text, "its last lines are shown"
    assert world.origin_dev() == before
    assert not world.lock_file.exists()
    assert world.logged() == NAMES[: index + 1], "nothing runs after a red check"


def test_unrunnable_check_is_red(world):
    before = world.origin_dev()
    bad = {"name": "ruff-check", "argv": ["/nonexistent/no-such-program"]}
    r = world.run(world.checks(**{"ruff-check": bad}), "unit-a")
    assert r.code == 5, r.text
    assert "ruff-check" in r.text
    assert world.origin_dev() == before
    assert not world.lock_file.exists()


# ---------------------------------------------------------------------------------------- conflict, held, lost


def test_conflict_aborts_the_merge_and_releases(world):
    world.branch("clash-1", {"c.txt": "one\n"})
    world.branch("clash-2", {"c.txt": "two\n"})
    before = world.origin_dev()
    r = world.run(world.checks(), "clash-1", "clash-2")
    assert r.code == 4, r.text
    assert "clash-2" in r.text
    assert world.origin_dev() == before
    assert not (world.work / ".git" / "MERGE_HEAD").exists(), "the merge is aborted"
    assert git(world.work, "status", "--porcelain") == ""
    assert not world.lock_file.exists()
    assert world.logged() == [], "no check runs after a conflict"


def test_held_lock_exits_3_and_touches_nothing(world):
    before = world.origin_dev()
    head = world.head()
    planted = plant_lock(world.repo, holder="other-pm")
    raw = world.lock_file.read_bytes()
    r = world.run(world.checks(), "unit-a", extra=["--wait", "0.5"])
    assert r.code == 3, r.text
    assert "other-pm" in r.text
    assert world.lock_file.read_bytes() == raw, "the other holder's lock is untouched"
    assert json.loads(raw)["token"] == planted["token"]
    assert world.origin_dev() == before
    assert world.head() == head, "no fetch-and-detach, no merge"
    assert world.logged() == []


def test_lock_reclaimed_mid_run_exits_3_and_pushes_nothing(world):
    before = world.origin_dev()
    thief = {
        "token": "thief-token",
        "holder": "other-pm",
        "worktree": str(world.work),
        "pid": os.getpid(),
        "host": "elsewhere.invalid",
        "acquired_at": "2026-12-31T00:00:00Z",
        "expires_at": "2099-12-31T00:00:00Z",
    }
    src = (
        "import sys, json; open(sys.argv[1], 'a').write('records-check\\n'); "
        "open(sys.argv[2], 'w').write(json.dumps(json.loads(sys.argv[3])))"
    )
    last = {
        "name": "records-check",
        "argv": [
            sys.executable,
            "-c",
            src,
            str(world.log),
            str(world.lock_file),
            json.dumps(thief),
        ],
    }
    r = world.run(world.checks(**{"records-check": last}), "unit-a")
    assert r.code == 3, r.text
    assert "lost" in r.text.lower()
    assert world.origin_dev() == before
    assert json.loads(world.lock_file.read_text())["token"] == "thief-token", (
        "a lock that is not ours is not released"
    )


def test_sigterm_mid_run_releases_the_lock(world):
    before = world.origin_dev()
    marker = world.base / "marker"
    src = (
        "import os, sys, time; open(sys.argv[1], 'w').write(str(os.getpid())); "
        "time.sleep(120)"
    )
    slow = {"name": "pytest", "argv": [sys.executable, "-c", src, str(marker)]}
    chk = world.checks(pytest=slow)
    p = subprocess.Popen(
        [sys.executable, str(MG), "--checks-file", str(chk), "-m", MSG, "unit-a"],
        cwd=str(world.work),
        env=clean_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        deadline = time.monotonic() + 60
        while not (marker.exists() and marker.read_text()):
            assert time.monotonic() < deadline, "the slow check never started"
            assert p.poll() is None, p.communicate()
            time.sleep(0.05)
        child = int(marker.read_text())
        assert world.lock_file.exists(), "the lock is held while the checks run"
        p.send_signal(signal.SIGTERM)
        p.communicate(timeout=30)
    finally:
        if p.poll() is None:
            p.kill()
            p.communicate()
    assert p.returncode != 0
    assert not world.lock_file.exists(), "SIGTERM releases the lock"
    assert world.origin_dev() == before
    deadline = time.monotonic() + 10
    while alive(child) and time.monotonic() < deadline:
        time.sleep(0.05)
    assert not alive(child), "the running check is stopped too"


# ----------------------------------------------------------------------------------------------- one check list


def load_module():
    need(MG)
    spec = importlib.util.spec_from_file_location("merge_gate_under_test", MG)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(TOOLS))
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.path.remove(str(TOOLS))
    return mod


def test_the_check_list_is_one_constant_with_the_five_commands():
    mod = load_module()
    checks = [(c["name"], c["argv"]) for c in mod.CHECKS]
    # S0/WP24-R1: CHECKS is the steps of ci.yml the gate runs, ruff over the repository; the five below are the ones this
    # test pinned, by name, and the others (uv-lock, pin-check, pin-tests, design-tests, link-check) are pinned in wp24
    assert [n for n, _ in checks] == REAL_NAMES
    assert set(NAMES) <= set(REAL_NAMES)
    by_name = dict(checks)
    assert by_name["ruff-check"] == ["uv", "run", "ruff", "check"]
    assert by_name["ruff-format"] == ["uv", "run", "ruff", "format", "--check"]
    assert by_name["pytest"] == [
        "env",
        "UV_PYTHON_PREFERENCE=only-managed",
        "uv",
        "run",
        "pytest",
        "org/tools/tests",
        "-q",
    ]
    assert by_name["scheduled-pytest"] == [
        "env",
        "-u",
        "UV_PYTHON_PREFERENCE",
        "uv",
        "run",
        "--no-project",
        "--managed-python",
        "--with",
        "pytest",
        "--with",
        "pyyaml",
        "--with",
        "jsonschema",
        "python",
        "-m",
        "pytest",
        "org/tools/scheduled/tests",
        "-q",
    ]
    assert by_name["records-check"] == ["uv", "run", "org/tools/records.py", "check"]


def test_the_command_names_live_only_in_the_constant():
    src = MG.read_text(encoding="utf-8")
    assert src.count('"ruff"') == 2, "ruff appears in the list, twice, and nowhere else"
    assert src.count("org/tools/scheduled/tests") == 1
    assert src.count("records.py") <= 2  # the list, and at most a docstring mention


def test_checks_file_replaces_the_list(world):
    only = world.base / "one.json"
    only.write_text(json.dumps([world.stub("only-one")]), encoding="utf-8")
    r = world.run(only, "unit-a")
    assert r.code == 0, r.text
    assert world.logged() == ["only-one"]


def test_default_run_does_not_use_a_checks_file():
    # the guard: without the option the module's own list is the one in force
    mod = load_module()
    assert mod.checks_for(None) is mod.CHECKS
    assert ROOT.exists()


# ------------------------------------------------------------------------------------ review round: U7 pushback


def held(world):
    """A planted foreign lock: a run that reaches `take` exits 3, one refused before it exits 2."""
    plant_lock(world.repo, holder="other-pm")
    return world.lock_file.read_bytes()


def test_missing_message_exits_2_before_the_lock(world):
    raw = held(world)
    r = world.run(world.checks(), "unit-a", message=None)
    assert r.code == 2, r.text
    assert "--message" in r.text
    assert world.lock_file.read_bytes() == raw
    assert world.logged() == []


@pytest.mark.parametrize(
    "bad",
    [
        "fix stuff",
        "S0/WP2b-U7:",
        "S0/WP2b-U7:x",
        "S0/WP2b-U7: ",
        "wp2b: thing",
        "",
        "S0/WP2c:",
        "S0/WP2c:x",
        "S0/WP2c-U: x",
        "S0/WP: x",
    ],
)
def test_malformed_message_is_refused_before_the_lock(world, bad):
    raw = held(world)
    before = world.origin_dev()
    r = world.run(world.checks(), "unit-a", message=bad)
    assert r.code == 2, r.text
    assert world.lock_file.read_bytes() == raw
    assert world.origin_dev() == before


@pytest.mark.parametrize(
    "msg",
    [
        "S0/WP2b-U7: x",
        "S12/WP3-U10: y z",
        "S0/records: z",
        "S0/WP2c: merge units",
        "S0/WP2b: scope",
    ],
)
def test_the_merge_commit_subject_is_the_message(world, msg):
    r = world.run(world.checks(), "unit-a", "unit-b", message=msg)
    assert r.code == 0, r.text
    assert git(world.origin, "log", "-1", "--format=%s", "dev") == msg
    assert git(world.origin, "log", "-1", "--format=%s", "dev~1") == msg, (
        "the same message is used for each merge"
    )


def test_dirty_untracked_file_exits_2_and_releases(world):
    before = world.origin_dev()
    (world.work / "stray.txt").write_text("never pushed\n", encoding="utf-8")
    r = world.run(world.checks(), "unit-a")
    assert r.code == 2, r.text
    assert "dirty" in r.text
    assert world.origin_dev() == before
    assert not world.lock_file.exists()
    assert world.logged() == []


def test_dirty_modified_tracked_file_exits_2_and_releases(world):
    before = world.origin_dev()
    (world.work / "README").write_text("edited\n", encoding="utf-8")
    r = world.run(world.checks(), "unit-a")
    assert r.code == 2, r.text
    assert "dirty" in r.text
    assert world.origin_dev() == before
    assert not world.lock_file.exists()
    assert world.logged() == []


def test_a_check_that_dirties_the_tree_is_refused(world):
    before = world.origin_dev()
    src = "open('made-by-check.txt', 'w').write('x')"
    bad = {"name": "pytest", "argv": [sys.executable, "-c", src]}
    r = world.run(world.checks(pytest=bad), "unit-a")
    assert r.code == 5, r.text
    assert "pytest" in r.text and "dirty" in r.text
    assert world.origin_dev() == before
    assert not world.lock_file.exists()


def test_a_check_that_moves_head_is_refused(world):
    before = world.origin_dev()
    src = "import subprocess; subprocess.run(['git','commit','-q','--allow-empty','-m','x'], check=True)"
    bad = {"name": "records-check", "argv": [sys.executable, "-c", src]}
    r = world.run(world.checks(**{"records-check": bad}), "unit-a")
    assert r.code == 5, r.text
    assert "HEAD" in r.text
    assert world.origin_dev() == before
    assert not world.lock_file.exists()


def test_base_main_is_refused_before_the_lock(world):
    raw = held(world)
    r = world.run(world.checks(), "unit-a", extra=["--base", "main"])
    assert r.code == 2, r.text
    assert "main" in r.text
    assert world.lock_file.read_bytes() == raw


@pytest.mark.parametrize("ref", ["v1", "origin/unit-a", "HEAD"])
def test_only_local_branch_names_are_accepted(world, ref):
    git(world.work, "tag", "v1", "unit-a")
    before = world.origin_dev()
    r = world.run(world.checks(), ref)
    assert r.code == 2, r.text
    assert world.origin_dev() == before
    assert not world.lock_file.exists()


def test_a_sha_is_not_a_branch(world):
    sha = git(world.work, "rev-parse", "unit-a")
    r = world.run(world.checks(), sha)
    assert r.code == 2, r.text
    assert not world.lock_file.exists()


def test_test_mode_is_loud(world):
    chk = world.checks()
    r = world.run(chk, "unit-a")
    assert r.code == 0, r.text
    assert f"TEST MODE: checks replaced by {chk}" in r.err


def _in_process(world, monkeypatch, wrapper):
    mod = load_module()
    monkeypatch.chdir(world.work)
    real = mod.lock_cli

    def lock_cli(top, *args):
        return wrapper(real, top, *args)

    monkeypatch.setattr(mod, "lock_cli", lock_cli)
    return mod


def test_unparseable_take_output_is_exit_2_and_our_own_lock_is_released(
    world, monkeypatch
):
    def wrapper(real, top, *args):
        r = real(top, *args)
        if args[0] == "take":
            return subprocess.CompletedProcess(r.args, 0, "not json", "")
        return r

    mod = _in_process(world, monkeypatch, wrapper)
    code = mod.main(
        ["--checks-file", str(world.checks()), "-m", MSG, "unit-a"],
    )
    assert code == 2
    assert not world.lock_file.exists(), "a lock this process just took is released"


def test_signal_between_take_and_token_releases_our_own_lock(world, monkeypatch):
    box = []

    def wrapper(real, top, *args):
        r = real(top, *args)
        if args[0] == "take":
            raise box[0].Stopped(143)
        return r

    mod = _in_process(world, monkeypatch, wrapper)
    box.append(mod)
    code = mod.main(["--checks-file", str(world.checks()), "-m", MSG, "unit-a"])
    assert code == 143
    assert not world.lock_file.exists()


def test_an_unparseable_take_never_releases_another_holders_lock(world, monkeypatch):
    planted = plant_lock(world.repo, holder="other-pm")

    def wrapper(real, top, *args):
        if args[0] == "take":
            return subprocess.CompletedProcess(args, 0, "not json", "")
        return real(top, *args)

    mod = _in_process(world, monkeypatch, wrapper)
    code = mod.main(["--checks-file", str(world.checks()), "-m", MSG, "unit-a"])
    assert code == 2
    assert json.loads(world.lock_file.read_text())["token"] == planted["token"]
