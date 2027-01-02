"""R1: `run.sh env` and its planted failures, through env/test_env.sh (needs docker, the image and the volume)."""

import subprocess
from pathlib import Path

SPIKE = Path(__file__).resolve().parents[1]


def test_docker_env_script_and_its_plants():
    proc = subprocess.run(
        ["bash", str(SPIKE / "env" / "test_env.sh")], capture_output=True, text=True, timeout=600
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "test_env: all passed" in proc.stdout
    assert "FAIL" not in proc.stdout
    # every plant named in R1 is exercised
    for name in ("wrong digest", "writable mount", "network on", "lockfile edited"):
        assert f"PASS {name}" in proc.stdout, name
