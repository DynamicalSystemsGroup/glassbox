"""THROWAWAY SPIKE (S0/WP25-U11): cleanup after a host timeout waits for the container to be really removed.

A stub `docker` on PATH stands in for the daemon (no real container). The defect: on a loaded host `docker rm -f` returned
before the container was gone, and the timeout path reported "removed" while two containers were left behind. Cleanup now
polls `docker ps -a` until the container is gone, up to a bound, and otherwise (or on a docker error) is "not established"
with the cause, never a quiet pass.
"""

import os
import stat
import subprocess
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
    echo "$3" >> "$d/rm_names"
    rm -f "$d/late_exists"
    if [ "${STUB_RM:-ok}" = nosuch ]; then echo "Error: No such container: x" >&2; exit 1; fi
    exit 0 ;;
  ps)
    n=$(cat "$d/ps_n" 2>/dev/null || echo 0); n=$((n + 1)); echo "$n" > "$d/ps_n"
    if [ "${STUB_PS:-ok}" = fail ]; then echo "Cannot connect to the Docker daemon" >&2; exit 1; fi
    if [ "$n" -le "${STUB_LEFT:-0}" ]; then echo aeaafaecf9bf; fi
    for k in ${STUB_SHOW:-}; do if [ "$n" = "$k" ]; then echo 2add873ed092; fi; done
    # STUB_LATE: the `docker run` client keeps creating the container while it lives; once it is dead the container
    # appears, once (Created). It is listed until an `rm -f` removes it.
    if [ -n "${STUB_LATE:-}" ] && [ -f "$d/client.pid" ] && ! kill -0 "$(cat "$d/client.pid")" 2>/dev/null \
       && [ ! -f "$d/late_done" ]; then touch "$d/late_done" "$d/late_exists"; fi
    if [ -f "$d/late_exists" ]; then echo 5c0ffee5c0ff; fi
    # STUB_LISTING: names the daemon holds; the --filter name=<regex> selects among them, as docker does.
    if [ -n "${STUB_LISTING:-}" ]; then
      pat="${5#name=}"
      for nm in $STUB_LISTING; do if echo "$nm" | grep -Eq -- "$pat"; then echo "id-$nm"; fi; done
    fi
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
    for k in ("STUB_RM", "STUB_PS", "STUB_LEFT", "STUB_SHOW", "STUB_LATE", "STUB_LISTING"):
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


def _fake_clock(monkeypatch):
    """A clock that moves only when cleanup sleeps, so the number of polls in a bound does not depend on host load."""
    now = [0.0]

    class T:
        @staticmethod
        def monotonic():
            return now[0]

        @staticmethod
        def sleep(s):
            now[0] += s

    monkeypatch.setattr(leanprint, "time", T)


def test_a_container_that_never_clears_is_a_loud_failure_naming_it(stub, monkeypatch):
    monkeypatch.setenv("STUB_LEFT", "1000000")
    _fake_clock(monkeypatch)
    cause = leanprint.remove_container(NAME, bound=0.3, interval=0.1)
    assert cause == f"container not removed: {NAME}"
    assert _polls(stub) == 4  # at 0, 0.1, 0.2 and 0.3 s of the fake clock: it waited the whole bound, polling
    assert len([c for c in _calls(stub) if c.startswith("rm")]) == _polls(stub)  # and removed again on every poll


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


def _client(tmp_path, state):
    """A stub `docker run` client: writes its pid where the stub daemon can see it, then lives until killed."""
    script = tmp_path / "client.sh"
    script.write_text(f'#!/bin/bash\necho $$ > "{state}/client.pid"\nexec sleep 60\n')
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    return [str(script)]


def test_the_client_is_killed_before_removal_so_a_container_it_was_still_creating_is_removed(stub, tmp_path, monkeypatch):
    """The host bound fires while `docker run` is still creating the container: it appears only once the client is dead.
    Removal before the kill polls clear, returns, and the container appears after it (the defect seen at load 100)."""
    monkeypatch.setenv("STUB_LATE", "1")
    monkeypatch.setattr(leanprint, "REMOVE_INTERVAL", 0.01)
    ctx = leanprint.RunCtx(_client(tmp_path, stub), NAME, Path("."), Path("."), [], 0.5)
    assert leanprint.default_runner(ctx) is None
    # what the daemon lists once the run is over (the stub makes the late container appear when the dead client is seen)
    left = subprocess.run(["docker", "ps", "-a", "-q"], capture_output=True, text=True).stdout.strip()
    assert left == "", "a container was left behind"


def test_a_last_check_just_before_returning_removes_a_container_that_shows_after_the_settle_run(stub, tmp_path, monkeypatch):
    monkeypatch.setenv("STUB_SHOW", str(1 + leanprint.REMOVE_SETTLE))  # the poll after the settle run lists it
    monkeypatch.setattr(leanprint, "REMOVE_INTERVAL", 0.01)
    ctx = leanprint.RunCtx(_client(tmp_path, stub), NAME, Path("."), Path("."), [], 0.5)
    assert leanprint.default_runner(ctx) is None
    assert _polls(stub) == 2 + leanprint.REMOVE_SETTLE  # settle run, the last check's listing, then its clear poll


def test_the_rm_f_argument_is_the_name_given_to_docker_run(stub, tmp_path, monkeypatch):
    fake = {}

    def runner(ctx):
        fake["ctx"] = ctx
        return 0

    lean = tmp_path / "lean"
    (lean / "KC" / "Data").mkdir(parents=True)
    src = SPIKE / "lean"
    (lean / "KC" / "Cx.lean").write_bytes((src / "KC" / "Cx.lean").read_bytes())
    (lean / "KC" / "Data" / "Clean.lean").write_bytes((src / "KC" / "Data" / "Clean.lean").read_bytes())
    leanprint.print_cx("Clean", lean, runner=runner, wait_load=False)
    ctx = fake["ctx"]
    given = ctx.argv[ctx.argv.index("--name") + 1]  # the --name of the `docker run`
    assert given == ctx.container
    monkeypatch.setenv("STUB_LATE", "1")
    monkeypatch.setattr(leanprint, "REMOVE_INTERVAL", 0.01)
    timed = leanprint.RunCtx(_client(tmp_path, stub), given, Path("."), Path("."), [], 0.5)
    leanprint.default_runner(timed)
    assert set((stub / "rm_names").read_text().split()) == {given}  # every rm -f names exactly that container


def test_a_client_that_will_not_exit_after_the_kill_is_a_loud_cause(stub, monkeypatch):
    class Stuck:
        def wait(self, timeout=None):
            if timeout is None:
                return 0
            raise leanprint.subprocess.TimeoutExpired("docker", timeout)

        def kill(self):
            pass

        def poll(self):
            return None

    real_popen, made = subprocess.Popen, []

    def popen(*a, **k):  # the first process is the stuck client; later ones (the stub docker's) are real
        if not made:
            made.append(1)
            return Stuck()
        return real_popen(*a, **k)

    monkeypatch.setattr(leanprint.subprocess, "Popen", popen)
    monkeypatch.setattr(leanprint, "REMOVE_INTERVAL", 0.01)
    monkeypatch.setattr(leanprint, "KILL_BOUND", 0.05)
    ctx = leanprint.RunCtx(["docker", "run"], NAME, Path("."), Path("."), [], 0.05)
    with pytest.raises(leanprint.ContainerNotRemoved, match=f"container not removed: {NAME}.*client did not exit"):
        leanprint.default_runner(ctx)


def test_the_no_leftover_check_looks_only_for_the_container_of_this_run(stub, monkeypatch):
    """Another session's `glassbox-kc-` container, running at the time, is not ours: nothing of ours listed passes."""
    monkeypatch.setenv("STUB_LISTING", "glassbox-kc-x glassbox-kc-print-9-9 glassbox-kc-print-1-10")
    assert leanprint.containers_named(NAME) == []  # NAME is glassbox-kc-print-1-1: not a prefix match of -1-10 either


def test_one_listing_of_our_container_fails_the_no_leftover_check(stub, monkeypatch):
    monkeypatch.setenv("STUB_LISTING", f"glassbox-kc-x {NAME}")
    assert leanprint.containers_named(NAME) == [f"id-{NAME}"]


def test_a_docker_error_in_the_no_leftover_check_is_not_an_empty_answer(stub, monkeypatch):
    monkeypatch.setenv("STUB_PS", "fail")
    with pytest.raises(RuntimeError, match="Cannot connect"):
        leanprint.containers_named(NAME)


def test_print_cx_reports_not_removed_as_its_own_status(tmp_path):
    lean = tmp_path / "lean"
    (lean / "KC" / "Data").mkdir(parents=True)
    src = SPIKE / "lean"
    (lean / "KC" / "Cx.lean").write_bytes((src / "KC" / "Cx.lean").read_bytes())
    (lean / "KC" / "Data" / "Clean.lean").write_bytes((src / "KC" / "Data" / "Clean.lean").read_bytes())

    def gone(ctx):
        raise leanprint.ContainerNotRemoved(f"container not removed: {ctx.container}")

    r = leanprint.print_cx("Clean", lean, runner=gone, wait_load=False)
    assert r.status == "not_removed" and r.cause.startswith("container not removed: glassbox-kc-print-") and r.lists is None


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
    assert r["lean_print"] == "not_removed"
    assert any(c.startswith("lean print not_removed: container not removed: glassbox-kc-print-") for c in r["causes"]), r["causes"]
