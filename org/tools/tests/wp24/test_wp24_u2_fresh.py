"""S0/WP24-R1, the second half (unit U2): the fresh checkout, the CI-only table and the link check.

What a pass means: a gate that exits 0 has run its checks again in a new checkout of the very commit it pushes, so a
file that is ignored or untracked in the developer's worktree cannot have made a check pass; and the steps it does not
run, or cannot run here, are named on stderr, never skipped in silence.
"""

import sys
from pathlib import Path

import pytest
from wp24helpers import Gate, git, mg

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


def test_an_ignored_file_that_a_check_needs_makes_the_fresh_checkout_red(gate):
    ignored_local_config(gate)
    before = gate.origin_dev()
    r = gate.run(
        [gate.script("needs-local", NEEDS_LOCAL, gate.log)], "unit-a", extra=[FRESH]
    )
    assert r.code == 5, r.text
    assert "fresh checkout" in r.err and "needs-local" in r.err, r.err
    ran = gate.log.read_text(encoding="utf-8").split()
    assert len(ran) == 2, (
        "once in the worktree (green), once in the fresh checkout (red)"
    )
    assert Path(ran[0]).resolve() == gate.work.resolve()
    assert Path(ran[1]).resolve() != gate.work.resolve()
    assert gate.origin_dev() == before, "nothing is pushed"


def test_the_same_check_is_green_in_the_worktree_alone(gate):
    """The control: without the fresh checkout the ignored file hides the defect, as it did."""
    ignored_local_config(gate)
    r = gate.run([gate.script("needs-local", NEEDS_LOCAL, gate.log)], "unit-a")
    assert r.code == 0, r.text
    assert len(gate.log.read_text(encoding="utf-8").split()) == 1


def test_a_check_that_leaves_an_untracked_file_in_the_fresh_checkout_is_red(gate):
    gate.branch("unit-a", {"a.txt": "a\n"})
    src = (
        "import os, sys; "
        "os.path.realpath(os.getcwd()) != os.path.realpath(sys.argv[1]) "
        "and open('junk.txt', 'w').write('x')"
    )
    r = gate.run([gate.script("junk", src, gate.work)], "unit-a", extra=[FRESH])
    assert r.code == 5, r.text
    assert "fresh checkout" in r.err and "dirty tree" in r.err, r.err
    assert "junk.txt" in r.err


def test_a_check_that_moves_head_in_the_fresh_checkout_is_red(gate):
    gate.branch("unit-a", {"a.txt": "a\n"})
    src = (
        "import os, subprocess, sys\n"
        "if os.path.realpath(os.getcwd()) != os.path.realpath(sys.argv[1]):\n"
        "    subprocess.run(['git', '-c', 'user.name=x', '-c', 'user.email=x@example.invalid',"
        " 'commit', '--allow-empty', '-qm', 'x'], check=True)\n"
    )
    r = gate.run([gate.script("mover", src, gate.work)], "unit-a", extra=[FRESH])
    assert r.code == 5, r.text
    assert "fresh checkout" in r.err and "moved HEAD" in r.err, r.err


def test_the_fresh_checkout_is_a_new_directory_removed_after_the_run_and_scrubbed(
    gate, tmp_path
):
    gate.branch("unit-a", {"a.txt": "a\n"})
    r = gate.run([gate.envdump()], "unit-a", extra=[FRESH])
    assert r.code == 0, r.text
    here, fresh = gate.dumped()
    assert Path(here["cwd"]).resolve() == gate.work.resolve()
    assert Path(fresh["cwd"]).resolve() != gate.work.resolve()
    assert not Path(fresh["cwd"]).exists(), "removed after the run"
    assert "PYTHONDONTWRITEBYTECODE" not in fresh["env"]
    listing = git(gate.work, "worktree", "list", "--porcelain")
    assert listing.count("worktree ") == 1, "no worktree of the fresh checkout is left"


def test_the_fresh_checkout_is_removed_after_a_red_run_too(gate):
    gate.branch("unit-a", {"a.txt": "a\n"})
    src = (
        "import os, sys; open(sys.argv[1], 'a').write(os.getcwd() + '\\n'); "
        "sys.exit(0 if os.path.realpath(os.getcwd()) == os.path.realpath(sys.argv[2]) else 1)"
    )
    r = gate.run(
        [gate.script("second-red", src, gate.log, gate.work)], "unit-a", extra=[FRESH]
    )
    assert r.code == 5, r.text
    fresh = gate.log.read_text(encoding="utf-8").split()[1]
    assert not Path(fresh).exists()
    assert git(gate.work, "worktree", "list", "--porcelain").count("worktree ") == 1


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


def test_the_link_check_is_the_last_of_the_real_checks_and_pipes_the_tracked_markdown():
    last = mg.CHECKS[-1]
    assert last["name"] == "link-check"
    assert last["argv"][:2] == ["sh", "-c"]
    script = last["argv"][2]
    assert script.startswith("git ls-files '*.md' | lychee ")
    assert script.endswith("--files-from -")
    assert sys.executable
