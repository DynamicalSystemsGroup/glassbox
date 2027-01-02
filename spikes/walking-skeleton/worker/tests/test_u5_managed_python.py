"""THROWAWAY SPIKE (S0/WP7-U5): lib.sh `managed_python` with a stubbed `uv python dir`: only a path that resolves inside the managed directory is accepted."""

import os
import subprocess
from pathlib import Path

import pytest

WORKER = Path(__file__).resolve().parent.parent


def _run(tmp_path, candidate: str) -> int:
    bindir = tmp_path / "bin"
    bindir.mkdir(exist_ok=True)
    managed = tmp_path / "mp"
    managed.mkdir(exist_ok=True)
    uv = bindir / "uv"
    uv.write_text(f'#!/bin/sh\necho "{managed}"\n')
    uv.chmod(0o755)
    env = {"PATH": f"{bindir}:/usr/bin:/bin", "SPIKE_DIR": str(WORKER.parent), "HOME": str(tmp_path)}
    done = subprocess.run(["/bin/bash", "-c", '. "$1"; managed_python "$2"', "_", str(WORKER / "lib.sh"), candidate], env=env, capture_output=True, text=True)
    return done.returncode


def test_a_file_inside_the_managed_directory_is_accepted(tmp_path):
    (tmp_path / "mp").mkdir()
    exe = tmp_path / "mp" / "python3"
    exe.write_text("")
    assert _run(tmp_path, str(exe)) == 0


def test_a_symlink_inside_that_points_outside_is_refused(tmp_path):
    (tmp_path / "mp").mkdir()
    link = tmp_path / "mp" / "python3"
    link.symlink_to("/usr/bin/true")
    assert _run(tmp_path, str(link)) != 0


def test_a_sibling_with_the_same_prefix_is_refused(tmp_path):
    (tmp_path / "mp-evil").mkdir()
    exe = tmp_path / "mp-evil" / "python3"
    exe.write_text("")
    assert _run(tmp_path, str(exe)) != 0


@pytest.mark.parametrize("candidate", ["/usr/bin/python3", "/bin/sh", ""])
def test_host_interpreters_and_the_empty_string_are_refused(tmp_path, candidate):
    assert _run(tmp_path, candidate) != 0


def test_the_directory_itself_is_refused(tmp_path):
    (tmp_path / "mp").mkdir()
    assert _run(tmp_path, str(tmp_path / "mp")) != 0
    assert os.path.isdir(tmp_path / "mp")
