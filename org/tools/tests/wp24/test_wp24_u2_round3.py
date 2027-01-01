"""S0/WP24-U2, round 3: the scratch trees are separate clones, the stale-temp sweep, and the link check's fixed phrases.

What a pass means: (1) nothing a check runs in the early pass or the fresh-checkout pass can resolve the real repository's
lock, queue or spool, because neither tree shares its git directory; (2) a gate removes only the temp directories that
carry the gate's own marker and whose owner is dead, and never anything else; (3) the link check's stderr never carries
the caller's lychee path or an operating-system error text.
"""

import json
import os
import socket
from pathlib import Path

import pytest
from wp24helpers import TOOLS, Gate, clean_env, dead_pid, git, mg, plant_lock

FRESH = "--with-fresh-checkout"


@pytest.fixture
def gate(tmp_path):
    return Gate(tmp_path)


# --------------------------------------------------------------------------------------- separate clones, not worktrees

RESOLVE = (
    "import json, os, sys\n"
    "from pathlib import Path\n"
    "sys.path.insert(0, sys.argv[2])\n"
    "import records_lock\n"
    "top, common = records_lock.locate(Path.cwd())\n"
    "real_git = os.path.realpath(sys.argv[3])\n"
    "seen = {'cwd': os.getcwd(), 'common': str(Path(common).resolve()),\n"
    "        'registered': os.path.exists(os.path.join(real_git, 'worktrees'))}\n"
    "open(sys.argv[1], 'a').write(json.dumps(seen) + '\\n')\n"
)


def test_the_lock_path_from_inside_either_scratch_tree_is_outside_the_real_repository(
    gate,
):
    gate.branch("unit-a", {"a.txt": "a\n"})
    real_git = gate.work / ".git"
    r = gate.run(
        [gate.script("resolve", RESOLVE, gate.log, TOOLS, real_git)],
        "unit-a",
        extra=[FRESH],
    )
    assert r.code == 0, r.text
    early, fresh = [
        json.loads(line) for line in gate.log.read_text(encoding="utf-8").splitlines()
    ]
    assert "glassbox-gate-early-" in early["cwd"]
    assert "glassbox-gate-fresh-" in fresh["cwd"]
    for seen in (early, fresh):
        common = Path(seen["common"])
        assert real_git.resolve() not in [common, *common.parents], seen
        assert not seen["registered"], "the real repository registers no worktree"


def test_the_fresh_clone_holds_exactly_the_merged_commit_that_is_pushed(gate):
    gate.branch("unit-a", {"a.txt": "a\n"})
    src = (
        "import subprocess, sys\n"
        "h = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()\n"
        "open(sys.argv[1], 'a').write(h + '\\n')\n"
    )
    r = gate.run([gate.script("head", src, gate.log)], "unit-a", extra=[FRESH])
    assert r.code == 0, r.text
    early, fresh = gate.log.read_text(encoding="utf-8").split()
    assert fresh == r.out.strip() == gate.origin_dev(), "the pushed commit was checked"
    assert early != fresh, "the early merge is a commit of its own"


# ------------------------------------------------------------------------------------------------ the marker and the sweep


def plant(tmp, name, marker=None, pid=None, host=None, signature=None):
    d = tmp / name
    d.mkdir()
    (d / "payload.txt").write_text("x", encoding="utf-8")
    if marker is not False:
        (d / mg.GATE_MARKER).write_text(
            json.dumps(
                {
                    "signature": signature or mg.GATE_SIGNATURE,
                    "pid": dead_pid() if pid is None else pid,
                    "host": host or socket.gethostname(),
                }
            ),
            encoding="utf-8",
        )
    return d


def run_with_tmp(gate, tmp):
    env = clean_env()
    env["TMPDIR"] = str(tmp)
    return gate.run([gate.stub("one")], "unit-a", env=env)


def test_a_gate_removes_a_stale_directory_with_its_own_marker_and_a_dead_owner(
    gate, tmp_path
):
    gate.branch("unit-a", {"a.txt": "a\n"})
    tmp = tmp_path / "tmpdir"
    tmp.mkdir()
    stale = [
        plant(tmp, "glassbox-gate-early-dead1"),
        plant(tmp, "glassbox-gate-fresh-dead2"),
        plant(tmp, "glassbox-gate-home-dead3"),
    ]
    r = run_with_tmp(gate, tmp)
    assert r.code == 0, r.text
    for d in stale:
        assert not d.exists(), d.name
    assert "swept" in r.err


def test_the_sweep_leaves_everything_that_is_not_a_dead_gate_owned_directory(
    gate, tmp_path
):
    gate.branch("unit-a", {"a.txt": "a\n"})
    tmp = tmp_path / "tmpdir"
    tmp.mkdir()
    kept = [
        plant(tmp, "glassbox-gate-fresh-nomarker", marker=False),
        plant(tmp, "glassbox-gate-fresh-live", pid=os.getpid()),
        plant(tmp, "glassbox-gate-fresh-otherhost", host="another-machine.invalid"),
        plant(tmp, "glassbox-gate-fresh-badsig", signature="someone-else"),
        plant(tmp, "not-a-gate-dir-at-all"),
        plant(tmp, "glassbox-gate-late-dead"),  # a prefix the gate does not make
    ]
    (tmp / "glassbox-gate-home-garbage").mkdir()
    (tmp / "glassbox-gate-home-garbage" / mg.GATE_MARKER).write_text("{not json")
    kept.append(tmp / "glassbox-gate-home-garbage")
    r = run_with_tmp(gate, tmp)
    assert r.code == 0, r.text
    for d in kept:
        assert (d / "payload.txt").exists() or d.name.endswith("garbage"), d.name
        assert d.exists(), d.name


def test_every_directory_the_gate_makes_carries_the_marker_of_the_running_gate(
    gate, tmp_path
):
    gate.branch("unit-a", {"a.txt": "a\n"})
    src = (
        "import json, os, sys\n"
        "seen = {}\n"
        "for label, path in (('tree', os.getcwd()), ('home', os.environ['HOME'])):\n"
        "    marker = os.path.join(os.path.dirname(path), sys.argv[2])\n"
        "    seen[label] = json.load(open(marker))\n"
        "seen['ppid'] = os.getppid()\n"
        "open(sys.argv[1], 'a').write(json.dumps(seen) + '\\n')\n"
    )
    r = gate.run(
        [gate.script("marker", src, gate.log, mg.GATE_MARKER)],
        "unit-a",
        extra=[FRESH],
    )
    assert r.code == 0, r.text
    for line in gate.log.read_text(encoding="utf-8").splitlines():
        seen = json.loads(line)
        for label in ("tree", "home"):
            assert seen[label]["signature"] == mg.GATE_SIGNATURE
            assert seen[label]["pid"] == seen["ppid"], "the gate's own pid"
            assert seen[label]["host"] == socket.gethostname()


# ------------------------------------------------------------------------------------- the link check's fixed phrases


def lychee_at(tmp_path, body):
    odd = tmp_path / "odd-wp24u2-secretpath"
    odd.mkdir()
    exe = odd / "lychee"
    exe.write_text(body, encoding="utf-8")
    exe.chmod(0o755)
    return odd


@pytest.mark.parametrize(
    "body, phrase",
    [
        ("#!/nonexistent-wp24u2/interpreter\n", "lychee could not be run"),
        ('#!/bin/sh\necho "oops $0" >&2\nexit 3\n', "lychee could not be run"),
        (
            '#!/bin/sh\necho "lychee ../../$0-9.9.9"\nexit 0\n',
            "lychee of unknown version",
        ),
    ],
)
def test_the_link_check_skip_names_no_caller_path_and_no_system_error_text(
    gate, tmp_path, body, phrase
):
    odd = lychee_at(tmp_path, body)
    gate.branch("unit-a", {"a.txt": "a\n"})
    env = clean_env()
    env["PATH"] = f"{odd}:/usr/bin:/bin"
    r = gate.run([gate.stub("one"), gate.stub("link-check")], "unit-a", env=env)
    assert r.code == 0, r.text
    assert "link-check: not run" in r.err and phrase in r.err, r.err
    assert "secretpath" not in r.err, "the caller's path is not echoed"
    for text in ("No such file", "Errno", "Permission denied", "Exec format"):
        assert text not in r.err, text
    assert gate.logged() == ["one"]


# ------------------------------------------------------------------------- the early pass checks the unit's own content


def test_the_early_pass_checks_the_merge_not_bare_dev(gate):
    """Red in the early pass only if the unit's file is missing (review M8): an early pass that merged nothing would check
    bare origin/dev, where `needed.txt` is absent, and refuse a unit that is fine."""
    gate.branch("unit-a", {"needed.txt": "from the unit\n"})
    src = (
        "import os, sys; open(sys.argv[1], 'a').write(os.getcwd() + '\\n'); "
        "sys.exit(0 if os.path.exists('needed.txt') else 1)"
    )
    r = gate.run(
        [gate.script("needs-unit-file", src, gate.log)], "unit-a", extra=[FRESH]
    )
    assert r.code == 0, r.text
    early, fresh = gate.log.read_text(encoding="utf-8").split()
    assert "glassbox-gate-early-" in early and "glassbox-gate-fresh-" in fresh


# --------------------------------------------------------------------------------------------------- the summary line


def summary_fields(r):
    import re

    m = re.match(
        r"^merge-gate: tier=(\w+) wait=([\d.]+) hold=([\d.]+) exit=(\d+)$",
        r.err.rstrip("\n").splitlines()[-1],
    )
    assert m, r.err
    return m.group(1), float(m.group(2)), float(m.group(3)), int(m.group(4))


def test_wait_counts_only_the_time_to_hold_the_lock_not_the_early_pass(gate):
    """A green early check that takes 1.5 s, a foreign lock and `--wait 2`: wait is about 2 s, not about 3.5 (review M13)."""
    gate.branch("unit-a", {"a.txt": "a\n"})
    plant_lock(gate.repo, holder="other-pm")
    slow = "import time; time.sleep(1.5)"
    r = gate.run(
        [gate.script("slow-early", slow)], "unit-a", extra=[FRESH, "--wait", "2"]
    )
    assert r.code == 3, r.text
    _, wait, hold, _ = summary_fields(r)
    assert 1.9 <= wait < 3.0, r.err
    assert hold == 0.0


def test_a_red_early_pass_reports_no_wait_and_no_hold(gate):
    gate.branch("unit-a", {"a.txt": "a\n"})
    r = gate.run([gate.stub("red", code=1)], "unit-a", extra=[FRESH])
    assert r.code == 5, r.text
    assert summary_fields(r) == ("full", 0.0, 0.0, 5)


def test_the_summary_line_keeps_the_form_its_readers_parse(gate):
    """No `early=` field: the WP20 and WP22 tests parse the line with an exact form."""
    gate.branch("unit-a", {"a.txt": "a\n"})
    r = gate.run([gate.stub("one")], "unit-a", extra=[FRESH])
    assert r.code == 0
    assert "early=" not in r.err.splitlines()[-1]


# ---------------------------------------------------------------------------------------------------- the early pass's refs


def refs_of(repo):
    return git(repo, "for-each-ref", "--format=%(refname) %(objectname)")


def test_the_early_pass_writes_no_ref_in_the_real_repository(gate, tmp_path):
    """The early pass works from the local view and never fetches (review M17): with origin moved on, a fetch would
    advance `refs/remotes/origin/dev`; here every ref, and HEAD, is as before."""
    gate.branch("unit-a", {"a.txt": "a\n"})
    other = tmp_path / "other"
    git(tmp_path, "clone", "-q", "-b", "dev", str(gate.origin), str(other))
    git(other, "config", "user.name", "o")
    git(other, "config", "user.email", "o@example.invalid")
    (other / "moved.txt").write_text("m\n", encoding="utf-8")
    git(other, "add", "-A")
    git(other, "commit", "-qm", "dev moves")
    git(other, "push", "-q", "origin", "dev")
    before = refs_of(gate.work), git(gate.work, "rev-parse", "HEAD")
    r = gate.run([gate.stub("red", code=1)], "unit-a", extra=[FRESH])
    assert r.code == 5, r.text
    assert (refs_of(gate.work), git(gate.work, "rev-parse", "HEAD")) == before


def test_a_red_early_pass_names_the_origin_sha_it_used_and_the_fetch_advice(gate):
    gate.branch("unit-a", {"a.txt": "a\n"})
    sha = git(gate.work, "rev-parse", "refs/remotes/origin/dev")
    r = gate.run([gate.stub("red", code=1)], "unit-a", extra=[FRESH])
    assert r.code == 5, r.text
    assert f"early pass on origin/dev {sha}" in r.err, r.err
    assert "git fetch first" in r.err


def test_the_ci_only_text_and_the_docstring_describe_the_file_listing_not_a_pipe():
    assert "pipes" not in " ".join(mg.CI_ONLY.values())
    assert "pipes" not in mg.__doc__
