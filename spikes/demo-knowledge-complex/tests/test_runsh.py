"""The dispatcher: `run.sh <target>` runs the one `*/steps/<target>.sh` found by a glob (copied from WP23, re-tested)."""

import shutil
import subprocess
from pathlib import Path

SPIKE = Path(__file__).resolve().parents[1]
BASH = "/bin/bash"  # bash 3.2 on macOS: the compatibility floor


def _mini(tmp_path):
    d = tmp_path / "spike"
    (d / "a" / "steps").mkdir(parents=True)
    (d / "b" / "steps").mkdir(parents=True)
    src = SPIKE / "run.sh"
    assert src.exists(), "run.sh is missing"
    shutil.copy(src, d / "run.sh")
    (d / "a" / "steps" / "hello.sh").write_text('echo "hello $*"; exit 7\n')
    (d / "a" / "steps" / "twice.sh").write_text("echo a\n")
    (d / "b" / "steps" / "twice.sh").write_text("echo b\n")
    return d


def _run(d, *args):
    return subprocess.run([BASH, str(d / "run.sh"), *args], capture_output=True, text=True)


def test_target_found_by_glob_args_forwarded_and_rc_passed_through(tmp_path):
    d = _mini(tmp_path)
    p = _run(d, "hello", "x", "y")
    assert p.stdout.strip() == "hello x y"
    assert p.returncode == 7


def test_unknown_target_is_rc2_with_message(tmp_path):
    p = _run(_mini(tmp_path), "nope")
    assert p.returncode == 2
    assert "no target named 'nope'" in p.stderr


def test_ambiguous_target_is_rc2(tmp_path):
    p = _run(_mini(tmp_path), "twice")
    assert p.returncode == 2
    assert "ambiguous" in p.stderr


def test_no_target_lists_found_targets_rc2(tmp_path):
    p = _run(_mini(tmp_path))
    assert p.returncode == 2
    assert "hello" in p.stdout and "twice" in p.stdout


def test_real_run_sh_lists_env_build_semweb():
    p = subprocess.run([BASH, str(SPIKE / "run.sh"), "--help"], capture_output=True, text=True)
    assert p.returncode == 0
    for t in ("env", "build", "semweb"):
        assert f"  {t} " in p.stdout, t


def test_a_new_directory_adds_a_target_without_editing_run_sh(tmp_path):
    d = _mini(tmp_path)
    (d / "lean" / "steps").mkdir(parents=True)
    (d / "lean" / "steps" / "lean.sh").write_text("echo lean-ran\n")
    p = _run(d, "lean")
    assert p.returncode == 0 and p.stdout.strip() == "lean-ran"
