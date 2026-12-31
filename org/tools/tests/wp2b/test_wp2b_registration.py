"""S0/WP2b-R9 (unit U5): `records.py merge-lock` and `records.py sample` run the two modules unchanged.

Same arguments, same exit status, same output, as running the module on its own. Everything runs on throwaway
repositories and the U1 plants; the real repository's lock is never touched.
"""

import pytest
from wp2bhelpers import (
    LOCK_PY,
    SAMPLE_PY,
    TOOLS,
    auditors_args,
    make_plant,
    make_repo,
    run_module,
)

RECORDS_PY = TOOLS / "records.py"


def via_records(command, args, cwd):
    return run_module(RECORDS_PY, [command, *args], cwd)


def same(a, b):
    assert (a.code, a.out, a.err) == (b.code, b.out, b.err)


@pytest.fixture
def repo(tmp_path):
    return make_repo(tmp_path)


@pytest.fixture(scope="module")
def plant(tmp_path_factory):
    return make_plant(tmp_path_factory.mktemp("plant"))


def test_merge_lock_status_equals_the_module_on_a_free_lock(repo):
    own = run_module(LOCK_PY, ["status"], repo.a)
    via = via_records("merge-lock", ["status"], repo.a)
    assert own.code == 0, own.text
    same(via, own)


def test_merge_lock_status_equals_the_module_on_a_held_lock(repo):
    got = via_records("merge-lock", ["take", "--as", "pm"], repo.a)
    assert got.code == 0, got.text
    own = run_module(LOCK_PY, ["status"], repo.b)
    via = via_records("merge-lock", ["status"], repo.b)
    assert own.code == via.code == 0
    assert "pm" in via.out


def test_a_held_lock_take_exits_3_through_records(repo):
    assert via_records("merge-lock", ["take", "--as", "pm"], repo.a).code == 0
    own = run_module(LOCK_PY, ["take", "--as", "other"], repo.b)
    via = via_records("merge-lock", ["take", "--as", "other"], repo.b)
    assert own.code == via.code == 3, own.text + via.text
    assert via.err.strip() and "pm" in via.err


def test_a_bad_lock_argument_exits_2_through_records(repo):
    own = run_module(LOCK_PY, ["take"], repo.a)
    via = via_records("merge-lock", ["take"], repo.a)
    assert own.code == via.code == 2
    assert via.out == own.out


def test_sample_auditors_is_byte_identical(plant):
    args = auditors_args(plant, seed=1)
    own = run_module(SAMPLE_PY, args, plant.root)
    via = via_records("sample", args, plant.root)
    assert own.code == 0, own.text
    assert own.out.strip()
    same(via, own)


def test_a_bad_rate_exits_2_through_records(plant, tmp_path):
    bad = tmp_path / "limits.yaml"
    bad.write_text("not: a limits file\n", encoding="utf-8")
    args = auditors_args(plant, seed=1, limits=bad)
    own = run_module(SAMPLE_PY, args, plant.root)
    via = via_records("sample", args, plant.root)
    assert own.code == via.code == 2, own.text + via.text
    same(via, own)


def test_a_bad_sample_argument_exits_2_through_records(plant):
    own = run_module(SAMPLE_PY, ["nonsense"], plant.root)
    via = via_records("sample", ["nonsense"], plant.root)
    assert own.code == via.code == 2
    assert via.out == own.out


def test_help_lists_both_commands(plant):
    r = run_module(RECORDS_PY, ["--help"], plant.root)
    assert r.code == 0
    assert "merge-lock" in r.out and "sample" in r.out
    assert "S0/WP2b" not in r.out, "they are built, not pending"


def test_the_registered_commands_are_no_longer_pending(plant):
    for command in ("merge-lock", "sample"):
        r = via_records(command, ["--help"], plant.root)
        assert r.code == 0, r.text
        assert "not built yet" not in r.text


def test_the_existing_commands_still_run(plant):
    r = run_module(RECORDS_PY, ["check", "--root", str(plant.root)], plant.root)
    assert r.code in (0, 1, 2)
    assert "unknown command" not in r.text
    r = run_module(RECORDS_PY, ["query"], plant.root)
    assert r.code == 2 and "S0/WP8" in r.err
