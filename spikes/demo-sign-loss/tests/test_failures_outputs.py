"""THROWAWAY SPIKE (S0/WP23-U8): planted-overwrite tests for the runner's trusted outputs (ACE isolation rule). Written first.

Run: UV_PYTHON_PREFERENCE=only-managed uv run --offline --project spikes/demo-sign-loss pytest spikes/demo-sign-loss/tests/test_failures_outputs.py

The runner's trusted outputs are `failures/out/results.json` and the two named files it copies out of scratch
(`row1-injected-Roundtrip.lean`, `row4-injected-results.json`). They are written only by host code, through U4's `safeio`.
For each output name this file plants a symlink, a hard link and a directory at the name, and a symlinked output directory,
and asserts the write is refused and the victim is untouched. Copying out of scratch accepts a named regular file with one link
and nothing else.
"""

import os
import pathlib
import sys

import pytest

SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (SPIKE, SPIKE / "reflect"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from explore import safeio  # noqa: E402
from failures import outputs  # noqa: E402

OUTPUT_NAMES = ("results.json", "row1-injected-Roundtrip.lean", "row4-injected-results.json")


def snapshot(path):
    st = os.lstat(path)
    return (pathlib.Path(path).read_bytes() if pathlib.Path(path).is_file() else None, st.st_mtime_ns, st.st_nlink)


@pytest.fixture()
def sentinel(tmp_path):
    victim = tmp_path / "victim.txt"
    victim.write_bytes(b"VICTIM\n")
    return victim


def test_the_three_output_names_are_the_ones_the_runner_publishes():
    assert outputs.OUTPUT_NAMES == OUTPUT_NAMES


@pytest.mark.parametrize("name", OUTPUT_NAMES)
def test_a_symlink_at_an_output_name_is_refused_and_the_victim_is_untouched(tmp_path, sentinel, name):
    out = tmp_path / "out"
    out.mkdir()
    os.symlink(sentinel, out / name)
    before = snapshot(sentinel)
    with pytest.raises(safeio.UnsafeWrite):
        outputs.publish(out, {name: b"NEW\n"})
    assert snapshot(sentinel) == before
    assert os.path.islink(out / name)


@pytest.mark.parametrize("name", OUTPUT_NAMES)
def test_a_hard_link_at_an_output_name_is_refused_and_the_victim_is_untouched(tmp_path, sentinel, name):
    out = tmp_path / "out"
    out.mkdir()
    os.link(sentinel, out / name)
    with pytest.raises(safeio.UnsafeWrite):
        outputs.publish(out, {name: b"NEW\n"})
    assert sentinel.read_bytes() == b"VICTIM\n"
    assert (out / name).read_bytes() == b"VICTIM\n"


@pytest.mark.parametrize("name", OUTPUT_NAMES)
def test_a_directory_at_an_output_name_is_refused(tmp_path, name):
    out = tmp_path / "out"
    (out / name).mkdir(parents=True)
    (out / name / "keep").write_text("kept")
    with pytest.raises(safeio.UnsafeWrite):
        outputs.publish(out, {name: b"NEW\n"})
    assert (out / name / "keep").read_text() == "kept"


@pytest.mark.parametrize("name", OUTPUT_NAMES)
def test_a_symlinked_output_directory_is_refused_and_nothing_is_written_through_it(tmp_path, name):
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "out"
    os.symlink(real, link)
    with pytest.raises(safeio.UnsafeWrite):
        outputs.publish(link, {name: b"NEW\n"})
    assert list(real.iterdir()) == []


def test_a_clean_publish_writes_regular_single_link_files_and_replaces_an_old_regular_file(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "results.json").write_bytes(b"old")
    outputs.publish(out, {"results.json": b"{}\n", "row1-injected-Roundtrip.lean": b"-- lean\n"})
    for name, data in (("results.json", b"{}\n"), ("row1-injected-Roundtrip.lean", b"-- lean\n")):
        st = os.lstat(out / name)
        assert (out / name).read_bytes() == data and st.st_nlink == 1 and not os.path.islink(out / name)
    assert sorted(p.name for p in out.iterdir()) == ["results.json", "row1-injected-Roundtrip.lean"]  # no temp file is left


def test_a_name_that_is_not_a_published_output_is_refused(tmp_path):
    with pytest.raises(outputs.Unsafe):
        outputs.publish(tmp_path, {"other.txt": b"x"})
    with pytest.raises(outputs.Unsafe):
        outputs.publish(tmp_path, {"../escape": b"x"})


# ---- copying a named file out of scratch -------------------------------------------------------------------------------


def test_copy_out_takes_a_named_regular_file(tmp_path):
    scratch, out = tmp_path / "scratch", tmp_path / "out"
    scratch.mkdir()
    (scratch / "Roundtrip.lean").write_bytes(b"-- generated\n")
    data = outputs.read_regular(scratch, "Roundtrip.lean")
    assert data == b"-- generated\n"
    outputs.publish(out, {"row1-injected-Roundtrip.lean": data})
    assert (out / "row1-injected-Roundtrip.lean").read_bytes() == b"-- generated\n"


def test_copy_out_refuses_a_symlink_a_hard_link_a_directory_and_a_symlinked_scratch_directory(tmp_path, sentinel):
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    os.symlink(sentinel, scratch / "as_link")
    os.link(sentinel, scratch / "as_hard")
    (scratch / "as_dir").mkdir()
    for name in ("as_link", "as_hard", "as_dir", "missing"):
        with pytest.raises(outputs.Unsafe):
            outputs.read_regular(scratch, name)
    linked = tmp_path / "linked_scratch"
    os.symlink(scratch, linked)
    (scratch / "plain").write_bytes(b"x")
    with pytest.raises(outputs.Unsafe):
        outputs.read_regular(linked, "plain")
    with pytest.raises(outputs.Unsafe):
        outputs.read_regular(scratch, "../victim.txt")


def test_copy_out_refuses_a_file_over_the_size_cap(tmp_path):
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    (scratch / "big").write_bytes(b"x" * 100)
    with pytest.raises(outputs.Unsafe):
        outputs.read_regular(scratch, "big", cap=10)
    assert outputs.read_regular(scratch, "big", cap=100) == b"x" * 100
