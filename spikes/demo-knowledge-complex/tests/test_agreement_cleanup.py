"""THROWAWAY SPIKE (S0/WP25-U11): cleanup after a host timeout waits for the container to be really removed.

A stub `docker` on PATH stands in for the daemon (no real container). The defect: on a loaded host `docker rm -f` returned
before the container was gone, and the timeout path reported "removed" while two containers were left behind. Cleanup now
polls `docker ps -a` until the container is gone, up to a bound, and otherwise (or on a docker error) is "not established"
with the cause, never a quiet pass.
"""

import os
import stat
from pathlib import Path

import pytest

from bridge import agreement, emit, leanprint

SPIKE = Path(__file__).resolve().parents[1]
CX_OUT = SPIKE / "complex" / "out"
NAME = "glassbox-kc-print-1-1"

STUB = """#!/bin/bash
d="$STUB_DIR"
echo "$@" >> "$d/calls"
case "$1" in
  rm)
    if [ "${STUB_RM:-ok}" = fail ]; then echo "Error response from daemon: rm broke" >&2; exit 1; fi
    if [ "${STUB_RM:-ok}" = nosuch ]; then echo "Error: No such container: x" >&2; exit 1; fi
    exit 0 ;;
  ps)
    n=$(cat "$d/ps_n" 2>/dev/null || echo 0); n=$((n + 1)); echo "$n" > "$d/ps_n"
    if [ "${STUB_PS:-ok}" = fail ]; then echo "Cannot connect to the Docker daemon" >&2; exit 1; fi
    if [ "$n" -le "${STUB_LEFT:-0}" ]; then echo aeaafaecf9bf; fi
    for k in ${STUB_SHOW:-}; do if [ "$n" = "$k" ]; then echo 2add873ed092; fi; done
    exit 0 ;;
esac
exit 0
"""


@pytest.fixture(autouse=True)
def policy_places_outside_the_checkout(tmp_path_factory, monkeypatch):
    """As in test_agreement.py: `print_cx` makes its scratch in a test-made temp root, not under the checkout."""
    root = Path(os.path.realpath(tmp_path_factory.mktemp("places")))
    for place in ("lean", "bridge"):
        (root / place).mkdir()
    monkeypatch.setenv("KC_POLICY_PLACES_ROOT", str(root))


@pytest.fixture
def stub(tmp_path, monkeypatch):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    exe = bindir / "docker"
    exe.write_text(STUB)
    exe.chmod(exe.stat().st_mode | stat.S_IXUSR)
    state = tmp_path / "state"
    state.mkdir()
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("STUB_DIR", str(state))
    for k in ("STUB_RM", "STUB_PS", "STUB_LEFT", "STUB_SHOW"):
        monkeypatch.delenv(k, raising=False)
    return state


def _polls(state):
    p = state / "ps_n"
    return int(p.read_text()) if p.exists() else 0


def _calls(state):
    return (state / "calls").read_text().splitlines()


def test_a_container_that_lingers_for_a_few_polls_is_waited_for_and_then_cleanup_passes(stub, monkeypatch):
    monkeypatch.setenv("STUB_LEFT", "3")
    assert leanprint.remove_container(NAME, bound=10, interval=0.01) is None
    assert _polls(stub) == 3 + leanprint.REMOVE_SETTLE  # three polls that still listed it, then the settle run
    calls = _calls(stub)
    assert calls[0].split()[:3] == ["rm", "-f", NAME]
    assert all("ps -a" in c and NAME in c for c in calls if c.startswith("ps"))


def test_a_container_that_appears_in_created_state_after_the_first_clear_poll_is_still_removed(stub, monkeypatch):
    """The timeout fires while `docker run` is still creating: the first `ps -a` is empty, then the container shows up
    (Created, never started), so a single clear poll is not proof; it is removed again and waited for."""
    monkeypatch.setenv("STUB_SHOW", "2 3")
    assert leanprint.remove_container(NAME, bound=10, interval=0.01) is None
    n = _polls(stub)
    assert n >= 6  # clear, listed, listed, then the settle run of clear polls
    rms = [c for c in _calls(stub) if c.startswith("rm")]
    assert len(rms) == n  # rm -f is repeated on every poll, so the late arrival is removed too


def test_a_created_container_that_keeps_reappearing_is_a_loud_failure(stub, monkeypatch):
    monkeypatch.setenv("STUB_SHOW", " ".join(str(i) for i in range(2, 2000, 2)))
    cause = leanprint.remove_container(NAME, bound=0.3, interval=0.01)
    assert cause == f"container not removed: {NAME}"


def test_a_container_that_never_clears_is_a_loud_failure_naming_it(stub, monkeypatch):
    monkeypatch.setenv("STUB_LEFT", "1000000")
    cause = leanprint.remove_container(NAME, bound=0.3, interval=0.01)
    assert cause == f"container not removed: {NAME}"
    assert _polls(stub) >= 1  # it polled (how many fit in the bound depends on the host's load)


def test_a_docker_error_in_rm_or_ps_is_a_loud_cause_never_removed(stub, monkeypatch):
    monkeypatch.setenv("STUB_RM", "fail")
    cause = leanprint.remove_container(NAME, bound=0.2, interval=0.01)
    assert cause is not None and NAME in cause and "rm broke" in cause
    monkeypatch.delenv("STUB_RM")
    monkeypatch.setenv("STUB_PS", "fail")
    cause = leanprint.remove_container(NAME, bound=0.2, interval=0.01)
    assert cause is not None and NAME in cause and "Cannot connect" in cause


def test_a_rm_that_says_no_such_container_is_removed_once_ps_confirms(stub, monkeypatch):
    monkeypatch.setenv("STUB_RM", "nosuch")
    assert leanprint.remove_container(NAME, bound=1, interval=0.01) is None


def test_the_timeout_path_of_the_default_runner_raises_when_the_container_stays(stub, monkeypatch):
    monkeypatch.setenv("STUB_LEFT", "1000000")
    monkeypatch.setattr(leanprint, "REMOVE_BOUND", 0.2)
    monkeypatch.setattr(leanprint, "REMOVE_INTERVAL", 0.01)
    ctx = leanprint.RunCtx(["sleep", "30"], NAME, Path("."), Path("."), [], 0.1)
    with pytest.raises(leanprint.ContainerNotRemoved, match=f"container not removed: {NAME}"):
        leanprint.default_runner(ctx)


def test_the_timeout_path_of_the_default_runner_is_a_timeout_when_the_container_clears(stub, monkeypatch):
    monkeypatch.setenv("STUB_LEFT", "2")
    monkeypatch.setattr(leanprint, "REMOVE_INTERVAL", 0.01)
    ctx = leanprint.RunCtx(["sleep", "30"], NAME, Path("."), Path("."), [], 0.1)
    assert leanprint.default_runner(ctx) is None


def test_a_not_removed_container_makes_the_agreement_not_established_with_the_cause(tmp_path):
    lean = tmp_path / "lean"
    (lean / "KC" / "Data").mkdir(parents=True)
    src = SPIKE / "lean"
    (lean / "KC" / "Cx.lean").write_bytes((src / "KC" / "Cx.lean").read_bytes())
    (lean / "KC" / "Data" / "Clean.lean").write_bytes((src / "KC" / "Data" / "Clean.lean").read_bytes())

    def gone(ctx):
        raise leanprint.ContainerNotRemoved(f"container not removed: {ctx.container}")

    def printer(name, lean_dir, **kw):
        return leanprint.print_cx(name, lean_dir, runner=gone, wait_load=False)

    ttl = CX_OUT / "clean.ttl"
    sha = emit.sha256_file(ttl)
    r = agreement.run_agreement("Clean", ttl, sha, lean, printer=printer)
    assert r["result"] == "not established"
    assert any("container not removed: glassbox-kc-print-" in c for c in r["causes"]), r["causes"]
