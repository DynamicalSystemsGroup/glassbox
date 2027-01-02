"""R10's writable-mount plants (S0/WP25-U3c): a container launch that mounts anything trusted writably is refused, by name, and
no container is started. Each plant goes through the real launch path of the step it names.

The `test_docker_*` tests start docker if the policy is not in force (that is what they detect), so the mutation run
excludes them; the same plants through a fake runner (test_plant_*) carry the mutants.
"""

import os
import shutil
import subprocess
import uuid
from pathlib import Path

import pytest

from bridge import leanprint

SPIKE = Path(__file__).resolve().parents[1]
LEAN = SPIKE / "lean"
BRIDGE = SPIKE / "bridge"
REFUSED = "MOUNT-REFUSED writable-mount"


def docker_names(prefix):
    p = subprocess.run(
        ["docker", "ps", "-a", "--format", "{{.Names}}", "--filter", f"name={prefix}"], capture_output=True, text=True, timeout=60
    )
    return [n for n in p.stdout.split() if n.startswith(prefix)]


@pytest.fixture
def image():
    p = subprocess.run(["docker", "image", "inspect", "glassbox-skeleton"], capture_output=True, timeout=60)
    if p.returncode != 0:
        pytest.skip("the glassbox-skeleton image is not available to docker")


LIB_HARNESS = r"""
set -u
export SPIKE_DIR="{spike}"
. "$SPIKE_DIR/lean/steps/lib.sh"
policy_scratch_new lean || exit 1
SCR=$POLICY_SCRATCH; SCR_ID=$POLICY_SCRATCH_ID
NAMES_FILE=$SCR/container-names; : > "$NAMES_FILE"
trap cleanup EXIT
mkdir -p "$SCR/in" "$SCR/out"
{setup}
run_container plant nosuch.sh {mounts}
echo "run_container rc=$?"
"""


def lean_step_plant(setup, mounts):
    """The Lean step's own run_container (lean/steps/lib.sh), with extra docker arguments, and a script that does not exist:
    if the launch is accepted the container starts and `sh` reports it cannot open the script; if refused, nothing starts."""
    script = LIB_HARNESS.format(spike=SPIKE, setup=setup, mounts=mounts)
    return subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=300)


# ---- 1. the Lean step with lean/ mounted writable


@pytest.mark.usefixtures("image")
def test_docker_lean_step_with_lean_dir_mounted_writable_is_refused_and_starts_nothing():
    p = lean_step_plant("", '--mount "$LEAN_DIR" /work/lean2 scratch-rw')
    out = p.stdout + p.stderr
    assert REFUSED in out, out
    assert "nosuch.sh" not in out, "the container ran: " + out
    assert "run_container rc=126" in out
    assert docker_names("glassbox-kc-plant") == []


# ---- 2. the Mathlib volume without :ro, through env.sh's own plant switch


@pytest.mark.usefixtures("image")
def test_docker_env_with_the_mathlib_volume_writable_is_refused_before_launch():
    env = dict(os.environ, ENV_PLANT_MOUNT="rw")
    p = subprocess.run(["bash", str(SPIKE / "env" / "steps" / "env.sh")], capture_output=True, text=True, env=env, timeout=600)
    out = p.stdout + p.stderr
    assert p.returncode == 1
    assert REFUSED in out and "glassbox-skeleton-mathlib" in out, out
    assert "ENV-FAIL mount-writable" in out
    assert "container: not started" in out
    assert docker_names("glassbox-wp25-env") == []


# ---- 3. the print harness with bridge/ writable


def _plant_bridge(monkeypatch):
    real = leanprint.launch_request

    def planted(*a, **k):
        r = real(*a, **k)
        r["mounts"] = list(r["mounts"]) + [(str(BRIDGE), "/plant", "scratch-rw")]
        return r

    monkeypatch.setattr(leanprint, "launch_request", planted)


@pytest.fixture
def tmp_places(tmp_path, monkeypatch):
    """The policy makes its scratch in places it knows; the pure tests redirect them under tmp_path."""
    for p in ("lean", "bridge"):
        (tmp_path / "places" / p).mkdir(parents=True)
    monkeypatch.setenv("KC_POLICY_PLACES_ROOT", str(tmp_path / "places"))
    return tmp_path / "places"


def test_plant_print_with_bridge_writable_is_refused_and_the_runner_is_never_called(monkeypatch, tmp_places):
    _plant_bridge(monkeypatch)
    calls = []
    r = leanprint.print_cx("Clean", LEAN, runner=lambda ctx: calls.append(ctx) or 0, wait_load=False)
    assert calls == []
    assert r.status == "refused" and REFUSED in r.cause and str(BRIDGE) in r.cause
    assert list((tmp_places / "bridge").iterdir()) == [], "the scratch must be removed"


def test_plant_print_launch_as_written_passes_the_policy(tmp_places):
    seen = []
    leanprint.print_cx("Clean", LEAN, runner=lambda ctx: seen.append(ctx.argv) or 1, wait_load=False)
    assert len(seen) == 1


@pytest.mark.usefixtures("image")
def test_docker_print_with_bridge_writable_starts_no_container(monkeypatch):
    _plant_bridge(monkeypatch)
    started = []

    def spy(ctx):
        started.append(ctx.container)
        return leanprint.default_runner(ctx)

    r = leanprint.print_cx("Clean", LEAN, runner=spy, wait_load=False)
    assert started == [], f"the launch ran (container {started}): print status {r.status}"
    assert r.status == "refused"
    assert docker_names("glassbox-kc-print") == []


# ---- 4. a mount whose source is a symlink to a trusted directory


@pytest.mark.usefixtures("image")
def test_docker_lean_step_with_a_symlink_to_lean_as_a_writable_source_is_refused():
    p = lean_step_plant('ln -s "$LEAN_DIR" "$SCR/link"', '--mount "$SCR/link" /x scratch-rw')
    out = p.stdout + p.stderr
    assert "MOUNT-REFUSED symlink-source" in out, out
    assert "nosuch.sh" not in out, "the container ran: " + out
    assert docker_names("glassbox-kc-plant") == []


@pytest.mark.usefixtures("image")
def test_docker_lean_step_with_a_symlink_to_lean_even_read_only_is_refused():
    p = lean_step_plant('ln -s "$LEAN_DIR" "$SCR/link"', '--mount "$SCR/link" /x ro')
    assert "MOUNT-REFUSED symlink-source" in p.stdout + p.stderr
    assert "nosuch.sh" not in p.stdout + p.stderr


def test_plant_print_with_a_symlink_source_is_refused(monkeypatch, tmp_places):
    real = leanprint.launch_request

    def planted(container, in_dir, out_dir, lean_dir, limit, module="Clean", scratch_id=None):
        link = Path(out_dir).parent / "link"
        link.symlink_to(BRIDGE, target_is_directory=True)
        r = real(container, in_dir, out_dir, lean_dir, limit, module, scratch_id)
        r["mounts"] = list(r["mounts"]) + [(str(link), "/plant", "ro")]
        return r

    monkeypatch.setattr(leanprint, "launch_request", planted)
    calls = []
    r = leanprint.print_cx("Clean", LEAN, runner=lambda ctx: calls.append(ctx) or 0, wait_load=False)
    assert calls == [] and r.status == "refused" and "MOUNT-REFUSED symlink-source" in r.cause
