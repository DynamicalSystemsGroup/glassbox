"""THROWAWAY SPIKE (S0/WP7-U5): lib.sh `must_refuse`, the helper every planted step relies on: it passes only when the command fails AND says the expected text."""

import subprocess
from pathlib import Path

import pytest

WORKER = Path(__file__).resolve().parent.parent


def _must_refuse(label, pattern, *cmd):
    script = '. "$1"; shift; must_refuse "$@"'
    done = subprocess.run(
        ["/bin/bash", "-c", script, "_", str(WORKER / "lib.sh"), label, pattern, *cmd],
        env={"PATH": "/usr/bin:/bin", "SPIKE_DIR": str(WORKER.parent), "HOME": "/nonexistent"},
        capture_output=True,
        text=True,
        check=False,
    )
    return done.returncode, done.stdout + done.stderr


def test_a_refusal_for_the_expected_reason_passes():
    rc, out = _must_refuse("plant", "unsafe name", "/bin/sh", "-c", "echo 'copy-out: unsafe name x'; exit 1")
    assert rc == 0, out
    assert "refused, as required" in out


def test_an_accepted_plant_fails():
    rc, out = _must_refuse("plant", "unsafe name", "/bin/sh", "-c", "echo 'unsafe name'; exit 0")
    assert rc != 0
    assert "was accepted" in out


def test_a_refusal_for_another_reason_fails():
    rc, out = _must_refuse("plant", "unsafe name", "/bin/sh", "-c", "echo 'docker: no such image'; exit 1")
    assert rc != 0
    assert "wrong reason" in out


@pytest.mark.parametrize("pattern", ["", " ", "\t ", "   "])
def test_an_empty_or_blank_expected_text_fails_even_when_the_command_fails(pattern):
    rc, out = _must_refuse("plant", pattern, "/bin/sh", "-c", "echo anything; exit 1")
    assert rc != 0, out
    assert "empty" in out
