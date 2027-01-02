"""Finding A (S0/WP25-U9): no caller names the scratch. The policy makes it (`scratch-new PLACE`: a fresh `.scratch.policy.*`
directory in a place the policy knows, with a marker), and a request names it only by an id in a closed alphabet, which the
policy turns back into a path itself and checks. `--scratch <path>` is a raw flag, refused like any other.

Pure tests (tmp_path; the places are redirected with KC_POLICY_PLACES_ROOT or the `places` argument).
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from hygiene import mountpolicy

SPIKE = Path(__file__).resolve().parents[1]
POLICY = SPIKE / "hygiene" / "mountpolicy.py"


@pytest.fixture
def env(tmp_path):
    places = {"lean": tmp_path / "places" / "lean", "bridge": tmp_path / "places" / "bridge"}
    for p in places.values():
        p.mkdir(parents=True)
    return {"places": places, "root": tmp_path, "env": dict(os.environ, KC_POLICY_PLACES_ROOT=str(tmp_path / "places"))}


def run(env, args):
    return subprocess.run([sys.executable, "-I", str(POLICY), *args], capture_output=True, text=True, env=env["env"])


def request(scratch_id, *mounts):
    return {"name": "glassbox-kc-x-1", "image": "img", "mounts": list(mounts), "env": {}, "workdir": None, "command": ["true"],
            "scratch_id": scratch_id}  # fmt: skip


def launch(env, scratch_id, *mounts):
    return mountpolicy.build_argv(request(scratch_id, *mounts), roots=[SPIKE], places=env["places"])


def test_the_reviewers_plant_a_caller_supplied_scratch_is_refused_and_nothing_is_written(env):
    """`--scratch <package root>` with lean/ as scratch-rw: the accepted case at 6b6dce1. Now --scratch is a raw flag."""
    p = run(env, ["--scratch", str(SPIKE), "--name", "glassbox-kc-x-1", "--image", "img",
                  "--mount", str(SPIKE / "lean"), "/work/lean", "scratch-rw", "--", "true"])  # fmt: skip
    assert p.returncode == 1 and p.stdout == ""
    assert "MOUNT-REFUSED raw-flag" in p.stderr and "--scratch" in p.stderr


def test_a_scratch_path_given_in_a_request_is_not_a_field_the_policy_reads(env):
    argv, ps = mountpolicy.build_argv(dict(request(None, (str(SPIKE / "lean"), "/l", "scratch-rw")), scratch=str(SPIKE)), roots=[SPIKE],
                                      places=env["places"])  # fmt: skip
    assert argv is None and ps == [p for p in ps if p.startswith("MOUNT-REFUSED writable-mount")] and ps


def test_scratch_new_makes_a_fresh_directory_with_a_marker_and_prints_id_and_path(env):
    p = run(env, ["scratch-new", "lean"])
    assert p.returncode == 0, p.stderr
    sid, path = p.stdout.rstrip("\n").split("\n")
    d = Path(path)
    assert d.is_dir() and not d.is_symlink() and d.parent == env["places"]["lean"]
    assert d.name.startswith(".scratch.policy.") and sid == "lean." + d.name[len(".scratch.policy."):]
    assert (d / ".policy-scratch-id").read_text() == sid
    assert [p.name for p in d.iterdir()] == [".policy-scratch-id"]
    assert oct(d.stat().st_mode & 0o777) == oct(0o700)


def test_scratch_new_refuses_a_place_it_does_not_know_and_an_empty_one(env):
    for place in ("other", "../x", "", "lean/x", "/"):
        p = run(env, ["scratch-new", place])
        assert p.returncode == 1 and p.stdout == "" and "MOUNT-REFUSED place" in p.stderr, place


def test_a_policy_made_scratch_allows_scratch_rw_inside_it_and_nothing_else(env):
    sid, path = mountpolicy.scratch_new("lean", env["places"])
    out = Path(path) / "out"
    out.mkdir()
    argv, ps = launch(env, sid, (str(out), "/out", "scratch-rw"))
    assert ps == [] and f"type=bind,src={out},dst=/out" in argv
    argv, ps = launch(env, sid, (str(SPIKE / "lean"), "/l", "scratch-rw"))
    assert argv is None and ps[0].startswith("MOUNT-REFUSED writable-mount")


@pytest.mark.parametrize(
    "sid",
    ["", "lean", "lean.", "other.abcdef12", "../lean.abcdef12", "lean.abc/def", "lean.abcdef12\n", "lean.ab", "lean.abcdef12 ", "lean.nosuchdir1",
     "LEAN.abcdef12"],
)  # fmt: skip
def test_an_id_that_does_not_resolve_to_a_policy_made_scratch_is_refused(env, sid):
    argv, ps = launch(env, sid)
    assert argv is None and ps[0].startswith("MOUNT-REFUSED bad-scratch"), ps


def test_an_id_for_a_directory_the_policy_did_not_make_is_refused(env):
    d = env["places"]["lean"] / ".scratch.policy.handmad1"
    d.mkdir()  # right name, but no marker: not made by the policy
    assert launch(env, "lean.handmad1")[1][0].startswith("MOUNT-REFUSED bad-scratch")
    (d / ".policy-scratch-id").write_text("lean.someothr")  # a marker for another id
    assert launch(env, "lean.handmad1")[1][0].startswith("MOUNT-REFUSED bad-scratch")
    (d / ".policy-scratch-id").write_text("lean.handmad1")  # a matching marker is what scratch-new writes: accepted
    assert launch(env, "lean.handmad1")[1] == []


def test_an_id_outside_the_alphabet_is_refused_even_if_a_marked_directory_exists(env):
    for suffix in ("ab", "abcdefghi", "ab-defgh"):  # a directory and a matching marker exist, but the id is not of the closed form
        d = env["places"]["lean"] / f".scratch.policy.{suffix}"
        d.mkdir()
        (d / ".policy-scratch-id").write_text(f"lean.{suffix}")
        assert launch(env, f"lean.{suffix}")[1][0].startswith("MOUNT-REFUSED bad-scratch"), suffix


def test_a_policy_scratch_replaced_by_a_symlink_is_refused(env):
    sid, path = mountpolicy.scratch_new("lean", env["places"])
    target = env["root"] / "elsewhere"
    target.mkdir()
    (target / ".policy-scratch-id").write_text(sid)
    os.rename(path, str(path) + ".moved")
    os.symlink(target, path, target_is_directory=True)
    argv, ps = launch(env, sid)
    assert argv is None and ps[0].startswith("MOUNT-REFUSED bad-scratch")


def test_a_scratch_under_a_symlinked_place_is_refused(env):
    real = env["root"] / "real-places-lean"
    real.mkdir()
    env["places"]["lean"].rmdir()
    os.symlink(real, env["places"]["lean"], target_is_directory=True)
    (real / ".scratch.policy.abcdef12").mkdir()
    (real / ".scratch.policy.abcdef12" / ".policy-scratch-id").write_text("lean.abcdef12")
    assert launch(env, "lean.abcdef12")[1][0].startswith("MOUNT-REFUSED bad-scratch")


def test_a_scratch_id_is_only_for_the_place_it_names(env):
    sid, _ = mountpolicy.scratch_new("lean", env["places"])
    swapped = "bridge." + sid.split(".", 1)[1]
    assert launch(env, swapped)[1][0].startswith("MOUNT-REFUSED bad-scratch")


def test_two_scratches_are_different_directories(env):
    a, pa = mountpolicy.scratch_new("lean", env["places"])
    b, pb = mountpolicy.scratch_new("lean", env["places"])
    assert a != b and pa != pb
