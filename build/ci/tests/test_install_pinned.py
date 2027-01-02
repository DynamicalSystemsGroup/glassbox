"""Tests of build/image/install-pinned.sh (S0/WP26-U6): the installer fails closed.

No Docker and no network: the "download" is a file:// URL to a file the test writes. A pin whose hash is wrong,
a file that is missing, an architecture or a version with no pin line must each stop the script with a nonzero
exit and leave nothing extracted; only a matching hash extracts.
"""

import hashlib
import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "image" / "install-pinned.sh"


def setup(
    tmp_path: Path, *, sha: str | None = None, payload: bytes = b"not an archive"
):
    blob = tmp_path / "lean-test.tar.zst"
    blob.write_bytes(payload)
    real = hashlib.sha256(payload).hexdigest()
    pins = tmp_path / "installers.txt"
    pins.write_text(f"lean 4.37.0 testarch {sha or real} file://{blob}\n")
    work = tmp_path / "work"
    work.mkdir()
    return blob, pins, work, tmp_path / "lean"


def run(pins: Path, work: Path, target: Path, *args: str, arch="testarch"):
    env = {
        **os.environ,
        "PIN_ARCH": arch,
        "PINS_FILE": str(pins),
        "WORK_DIR": str(work),
        "LEAN_DIR": str(target),
    }
    return subprocess.run(
        ["bash", str(SCRIPT), *args],
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )


def test_a_wrong_hash_stops_before_anything_is_extracted(tmp_path):
    _, pins, work, target = setup(tmp_path, sha="0" * 64)
    done = run(pins, work, target, "lean", "4.37.0")
    assert done.returncode != 0
    assert "hash-mismatch" in done.stderr
    assert not target.exists()
    assert list(work.iterdir()) == []


def test_a_missing_file_stops(tmp_path):
    blob, pins, work, target = setup(tmp_path)
    blob.unlink()
    done = run(pins, work, target, "lean", "4.37.0")
    assert done.returncode != 0
    assert "fetch-failed" in done.stderr
    assert not target.exists()


def test_an_architecture_with_no_pin_stops(tmp_path):
    _, pins, work, target = setup(tmp_path)
    done = run(pins, work, target, "lean", "4.37.0", arch="otherarch")
    assert done.returncode != 0
    assert "no-pin" in done.stderr
    assert not target.exists()


def test_a_version_with_no_pin_stops(tmp_path):
    _, pins, work, target = setup(tmp_path)
    done = run(pins, work, target, "lean", "9.9.9")
    assert done.returncode != 0
    assert "no-pin" in done.stderr
    assert not target.exists()


def test_an_unknown_installer_stops(tmp_path):
    _, pins, work, target = setup(tmp_path)
    pins.write_text(pins.read_text().replace("lean ", "other ", 1))
    done = run(pins, work, target, "other", "4.37.0")
    assert done.returncode != 0
    assert "unknown-installer" in done.stderr
    assert not target.exists()


@pytest.mark.skipif(shutil.which("zstd") is None, reason="no zstd on the host")
def test_a_matching_hash_extracts_the_archive(tmp_path):
    src = tmp_path / "lean-4.37.0-test" / "bin"
    src.mkdir(parents=True)
    (src / "lean").write_text("#!/bin/sh\n")
    archive = tmp_path / "made.tar.zst"
    subprocess.run(
        ["tar", "--zstd", "-cf", str(archive), "-C", str(tmp_path), "lean-4.37.0-test"],
        check=True,
    )
    _, pins, work, target = setup(tmp_path, payload=archive.read_bytes())
    done = run(pins, work, target, "lean", "4.37.0")
    assert done.returncode == 0, done.stderr
    assert (target / "bin" / "lean").is_file()
    assert list(work.iterdir()) == []
