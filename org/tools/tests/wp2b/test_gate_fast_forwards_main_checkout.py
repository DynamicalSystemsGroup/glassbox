"""The merge gate fast-forwards the repository's main checkout after its push (org/tools/merge_gate.py).

The sessions read settings and role files from the main checkout, which sits on `dev`; the gate runs in a PM's own
worktree of the same repository. So after a push the gate fast-forwards the main checkout to the pushed commit, when that
checkout is on the base branch and the update cannot touch work there: fast-forward only, never a merge, rebase or reset.
A main checkout on another branch, with commits the push lacks, or with uncommitted edits the update would overwrite, is
left as it is and said. Uncommitted edits to other files are kept. A run that pushes nothing touches nothing, and a gate
run from the main checkout itself has nothing to do.

The world is the merge gate's test world, with the gate run from a second worktree as a PM runs it.
"""

import os
import subprocess
import sys
import time

import pytest
from test_wp2b_merge_gate import MG, MSG, World, load_module
from wp2bhelpers import Result, clean_env, git, need


def hook(repo_git_dir, name, body):
    """A hook script in a repository's git directory (the main checkout's own `.git/hooks`, or a bare origin's)."""
    p = repo_git_dir / "hooks" / name
    p.parent.mkdir(exist_ok=True)
    p.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
    p.chmod(0o755)


def main_checkout_hook(world, name, body):
    """A hook that acts only in the main checkout. Hooks live in the shared git directory, so they run in every worktree;
    this one does nothing in the PM's worktree, where the gate makes its own merges."""
    hook(
        world.work / ".git",
        name,
        f'[ "$(pwd -P)" = "{world.work.resolve()}" ] || exit 0\n{body}',
    )


@pytest.fixture
def world(tmp_path):
    need(MG)
    w = World(tmp_path)
    w.branch("unit-a", {"a.txt": "a\n"})
    w.pm = tmp_path / "pm"
    git(w.work, "worktree", "add", "-q", "--detach", str(w.pm), "dev")
    return w


def run_from_pm(world, checks, *branches):
    r = subprocess.run(
        [
            sys.executable,
            str(MG),
            "--checks-file",
            str(checks),
            "--message",
            MSG,
            *branches,
        ],
        cwd=str(world.pm),
        env=clean_env(),
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    return Result(r.returncode, r.stdout, r.stderr)


def main_head(world):
    return git(world.work, "rev-parse", "HEAD")


def test_a_clean_main_checkout_on_dev_is_fast_forwarded(world):
    r = run_from_pm(world, world.checks(), "unit-a")
    assert r.code == 0, r.text
    assert main_head(world) == world.origin_dev()
    assert git(world.work, "symbolic-ref", "HEAD") == "refs/heads/dev", (
        "still on dev, not detached"
    )
    assert (world.work / "a.txt").read_text(encoding="utf-8") == "a\n"
    assert "main checkout: fast-forwarded" in r.err


def test_uncommitted_edits_to_other_files_are_kept(world):
    (world.work / "notes.txt").write_text("mine\n", encoding="utf-8")
    r = run_from_pm(world, world.checks(), "unit-a")
    assert r.code == 0, r.text
    assert main_head(world) == world.origin_dev()
    assert (world.work / "notes.txt").read_text(encoding="utf-8") == "mine\n"


def test_an_uncommitted_edit_the_update_touches_is_left_alone(world):
    world.branch("unit-r", {"README": "from the unit\n"})
    before = main_head(world)
    (world.work / "README").write_text("my edit\n", encoding="utf-8")
    r = run_from_pm(world, world.checks(), "unit-r")
    assert r.code == 0, r.text
    assert world.origin_dev() != before, "the push still happens"
    assert main_head(world) == before
    assert (world.work / "README").read_text(encoding="utf-8") == "my edit\n"
    assert "main checkout: not fast-forwarded" in r.err


def test_a_main_checkout_on_another_branch_is_left_alone(world):
    git(world.work, "checkout", "-q", "-b", "mine")
    before = main_head(world)
    r = run_from_pm(world, world.checks(), "unit-a")
    assert r.code == 0, r.text
    assert main_head(world) == before
    assert git(world.work, "symbolic-ref", "HEAD") == "refs/heads/mine"
    assert git(world.work, "rev-parse", "dev") != world.origin_dev(), (
        "the local dev branch is not moved either"
    )
    assert "main checkout: not fast-forwarded" in r.err


def test_a_main_checkout_with_commits_the_push_lacks_is_left_alone(world):
    (world.work / "local.txt").write_text("l\n", encoding="utf-8")
    git(world.work, "add", "local.txt")
    git(world.work, "commit", "-q", "-m", "local work")
    before = main_head(world)
    r = run_from_pm(world, world.checks(), "unit-a")
    assert r.code == 0, r.text
    assert main_head(world) == before
    assert len(git(world.work, "rev-list", "--parents", "-n1", "HEAD").split()) == 2, (
        "no merge commit was made"
    )
    assert "main checkout: not fast-forwarded" in r.err


def test_a_red_check_touches_the_main_checkout_not_at_all(world):
    before = main_head(world)
    r = run_from_pm(
        world, world.checks(pytest=world.stub("pytest", 1, "red")), "unit-a"
    )
    assert r.code == 5, r.text
    assert main_head(world) == before
    assert "main checkout" not in r.err


def test_a_gate_run_from_the_main_checkout_itself_says_nothing_about_it(world):
    r = world.run(
        world.checks(), "unit-a"
    )  # from the main checkout, as the older gate tests run
    assert r.code == 0, r.text
    assert "main checkout" not in r.err


# ------------------------------------------------ after the push, nothing in the main checkout can undo the gate's exit


@pytest.mark.parametrize(
    "body",
    [
        "printf '\\377\\376 not utf-8\\n' >&2; exit 1",  # bytes the gate's text reads cannot decode
        "exit 3",
    ],
)
def test_a_failing_post_merge_hook_in_the_main_checkout_leaves_the_pushed_gate_green(
    world, body
):
    main_checkout_hook(world, "post-merge", body)
    r = run_from_pm(world, world.checks(), "unit-a")
    assert r.code == 0, r.text
    assert world.origin_dev() in r.out, "the pushed sha is printed"
    # git ignores a post-merge hook's exit: the fast-forward happened, and is reported as one (S2)
    assert main_head(world) == world.origin_dev()
    assert "main checkout: fast-forwarded to" in r.err, r.err


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def test_a_hung_hook_that_ignores_term_is_stopped_with_its_children(
    world, capsys, tmp_path
):
    mod = load_module()
    mod.FF_TIMEOUT = 1
    git(world.pm, "checkout", "-q", "--detach", "unit-a")
    target = git(world.pm, "rev-parse", "HEAD")
    pids = tmp_path / "hook.pids"
    main_checkout_hook(
        world,
        "post-merge",
        f"trap '' TERM\nsleep 30 &\necho $$ $! > {pids}\nwait",
    )
    start = time.monotonic()
    mod.fast_forward_main_checkout(world.pm, "dev", target)
    assert time.monotonic() - start < 10, "the hook did not hold the gate"
    err = capsys.readouterr().err
    assert "stopped after 1 s" in err, err
    hook_pid, child_pid = (int(p) for p in pids.read_text().split())
    deadline = time.monotonic() + 5
    while (alive(hook_pid) or alive(child_pid)) and time.monotonic() < deadline:
        time.sleep(0.1)
    assert not alive(hook_pid), "the hook that ignores TERM was killed"
    assert not alive(child_pid), "its child in the same group was killed"


@pytest.mark.parametrize("error", [FileNotFoundError, UnicodeDecodeError, OSError])
def test_anything_the_step_raises_is_one_line_never_an_exception(world, capsys, error):
    mod = load_module()

    def boom(*_args):
        if error is UnicodeDecodeError:
            raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "planted")
        raise error("planted")

    mod._ff_merge = boom
    target = git(world.work, "rev-parse", "unit-a")
    mod.fast_forward_main_checkout(world.pm, "dev", target)  # raises nothing
    err = capsys.readouterr().err
    line = f"main checkout: not fast-forwarded ({error.__name__}); pull it yourself"
    assert line in err.splitlines()[-1], err
    assert "planted" not in err, "the exception's own text is never echoed (S1)"


def test_a_refused_push_touches_the_main_checkout_not_at_all(world):
    hook(world.origin, "pre-receive", "exit 1")
    before = main_head(world)
    r = run_from_pm(world, world.checks(), "unit-a")
    assert r.code == 6, r.text
    assert main_head(world) == before
    assert "main checkout" not in r.err


def test_a_main_checkout_with_a_separate_git_directory_is_left_alone_silently(
    tmp_path,
):
    need(MG)
    w = World(tmp_path)
    w.branch("unit-a", {"a.txt": "a\n"})
    sep = tmp_path / "separate.git"
    os.rename(w.work / ".git", sep)
    (w.work / ".git").write_text(f"gitdir: {sep}\n", encoding="utf-8")
    git(w.work, "config", "core.worktree", str(w.work))
    w.pm = tmp_path / "pm"
    git(w.work, "worktree", "add", "-q", "--detach", str(w.pm), "dev")
    before = git(w.work, "rev-parse", "HEAD")
    r = run_from_pm(w, w.checks(), "unit-a")
    assert r.code == 0, r.text
    assert git(w.work, "rev-parse", "HEAD") == before
    assert "main checkout" not in r.err
