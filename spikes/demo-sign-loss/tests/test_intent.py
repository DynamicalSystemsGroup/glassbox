"""THROWAWAY SPIKE (S0/WP23-U5): tests for the intent choices (R16). Written before the code.

Run: UV_PYTHON_PREFERENCE=only-managed uv run --project spikes/demo-sign-loss pytest spikes/demo-sign-loss/tests/test_intent.py
The corrected claim's own Lean check (`cancellation`) is run by `run.sh lean`; here its status is read from that run's records.
"""

import json
import pathlib
import shutil
import sys

import pytest

SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (SPIKE, SPIKE / "reflect"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import loader  # noqa: E402
from explore import rows as rows_mod  # noqa: E402
from intent import choices, labels, status  # noqa: E402

EVIDENCE = (
    "lean/captures/results.json",
    "audit/report.json",
    "explore/out/rows.json",
    "reflect/out/magnitude.json",
    "reflect/out/cancellation.json",
    "intent/designated_user.json",
    "lean/SignLoss/Claims.lean",
    "lean/SignLoss/Refutation.lean",
    "reconstruct/out/Roundtrip.lean",
    "reconstruct/out/corrected.json",
    "lean/inside/statements.sh",
    "lean/lean-toolchain",
    "lean/lake-manifest.json",
    "lean/captures/source-pin.txt",
)
NEGATIVE_IDS = [f"k={k}" for k in range(-16, 0)]


@pytest.fixture
def scratch(tmp_path):
    for rel in EVIDENCE:
        dest = tmp_path / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(SPIKE / rel, dest)
    return status.Paths.under(tmp_path)


def reseal_to(paths, name, fn):
    """Plant a changed reflection record with a valid self-hash (so the loader accepts it)."""
    path = paths.root / "reflect" / "out" / f"{name}.json"
    record = json.loads(path.read_text())
    fn(record)
    path.write_text(json.dumps(loader.seal(record), indent=1))
    return path


def test_the_row_code_is_imported_from_explore_not_copied():
    assert choices.build_rows is rows_mod.build_rows
    source = (SPIKE / "intent" / "choices.py").read_text()
    assert "def build_rows" not in source and "Rational(k, 2)" not in source


def test_cancellation_yields_a_new_claim_and_reflection_with_the_hypothesis(scratch):
    result = choices.choose(scratch, "cancellation")
    original, claim = result["original"], result["claim"]
    assert result["choice"] == "cancellation" and result["state"] == "corrected"
    assert claim["claim_id"] != original["claim_id"]
    assert claim["claim_version"] != original["claim_version"]
    assert claim["reflection"]["id"] != original["reflection"]["id"]
    assert claim["reflection"]["version"] != original["reflection"]["version"]
    assert claim["hypotheses"] == ["0 ≤ x"]
    assert claim["assumptions"] == ["0 ≤ x"]
    assert original["assumptions"] == [] and original["hypotheses"] == []
    # the corrected claim is the loaded cancellation record
    loaded = loader.load_file(scratch.root / "reflect/out/cancellation.json")
    assert claim["expression"] == str(loaded.relation)
    assert claim["reflection"]["id"] == loaded.record_id


def test_cancellation_rows_mark_the_16_negatives_out_of_domain_and_none_violation(scratch):
    result = choices.choose(scratch, "cancellation")
    rows = result["rows"]
    assert len(rows) == 33
    negatives = [r for r in rows if r["input"].startswith("-")]
    assert len(negatives) == 16
    assert all(r["status"] == "out of domain" for r in negatives)
    assert [r["sample_id"] for r in negatives] == NEGATIVE_IDS
    assert not [r for r in rows if r["status"] == "violation"]
    inside = [r for r in rows if not r["input"].startswith("-")]
    assert len(inside) == 17 and all(r["status"] == "agrees" for r in inside)
    # the negatives stay as counterexamples (the relation fails there), outside the corrected claim's domain
    assert all(r["theorem_agrees"] is False for r in negatives)


def test_selecting_the_assumption_exposes_the_excluded_population(scratch):
    result = choices.choose(scratch, "cancellation")
    pop = result["excluded_population"]
    assert pop["selection_key"] == "sample_id"
    assert pop["sample_ids"] == NEGATIVE_IDS
    assert pop["count"] == 16
    assert pop["assumption"] == "0 ≤ x"
    assert pop["kept_as_counterexamples"] == NEGATIVE_IDS
    assert "violation" in pop["note"] and "not" in pop["note"]
    assert "theorem" not in pop["note"].lower()  # `theorem` is a Lean word; the builder's unqualified use is gone
    assert "not violations of the corrected claim" in pop["note"]


def test_a_violation_is_still_reported_when_the_domain_admits_one(scratch):
    """The classifier is not vacuous: in a domain that includes negatives, they are violations of that claim."""

    def plant(record):
        record["hypotheses"] = [
            {"tree": {"op": "Le", "args": [{"op": "var", "name": "x"}, {"value": 2, "op": "num"}]}, "sympy": "Le(x, 2)"}
        ]

    reseal_to(scratch, "cancellation", plant)
    result = choices.choose(scratch, "cancellation")
    violations = [r for r in result["rows"] if r["status"] == "violation"]
    assert violations and all(r["input"].startswith("-") for r in violations)
    assert result["claim"]["hypotheses"] == ["x ≤ 2"]
    assert result["excluded_population"]["sample_ids"] == [f"k={k}" for k in range(5, 17)]


def test_the_selection_key_is_general_not_tied_to_the_variable_x(scratch):
    """Rename the variable: the excluded population is still found, by sample id."""

    def rename(record):
        text = json.dumps(record).replace('"name": "x"', '"name": "t"')
        record.clear()
        record.update(json.loads(text))
        record["variables"] = [{"name": "t", "domain": "Real"}]

    reseal_to(scratch, "cancellation", rename)
    result = choices.choose(scratch, "cancellation")
    assert result["excluded_population"]["sample_ids"] == NEGATIVE_IDS
    assert result["claim"]["hypotheses"] == ["0 ≤ t"]
    source = (SPIKE / "intent" / "choices.py").read_text()
    assert '"x"' not in source and "'x'" not in source


def test_the_corrected_claims_formal_status_is_the_cancellation_declaration(scratch):
    result = choices.choose(scratch, "cancellation")
    formal = result["formal"]
    assert formal["name"] == "cancellation"
    assert formal["routes"] == {"a": "accepted", "b": "accepted"}
    assert formal["state"] == labels.ESTABLISHED
    assert result["original_formal"]["name"] == "magnitude"
    # its own status: removing the cancellation results leaves the original's intact
    data = json.loads(scratch.results.read_text())
    data["declarations"] = [d for d in data["declarations"] if d["name"] != "cancellation"]
    scratch.results.write_text(json.dumps(data))
    result = choices.choose(scratch, "cancellation")
    assert result["formal"]["state"] == labels.NOT_ESTABLISHED
    assert result["original_formal"]["state"] == labels.ESTABLISHED


def test_the_two_claims_are_two_claims_each_with_its_own_evidence(scratch):
    result = choices.choose(scratch, "cancellation")
    assert result["original_formal"]["name"] != result["formal"]["name"]
    assert result["claim"]["expression"] != result["original"]["expression"]


def test_neither_returns_ask_with_the_recorded_gap(scratch):
    result = choices.choose(scratch, "neither")
    assert result["state"] == "ask" and result["choice"] == "neither"
    gap = result["gap"]
    assert gap["failing_count"] == 16 and gap["of"] == 33
    assert gap["sample_ids"] == NEGATIVE_IDS
    assert "refus" in result["text"].lower()
    assert "Abs" in gap["theorem"] or "|x|" in gap["theorem"]
    assert "claim" not in result  # nothing is corrected, nothing is recorded as a claim


def test_neither_with_missing_simulation_records_still_asks_and_names_the_cause(scratch):
    (scratch.root / "explore/out/rows.json").unlink()
    result = choices.choose(scratch, "neither")
    assert result["state"] == "ask"
    assert result["gap"]["failing_count"] is None and "rows.json" in result["gap"]["cause"]


def test_magnitude_keeps_the_theorem_for_every_real(scratch):
    result = choices.choose(scratch, "magnitude")
    assert result["state"] == "kept" and result["claim"] == result["original"]
    assert result["claim"]["assumptions"] == []
    assert result["claim"]["domain"] == "Real"


def test_an_unknown_choice_is_refused(scratch):
    with pytest.raises(ValueError):
        choices.choose(scratch, "both")


def test_the_baseline_and_current_claim_without_a_revision_is_the_original(scratch, tmp_path):
    assert choices.current_claim(scratch, tmp_path / "empty-store") == choices.baseline_claim(scratch)
