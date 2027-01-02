"""R10's isolation rule as a checked rule (S0/WP25-U3c): the one mount policy every container launch goes through.

Pure tests: everything is built under tmp_path (nothing under the checkout, no docker), so the mutation tool can run them.
The rule: a `-v` / `--volume` / `--mount` that is writable is refused unless its source is the run's own scratch directory
(or inside it, by real path); a source that is a symlink is refused whatever its mode; the Mathlib volume and the package's
source directories are therefore refused unless `:ro`.
"""

import subprocess
import sys
from pathlib import Path

import pytest

from hygiene import mountpolicy

SPIKE = Path(__file__).resolve().parents[1]
POLICY = SPIKE / "hygiene" / "mountpolicy.py"
HEAD = ["docker", "run", "--rm", "--name", "glassbox-kc-x-1", "--pull", "never", "--network", "none"]


def argv(*vols, extra=()):
    a = list(HEAD)
    for v in vols:
        a += ["-v", v]
    return a + list(extra) + ["glassbox-skeleton", "sh", "/in/x.sh"]


@pytest.fixture
def world(tmp_path):
    """A trusted source tree, and a run's scratch (with in/ and out/) beside it."""
    lean = tmp_path / "lean"
    bridge = tmp_path / "bridge"
    scratch = tmp_path / "scratch"
    for d in (lean, bridge, scratch / "in", scratch / "out"):
        d.mkdir(parents=True)
    return {"lean": lean, "bridge": bridge, "scratch": scratch, "root": tmp_path}


def problems(world, *vols, extra=(), scratch=True):
    return mountpolicy.check_docker_args(argv(*vols, extra=extra), world["scratch"] if scratch else None)


def codes(ps):
    return [p.split(":")[0] for p in ps]


def test_the_expected_launch_is_accepted(world):
    w = world
    ps = problems(
        w,
        "glassbox-skeleton-mathlib:/cache:ro",
        f"{w['lean']}:/work/lean:ro",
        f"{w['scratch'] / 'in'}:/in:ro",
        f"{w['scratch'] / 'out'}:/out",
    )
    assert ps == []


def test_a_launch_with_no_mount_and_no_scratch_is_accepted(world):
    assert problems(world, scratch=False) == []


def test_lean_dir_writable_is_refused_and_named(world):
    ps = problems(world, f"{world['lean']}:/work/lean")
    assert codes(ps) == ["MOUNT-REFUSED writable-mount"]
    assert str(world["lean"]) in ps[0]


def test_the_mathlib_volume_without_ro_is_refused(world):
    ps = problems(world, "glassbox-skeleton-mathlib:/cache")
    assert codes(ps) == ["MOUNT-REFUSED writable-mount"]
    assert "glassbox-skeleton-mathlib" in ps[0]


def test_the_mathlib_volume_explicitly_rw_is_refused(world):
    assert codes(problems(world, "glassbox-skeleton-mathlib:/cache:rw")) == ["MOUNT-REFUSED writable-mount"]


def test_bridge_dir_writable_is_refused(world):
    assert codes(problems(world, f"{world['bridge']}:/out")) == ["MOUNT-REFUSED writable-mount"]


def test_a_writable_mount_is_refused_when_no_scratch_is_named(world):
    assert codes(problems(world, f"{world['scratch'] / 'out'}:/out", scratch=False)) == ["MOUNT-REFUSED writable-mount"]


def test_the_scratch_parent_and_a_prefix_sibling_are_not_the_scratch(world):
    w = world
    sibling = w["root"] / "scratch2"
    sibling.mkdir()
    assert codes(problems(w, f"{w['root']}:/out")) == ["MOUNT-REFUSED writable-mount"]
    assert codes(problems(w, f"{sibling}:/out")) == ["MOUNT-REFUSED writable-mount"]


def test_dotdot_out_of_the_scratch_is_refused(world):
    w = world
    assert codes(problems(w, f"{w['scratch']}/out/../../lean:/out")) == ["MOUNT-REFUSED writable-mount"]


def test_the_scratch_itself_and_a_directory_inside_it_are_writable(world):
    w = world
    assert problems(w, f"{w['scratch']}:/out") == []
    assert problems(w, f"{w['scratch'] / 'out'}:/out:rw") == []


@pytest.mark.parametrize("mode", ["ro", "rw", ""])
def test_a_symlink_source_to_a_trusted_dir_is_refused_in_any_mode(world, mode):
    w = world
    link = w["scratch"] / "link"
    link.symlink_to(w["lean"], target_is_directory=True)
    spec = f"{link}:/x" + (f":{mode}" if mode else "")
    ps = problems(w, spec)
    assert "MOUNT-REFUSED symlink-source" in codes(ps)
    assert str(link) in " ".join(ps)


def test_a_symlink_outside_the_scratch_is_refused_even_read_only(world):
    w = world
    link = w["root"] / "alias"
    link.symlink_to(w["lean"], target_is_directory=True)
    assert "MOUNT-REFUSED symlink-source" in codes(problems(w, f"{link}:/work/lean:ro"))


def test_a_scratch_that_is_a_symlink_is_refused(world, tmp_path):
    w = world
    link = tmp_path / "linked-scratch"
    link.symlink_to(w["lean"], target_is_directory=True)
    ps = mountpolicy.check_docker_args(argv(f"{link}:/out"), link)
    assert "MOUNT-REFUSED bad-scratch" in codes(ps)


def test_a_scratch_that_does_not_exist_is_refused(world, tmp_path):
    ps = mountpolicy.check_docker_args(argv(f"{tmp_path / 'nope'}:/out"), tmp_path / "nope")
    assert "MOUNT-REFUSED bad-scratch" in codes(ps)


def test_a_symlink_inside_the_scratch_to_outside_is_refused_by_real_path(world):
    w = world
    # a source reached THROUGH a symlinked parent leaves the scratch by real path
    (w["scratch"] / "viaparent").symlink_to(w["root"], target_is_directory=True)
    ps = problems(w, f"{w['scratch'] / 'viaparent' / 'lean'}:/out")
    assert "MOUNT-REFUSED writable-mount" in codes(ps)


def test_read_only_spellings_are_accepted(world):
    w = world
    for spec in (f"{w['lean']}:/l:ro", f"{w['lean']}:/l:readonly", f"{w['lean']}:/l:ro,z", "vol:/c:ro"):
        assert problems(w, spec) == [], spec


def test_ro_and_rw_together_is_refused(world):
    assert codes(problems(world, f"{world['lean']}:/l:ro,rw")) == ["MOUNT-REFUSED writable-mount"]


def test_volume_flag_spellings_are_all_seen(world):
    w = world
    lean = str(w["lean"])
    for a in (
        HEAD + [f"--volume={lean}:/l", "img"],
        HEAD + ["--volume", f"{lean}:/l", "img"],
        HEAD + [f"-v{lean}:/l", "img"],
        HEAD + [f"-v={lean}:/l", "img"],
        HEAD + ["-itv", f"{lean}:/l", "img"],
    ):
        assert codes(mountpolicy.check_docker_args(a, w["scratch"])) == ["MOUNT-REFUSED writable-mount"], a


def test_mount_flag_forms(world):
    w = world
    lean = str(w["lean"])
    bad = [
        f"type=bind,src={lean},dst=/l",
        f"type=bind,source={lean},target=/l,readonly=false",
        f"source={lean},target=/l",
        "type=volume,src=glassbox-skeleton-mathlib,dst=/cache",
    ]
    good = [
        f"type=bind,src={lean},dst=/l,readonly",
        f"type=bind,source={lean},target=/l,ro=true",
        f"type=bind,src={lean},dst=/l,readonly=1",
        "type=volume,src=glassbox-skeleton-mathlib,dst=/cache,ro",
        "type=tmpfs,dst=/tmp",
        f"type=bind,src={w['scratch'] / 'out'},dst=/out",
    ]
    for m in bad:
        for a in (HEAD + ["--mount", m, "img"], HEAD + [f"--mount={m}", "img"]):
            assert codes(mountpolicy.check_docker_args(a, w["scratch"])) == ["MOUNT-REFUSED writable-mount"], a
    for m in good:
        assert mountpolicy.check_docker_args(HEAD + ["--mount", m, "img"], w["scratch"]) == [], m


def test_a_mount_of_an_unknown_type_is_refused(world):
    ps = mountpolicy.check_docker_args(HEAD + ["--mount", "type=npipe,src=a,dst=b", "img"], world["scratch"])
    assert codes(ps) == ["MOUNT-REFUSED mount-type"]


def test_an_anonymous_volume_is_writable_and_refused(world):
    assert codes(problems(world, "/data")) == ["MOUNT-REFUSED writable-mount"]


@pytest.mark.parametrize(
    "flag, code",
    [(["--privileged"], "privileged"), (["--volumes-from", "other"], "volumes-from"), (["--device", "/dev/x"], "device"),
     (["--volumes-from=other"], "volumes-from"), (["--device=/dev/x"], "device")],
)  # fmt: skip
def test_flags_that_reach_trusted_state_another_way_are_refused(world, flag, code):
    assert codes(problems(world, extra=flag)) == [f"MOUNT-REFUSED {code}"]


def test_every_problem_is_reported_not_only_the_first(world):
    w = world
    ps = problems(w, f"{w['lean']}:/work/lean", f"{w['bridge']}:/b", "glassbox-skeleton-mathlib:/cache")
    assert codes(ps) == ["MOUNT-REFUSED writable-mount"] * 3


def test_the_real_print_launch_is_accepted_and_the_bridge_plant_is_not(world):
    from bridge import leanprint

    w = world
    ok = leanprint.docker_argv("glassbox-kc-print-1-1", w["scratch"] / "in", w["scratch"] / "out", w["lean"], 60)
    assert mountpolicy.check_docker_args(ok, w["scratch"]) == []
    bad = leanprint.docker_argv("glassbox-kc-print-1-1", w["scratch"] / "in", w["bridge"], w["lean"], 60)
    assert codes(mountpolicy.check_docker_args(bad, w["scratch"])) == ["MOUNT-REFUSED writable-mount"]


# ---- the command line the shell call sites use: it must agree with the function, on every case


def _cli(args, scratch):
    cmd = [sys.executable, "-I", str(POLICY)]
    if scratch is not None:
        cmd += ["--scratch", str(scratch)]
    return subprocess.run(cmd + ["--"] + args, capture_output=True, text=True)


def test_the_command_line_agrees_with_the_function(world):
    w = world
    cases = [
        argv(f"{w['scratch'] / 'out'}:/out", "glassbox-skeleton-mathlib:/cache:ro"),
        argv(f"{w['lean']}:/work/lean"),
        argv("glassbox-skeleton-mathlib:/cache"),
        argv(f"{w['bridge']}:/out:ro"),
        argv(f"{w['lean']}:/l", extra=["--privileged"]),
    ]
    for a in cases:
        want = mountpolicy.check_docker_args(a, w["scratch"])
        p = _cli(a, w["scratch"])
        assert (p.returncode == 0) == (want == []), (a, p.stderr)
        assert p.stderr.strip().splitlines() == want
        assert p.stdout == ""


def test_the_command_line_without_a_scratch_agrees_too(world):
    a = argv(f"{world['lean']}:/work/lean")
    p = _cli(a, None)
    assert p.returncode == 1 and p.stderr.startswith("MOUNT-REFUSED writable-mount")
    assert _cli(argv("vol:/c:ro"), None).returncode == 0


def test_the_command_line_never_runs_the_command_it_checks(world, tmp_path):
    marker = tmp_path / "ran"
    p = _cli(["sh", "-c", f"touch {marker}", "-v", f"{world['lean']}:/x"], world["scratch"])
    assert p.returncode == 1 and not marker.exists()
