"""The launchers fail closed (S0/WP25-U9): docker runs only if the policy exited 0 AND wrote a non-empty argument list starting
`run`. An empty policy program, one that just exits 0, a crash, empty output, a missing file and a silent non-zero exit all refuse.

Pure tests (stub `docker` and `uv` on PATH under tmp_path; no docker, no uv, nothing under the checkout), so they run in the
mutation sandbox and kill a mutant of the shell launcher (`|| return 126` made `|| true`) and of the bridge's verdict branch.
"""

import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from bridge import leanprint
from hygiene import mountpolicy

SPIKE = Path(__file__).resolve().parents[1]
LEAN = SPIKE / "lean"


@pytest.fixture(autouse=True)
def tmp_places(tmp_path, monkeypatch):
    """The policy makes its scratch in places it knows; here they are redirected under tmp_path (nothing under the checkout)."""
    for p in ("lean", "bridge"):
        (tmp_path / "places" / p).mkdir(parents=True)
    monkeypatch.setenv("KC_POLICY_PLACES_ROOT", str(tmp_path / "places"))

# policy programs that are NOT the policy: each must be read as a refusal
BROKEN = {
    "empty-file": "",
    "exit-0-says-nothing": "import sys\nsys.exit(0)\n",
    "exit-1-says-nothing": "import sys\nsys.exit(1)\n",
    "crash": "raise RuntimeError('boom')\n",
    "syntax-error": "def (\n",
    "exit-0-garbage": "import sys\nsys.stdout.write('allowed\\n')\n",
    "exit-0-not-run": "import sys\nsys.stdout.write('exec\\0rm\\0')\n",
    "exit-0-no-terminator": "import sys\nsys.stdout.write('run')\n",
    "exit-1-with-a-full-argument-list": "import sys\nsys.stdout.write('run\\0--rm\\0img\\0')\nsys.exit(1)\n",
}


# ---- the shell launcher, policy.sh


@pytest.fixture
def shell(tmp_path):
    """policy.sh copied beside a policy program of our choosing, and stub docker and uv first on PATH."""
    hy = tmp_path / "hygiene"
    hy.mkdir()
    shutil.copy(SPIKE / "hygiene" / "policy.sh", hy / "policy.sh")
    shutil.copy(SPIKE / "hygiene" / "mountpolicy.py", hy / "mountpolicy.py")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    marker = tmp_path / "docker-was-run"
    (bindir / "docker").write_text(f'#!/bin/sh\nprintf "%s\\n" "$@" > "{marker}"\nexit 0\n')
    # stub uv: drop everything up to `python`, then run the interpreter this test runs under
    (bindir / "uv").write_text(f'#!/bin/sh\nwhile [ "$1" != python ]; do shift; done; shift\nexec "{sys.executable}" "$@"\n')
    for f in ("docker", "uv"):
        (bindir / f).chmod((bindir / f).stat().st_mode | stat.S_IEXEC)
    (tmp_path / "pkg").mkdir()
    sid, _ = mountpolicy.scratch_new("lean", {"lean": tmp_path / "places" / "lean"})
    return {"root": tmp_path, "hy": hy, "marker": marker, "bin": bindir, "sid": sid}


def launch(sh, *mount_args):
    env = {"PATH": f"{sh['bin']}:/usr/bin:/bin", "HOME": str(sh["root"]), "SPIKE_DIR": str(sh["root"]), "TMPDIR": str(sh["root"]),
           "KC_POLICY_PLACES_ROOT": str(sh["root"] / "places")}  # fmt: skip
    script = (
        f'. "{sh["hy"]}/policy.sh"\n'
        f'policy_docker_run --scratch-id "{sh["sid"]}" --name glassbox-x-1 --image img {" ".join(mount_args)} -- true\n'
        'echo "rc=$?"\n'
    )
    return subprocess.run(["/bin/bash", "-c", script], capture_output=True, text=True, env=env, timeout=120)


def test_policy_sh_starts_the_container_with_the_policys_arguments_when_allowed(shell):
    p = launch(shell, f'--mount "{shell["root"]}/pkg" /work/pkg ro')
    assert "rc=0" in p.stdout, p.stdout + p.stderr
    args = shell["marker"].read_text().split("\n")
    assert args[0] == "run" and "--read-only" in args and "--network" in args
    assert f"type=bind,src={shell['root']}/pkg,dst=/work/pkg,readonly" in args
    assert args[-3:-1] == ["img", "true"]


def test_policy_sh_refuses_a_writable_trusted_mount_and_starts_no_container(shell):
    p = launch(shell, f'--mount "{shell["root"]}/pkg" /work/pkg scratch-rw')
    assert "rc=126" in p.stdout
    assert "MOUNT-REFUSED writable-mount" in p.stderr
    assert not shell["marker"].exists()


@pytest.mark.parametrize("name", sorted(BROKEN))
def test_policy_sh_refuses_when_the_policy_program_is_not_the_policy(shell, name):
    (shell["hy"] / "mountpolicy.py").write_text(BROKEN[name])
    p = launch(shell)
    assert "rc=126" in p.stdout, p.stdout + p.stderr
    assert "MOUNT-REFUSED" in p.stderr
    assert not shell["marker"].exists(), "docker ran: " + shell["marker"].read_text()


def test_policy_sh_refuses_when_the_policy_program_is_missing(shell):
    (shell["hy"] / "mountpolicy.py").unlink()
    p = launch(shell)
    assert "rc=126" in p.stdout and "MOUNT-REFUSED" in p.stderr
    assert not shell["marker"].exists()


def test_policy_sh_leaves_no_temporary_file_behind(shell):
    launch(shell)
    launch(shell, f'--mount "{shell["root"]}/pkg" /work/pkg scratch-rw')
    assert [p.name for p in shell["root"].iterdir() if p.name.startswith("glassbox-policy")] == []


# ---- the bridge's launcher, leanprint.policy_argv and print_cx


@pytest.fixture
def program(tmp_path, monkeypatch):
    def use(text=None):
        f = tmp_path / "policy.py"
        if text is not None:
            f.write_text(text)
        monkeypatch.setattr(leanprint, "MOUNT_POLICY", f)

    return use


REQ = {"name": "glassbox-kc-print-1-1", "image": "img", "mounts": [], "env": {}, "workdir": None, "command": ["true"]}


@pytest.mark.parametrize("name", sorted(BROKEN))
def test_policy_argv_refuses_when_the_policy_program_is_not_the_policy(program, tmp_path, name):
    program(BROKEN[name])
    argv, problems = leanprint.policy_argv(REQ)
    assert argv is None
    assert problems and all(p.startswith("MOUNT-REFUSED") for p in problems)


def test_policy_argv_says_no_verdict_when_the_program_is_silent(program, tmp_path):
    program("import sys\nsys.exit(1)\n")
    _, problems = leanprint.policy_argv(REQ)
    assert len(problems) == 1 and "no-verdict" in problems[0]


def test_policy_argv_refuses_when_the_program_is_missing(program, tmp_path):
    program(None)
    argv, problems = leanprint.policy_argv(REQ)
    assert argv is None and "no-verdict" in problems[0]


@pytest.mark.parametrize("name", sorted(BROKEN))
def test_print_cx_does_not_start_a_container_when_the_policy_program_is_not_the_policy(program, tmp_path, name):
    program(BROKEN[name])
    calls = []
    r = leanprint.print_cx("Clean", LEAN, runner=lambda ctx: calls.append(ctx) or 0, wait_load=False, scratch_root=tmp_path)
    assert calls == [] and r.status == "refused" and "MOUNT-REFUSED" in r.cause


def test_print_cx_with_a_silent_nonzero_policy_is_refused_with_no_verdict(program, tmp_path):
    program("import sys\nsys.exit(3)\n")
    r = leanprint.print_cx("Clean", LEAN, runner=lambda ctx: 0, wait_load=False, scratch_root=tmp_path)
    assert r.status == "refused" and "no-verdict" in r.cause


def test_print_cx_runs_the_container_only_with_what_the_policy_wrote(tmp_path):
    seen = []
    leanprint.print_cx("Clean", LEAN, runner=lambda ctx: seen.append(ctx.argv) or 1, wait_load=False, scratch_root=tmp_path)
    assert len(seen) == 1
    argv = seen[0]
    assert argv[:2] == ["docker", "run"] and "--read-only" in argv and "--cap-drop" in argv
    assert all(a not in argv for a in ("-v", "--volume", "--privileged"))
