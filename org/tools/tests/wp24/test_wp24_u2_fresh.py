"""S0/WP24-R1, the second half (unit U2): the fresh checkout, the CI-only table and the link check.

What a pass means: a gate that exits 0 has run its checks again in a new checkout of the very commit it pushes, so a
file that is ignored or untracked in the developer's worktree cannot have made a check pass; and the steps it does not
run, or cannot run here, are named on stderr, never skipped in silence.
"""

import subprocess
import sys
import time
from pathlib import Path

import pytest
from wp24helpers import MG, MSG, Gate, git, mg, plant_lock

FRESH = "--with-fresh-checkout"


@pytest.fixture
def gate(tmp_path):
    return Gate(tmp_path)


def env_of(tmp_path, path):
    from wp2bhelpers import clean_env

    env = clean_env()
    env["PATH"] = path
    env["HOME"] = str(tmp_path)
    return env


def ignored_local_config(gate):
    """`local.cfg` is ignored by `dev`'s own `.gitignore` and present in the worktree only."""
    (gate.work / ".gitignore").write_text("local.cfg\n", encoding="utf-8")
    git(gate.work, "add", "-A")
    git(gate.work, "commit", "-q", "-m", "ignore local.cfg")
    git(gate.work, "push", "-q", "origin", "dev")
    (gate.work / "local.cfg").write_text("present\n", encoding="utf-8")
    gate.branch("unit-a", {"a.txt": "a\n"})


NEEDS_LOCAL = (
    "import os, sys; open(sys.argv[1], 'a').write(os.getcwd() + '\\n'); "
    "sys.exit(0 if os.path.exists('local.cfg') else 1)"
)


# ---------------------------------------------------------------------------------------------------- fresh checkout


def test_an_ignored_file_that_a_check_needs_is_refused_before_the_lock_is_taken(gate):
    """The early pass runs in a scratch worktree of its own, which has no ignored file of the merging worktree's."""
    ignored_local_config(gate)
    plant_lock(
        gate.repo, holder="other-pm"
    )  # a take would exit 3: a 5 proves it was never tried
    planted = gate.lock_file.read_bytes()
    before = gate.origin_dev()
    r = gate.run(
        [gate.script("needs-local", NEEDS_LOCAL, gate.log)], "unit-a", extra=[FRESH]
    )
    assert r.code == 5, r.text
    assert "needs-local (early pass)" in r.err, r.err
    ran = gate.log.read_text(encoding="utf-8").split()
    assert len(ran) == 1 and Path(ran[0]).resolve() != gate.work.resolve()
    assert gate.lock_file.read_bytes() == planted, "the lock was never touched"
    assert gate.origin_dev() == before, "nothing is pushed"
    assert "hold=0.0 exit=5" in r.err


def test_a_check_that_passes_early_and_fails_in_the_fresh_checkout_is_refused_under_the_lock(
    gate,
):
    """Green in the early pass (a different directory), red in the fresh checkout under the lock: exit 5."""
    gate.branch("unit-a", {"a.txt": "a\n"})
    src = (
        "import os, sys; open(sys.argv[1], 'a').write(os.getcwd() + '\\n'); "
        "sys.exit(1 if 'glassbox-gate-fresh-' in os.getcwd() else 0)"
    )
    before = gate.origin_dev()
    r = gate.run([gate.script("fresh-only", src, gate.log)], "unit-a", extra=[FRESH])
    assert r.code == 5, r.text
    assert "fresh-only (fresh checkout)" in r.err and "was red" in r.err, r.err
    ran = gate.log.read_text(encoding="utf-8").split()
    assert len(ran) == 2, "once early (green), once in the fresh checkout (red)"
    assert "glassbox-gate-early-" in ran[0] and "glassbox-gate-fresh-" in ran[1]
    assert not any(Path(p).exists() for p in ran), "both scratch trees are removed"
    assert gate.origin_dev() == before
    assert "hold=0.0" not in r.err.splitlines()[-1], (
        "the lock was held for the fresh pass"
    )


def test_a_check_red_in_the_early_pass_only_is_refused_before_the_lock(gate):
    gate.branch("unit-a", {"a.txt": "a\n"})
    plant_lock(gate.repo, holder="other-pm")
    src = "import os, sys; sys.exit(1 if 'glassbox-gate-early-' in os.getcwd() else 0)"
    r = gate.run([gate.script("early-only", src)], "unit-a", extra=[FRESH])
    assert r.code == 5, r.text
    assert "early-only (early pass)" in r.err and "was red" in r.err, r.err
    assert "(fresh checkout)" not in r.err, "the fresh pass never started"


def test_dev_moving_after_the_early_pass_still_runs_every_check_in_the_fresh_pass(
    gate, tmp_path
):
    gate.branch("unit-a", {"a.txt": "a\n"})
    other = tmp_path / "other"
    git(tmp_path, "clone", "-q", "-b", "dev", str(gate.origin), str(other))
    git(other, "config", "user.name", "o")
    git(other, "config", "user.email", "o@example.invalid")
    src = (
        "import os, subprocess, sys\n"
        "open(sys.argv[1], 'a').write(sys.argv[2] + ' ' + ('early' if 'early-' in os.getcwd() else 'fresh') + '\\n')\n"
        "if sys.argv[2] == 'one' and 'early-' in os.getcwd():\n"
        "    open(sys.argv[3] + '/moved.txt', 'w').write('x')\n"
        "    for c in (['add', '-A'], ['commit', '-qm', 'dev moves']):\n"
        "        subprocess.run(['git', *c], cwd=sys.argv[3], check=True)\n"
        "    subprocess.run(['git', 'push', '-q', 'origin', 'dev'], cwd=sys.argv[3], check=True)\n"
    )
    checks = [gate.script(n, src, gate.log, n, other) for n in ("one", "two")]
    r = gate.run(checks, "unit-a", extra=[FRESH])
    assert r.code == 0, r.text
    assert gate.log.read_text(encoding="utf-8").splitlines() == [
        "one early",
        "two early",
        "one fresh",
        "two fresh",
    ]
    pushed = r.out.strip()
    assert git(gate.origin, "show", f"{pushed}:moved.txt") == "x", (
        "built on the moved dev"
    )


def test_the_early_scratch_worktree_is_removed_after_a_green_a_red_and_a_killed_run(
    gate, tmp_path
):
    gate.branch("unit-a", {"a.txt": "a\n"})
    r = gate.run([gate.envdump()], "unit-a", extra=[FRESH])
    assert r.code == 0, r.text
    early, fresh = gate.dumped()
    assert "glassbox-gate-early-" in early["cwd"] and not Path(early["cwd"]).exists()
    assert "glassbox-gate-fresh-" in fresh["cwd"]
    assert git(gate.work, "worktree", "list", "--porcelain").count("worktree ") == 1
    red = gate.run([gate.stub("red", code=1)], "unit-a", extra=[FRESH])
    assert red.code == 5
    assert git(gate.work, "worktree", "list", "--porcelain").count("worktree ") == 1
    # killed while the early pass runs: the check announces itself, then waits for its own kill
    marker = tmp_path / "started.txt"
    src = (
        "import os, sys, time\n"
        "open(sys.argv[1], 'w').write(os.getcwd())\n"
        "for _ in range(600):\n"
        "    time.sleep(0.1)\n"
    )
    path = gate.write_checks([gate.script("hang", src, marker)])
    proc = subprocess.Popen(
        [
            sys.executable,
            str(MG),
            "--checks-file",
            str(path),
            "--message",
            MSG,
            "--with-fresh-checkout",
            "unit-a",
        ],
        cwd=str(gate.work),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        for _ in range(300):
            if marker.exists() and marker.read_text():
                break
            time.sleep(0.1)
        assert marker.exists(), "the early pass never started"
        scratch = Path(marker.read_text())
        assert "glassbox-gate-early-" in str(scratch)
        proc.terminate()
        _, err = proc.communicate(timeout=60)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
    assert proc.returncode == 143, err
    assert not scratch.exists()
    assert git(gate.work, "worktree", "list", "--porcelain").count("worktree ") == 1


# ------------------------------------------------------------------------------- a real run cannot skip the fresh pass


def test_no_flag_combination_on_a_real_run_turns_the_fresh_pass_off():
    """A real run is one with no --checks-file. Every flag of the gate, alone and together, and the test-only one absent
    and present: the fresh pass is required. A flag added to the gate fails this test until it is listed here."""
    import itertools

    p = mg.build_parser()
    options = {o for a in p._actions for o in a.option_strings} - {"-h", "--help"}
    assert options == {
        "--wait",
        "--remote",
        "--base",
        "-m",
        "--message",
        "--checks-file",
        "--fold-lock-waits",
        "--with-fresh-checkout",
    }
    flags = [
        ["--wait", "5"],
        ["--remote", "upstream"],
        ["--base", "other"],
        ["--fold-lock-waits"],
        ["--with-fresh-checkout"],
    ]
    for n in range(len(flags) + 1):
        for combo in itertools.combinations(flags, n):
            argv = ["-m", "S0/WP24-U2: x", *[x for f in combo for x in f], "unit-a"]
            args = p.parse_args(argv)
            assert args.checks_file is None
            assert mg.fresh_pass_required(args), argv
    test_mode = p.parse_args(
        ["-m", "S0/WP24-U2: x", "--checks-file", "c.json", "unit-a"]
    )
    assert not mg.fresh_pass_required(test_mode), "the test door: off unless asked"
    asked = p.parse_args(
        [
            "-m",
            "S0/WP24-U2: x",
            "--checks-file",
            "c.json",
            "--with-fresh-checkout",
            "unit-a",
        ]
    )
    assert mg.fresh_pass_required(asked)


def test_the_same_check_is_green_in_the_worktree_alone(gate):
    """The control: without the fresh checkout the ignored file hides the defect, as it did."""
    ignored_local_config(gate)
    r = gate.run([gate.script("needs-local", NEEDS_LOCAL, gate.log)], "unit-a")
    assert r.code == 0, r.text
    assert len(gate.log.read_text(encoding="utf-8").split()) == 1


def test_a_check_that_leaves_an_untracked_file_in_the_fresh_checkout_is_red(gate):
    gate.branch("unit-a", {"a.txt": "a\n"})
    src = (
        "import os; 'glassbox-gate-fresh-' in os.getcwd() "
        "and open('junk.txt', 'w').write('x')"
    )
    r = gate.run([gate.script("junk", src)], "unit-a", extra=[FRESH])
    assert r.code == 5, r.text
    assert "fresh checkout" in r.err and "dirty tree" in r.err, r.err
    assert "junk.txt" in r.err


def test_a_check_that_moves_head_in_the_fresh_checkout_is_red(gate):
    gate.branch("unit-a", {"a.txt": "a\n"})
    src = (
        "import os, subprocess, sys\n"
        "if 'glassbox-gate-fresh-' in os.getcwd():\n"
        "    subprocess.run(['git', '-c', 'user.name=x', '-c', 'user.email=x@example.invalid',"
        " 'commit', '--allow-empty', '-qm', 'x'], check=True)\n"
    )
    r = gate.run([gate.script("mover", src)], "unit-a", extra=[FRESH])
    assert r.code == 5, r.text
    assert "fresh checkout" in r.err and "moved HEAD" in r.err, r.err


def test_the_fresh_checkout_is_scrubbed_like_the_first_pass(gate):
    gate.branch("unit-a", {"a.txt": "a\n"})
    r = gate.run([gate.envdump()], "unit-a", extra=[FRESH])
    assert r.code == 0, r.text
    early, fresh = gate.dumped()
    assert "PYTHONDONTWRITEBYTECODE" not in fresh["env"]
    assert (
        not Path(fresh["env"]["HOME"]).exists()
        and not Path(early["env"]["HOME"]).exists()
    )


def test_a_green_run_with_the_fresh_checkout_pushes_the_merged_commit(gate):
    gate.branch("unit-a", {"a.txt": "a\n"})
    r = gate.run([gate.stub("one"), gate.stub("two")], "unit-a", extra=[FRESH])
    assert r.code == 0, r.text
    assert gate.logged() == ["one", "two", "one", "two"], "each check, twice"
    assert gate.origin_dev() == r.out.strip()


def test_the_test_only_option_keeps_a_test_mode_run_to_the_worktree(gate):
    """With `--checks-file` the fresh checkout is off unless asked for: the other gate tests count their checks' runs."""
    gate.branch("unit-a", {"a.txt": "a\n"})
    r = gate.run([gate.stub("one")], "unit-a")
    assert r.code == 0, r.text
    assert gate.logged() == ["one"]


# ---------------------------------------------------------------------------------------------------- CI-only steps


def test_the_ci_only_steps_are_named_on_stderr_each_run(gate):
    gate.branch("unit-a", {"a.txt": "a\n"})
    r = gate.run([gate.stub("one")], "unit-a")
    assert r.code == 0, r.text
    assert mg.CI_ONLY, "the table is not empty: the amd64 runner at least"
    for key, why in mg.CI_ONLY.items():
        assert key in r.err, f"{key!r} is not named on stderr:\n{r.err}"
        assert why in r.err, f"its reason is not given:\n{r.err}"


def test_the_ci_only_table_names_the_amd64_runner_the_architecture_echo_and_the_listing():
    keys = set(mg.CI_ONLY)
    assert "matrix:amd64" in keys
    assert "uname -m" in keys
    assert any(k.startswith("git ls-files") for k in keys)
    assert all(isinstance(v, str) and len(v) > 20 for v in mg.CI_ONLY.values())


# -------------------------------------------------------------------------------------------------------- link check


def link_gate(gate, tmp_path, lychee_says=None):
    gate.branch("unit-a", {"a.txt": "a\n"})
    path = "/usr/bin:/bin"
    if lychee_says is not None:
        fake = tmp_path / "lycheebin"
        fake.mkdir()
        exe = fake / "lychee"
        exe.write_text(f'#!/bin/sh\necho "lychee {lychee_says}"\n', encoding="utf-8")
        exe.chmod(0o755)
        path = f"{fake}:{path}"
    return gate.run(
        [gate.stub("one"), gate.stub("link-check"), gate.stub("two")],
        "unit-a",
        env=env_of(tmp_path, path),
    )


def test_a_gate_without_lychee_says_so_and_does_not_run_the_link_check(gate, tmp_path):
    r = link_gate(gate, tmp_path)
    assert r.code == 0, r.text
    assert "link-check: not run (lychee absent)" in r.err, r.err
    assert gate.logged() == ["one", "two"]


def test_the_pinned_lychee_on_the_path_runs_the_link_check(gate, tmp_path):
    r = link_gate(gate, tmp_path, lychee_says=mg.LYCHEE_VERSION)
    assert r.code == 0, r.text
    assert "link-check: not run" not in r.err
    assert gate.logged() == ["one", "link-check", "two"]


def test_another_lychee_version_is_named_and_not_taken_for_the_pin(gate, tmp_path):
    r = link_gate(gate, tmp_path, lychee_says="0.1.0")
    assert r.code == 0, r.text
    assert "link-check: not run" in r.err and "0.1.0" in r.err, r.err
    assert gate.logged() == ["one", "two"]


def test_every_real_check_runs_in_both_passes_of_a_real_run(gate, monkeypatch):
    """The gate's REAL list, through a stubbed runner: each name runs once in the early pass and once in the fresh
    checkout under the lock (a check skipped in either pass turns this red)."""
    gate.branch("unit-a", {"a.txt": "a\n"})
    ran = []

    def fake_run_check(top, check, env=None):
        ran.append((check["name"], Path(top).name, env is not None))
        return 0, ""

    monkeypatch.setattr(mg, "run_check", fake_run_check)
    monkeypatch.setattr(mg, "link_check_skip", lambda env: None)
    args = mg.build_parser().parse_args(["-m", "S0/WP24-U2: x", "unit-a"])
    assert args.checks_file is None
    assert mg.early_pass(args, gate.work) == 0
    merged = git(gate.work, "rev-parse", "unit-a")
    assert mg.verify(gate.work, args, merged, mg.CHECKS) == 0
    names = [c["name"] for c in mg.CHECKS]
    assert [n for n, *_ in ran] == names + names
    assert all(scrubbed for *_, scrubbed in ran), (
        "every check got the built environment"
    )


def link_check_argv():
    last = mg.CHECKS[-1]
    assert last["name"] == "link-check"
    assert last["argv"][:2] == ["sh", "-c"]
    return last["argv"]


FAKE_LYCHEE = (
    '#!/bin/sh\nif [ "$1" = "--version" ]; then echo "lychee %s"; exit 0; fi\n'
    'echo "$@" > "$0.args"\nprev=""\nfor a in "$@"; do\n'
    '  [ "$prev" = "--files-from" ] && [ -f "$a" ] && cp "$a" "$0.listing"\n  prev="$a"\ndone\nexit 0\n'
)


def run_link_check(tmp_path, cwd):
    fake = tmp_path / "lycheebin"
    fake.mkdir(exist_ok=True)
    exe = fake / "lychee"
    exe.write_text(FAKE_LYCHEE % mg.LYCHEE_VERSION, encoding="utf-8")
    exe.chmod(0o755)
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    env = mg.scrubbed_env(home, {"PATH": f"{fake}:/usr/bin:/bin"})
    r = subprocess.run(
        link_check_argv(),
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    return r, exe


def test_the_link_check_lists_the_tracked_markdown_into_a_file_as_ci_does(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "dev")
    (repo / "a.md").write_text("# a\n", encoding="utf-8")
    (repo / "b.txt").write_text("b\n", encoding="utf-8")
    git(repo, "add", "-A")
    r, exe = run_link_check(tmp_path, repo)
    assert r.returncode == 0, r.stderr
    args = Path(str(exe) + ".args").read_text(encoding="utf-8").split()
    assert args[: len(mg.LYCHEE_FLAGS)] == list(mg.LYCHEE_FLAGS)
    assert Path(str(exe) + ".listing").read_text(encoding="utf-8").split() == ["a.md"]


def test_the_link_check_is_red_when_git_cannot_list_the_files(tmp_path):
    """A failing `git ls-files` must not become an empty list that a link checker accepts (review P3)."""
    not_a_repository = tmp_path / "plain"
    not_a_repository.mkdir()
    r, _ = run_link_check(tmp_path, not_a_repository)
    assert r.returncode != 0, "git failed and the link check still exited 0"
