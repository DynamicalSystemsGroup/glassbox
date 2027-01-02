"""THROWAWAY SPIKE (S0/WP23-U3): tests for the driver's preconditions and for the absence of record text in the Lean file
(R12, R4, trust review blocking 1). The verdict logic is in test_judge.py.

No Lean or docker is started here: a refusal happens before compiling.
"""

import copy
import json
import pathlib
import sys

import pytest
import sympy

RECON = pathlib.Path(__file__).resolve().parent.parent
SPIKE = RECON.parent
sys.path.insert(0, str(RECON))
sys.path.insert(0, str(SPIKE / "reflect"))

import compiler
import loader
import roundtrip

RECORD = json.loads((SPIKE / "reflect" / "out" / "reflection.json").read_text())
SIDECAR = (SPIKE / "reflect" / "out" / "reflection.modules.txt").read_text()


def reseal(**changes):
    rec = copy.deepcopy(RECORD)
    rec.update(changes)
    return loader.seal(rec)


def refused_name(record, sidecar=SIDECAR):
    with pytest.raises(roundtrip.Refused) as err:
        roundtrip.check_preconditions(record, sidecar)
    return err.value.name


def test_the_primary_record_passes_the_preconditions():
    loaded = roundtrip.check_preconditions(RECORD, SIDECAR)
    assert loaded.declaration == "Real.sqrt_sq_eq_abs"


def test_a_record_the_loader_refuses_is_refused():
    bad = copy.deepcopy(RECORD)
    bad["declaration"] = "something.else"  # hash no longer matches
    assert refused_name(bad) == "record-not-loadable"


def test_origin_must_be_pinned_mathlib():
    assert (
        refused_name(reseal(origin="claim file (code)")) == "origin-not-pinned-mathlib"
    )


def test_outside_modules_must_be_exactly_reflect():
    for outside in (["Reflect", "SignLoss.Claims"], ["SignLoss.Claims"], []):
        assert (
            refused_name(reseal(loaded_modules_outside_core_mathlib=outside))
            == "outside-modules-not-reflect"
        )


def test_a_sidecar_with_one_line_changed_is_refused():
    lines = SIDECAR.split("\n")
    lines[10] = lines[10] + "X"
    assert refused_name(RECORD, "\n".join(lines)) == "sidecar-hash-mismatch"


def test_a_wrong_count_is_refused():
    assert refused_name(reseal(loaded_modules_count=4050)) == "sidecar-count-mismatch"


def test_a_sidecar_with_a_line_dropped_is_refused():
    lines = SIDECAR.split("\n")
    del lines[10]
    assert refused_name(RECORD, "\n".join(lines)) in (
        "sidecar-count-mismatch",
        "sidecar-hash-mismatch",
    )


def test_more_than_one_variable_is_refused():
    rec = copy.deepcopy(RECORD)
    rec["variables"].append({"name": "y", "domain": "Real"})
    assert refused_name(loader.seal(rec)) == "not-a-single-variable-claim"


# ---- trust review, blocking 1: no record string enters the Lean text -------------------------------------------------------

EVIL_ID = 'r -/\nimport Mathlib\n#eval IO.println "forged"\n#eval (IO.Process.exit 0 : IO Unit)\n/-'


def _lean_for(record):
    loaded = roundtrip.check_preconditions(record, SIDECAR)
    compiled = compiler.compile_definition(loaded.relation, loaded.variables)
    abs_rhs = compiler.compile_expression(
        sympy.Abs(loaded.variables[0], evaluate=False), loaded.variables
    )
    return roundtrip.build_lean(compiled.text, abs_rhs)


def test_a_record_string_never_reaches_the_lean_text():
    text = _lean_for(reseal(reflection_id=EVIL_ID))
    assert EVIL_ID not in text
    assert "#eval" not in text and "forged" not in text
    assert text.count("\nimport ") + text.startswith("import ") == 1
    assert text == _lean_for(RECORD)  # the honest file, byte for byte


def test_the_lean_text_carries_no_field_of_the_record():
    text = _lean_for(RECORD)
    for value in (RECORD["reflection_id"], RECORD["record_sha256"], RECORD["origin"]):
        assert value not in text


def test_a_record_sha256_that_is_not_lowercase_hex_is_refused_first():
    for bad in ("XYZ", "A" * 64, "a" * 63, 7):
        rec = copy.deepcopy(RECORD)
        rec["record_sha256"] = bad
        assert refused_name(rec) == "record-sha256-malformed"


def test_another_declaration_is_refused():
    assert (
        refused_name(reseal(declaration="Real.sqrt_nonneg"))
        == "declaration-not-sqrt-sq-eq-abs"
    )


def test_a_hypothesis_is_refused():
    hyp = {
        "tree": {
            "op": "Le",
            "args": [{"op": "num", "value": 0}, {"op": "var", "name": "x"}],
        }
    }
    assert refused_name(reseal(hypotheses=[hyp])) == "hypotheses-not-empty"


def test_the_variable_must_be_named_x():
    rec = copy.deepcopy(RECORD)
    rec["variables"][0]["name"] = "y"

    def rename(node):
        if isinstance(node, dict):
            if node.get("op") == "var":
                node["name"] = "y"
            for v in node.values():
                rename(v)
        elif isinstance(node, list):
            for v in node:
                rename(v)

    rename(rec["relation"])
    assert refused_name(loader.seal(rec)) == "variable-not-x"


def test_the_generated_round_trip_file_has_no_axioms_command():
    """The axiom inventory runs in a separate process: the round trip's own file contains no #axioms_json and no custom command."""
    text = _lean_for(RECORD)
    assert "axioms_json" not in text and "collectAxioms" not in text
    assert "elab " not in text and "logInfo" not in text


def test_the_axioms_file_is_generated_without_record_text():
    text, cmd_lines = roundtrip.build_axioms_file(list(roundtrip.THEOREMS))
    assert text.count("\nimport ") + text.startswith("import ") == 1
    assert "import Roundtrip" in text
    assert list(cmd_lines.values()) == list(roundtrip.THEOREMS)
    lines = text.splitlines()
    for n, name in cmd_lines.items():
        assert lines[n - 1] == f"#axioms_json {name}"


def test_the_caveat_carries_the_validation_sentence_and_the_p2_phrases():
    c = roundtrip.CAVEAT
    for phrase in (
        "No record string enters the generated Lean file unvalidated; a resealed record with a valid self-hash cannot change the Lean source except through the compiled relation.",
        "the round trip's own Lean process can write `/work/out` (P2)",
        "the axiom inventory runs in a separate process that imports the compiled module and elaborates no generated or record text",
        "can still have been forged by elaborator code in the first process (P2)",
        "the operator check is the compiler's Abs rule at Abs(x)",
    ):
        assert phrase in c, phrase
