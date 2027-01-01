"""S0/WP22-U2 (R3): the one spool, `org/tools/recordslib/spool.py`: its file format, its reader, its drain.

Stdlib-only module, loaded by path (the watchdog runs as a script and loads it the same way). Every test uses a
directory under `tmp_path`.
"""

import importlib.util
import json
import os
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[2]
SPOOL_PY = TOOLS / "recordslib" / "spool.py"
APPEND_PY = TOOLS / "recordslib" / "append.py"


@pytest.fixture
def sp():
    spec = importlib.util.spec_from_file_location("glassbox_spool_under_test", SPOOL_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def names(d):
    return sorted(p.name for p in Path(d).iterdir())


def test_a_request_is_one_json_file_of_the_five_keys_named_by_its_time_kind_and_id(
    sp, tmp_path
):
    p = sp.write(
        tmp_path, "watchdog-entry", "gate-pm-silent", "2027-01-10T12:00:00Z", {"a": 1}
    )
    assert p.parent == tmp_path
    assert p.name == "20270110T120000Z-watchdog-entry-gate-pm-silent.json"
    doc = json.loads(p.read_text())
    assert doc == {
        "v": 1,
        "id": "gate-pm-silent",
        "kind": "watchdog-entry",
        "ts": "2027-01-10T12:00:00Z",
        "payload": {"a": 1},
    }
    assert names(tmp_path) == [p.name]


def test_the_write_is_atomic_a_failure_leaves_no_file_and_no_debris(
    sp, tmp_path, monkeypatch
):
    def boom(*a, **k):
        raise OSError("disk")

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(OSError):
        sp.write(tmp_path, "watchdog-entry", "x", "2027-01-10T12:00:00Z", {})
    assert names(tmp_path) == []


def test_the_same_id_is_rewritten_in_place_keeping_its_first_time(sp, tmp_path):
    a = sp.write(tmp_path, "watchdog-entry", "x", "2027-01-10T12:00:00Z", {"count": 1})
    b = sp.write(tmp_path, "watchdog-entry", "x", "2027-01-10T18:00:00Z", {"count": 2})
    assert a == b and names(tmp_path) == [a.name]
    doc = json.loads(b.read_text())
    assert doc["ts"] == "2027-01-10T12:00:00Z" and doc["payload"] == {"count": 2}


def test_an_id_with_odd_characters_gives_a_safe_file_name(sp, tmp_path):
    p = sp.write(tmp_path, "watchdog-entry", "a/b c:d", "2027-01-10T12:00:00Z", {})
    assert "/" not in p.name.replace("\\", "") and p.parent == tmp_path
    assert json.loads(p.read_text())["id"] == "a/b c:d"


def test_the_default_place_is_beside_the_heartbeat_and_the_option_and_the_variable_move_it(
    sp, tmp_path
):
    hb = tmp_path / ".glassbox" / "watchdog-last-run"
    assert sp.resolve_dir(None, {}, hb) == hb.parent / "spool"
    env = {sp.ENV_DIR: str(tmp_path / "e")}
    assert sp.resolve_dir(None, env, hb) == tmp_path / "e"
    assert sp.resolve_dir(str(tmp_path / "o"), env, hb) == tmp_path / "o"


def test_a_spool_inside_the_repository_is_refused(sp, tmp_path):
    with pytest.raises(sp.SpoolError):
        sp.refuse_inside(tmp_path / "repo" / "spool", tmp_path / "repo")
    sp.refuse_inside(tmp_path / "elsewhere", tmp_path / "repo")


def test_the_reader_skips_temporary_names_and_reports_an_unreadable_file(sp, tmp_path):
    sp.write(tmp_path, "watchdog-entry", "ok", "2027-01-10T12:00:00Z", {})
    (tmp_path / ".tmp-abc").write_text("{")
    (tmp_path / "bad.json").write_text("{not json")
    reqs, problems = sp.read_all(tmp_path)
    assert [r.doc["id"] for r in reqs] == ["ok"]
    assert [p[0] for p in problems] == ["bad.json"]


def fill(sp, d):
    for ts, i in (
        ("2027-01-10T14:00:00Z", "c"),
        ("2027-01-10T12:00:00Z", "b"),
        ("2027-01-10T12:00:00Z", "a"),
    ):
        sp.write(d, "watchdog-entry", i, ts, {})


def test_the_drain_applies_in_the_order_of_time_then_id_and_deletes_nothing(
    sp, tmp_path
):
    fill(sp, tmp_path)
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    seen = []
    res = sp.drain(tmp_path, {"watchdog-entry": lambda r: seen.append(r.doc["id"])})
    assert seen == ["a", "b", "c"]
    assert len(res.applied) == 3
    assert before == {p.name: p.read_bytes() for p in tmp_path.iterdir()}


def test_an_unknown_kind_or_version_is_left_in_place_and_reported(sp, tmp_path):
    sp.write(tmp_path, "mystery", "m", "2027-01-10T12:00:00Z", {})
    (tmp_path / "20270110T130000Z-watchdog-entry-v2.json").write_text(
        json.dumps(
            {
                "v": 2,
                "id": "v2",
                "kind": "watchdog-entry",
                "ts": "2027-01-10T13:00:00Z",
                "payload": {},
            }
        )
    )
    res = sp.drain(tmp_path, {"watchdog-entry": lambda r: None})
    assert res.applied == [] and res.rejected == []
    assert sorted(n for n, _ in res.left) == sorted(names(tmp_path))
    assert "rejected" not in names(tmp_path)


def test_a_malformed_file_and_a_refused_request_go_to_rejected_with_the_reason(
    sp, tmp_path
):
    (tmp_path / "junk.json").write_text("{not json")
    (tmp_path / "shape.json").write_text(json.dumps({"v": 1, "kind": "watchdog-entry"}))
    sp.write(tmp_path, "watchdog-entry", "refused", "2027-01-10T12:00:00Z", {})

    def refuse(r):
        raise sp.Reject("the inbox schema refuses it")

    res = sp.drain(tmp_path, {"watchdog-entry": refuse})
    assert sorted(n for n, _ in res.rejected) == [
        "20270110T120000Z-watchdog-entry-refused.json",
        "junk.json",
        "shape.json",
    ]
    rej = tmp_path / "rejected"
    assert sorted(p.name for p in rej.glob("*.json")) == sorted(
        n for n, _ in res.rejected
    )
    assert (
        "schema"
        in (rej / "20270110T120000Z-watchdog-entry-refused.json.reason").read_text()
    )
    assert [p.name for p in tmp_path.glob("*.json")] == []


def test_delete_removes_only_the_named_files_inside_the_spool(sp, tmp_path):
    spool = tmp_path / "spool"
    spool.mkdir()
    p = sp.write(spool, "watchdog-entry", "x", "2027-01-10T12:00:00Z", {})
    q = sp.write(spool, "watchdog-entry", "y", "2027-01-10T12:00:00Z", {})
    outside = tmp_path / "keep.json"
    outside.write_text("{}")
    sp.delete(spool, [p.name, "../keep.json", "missing.json"])
    assert not p.exists() and q.exists() and outside.exists()


def test_append_does_not_drain():
    text = APPEND_PY.read_text()
    assert "spool" not in text


def test_a_deeply_nested_file_is_rejected_and_the_others_are_still_applied(
    sp, tmp_path
):
    (tmp_path / "deep.json").write_text("[" * 100000)
    sp.write(tmp_path, "watchdog-entry", "ok", "2027-01-10T12:00:00Z", {})
    seen = []
    res = sp.drain(tmp_path, {"watchdog-entry": lambda r: seen.append(r.doc["id"])})
    assert seen == ["ok"]
    assert [n for n, _ in res.rejected] == ["deep.json"]
    assert (tmp_path / "rejected" / "deep.json").exists()
    assert (tmp_path / "rejected" / "deep.json.reason").exists()


def test_a_ts_that_is_not_a_real_time_is_rejected(sp, tmp_path):
    (tmp_path / "bad.json").write_text(
        json.dumps(
            {
                "v": 1,
                "id": "x",
                "kind": "watchdog-entry",
                "ts": "2026-99-99T99:99:99Z",
                "payload": {},
            }
        )
    )
    res = sp.drain(tmp_path, {"watchdog-entry": lambda r: None})
    assert [n for n, _ in res.rejected] == ["bad.json"]
    assert (tmp_path / "rejected" / "bad.json.reason").exists()
