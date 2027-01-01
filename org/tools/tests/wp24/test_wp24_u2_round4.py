"""S0/WP24-U2, round 4: the stale-temp sweep can never stop a gate, and never removes what it did not make.

What a pass means: (1) a marker that is not a dict, with a pid that is not a plain positive int, a FIFO, a symlink, or
larger than the cap leaves its directory alone and the gate goes on; (2) a sweep that fails for any reason (even outside one
directory) is a warning and the gate goes on; (3) `swept N` counts only directories that are gone, and says `left N` for the
others; (4) the sweep prunes no worktree registration of the real repository.
"""

import json
import os
import socket
import stat
import subprocess
import sys

import pytest
from wp24helpers import Gate, clean_env, dead_pid, mg


@pytest.fixture
def gate(tmp_path):
    return Gate(tmp_path)


def plant(tmp, name):
    d = tmp / name
    d.mkdir()
    (d / "payload.txt").write_text("x", encoding="utf-8")
    return d


def valid_doc(pid=None):
    return {
        "signature": mg.GATE_SIGNATURE,
        "pid": dead_pid() if pid is None else pid,
        "host": socket.gethostname(),
    }


def run_with_tmp(gate, tmp):
    env = clean_env()
    env["TMPDIR"] = str(tmp)
    return gate.run([gate.stub("one")], "unit-a", env=env)


def tmpdir(tmp_path):
    t = tmp_path / "tmpdir"
    t.mkdir()
    return t


BAD_MARKERS = {
    "list": "[]",
    "null": "null",
    "string": '"x"',
    "int": "5",
    "huge pid": json.dumps(valid_doc() | {"pid": 10**30}),
    "negative pid": json.dumps(valid_doc() | {"pid": -7}),
    "float pid": json.dumps(valid_doc() | {"pid": 2.5}),
    "bool pid": json.dumps(valid_doc() | {"pid": True}),
    "not json": "{{{",
}


@pytest.mark.parametrize("shape", sorted(BAD_MARKERS))
def test_a_malformed_marker_leaves_its_directory_and_the_gate_goes_on(
    gate, tmp_path, shape
):
    gate.branch("unit-a", {"a.txt": "a\n"})
    tmp = tmpdir(tmp_path)
    d = plant(tmp, "glassbox-gate-fresh-odd")
    (d / mg.GATE_MARKER).write_text(BAD_MARKERS[shape], encoding="utf-8")
    r = run_with_tmp(gate, tmp)
    assert r.code == 0, r.text
    assert d.exists(), shape
    assert "Traceback" not in r.err


@pytest.mark.parametrize("shape", sorted(set(BAD_MARKERS) - {"not json"}))
def test_the_marker_reader_itself_answers_false_for_a_malformed_marker(tmp_path, shape):
    """Each guard on its own, without the sweep's catch-all behind it: the reader answers False and raises nothing."""
    d = plant(tmp_path, "glassbox-gate-fresh-odd")
    (d / mg.GATE_MARKER).write_text(BAD_MARKERS[shape], encoding="utf-8")
    assert mg.dead_gate_marker(d) is False


def test_the_marker_reader_answers_false_for_a_fifo_a_symlink_and_a_big_file(
    tmp_path,
):
    fifo = plant(tmp_path, "glassbox-gate-fresh-fifo")
    os.mkfifo(fifo / mg.GATE_MARKER)
    assert (
        mg.dead_gate_marker(fifo) is False
    )  # without the type check this blocks or parses empty
    target = tmp_path / "t.json"
    target.write_text(json.dumps(valid_doc()), encoding="utf-8")
    link = plant(tmp_path, "glassbox-gate-fresh-link")
    os.symlink(target, link / mg.GATE_MARKER)
    assert mg.dead_gate_marker(link) is False
    big = plant(tmp_path, "glassbox-gate-fresh-big")
    (big / mg.GATE_MARKER).write_text(
        json.dumps(valid_doc()) + " " * 8192, encoding="utf-8"
    )
    assert mg.dead_gate_marker(big) is False
    ok = plant(tmp_path, "glassbox-gate-fresh-ok")
    (ok / mg.GATE_MARKER).write_text(json.dumps(valid_doc()), encoding="utf-8")
    assert mg.dead_gate_marker(ok) is True


def test_a_fifo_marker_does_not_hang_the_gate_and_leaves_its_directory(gate, tmp_path):
    gate.branch("unit-a", {"a.txt": "a\n"})
    tmp = tmpdir(tmp_path)
    d = plant(tmp, "glassbox-gate-fresh-fifo")
    os.mkfifo(d / mg.GATE_MARKER)
    env = clean_env()
    env["TMPDIR"] = str(tmp)
    try:
        r = gate.run([gate.stub("one")], "unit-a", env=env, timeout=60)
    except subprocess.TimeoutExpired:  # the gate hung on the FIFO
        pytest.fail("the gate hung on a FIFO marker")
    assert r.code == 0, r.text
    assert d.exists()


def test_a_huge_marker_is_left_and_not_read_whole(gate, tmp_path, monkeypatch):
    """The marker is a sparse 50 MB file whose head is a valid dead marker: read whole or in part it would qualify."""
    tmp = tmpdir(tmp_path)
    d = plant(tmp, "glassbox-gate-fresh-huge")
    body = json.dumps(valid_doc()).encode()
    with open(
        d / mg.GATE_MARKER, "wb"
    ) as f:  # valid JSON, then blanks: read whole it still parses as a dead marker
        f.write(body)
        f.write(b" " * (50 * 1024 * 1024))
    monkeypatch.setattr(mg.tempfile, "gettempdir", lambda: str(tmp))
    assert mg.sweep_stale(tmp_path) == []
    assert d.exists()


def test_a_symlink_marker_to_a_valid_dead_marker_leaves_the_directory(
    tmp_path, monkeypatch
):
    tmp = tmpdir(tmp_path)
    elsewhere = tmp_path / "elsewhere.json"
    elsewhere.write_text(json.dumps(valid_doc()), encoding="utf-8")
    d = plant(tmp, "glassbox-gate-fresh-link")
    os.symlink(elsewhere, d / mg.GATE_MARKER)
    monkeypatch.setattr(mg.tempfile, "gettempdir", lambda: str(tmp))
    assert mg.sweep_stale(tmp_path) == []
    assert d.exists()


def test_one_odd_directory_does_not_stop_the_sweep_of_the_next(tmp_path, monkeypatch):
    """The sweep itself raises nothing and goes on past a directory whose marker is not JSON (the `_main` wrapper is not
    what saves it here): the valid dead directory after it is still removed."""
    tmp = tmpdir(tmp_path)
    odd = plant(tmp, "glassbox-gate-early-a-odd")
    (odd / mg.GATE_MARKER).write_text("{{{", encoding="utf-8")
    dead = plant(tmp, "glassbox-gate-early-z-dead")
    (dead / mg.GATE_MARKER).write_text(json.dumps(valid_doc()), encoding="utf-8")
    monkeypatch.setattr(mg.tempfile, "gettempdir", lambda: str(tmp))
    assert mg.sweep_stale(tmp_path) == ["glassbox-gate-early-z-dead"]
    assert odd.exists() and not dead.exists()


def test_a_regular_dead_marker_still_removes_the_directory(tmp_path, monkeypatch):
    tmp = tmpdir(tmp_path)
    d = plant(tmp, "glassbox-gate-fresh-dead")
    (d / mg.GATE_MARKER).write_text(json.dumps(valid_doc()), encoding="utf-8")
    monkeypatch.setattr(mg.tempfile, "gettempdir", lambda: str(tmp))
    assert mg.sweep_stale(tmp_path) == ["glassbox-gate-fresh-dead"]
    assert not d.exists()


def test_a_sweep_that_fails_outside_any_one_directory_never_stops_the_gate(
    gate, monkeypatch, capsys
):
    gate.branch("unit-a", {"a.txt": "a\n"})

    def boom(top):
        raise RuntimeError("secret-content-xyz")

    monkeypatch.setattr(mg, "sweep_stale", boom)
    monkeypatch.chdir(gate.work)
    checks = gate.write_checks([gate.stub("one")])
    code = mg.main(
        ["--checks-file", str(checks), "--message", "S0/WP24-U2: sweep", "unit-a"]
    )
    err = capsys.readouterr().err
    assert code == 0, err
    assert "sweep" in err and "secret-content-xyz" not in err
    assert "Traceback" not in err


def test_swept_counts_only_what_is_gone_and_says_left_for_the_rest(
    tmp_path, monkeypatch, capsys
):
    tmp = tmpdir(tmp_path)
    d = plant(tmp, "glassbox-gate-fresh-stuck")
    (d / mg.GATE_MARKER).write_text(json.dumps(valid_doc()), encoding="utf-8")
    sub = d / "locked"
    sub.mkdir()
    (sub / "f").write_text("x", encoding="utf-8")
    sub.chmod(0o500)  # a file in it cannot be unlinked
    try:
        monkeypatch.setattr(mg.tempfile, "gettempdir", lambda: str(tmp))
        swept = mg.sweep_stale(tmp_path)
        err = capsys.readouterr().err
        assert d.exists()
        assert swept == []
        assert "swept 0" in err and "left 1" in err, err
    finally:
        sub.chmod(stat.S_IRWXU)


def test_the_sweep_never_touches_the_real_repositorys_worktree_registrations(
    tmp_path, monkeypatch
):
    tmp = tmpdir(tmp_path)
    d = plant(tmp, "glassbox-gate-fresh-dead")
    (d / mg.GATE_MARKER).write_text(json.dumps(valid_doc()), encoding="utf-8")
    monkeypatch.setattr(mg.tempfile, "gettempdir", lambda: str(tmp))
    calls = []
    real = mg.git
    monkeypatch.setattr(mg, "git", lambda *a, **k: calls.append(a) or real(*a, **k))
    mg.sweep_stale(tmp_path)
    assert not any("worktree" in a for a in calls), calls
    assert sys.executable
