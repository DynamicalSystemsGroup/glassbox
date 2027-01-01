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
from wp24helpers import TOOLS, Gate, clean_env, dead_pid, mg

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
