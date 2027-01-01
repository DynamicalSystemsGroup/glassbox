"""S0/WP22-U2 (R3, R4): the watchdog takes no merge lock, records locally first, and queues its repository record.

Every test runs on a throwaway repository and a home and spool under `tmp_path`; nothing real is touched.
"""

import ast
import json
import subprocess
import sys
import time
from datetime import timedelta
from pathlib import Path

import pytest
from conftest import NOW, SCHEDULED, iso, real_limits
from test_git import remote_setup, silent_gate_pm, step1

RECORDS_LOCK = SCHEDULED.parent / "records_lock.py"
WATCHDOG_SRC = SCHEDULED / "watchdog.py"
SPOOL_SRC = SCHEDULED.parent / "recordslib" / "spool.py"
GATE_SRC = SCHEDULED.parent / "merge_gate.py"


def take_lock(repo, name="pm-gate"):
    r = subprocess.run(
        [sys.executable, str(RECORDS_LOCK), "take", "--as", name],
        cwd=str(repo),
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)["token"]


def lock_path(fx):
    return fx.root / ".git" / "glassbox-merge.lock"


# ---- the lock is not the watchdog's business --------------------------------------------------------------------------
def test_a_run_completes_and_stamps_while_another_party_holds_the_lock_all_the_time(
    tmp_path, wd, monkeypatch
):
    # a hang guard for code that still waits for the lock (the old code waited 25 minutes); the new code has no such name
    monkeypatch.setattr(wd, "LOCK_WAIT_SECONDS", 3, raising=False)
    fx, _bare = remote_setup(tmp_path, wd)
    silent_gate_pm(fx)
    fx.git("push", "-q", "origin", "dev")
    take_lock(fx.root)
    held = lock_path(fx).read_text()
    start = time.monotonic()
    assert fx.run(extra=["--sync", "--commit", "--push"]) == 0
    assert time.monotonic() - start < 30  # a hang guard, not the claim
    assert fx.state.read_text().strip() == iso(NOW)
    reqs = fx.requests("watchdog-entry")
    assert len(reqs) == 1 and reqs[0]["payload"]["ref"] == "watchdog:gate-pm-silent"
    assert len(fx.notified()) == 1
    assert lock_path(fx).read_text() == held  # never taken, released or touched
    assert fx.porcelain() == ""


def test_the_source_has_no_trace_of_the_lock_tool():
    text = WATCHDOG_SRC.read_text()
    assert "records_lock" not in text  # grep -n records_lock finds nothing
    tree = ast.parse(text)
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {
        n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)
    }
    assert not names & {"merge_lock", "lock_tool", "LOCK_WAIT_SECONDS", "publish"}
    imports = {
        a.name
        for n in ast.walk(tree)
        if isinstance(n, ast.Import | ast.ImportFrom)
        for a in n.names
    }
    assert not {i for i in imports if "lock" in i}
    assert "--lock-timeout" not in text


def test_a_run_never_starts_the_lock_tool(fx, monkeypatch):
    silent_gate_pm(fx)
    real = subprocess.run
    seen = []

    def guarded(argv, *a, **kw):
        seen.append(list(argv))
        if any("records_lock" in str(x) for x in argv):
            raise AssertionError("the lock tool was run: " + str(argv))
        return real(argv, *a, **kw)

    monkeypatch.setattr(subprocess, "run", guarded)
    assert fx.run(extra=["--commit", "--push"]) == 0
    assert seen  # the guard was in the path


def test_a_failing_run_writes_the_local_line_the_request_and_notifies_with_the_lock_held(
    tmp_path, wd, monkeypatch
):
    monkeypatch.setattr(
        wd, "LOCK_WAIT_SECONDS", 3, raising=False
    )  # hang guard, as above
    fx, _bare = remote_setup(tmp_path, wd)
    take_lock(fx.root)
    (fx.root / "ops" / "limits.yaml").write_text("gates: [unclosed\n")
    start = time.monotonic()
    assert fx.run(extra=["--sync", "--commit", "--push"]) != 0
    assert time.monotonic() - start < 30
    assert "limits" in (fx.state.parent / "watchdog-failures.log").read_text()
    reqs = fx.requests("watchdog-entry")
    assert [r["payload"]["ref"] for r in reqs] == ["watchdog:watchdog-failed"]
    assert len(fx.notified()) == 1
    assert not fx.state.exists()


def test_a_check_raised_in_two_runs_is_one_request_with_a_greater_count(fx):
    silent_gate_pm(fx)
    assert fx.run() == 0
    one = fx.requests("watchdog-entry")
    silent_gate_pm(fx)
    fx.commit("S1/records: more work", hours_ago=-(step1() + 0.9))
    assert fx.run(now=NOW + timedelta(hours=step1() + 1)) == 0
    two = fx.requests("watchdog-entry")
    assert len(one) == len(two) == 1
    assert (one[0]["payload"]["count"], two[0]["payload"]["count"]) == (1, 2)
    assert one[0]["ts"] == two[0]["ts"] and one[0]["id"] == two[0]["id"]


def test_a_check_whose_item_is_already_open_in_the_inbox_queues_nothing(fx):
    silent_gate_pm(fx)
    (fx.root / "ops" / "inbox" / "chief-engineer.yaml").write_text(
        "# fixture\nowner: chief-engineer\nitems:\n"
        "- id: IN-CE-1\n"
        f"  ts: '{iso(NOW - timedelta(hours=1))}'\n"
        "  source: watchdog\n  kind: escalation\n"
        "  text: 'watchdog gate-pm-silent: x; age 1.0 h; count 1'\n"
        "  refs: [watchdog:gate-pm-silent]\n  state: open\n"
    )
    fx.commit("S0/records: open item", hours_ago=0.4)
    assert fx.run() == 0
    assert fx.requests() == []
    assert fx.notified() == []


def test_a_run_reads_the_spool_so_it_never_raises_a_check_already_queued(fx):
    silent_gate_pm(fx)
    assert fx.run() == 0
    blobs = sorted((p.name, p.read_bytes()) for p in fx.spool.iterdir())
    assert fx.run(now=NOW + timedelta(minutes=10)) == 0
    assert blobs == sorted((p.name, p.read_bytes()) for p in fx.spool.iterdir())
    assert len(fx.notified()) == 1


# ---- the request and its place -----------------------------------------------------------------------------------------
def test_the_request_has_the_spool_format_and_no_debris(fx):
    silent_gate_pm(fx)
    assert fx.run() == 0
    files = sorted(fx.spool.iterdir())
    assert len(files) == 1 and files[0].suffix == ".json"
    assert files[0].name.startswith("20270110T120000Z-watchdog-entry-")
    doc = json.loads(files[0].read_text())
    assert set(doc) == {"v", "id", "kind", "ts", "payload"}
    assert doc["v"] == 1 and doc["kind"] == "watchdog-entry" and doc["ts"] == iso(NOW)
    assert doc["payload"]["file"] == "ops/inbox/chief-engineer.yaml"


def test_the_spool_sits_beside_the_heartbeat_by_default(fx):
    silent_gate_pm(fx)
    assert fx.run() == 0
    assert fx.spool == fx.state.parent / "spool" and len(list(fx.spool.glob("*.json")))


def test_the_spool_option_and_the_environment_variable_move_it(
    fx, tmp_path, monkeypatch
):
    silent_gate_pm(fx)
    env_dir = tmp_path / "by-env"
    opt_dir = tmp_path / "by-option"
    monkeypatch.setenv("GLASSBOX_SPOOL_DIR", str(env_dir))
    assert fx.run() == 0
    assert list(env_dir.glob("*.json")) and not fx.spool.exists()
    assert fx.run(extra=["--spool-dir", str(opt_dir)]) == 0
    assert list(opt_dir.glob("*.json"))  # the option beats the variable


def test_a_spool_inside_the_repository_is_refused(fx):
    silent_gate_pm(fx)
    inside = fx.root / "spool"
    assert fx.run(extra=["--spool-dir", str(inside)]) != 0
    assert not inside.exists()
    assert not fx.state.exists()


def test_no_private_path_is_written_into_the_tools():
    for src in (WATCHDOG_SRC, SPOOL_SRC, GATE_SRC):
        text = src.read_text()
        assert str(Path.home()) not in text, src
        assert "/Users/" not in text, src


# ---- the audit exception's copy is a request too -----------------------------------------------------------------------
def test_the_copy_of_an_auditor_exception_is_a_request_for_the_ace_inbox(fx):
    lat = real_limits()["gates"]["latency_target_hours"]
    ts = iso(NOW - timedelta(hours=lat + 2))
    fx.jsonl(
        "register",
        {
            "ts": ts,
            "subsystem": "S0",
            "package": "S0/WP1a",
            "decision": "audit-exception",
            "by": "office",
            "reviewers": [],
            "evidence": [],
            "corrects": "2027-01-01T00:00Z",
            "note": "held back",
        },
    )
    assert fx.run() == 0
    files = {r["payload"]["file"] for r in fx.requests("watchdog-entry")}
    assert "ops/inbox/ACE.yaml" in files
    assert fx.ace()["items"] == []


# ---- a stale spool says so, locally ---------------------------------------------------------------------------------------
def plant_request(wd, fx, age_hours):
    wd.spool.write(
        fx.spool,
        "watchdog-entry",
        "planted",
        iso(NOW - timedelta(hours=age_hours)),
        {"file": "ops/inbox/chief-engineer.yaml", "ref": "watchdog:planted"},
    )


def test_a_spool_older_than_the_gate_pm_silent_hours_notifies_once_per_step(fx, wd):
    limit = real_limits()["gates"]["gate_pm_silent_hours"]
    plant_request(wd, fx, limit + 1)
    assert fx.run() == 0
    spool_notes = [n for n in fx.notified() if "spool" in n]
    assert len(spool_notes) == 1
    assert "1 queued" in spool_notes[0] and f"{limit + 1:.1f} h" in spool_notes[0]
    assert fx.porcelain() == ""
    assert step1() > 2  # one hour on is still below step 1
    assert fx.run(now=NOW + timedelta(hours=1)) == 0
    assert len([n for n in fx.notified() if "spool" in n]) == 1
    assert fx.run(now=NOW + timedelta(hours=step1() + 1)) == 0  # step 1 crossed
    assert len([n for n in fx.notified() if "spool" in n]) == 2


def test_a_young_spool_is_not_announced(fx, wd):
    plant_request(wd, fx, real_limits()["gates"]["gate_pm_silent_hours"] / 2)
    assert fx.run() == 0
    assert [n for n in fx.notified() if "spool" in n] == []


@pytest.mark.parametrize("name", ["--commit", "--push"])
def test_each_legacy_flag_alone_is_accepted(fx, name):
    assert fx.run(extra=[name]) == 0


def test_a_failing_sync_fetch_does_not_stop_the_heartbeat_or_the_requests(
    tmp_path, wd, capsys
):
    fx, _bare = remote_setup(tmp_path, wd)
    silent_gate_pm(fx)
    fx.git("remote", "set-url", "origin", str(tmp_path / "no-such-remote.git"))
    assert fx.run(extra=["--sync"]) == 0
    assert fx.state.read_text().strip() == iso(NOW)
    assert len(fx.requests("watchdog-entry")) == 1
    assert "fetch" in capsys.readouterr().err
