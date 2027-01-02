"""The merge gate brings `main` into `dev` by itself (org/tools/merge_gate.py).

Governance changes reach `main` by the chief engineer's merge; the sessions read `dev`. So every gate run, under the lock
and after its fetch, merges `<remote>/main` into the base first when `main` has commits the base lacks, as a commit of its
own (`S0/records: main into dev (automatic)`), before the named branches. The merged commit is checked and pushed as one,
so a red check pushes neither. A `main` that does not merge cleanly is skipped, said on stderr, and left to a person; the
units still merge. No `main` on the remote, or a `main` already in the base, changes nothing.

The world is the merge gate's own test world: a bare origin, a clone, stub checks.
"""

import pytest
from test_wp2b_merge_gate import MG, MSG, World
from wp2bhelpers import git, need

SUBJECT = "S0/records: main into dev (automatic)"


@pytest.fixture
def world(tmp_path):
    need(MG)
    w = World(tmp_path)
    w.branch("unit-a", {"a.txt": "a\n"})
    return w


def push_main(world, files):
    """origin/main: the base plus one commit holding `files` (none: main equals the base)."""
    git(world.work, "checkout", "-q", "-b", "main", "dev")
    if files:
        for f, text in files.items():
            (world.work / f).write_text(text, encoding="utf-8")
        git(world.work, "add", "-A")
        git(world.work, "commit", "-q", "-m", "governance on main")
    git(world.work, "push", "-q", "origin", "main")
    git(world.work, "checkout", "-q", "dev")
    return git(world.origin, "rev-parse", "main")


def subjects(world, n=5):
    return git(world.origin, "log", f"-{n}", "--format=%s", "dev").splitlines()


def test_main_ahead_of_dev_is_merged_first_as_a_commit_of_its_own(world):
    main = push_main(world, {"m.txt": "m\n"})
    r = world.run(world.checks(), "unit-a")
    assert r.code == 0, r.text
    assert git(world.origin, "show", "dev:m.txt") == "m"
    assert git(world.origin, "show", "dev:a.txt") == "a"
    git(
        world.origin, "merge-base", "--is-ancestor", main, "dev"
    )  # raises unless main is in dev
    head, below = subjects(world, 2)
    assert head == MSG
    assert below.startswith(SUBJECT), subjects(world)
    assert main[:12] in below
    assert "main into dev" in r.err


def test_main_already_in_dev_adds_nothing(world):
    push_main(world, {})
    before = world.origin_dev()
    r = world.run(world.checks(), "unit-a")
    assert r.code == 0, r.text
    assert git(world.origin, "rev-parse", "dev~1") == before
    assert not any(s.startswith(SUBJECT) for s in subjects(world))


def test_no_main_on_the_remote_changes_nothing(world):
    before = world.origin_dev()
    r = world.run(world.checks(), "unit-a")
    assert r.code == 0, r.text
    assert git(world.origin, "rev-parse", "dev~1") == before
    assert not any(s.startswith(SUBJECT) for s in subjects(world))
    for said in (
        "main into dev",
        "does not merge into dev",
    ):  # no main: neither of the gate's lines about main
        assert said not in r.err, r.err


def test_a_red_check_pushes_neither_main_nor_the_unit(world):
    push_main(world, {"m.txt": "m\n"})
    before = world.origin_dev()
    r = world.run(world.checks(pytest=world.stub("pytest", 1, "red")), "unit-a")
    assert r.code == 5, r.text
    assert world.origin_dev() == before


def test_a_main_that_conflicts_is_skipped_said_and_the_unit_still_merges(world):
    push_main(world, {"README": "main's version\n"})
    git(world.work, "checkout", "-q", "dev")
    (world.work / "README").write_text("dev's version\n", encoding="utf-8")
    git(world.work, "commit", "-q", "-am", "dev edits README")
    git(world.work, "push", "-q", "origin", "dev")
    r = world.run(world.checks(), "unit-a")
    assert r.code == 0, r.text
    assert git(world.origin, "show", "dev:README") == "dev's version"
    assert git(world.origin, "show", "dev:a.txt") == "a"
    assert "main does not merge into dev cleanly" in r.err
    assert not any(s.startswith(SUBJECT) for s in subjects(world))
