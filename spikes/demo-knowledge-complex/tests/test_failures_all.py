"""`run.sh all` (S0/WP25-U7, R14's verification): reruns every command LOG.md cites, in order (env, build, semweb, lean, bridge,
audit, status, views if present, failures, hygiene), prints each command with its rc, and stops at the first non-zero exit.
`run.sh failures` is the runner's target. Both are found by the dispatcher's glob, so each is a file in its own directory.

Pure tests on a mini spike (the real run.sh and all.sh, fake targets that only log their name): no uv, no docker.
Names contain `run_sh`: the mutation run excludes what starts uv.
"""

import shutil
import subprocess
from pathlib import Path

SPIKE = Path(__file__).resolve().parents[1]
BASH = "/bin/bash"
ORDER = ["env", "build", "semweb", "lean", "bridge", "audit", "status", "views", "failures", "hygiene"]


def mini(tmp_path, present=ORDER, fail=None):
    d = tmp_path / "spike"
    d.mkdir()
    shutil.copy(SPIKE / "run.sh", d / "run.sh")
    (d / "failures" / "steps").mkdir(parents=True)
    shutil.copy(SPIKE / "failures" / "steps" / "all.sh", d / "failures" / "steps" / "all.sh")
    log = tmp_path / "log.txt"
    for t in present:
        if t == "all":
            continue
        (d / f"x_{t}" / "steps").mkdir(parents=True)
        rc = 7 if t == fail else 0
        (d / f"x_{t}" / "steps" / f"{t}.sh").write_text(f'echo {t} >> "{log}"\necho "out of {t}"\nexit {rc}\n')
    return d, log


def run_all(d):
    return subprocess.run([BASH, str(d / "run.sh"), "all"], capture_output=True, text=True, timeout=120)


def ran(log):
    return log.read_text().split() if log.exists() else []


def test_run_sh_all_runs_every_command_in_order_and_prints_each_rc(tmp_path):
    d, log = mini(tmp_path)
    p = run_all(d)
    assert p.returncode == 0, p.stdout + p.stderr
    assert ran(log) == ORDER
    for t in ORDER:
        assert f"run.sh {t}: rc=0" in p.stdout
    assert p.stdout.index("run.sh env: rc=0") < p.stdout.index("run.sh hygiene: rc=0")
    assert "out of semweb" in p.stdout  # each command's own output passes through


def test_run_sh_all_stops_at_the_first_non_zero_exit_and_says_which(tmp_path):
    d, log = mini(tmp_path, fail="bridge")
    p = run_all(d)
    assert p.returncode == 7
    assert ran(log) == ["env", "build", "semweb", "lean", "bridge"]
    assert "run.sh bridge: rc=7" in p.stdout and "run.sh audit" not in p.stdout
    assert "all: stopped at run.sh bridge" in p.stdout
    assert "run.sh bridge exited non-zero (rc=7)" in p.stdout and "says why" in p.stdout


def test_run_sh_all_skips_views_when_it_is_not_there_and_says_so(tmp_path):
    d, log = mini(tmp_path, present=[t for t in ORDER if t != "views"])
    p = run_all(d)
    assert p.returncode == 0, p.stdout + p.stderr
    assert "views" not in ran(log) and ran(log)[-2:] == ["failures", "hygiene"]
    assert "run.sh views: not present, skipped" in p.stdout


def test_run_sh_all_fails_when_a_required_command_is_missing(tmp_path):
    d, log = mini(tmp_path, present=[t for t in ORDER if t != "lean"])
    p = run_all(d)
    assert p.returncode != 0
    assert ran(log) == ["env", "build", "semweb"]
    assert "run.sh lean: rc=2" in p.stdout  # the dispatcher's own refusal (no such target), not a skip


def test_run_sh_failures_is_a_target_of_the_dispatcher():
    p = subprocess.run([BASH, str(SPIKE / "run.sh"), "--help"], capture_output=True, text=True)
    assert "failures" in p.stdout and "all" in p.stdout
