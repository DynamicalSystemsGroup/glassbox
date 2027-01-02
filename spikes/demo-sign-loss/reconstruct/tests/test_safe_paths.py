"""THROWAWAY SPIKE (S0/WP23-U3): tests for the scratch-directory checks (symlink hardening). No Lean or docker is started."""

import os
import pathlib
import sys

import pytest

RECON = pathlib.Path(__file__).resolve().parent.parent
SPIKE = RECON.parent
sys.path.insert(0, str(RECON))
sys.path.insert(0, str(SPIKE / "reflect"))

import roundtrip


def test_a_regular_file_inside_scratch_is_read(tmp_path):
    (tmp_path / "a.txt").write_bytes(b"hello")
    assert roundtrip._safe_read(tmp_path, "a.txt") == b"hello"
    assert roundtrip._safe_read(tmp_path, "absent.txt") is None


def test_a_symlink_is_refused_not_followed(tmp_path):
    outside = tmp_path / "outside" / "secret"
    outside.parent.mkdir()
    outside.write_bytes(b"SECRET")
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    os.symlink(outside, scratch / "lean1.rc")
    with pytest.raises(roundtrip.Unsafe):
        roundtrip._safe_read(scratch, "lean1.rc")


def test_a_symlinked_directory_component_is_refused(tmp_path):
    other = tmp_path / "other"
    (other).mkdir()
    (other / "Roundtrip.olean").write_bytes(b"x")
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    os.symlink(other, scratch / "build")
    with pytest.raises(roundtrip.Unsafe):
        roundtrip._safe_read(scratch, "build/Roundtrip.olean")


def test_a_directory_or_fifo_in_place_of_a_file_is_refused(tmp_path):
    (tmp_path / "lean1.rc").mkdir()
    with pytest.raises(roundtrip.Unsafe):
        roundtrip._safe_read(tmp_path, "lean1.rc")


def test_publish_copies_a_regular_file_and_skips_a_link(tmp_path):
    scratch, dest = tmp_path / "s", tmp_path / "d"
    scratch.mkdir()
    dest.mkdir()
    (scratch / "ok.txt").write_bytes(b"fine")
    os.symlink(tmp_path / "nowhere", scratch / "bad.txt")
    roundtrip._publish(scratch, "ok.txt", dest)
    roundtrip._publish(scratch, "bad.txt", dest)
    assert (dest / "ok.txt").read_bytes() == b"fine"
    assert not (dest / "bad.txt").exists() and not (dest / "bad.txt").is_symlink()


def test_write_file_replaces_a_symlink_and_never_writes_through_it(tmp_path):
    sentinel = tmp_path / "sentinel"
    sentinel.write_bytes(b"SENTINEL")
    target = tmp_path / "roundtrip.json"
    os.symlink(sentinel, target)
    roundtrip._write_file(target, "new content")
    assert sentinel.read_bytes() == b"SENTINEL"
    assert not target.is_symlink() and target.read_bytes() == b"new content"


def test_new_scratch_directories_are_fresh_and_under_build():
    a, b = roundtrip._new_scratch(), roundtrip._new_scratch()
    try:
        assert a != b and a.parent == roundtrip.LOCK_PATH.parent.resolve()
        assert list(a.iterdir()) == []
    finally:
        a.rmdir()
        b.rmdir()
