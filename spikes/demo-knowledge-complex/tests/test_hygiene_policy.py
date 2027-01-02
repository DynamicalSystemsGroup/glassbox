"""R10's isolation rule as a checked rule, closed by construction (S0/WP25-U9): the one launch policy.

A launch site passes a structured request (name, image, mounts `(source, target, mode)` with mode `ro` or `scratch-rw`,
variables, command), never docker flags. The policy writes the only argument list it knows, or refuses. Pure tests: all under
tmp_path (nothing under the checkout, no docker), so the mutation tool can run them.

Replaces the U9 first version, which parsed docker's flags (`-v`, `--mount`) and was bypassed by the reviewer's plants
(`readonly,readonly=false`, a trailing slash, a quoted source, ...). Each of those plants is a test below that the policy
refuses, or cannot express.
"""

import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from hygiene import mountpolicy

SPIKE = Path(__file__).resolve().parents[1]
POLICY = SPIKE / "hygiene" / "mountpolicy.py"
VOL = "glassbox-skeleton-mathlib"


@pytest.fixture
def world(tmp_path):
    """A package tree (pkg/lean, pkg/bridge) and a run's scratch (scratch/in, scratch/out) beside it, and a foreign dir."""
    pkg, foreign = tmp_path / "pkg", tmp_path / "foreign"
    places = {"lean": tmp_path / "places" / "lean", "bridge": tmp_path / "places" / "bridge"}
    for d in (pkg / "lean", pkg / "bridge", foreign, *places.values()):
        d.mkdir(parents=True)
    sid, path = mountpolicy.scratch_new("lean", places)  # the scratch is made by the policy: no caller names a path
    scratch = Path(path)
    for d in (scratch / "in", scratch / "out"):
        d.mkdir()
    return {"pkg": pkg, "lean": pkg / "lean", "bridge": pkg / "bridge", "scratch": scratch, "sid": sid, "places": places,
            "foreign": foreign, "root": tmp_path}  # fmt: skip


def req(w, *mounts, **kw):
    r = {"name": "glassbox-kc-x-1", "image": "glassbox-skeleton", "mounts": list(mounts), "env": {"KC_MODULE": "Clean"},
         "workdir": "/work", "command": ["sh", "/in/x.sh"]}  # fmt: skip
    r.update(kw)
    return r


def build(w, *mounts, scratch=True, **kw):
    r = req(w, *mounts, **kw)
    r["scratch_id"] = w["sid"] if scratch else None
    return mountpolicy.build_argv(r, roots=[w["pkg"]], places=w["places"])


def refusal(w, *mounts, **kw):
    argv, problems = build(w, *mounts, **kw)
    assert argv is None, argv
    return [p.split(":")[0] for p in problems], problems


def standard(w):
    return [(VOL, "/cache", "ro"), (str(w["lean"]), "/work/lean", "ro"), (str(w["scratch"] / "in"), "/in", "ro"),
            (str(w["scratch"] / "out"), "/out", "scratch-rw")]  # fmt: skip


# ---- what it writes


def test_the_expected_launch_is_written_in_the_one_fixed_form(world):
    w = world
    argv, problems = build(w, *standard(w))
    assert problems == []
    assert argv[:14] == [
        "run", "--rm", "--pull", "never", "--network", "none", "--read-only", "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges", "--tmpfs", "/tmp", "--name",
    ]  # fmt: skip
    assert argv[14] == "glassbox-kc-x-1"
    mounts = [argv[i + 1] for i, a in enumerate(argv) if a == "--mount"]
    assert mounts == [
        f"type=volume,src={VOL},dst=/cache,readonly",
        f"type=bind,src={w['lean']},dst=/work/lean,readonly",
        f"type=bind,src={w['scratch'] / 'in'},dst=/in,readonly",
        f"type=bind,src={w['scratch'] / 'out'},dst=/out",
    ]
    assert argv[-7:] == ["-e", "KC_MODULE=Clean", "-w", "/work", "glassbox-skeleton", "sh", "/in/x.sh"][-7:]
    assert "-v" not in argv and "--volume" not in argv and "--privileged" not in argv


def test_only_the_scratch_mount_is_without_readonly(world):
    w = world
    argv, _ = build(w, *standard(w))
    writable = [argv[i + 1] for i, a in enumerate(argv) if a == "--mount" and "readonly" not in argv[i + 1]]
    assert writable == [f"type=bind,src={w['scratch'] / 'out'},dst=/out"]


def test_no_mounts_and_no_scratch_is_fine(world):
    argv, problems = build(world, scratch=False)
    assert problems == [] and argv[0] == "run"


def test_a_regular_file_source_is_allowed_read_only(world):
    f = world["lean"] / "a.lean"
    f.write_text("x")
    assert build(world, (str(f), "/a.lean", "ro"))[1] == []


# ---- the plants that must be refused


def test_lean_dir_writable_is_refused(world):
    codes, ps = refusal(world, (str(world["lean"]), "/work/lean", "scratch-rw"))
    assert codes == ["MOUNT-REFUSED writable-mount"] and str(world["lean"]) in ps[0]


def test_the_mathlib_volume_is_ro_only(world):
    for mode in ("scratch-rw", "rw", ""):
        codes, _ = refusal(world, (VOL, "/cache", mode))
        assert codes and codes[0] in ("MOUNT-REFUSED writable-mount", "MOUNT-REFUSED mode"), mode
    assert refusal(world, (VOL, "/cache", "scratch-rw"))[0] == ["MOUNT-REFUSED writable-mount"]


def test_another_named_volume_is_refused(world):
    assert refusal(world, ("somebody-elses", "/x", "ro"))[0] == ["MOUNT-REFUSED volume"]


def test_bridge_dir_writable_is_refused(world):
    assert refusal(world, (str(world["bridge"]), "/out", "scratch-rw"))[0] == ["MOUNT-REFUSED writable-mount"]


def test_an_unknown_mode_is_refused_not_read_as_read_only_or_writable(world):
    for mode in ("rw", "readonly", "ro,rw", "RO", "scratch-rw,ro", None):
        assert refusal(world, (str(world["lean"]), "/l", mode))[0] == ["MOUNT-REFUSED mode"], mode


def test_a_source_outside_the_roots_is_refused_even_read_only(world):
    codes, _ = refusal(world, (str(world["foreign"]), "/f", "ro"))
    assert codes == ["MOUNT-REFUSED source-root"]


def test_slash_and_every_ancestor_of_the_repository_are_refused(world):
    repo = SPIKE.parents[1]
    for src in ("/", str(repo.parent), str(repo), str(SPIKE.parent)):
        argv, ps = mountpolicy.build_argv(dict(req(world, (src, "/h", "ro")), scratch_id=world["sid"]), roots=[SPIKE], places=world["places"])
        assert argv is None and ps, src
    assert refusal(world, ("/", "/h", "ro"))[0] == ["MOUNT-REFUSED source-root"]


def test_a_socket_source_is_refused_even_read_only(world, monkeypatch):
    monkeypatch.chdir(world["pkg"])  # a unix socket path must be short: bind by a relative name
    s = socket.socket(socket.AF_UNIX)
    try:
        s.bind("sock")
    except OSError:
        s.close()
        pytest.skip("this sandbox does not allow a unix socket (the fifo test below covers the same rule)")
    try:
        codes, _ = refusal(world, (str(world["pkg"] / "sock"), "/var/run/docker.sock", "ro"))
    finally:
        s.close()
    assert codes == ["MOUNT-REFUSED source-type"]


def test_a_fifo_source_is_refused_even_read_only(world):
    fifo = world["pkg"] / "pipe"
    os.mkfifo(fifo)
    assert refusal(world, (str(fifo), "/p", "ro"))[0] == ["MOUNT-REFUSED source-type"]


def test_a_source_that_does_not_exist_is_refused(world):
    assert refusal(world, (str(world["pkg"] / "nope"), "/n", "ro"))[0] == ["MOUNT-REFUSED source"]


@pytest.mark.parametrize("mode", ["ro", "scratch-rw"])
def test_a_symlink_source_to_a_trusted_dir_is_refused_in_any_mode(world, mode):
    w = world
    link = w["scratch"] / "link"
    link.symlink_to(w["lean"], target_is_directory=True)
    codes, ps = refusal(w, (str(link), "/x", mode))
    assert codes == ["MOUNT-REFUSED symlink-source"] and str(link) in ps[0]


def test_a_symlink_with_a_trailing_slash_is_refused(world):
    w = world
    link = w["scratch"] / "link"
    link.symlink_to(w["lean"], target_is_directory=True)
    for src in (f"{link}/", f"{link}//", f"{link}/."):
        assert refusal(w, (src, "/x", "ro"))[0] == ["MOUNT-REFUSED symlink-source"], src


def test_a_symlinked_parent_and_a_dotdot_through_one_are_refused(world):
    w = world
    (w["scratch"] / "viaparent").symlink_to(w["root"], target_is_directory=True)
    assert refusal(w, (str(w["scratch"] / "viaparent" / "pkg" / "lean"), "/x", "ro"))[0] == ["MOUNT-REFUSED symlink-source"]
    assert refusal(w, (f"{w['scratch']}/viaparent/../pkg/lean", "/x", "ro"))[0] == ["MOUNT-REFUSED symlink-source"]


def test_a_symlink_inside_the_scratch_pointing_out_is_refused(world):
    w = world
    (w["scratch"] / "out" / "d").symlink_to(w["lean"], target_is_directory=True)
    assert refusal(w, (str(w["scratch"] / "out" / "d"), "/x", "scratch-rw"))[0] == ["MOUNT-REFUSED symlink-source"]


def test_a_scratch_rw_source_must_be_inside_the_scratch_by_real_path(world):
    w = world
    sibling = w["pkg"] / "scratch2"  # inside the package tree, a prefix-sibling of nothing: not the scratch
    sibling.mkdir()
    assert refusal(w, (str(sibling), "/o", "scratch-rw"))[0] == ["MOUNT-REFUSED writable-mount"]
    assert refusal(w, (str(w["root"]), "/o", "scratch-rw"))[0] == ["MOUNT-REFUSED source-root", "MOUNT-REFUSED writable-mount"]
    assert refusal(w, (f"{w['scratch']}/out/../../../../pkg/lean", "/o", "scratch-rw"))[0] == ["MOUNT-REFUSED writable-mount"]


def test_the_scratch_itself_and_a_directory_in_it_can_be_writable(world):
    w = world
    assert build(w, (str(w["scratch"]), "/o", "scratch-rw"))[1] == []
    assert build(w, (str(w["scratch"] / "out"), "/o", "scratch-rw"))[1] == []


def test_a_scratch_rw_mount_with_no_scratch_is_refused(world):
    w = world
    assert refusal(w, (str(w["scratch"] / "out"), "/o", "scratch-rw"), scratch=False)[0][-1] == "MOUNT-REFUSED writable-mount"


# ---- a value that would add --mount options, and the readonly plants


@pytest.mark.parametrize(
    "target",
    ["/x,readonly=false", "/x,readonly,readonly=false", "/x,ro,ro=false", "/x readonly", "/x\"", "/x=y", "x", "/x/../y"],
)  # fmt: skip
def test_a_target_cannot_carry_mount_options(world, target):
    assert refusal(world, (str(world["lean"]), target, "ro"))[0] == ["MOUNT-REFUSED target"]


@pytest.mark.parametrize("c", [",", '"', "'", "\n", "=", "\0"])
def test_a_source_holding_an_option_character_is_refused(world, c):
    w = world
    d = w["pkg"] / f"a{c.replace(chr(0), 'Z')}b"
    if c != "\0":
        d.mkdir()
    src = str(d) if c != "\0" else str(w["pkg"]) + "/a\0b"
    assert refusal(w, (src, "/x", "ro"))[0] == ["MOUNT-REFUSED source"]


def test_the_reviewers_readonly_plants_cannot_be_expressed(world):
    w = world
    # the request has no field in which "readonly,readonly=false" could be written: as a mode, a target or a source it is refused
    for spelling in ("readonly,readonly=false", "readonly=false,readonly", "ro,ro=false", "ro=false,ro"):
        assert refusal(w, (str(w["lean"]), "/x", spelling))[0] == ["MOUNT-REFUSED mode"]
        assert refusal(w, (str(w["lean"]), "/x," + spelling, "ro"))[0] == ["MOUNT-REFUSED target"]
        assert refusal(w, (str(w["lean"]) + "," + spelling, "/x", "ro"))[0] == ["MOUNT-REFUSED source"]


def test_a_quoted_source_is_refused(world):
    link = world["scratch"] / "link"
    link.symlink_to(world["lean"], target_is_directory=True)
    assert refusal(world, (f'"source={link}"', "/x", "ro"))[0] == ["MOUNT-REFUSED source"]
    assert refusal(world, (f'"{link}"', "/x", "ro"))[0] == ["MOUNT-REFUSED source"]  # not absolute: read as a volume name


# ---- raw flags and the other fields


@pytest.mark.parametrize(
    "flag",
    ["--cap-add=SYS_ADMIN", "--cap-add", "--security-opt", "--pid=host", "--ipc=host", "--userns=host", "--uts=host",
     "--cgroupns=host", "--network", "bridge", "--net=host", "--privileged", "--volumes-from", "--device", "-v", "--mount"],
)  # fmt: skip
def test_a_raw_flag_from_a_caller_is_refused(world, flag):
    codes, ps = refusal(world, raw=[flag])
    assert codes == ["MOUNT-REFUSED raw-flag"] and flag in ps[0]


def test_name_image_env_workdir_and_command_are_closed(world):
    for kw in (
        {"name": "other-1"}, {"name": "glassbox-x y"}, {"name": "glassbox-x,y"}, {"image": "-v"}, {"image": "a b"},
        {"image": ""}, {"env": {"1bad": "x"}}, {"env": {"A=B": "x"}}, {"env": {"A": "x\0"}}, {"workdir": "work"},
        {"workdir": "/a b"}, {"command": ["a", "b\0"]},
    ):  # fmt: skip
        argv, ps = build(world, **kw)
        assert argv is None and ps, kw


def test_every_problem_is_reported_not_only_the_first(world):
    w = world
    codes, _ = refusal(w, (str(w["lean"]), "/a", "scratch-rw"), (str(w["bridge"]), "/b", "scratch-rw"), (VOL, "/c", "scratch-rw"))
    assert codes == ["MOUNT-REFUSED writable-mount"] * 3


# ---- the command line the shell steps run: same function, NUL-separated output, nothing on stdout when refused


def cli(args, w=None):
    """Run the policy; with w, the scratch id is named and the scratch places are the test's own (KC_POLICY_PLACES_ROOT)."""
    cmd = [sys.executable, "-I", str(POLICY)]
    env = dict(os.environ)
    if w is not None:
        cmd += ["--scratch-id", w["sid"]]
        env["KC_POLICY_PLACES_ROOT"] = str(w["root"] / "places")
    return subprocess.run(cmd + args, capture_output=True, text=True, env=env)


def cli_args(w, mounts, extra=()):
    a = ["--name", "glassbox-kc-x-1", "--image", "glassbox-skeleton", "--workdir", "/work", "--env", "KC_MODULE=Clean"]
    for m in mounts:
        a += ["--mount", *m]
    return a + list(extra) + ["--", "sh", "/in/x.sh"]


def test_the_command_line_writes_what_the_function_writes(world):
    w = world
    mounts = [(VOL, "/cache", "ro"), (str(SPIKE / "lean"), "/work/lean", "ro"), (str(w["scratch"] / "out"), "/out", "scratch-rw")]
    rid = mountpolicy.run_new()  # F6 (U7): every launch is labelled with a run id; both sides name the same one
    p = cli(["--run-id", rid] + cli_args(w, mounts), w)
    assert p.returncode == 0 and p.stderr == ""
    want, _ = mountpolicy.build_argv(dict(req(w, *mounts), scratch_id=w["sid"], run_id=rid), places=w["places"])
    assert p.stdout.split("\0")[:-1] == want


def test_the_command_line_refuses_with_nothing_on_stdout(world):
    w = world
    for mounts, extra in (
        ([(str(SPIKE / "lean"), "/work/lean", "scratch-rw")], []),
        ([(str(SPIKE / "bridge"), "/out", "scratch-rw")], []),
        ([(VOL, "/cache", "scratch-rw")], []),
        ([], ["--network", "bridge"]),
        ([], ["--cap-add=ALL"]),
        ([], ["--pid=host"]),
        ([], ["-v", f"{SPIKE / 'lean'}:/x"]),
    ):
        p = cli(cli_args(w, mounts, extra), w)
        assert p.returncode == 1 and p.stdout == "" and p.stderr.startswith("MOUNT-REFUSED"), (mounts, extra, p.stderr)


def test_the_command_line_never_runs_the_command_it_is_given(world, tmp_path):
    marker = tmp_path / "ran"
    a = ["--name", "glassbox-kc-x-1", "--image", "img", "--", "sh", "-c", f"touch {marker}"]
    assert cli(a).returncode == 0 and not marker.exists()


def test_the_command_line_refuses_a_missing_name_and_an_unknown_option(world):
    assert cli(["--image", "img", "--", "true"]).returncode == 1
    p = cli(["--name", "glassbox-a", "--image", "img", "--bogus", "--", "true"])
    assert p.returncode == 1 and "raw-flag" in p.stderr
