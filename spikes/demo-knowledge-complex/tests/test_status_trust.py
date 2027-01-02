"""R9 (S0/WP25-U4): the trust table as structured records. Each row's witness is a path that exists and a result read from the
run's own records (never typed into the table); a row with no witness, a missing witness or a result that does not match
fails. Pure tests on copies under tmp_path; no docker."""

import copy
import json
import shutil
from pathlib import Path

import pytest
from status import trust

SPIKE = Path(__file__).resolve().parents[1]
FILES = [
    "semweb/out/shacl_record.json",
    "semweb/out/owl_rl.json",
    "lean/captures/results.json",
    "bridge/out/bridge.json",
]


@pytest.fixture
def root(tmp_path):
    r = tmp_path / "spike"
    for rel in FILES:
        (r / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(SPIKE / rel, r / rel)
    return r


def by_id(rows):
    return {row["id"]: row for row in rows}


def edit_json(path, fn):
    doc = json.loads(path.read_text())
    fn(doc)
    path.write_text(json.dumps(doc))


def test_the_committed_table_has_no_problem(root):
    rows = trust.build(root)
    assert trust.problems(rows) == []


def test_it_has_r9s_rows_one_to_seven_and_the_lean_columns_does_not_rows(root):
    rows = trust.build(root)
    ids = by_id(rows)
    assert {
        "shacl-1-approximation",
        "shacl-2-untargeted",
        "shacl-3-owl",
        "shacl-4-shapes-code",
    } <= set(ids)
    assert {"shacl-5-unoriented", "shacl-6-meaning", "shacl-7-lean-wins"} <= set(ids)
    assert {"lean-1-p2", "lean-2-instance-only", "lean-3-comparison"} <= set(ids)
    does_not = [r for r in rows if r["does"] == "does_not"]
    assert len(does_not) >= 10
    assert {r["column"] for r in rows} == {"shacl", "lean"}
    assert any(r["does"] == "establishes" and r["column"] == "shacl" for r in rows)
    assert any(r["does"] == "establishes" and r["column"] == "lean" for r in rows)


def test_every_does_not_row_has_an_existing_witness_and_a_result_read_from_the_run(
    root,
):
    for row in trust.build(root):
        assert row["witnesses"], row["id"]
        assert row["holds"] is True, row["id"]
        for w in row["witnesses"]:
            assert (root / w["file"]).is_file() and len(w["sha256"]) == 64
            assert w["state"] == "ok" and w["holds"] is True


def test_the_degenerate_row_reads_both_results_from_the_shacl_record_and_the_lean_capture(
    root,
):
    row = by_id(trust.build(root))["shacl-1-approximation"]
    vals = {(w["file"], w["select_text"]): w["value"] for w in row["witnesses"]}
    assert (
        vals[("semweb/out/shacl_record.json", "records[label=degenerate].status")]
        == "conforms"
    )
    lean = "lean/captures/results.json"
    assert (
        vals[(lean, "claims[name=KC.Claims.degenerate_not_wellFormed].result")]
        == "accepted"
    )


def test_the_degenerate_row_follows_the_records_it_reads(root):
    def fn(d):
        for rec in d["records"]:
            if rec["label"] == "degenerate":
                rec["status"] = "does not conform"

    edit_json(root / "semweb/out/shacl_record.json", fn)
    rows = trust.build(root)
    row = by_id(rows)["shacl-1-approximation"]
    assert row["holds"] is False
    assert any(w["value"] == "does not conform" for w in row["witnesses"])
    assert any("shacl-1-approximation" in p for p in trust.problems(rows))


def test_a_planted_row_with_no_witness_fails(root):
    planted = {
        "id": "planted",
        "column": "shacl",
        "does": "does_not",
        "text": "a claim with nothing behind it",
        "witnesses": [],
    }
    rows = trust.build(root, spec=trust.SPEC + [planted])
    probs = trust.problems(rows)
    assert any("planted" in p and "no witness" in p for p in probs)
    assert by_id(rows)["planted"]["holds"] is False


def test_a_planted_row_whose_witness_file_does_not_exist_fails(root):
    w = {"file": "semweb/out/absent.json", "select": ["x"], "expect": {"equals": 1}}
    planted = {
        "id": "ghost",
        "column": "lean",
        "does": "does_not",
        "text": "t",
        "witnesses": [w],
    }
    probs = trust.problems(trust.build(root, spec=trust.SPEC + [planted]))
    assert any("ghost" in p and "missing" in p for p in probs)


def test_a_witness_whose_result_does_not_match_fails(root):
    w = {
        "file": "lean/captures/results.json",
        "select": ["route"],
        "expect": {"equals": "b"},
    }
    planted = {
        "id": "wrong",
        "column": "lean",
        "does": "does_not",
        "text": "t",
        "witnesses": [w],
    }
    rows = trust.build(root, spec=trust.SPEC + [planted])
    assert by_id(rows)["wrong"]["witnesses"][0]["value"] == "a"
    assert any("wrong" in p and "does not match" in p for p in trust.problems(rows))


def test_a_witness_that_selects_nothing_fails(root):
    w = {
        "file": "lean/captures/results.json",
        "select": ["claims", {"name": "none"}, "result"],
        "expect": {"equals": "x"},
    }
    planted = {
        "id": "nosel",
        "column": "lean",
        "does": "does_not",
        "text": "t",
        "witnesses": [w],
    }
    probs = trust.problems(trust.build(root, spec=trust.SPEC + [planted]))
    assert any("nosel" in p for p in probs)


@pytest.mark.parametrize(
    "expect, ok",
    [
        ({"equals": "a"}, True),
        ({"equals": "b"}, False),
        ({"contains": "ZMod"}, False),
        ({"startswith": "Lean"}, False),
        ({"matches": "^[a-z]$"}, True),
        ({"matches": "^[0-9]$"}, False),
        ({"unknown": 1}, False),
        ({}, False),
    ],
)
def test_the_expectation_operators(root, expect, ok):
    w = {"file": "lean/captures/results.json", "select": ["route"], "expect": expect}
    row = {
        "id": "x",
        "column": "lean",
        "does": "does_not",
        "text": "t",
        "witnesses": [w],
    }
    assert by_id(trust.build(root, spec=[row]))["x"]["holds"] is ok


def test_an_equals_witness_does_not_treat_a_boolean_as_a_number(root):
    edit_json(
        root / "lean/captures/results.json", lambda d: d.update(pin_overridden=True)
    )
    w = {
        "file": "lean/captures/results.json",
        "select": ["pin_overridden"],
        "expect": {"equals": 1},
    }
    r = {"id": "b", "column": "lean", "does": "does_not", "text": "t", "witnesses": [w]}
    assert by_id(trust.build(root, spec=[r]))["b"]["holds"] is False
    w["expect"] = {"equals": True}
    assert by_id(trust.build(root, spec=[r]))["b"]["holds"] is True


def test_the_table_is_deterministic_and_plain_data(root):
    a, b = trust.build(root), trust.build(root)
    assert a == b
    assert json.loads(json.dumps(a)) == a
    assert copy.deepcopy(trust.SPEC) == trust.SPEC
