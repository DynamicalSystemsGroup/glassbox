"""S0/WP22-U2, added by the ACE's call: the gate logs how each check ended and when it was signalled itself.

Lines go to the gate's stderr ('merge-gate: ...'), never to a tracked file. Throwaway repositories only.
"""

import json
import re
import signal
import subprocess
import sys
import time

import pytest
from test_wp22_drain import MG, MSG, NAMES, World


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


def run_with(world, overrides):
    specs = [overrides.get(n) or world.stub(n) for n in NAMES]
    p = world.base / "checks-sig.json"
    p.write_text(json.dumps(specs))
    return p


def test_a_check_that_kills_itself_with_sigterm_is_reported_by_name(world):
    killer = {
        "name": "pytest",
        "argv": [
            sys.executable,
            "-c",
            "import os,signal; os.kill(os.getpid(), signal.SIGTERM)",
        ],
    }
    r = subprocess.run(
        [
            sys.executable,
            str(MG),
            "--checks-file",
            str(run_with(world, {"pytest": killer})),
            "--message",
            MSG,
            "unit-a",
        ],
        cwd=str(world.work),
        env=world.env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert r.returncode == 5
    assert "check pytest ended by SIGTERM (exit status 143)" in r.stderr


def test_an_exit_status_of_128_plus_n_names_the_signal_and_a_green_check_logs_its_status(
    world,
):
    uv_like = {
        "name": "scheduled-pytest",
        "argv": [sys.executable, "-c", "raise SystemExit(143)"],
    }
    r = subprocess.run(
        [
            sys.executable,
            str(MG),
            "--checks-file",
            str(run_with(world, {"scheduled-pytest": uv_like})),
            "--message",
            MSG,
            "unit-a",
        ],
        cwd=str(world.work),
        env=world.env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert r.returncode == 5
    assert "check scheduled-pytest ended by SIGTERM (exit status 143)" in r.stderr
    assert "check ruff-check exited with status 0" in r.stderr


def test_a_gate_sent_sigterm_logs_the_time_the_signal_and_the_parent_pid(world):
    sleeper = {
        "name": "pytest",
        "argv": [sys.executable, "-c", "import time; time.sleep(60)"],
    }
    p = subprocess.Popen(
        [
            sys.executable,
            str(MG),
            "--checks-file",
            str(run_with(world, {"pytest": sleeper})),
            "--message",
            MSG,
            "unit-a",
        ],
        cwd=str(world.work),
        env=world.env,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        seen = ""
        deadline = time.monotonic() + 60
        while "running pytest" not in seen and time.monotonic() < deadline:
            seen += p.stderr.readline()
        p.send_signal(signal.SIGTERM)
        rest = p.communicate(timeout=60)[1]
    finally:
        if p.poll() is None:
            p.kill()
    assert p.returncode == 143
    assert re.search(
        r"merge-gate: received SIGTERM at \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ \(parent pid \d+\)",
        seen + rest,
    )
