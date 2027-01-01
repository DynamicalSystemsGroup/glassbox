"""THROWAWAY SPIKE (S0/WP23-U3): tests for the narrow-trust-check fixes: version pins, read cap, refused logs, waiting for a killed
container, clearing salvage/. No Lean or docker is started (docker is faked where needed)."""

import json
import os
import pathlib
import sys
import types

import pytest

RECON = pathlib.Path(__file__).resolve().parent.parent
SPIKE = RECON.parent
sys.path.insert(0, str(RECON))
sys.path.insert(0, str(SPIKE / "reflect"))

import roundtrip

GOOD = {
    "lean": "Lean (version 4.37.0, aarch64-unknown-linux-gnu, commit 8ace68f13a4e75a6379035dc8cb6366221ca8c1d, Release)",
    "mathlib_rev": "b19a33db3379b26e9dd8e640ee93c4f0548fca0a",
}


def test_the_pins_are_read_from_the_spikes_own_pin_files_not_hard_coded():
    pins = roundtrip.expected_pins()
    toolchain = (SPIKE / "lean" / "lean-toolchain").read_text()
    manifest = json.loads((SPIKE / "lean" / "lake-manifest.json").read_text())
    rev = next(p["rev"] for p in manifest["packages"] if p["name"] == "mathlib")
    assert pins == {"lean": toolchain.strip().rsplit(":v", 1)[1], "mathlib_rev": rev}
    source = (RECON / "roundtrip.py").read_text()
    assert "4.37.0" not in source and rev[:8] not in source


def test_matching_versions_pass_the_check():
    assert roundtrip.check_versions(GOOD, roundtrip.expected_pins()) is None


@pytest.mark.parametrize(
    "bad",
    [
        {"lean": "FORGED-VERSION", "mathlib_rev": GOOD["mathlib_rev"]},
        {
            "lean": GOOD["lean"].replace("4.37.0", "4.36.0"),
            "mathlib_rev": GOOD["mathlib_rev"],
        },
        {"lean": GOOD["lean"], "mathlib_rev": "deadbeef" * 5},
        {"lean": None, "mathlib_rev": None},
        {"lean": GOOD["lean"], "mathlib_rev": GOOD["mathlib_rev"] + "0"},
    ],
)
def test_a_version_that_is_not_the_pin_is_a_problem(bad):
    assert roundtrip.check_versions(bad, roundtrip.expected_pins())


def test_a_version_problem_never_masks_a_rejection():
    results = [
        {"name": "a", "result": "accepted", "axioms": [], "detail": ""},
        {
            "name": "b",
            "result": "rejected",
            "axioms": None,
            "detail": "error at line 3",
        },
        {
            "name": "c",
            "result": "rejected (axiom outside the allowlist: cheat)",
            "axioms": ["cheat"],
            "detail": "",
        },
    ]
    out = roundtrip.apply_version_problem(results, "lean version is FORGED")
    assert out[0]["result"].startswith("no result (version mismatch")
    assert out[1]["result"] == "rejected" and out[2]["result"].startswith(
        "rejected (axiom"
    )
    assert roundtrip.verdict_of(out, True) == "fail"
    only_accepted = roundtrip.apply_version_problem(results[:1], "x")
    assert roundtrip.verdict_of(only_accepted, True) == "no result"
    assert roundtrip.apply_version_problem(results, None) == results


def test_safe_read_refuses_a_file_over_the_cap(tmp_path):
    (tmp_path / "big").write_bytes(b"x" * 100)
    assert roundtrip._safe_read(tmp_path, "big", limit=100) == b"x" * 100
    with pytest.raises(roundtrip.Unsafe, match="exceeds"):
        roundtrip._safe_read(tmp_path, "big", limit=99)


def test_publish_reports_what_it_refused(tmp_path):
    scratch, dest = tmp_path / "s", tmp_path / "d"
    scratch.mkdir()
    dest.mkdir()
    (scratch / "ok.txt").write_bytes(b"fine")
    (scratch / "big.txt").write_bytes(b"x" * 10)
    os.symlink(tmp_path / "nowhere", scratch / "bad.txt")
    assert roundtrip._publish(scratch, "ok.txt", dest) is None
    assert roundtrip._publish(scratch, "absent.txt", dest) is None
    assert "symlink" in roundtrip._publish(scratch, "bad.txt", dest)
    assert "exceeds" in roundtrip._publish(scratch, "big.txt", dest, limit=5)
    assert not (dest / "bad.txt").exists() and not (dest / "big.txt").exists()


def test_clear_dir_removes_a_directory_and_a_symlink_without_following(tmp_path):
    victim = tmp_path / "victim"
    victim.mkdir()
    (victim / "keep").write_text("x")
    (tmp_path / "d").mkdir()
    (tmp_path / "d" / "f").write_text("y")
    roundtrip._clear_dir(tmp_path / "d")
    assert not (tmp_path / "d").exists()
    os.symlink(victim, tmp_path / "salvage")
    roundtrip._clear_dir(tmp_path / "salvage")
    assert not (tmp_path / "salvage").exists() and (victim / "keep").read_text() == "x"


def test_wait_gone_waits_until_docker_no_longer_lists_the_container(monkeypatch):
    calls = []
    answers = iter(["glassbox-wp23-roundtrip-1\n", "glassbox-wp23-roundtrip-1\n", ""])

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        return types.SimpleNamespace(returncode=0, stdout=next(answers), stderr="")

    monkeypatch.setattr(roundtrip.subprocess, "run", fake_run)
    monkeypatch.setattr(roundtrip.time, "sleep", lambda s: None)
    assert roundtrip._wait_gone("glassbox-wp23-roundtrip-1", limit_s=30) is True
    assert len(calls) == 3


def test_wait_gone_gives_up_and_says_so(monkeypatch):
    monkeypatch.setattr(
        roundtrip.subprocess,
        "run",
        lambda cmd, **k: types.SimpleNamespace(
            returncode=0, stdout="glassbox-wp23-roundtrip-1\n", stderr=""
        ),
    )
    monkeypatch.setattr(roundtrip.time, "sleep", lambda s: None)
    assert roundtrip._wait_gone("glassbox-wp23-roundtrip-1", limit_s=4) is False


def test_the_container_mounts_only_the_inside_directory():
    source = (RECON / "roundtrip.py").read_text()
    assert "/work/reconstruct/inside:ro" in source
    assert "{recon_dir}:/work/reconstruct:ro" not in source
