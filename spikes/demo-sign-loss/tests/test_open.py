"""THROWAWAY SPIKE (S0/WP23-U6): tests for the opening record (R5). Written before the code.

Run: UV_PYTHON_PREFERENCE=only-managed uv run --project spikes/demo-sign-loss pytest spikes/demo-sign-loss/tests/test_open.py
Nothing here starts Lean or a container. The opening comes from the guarded reflection record through U4's row code.
"""

import copy
import json
import pathlib
import re
import sys
from fractions import Fraction

import pytest

SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (SPIKE, SPIKE / "reflect"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import loader  # noqa: E402
from views import open_record  # noqa: E402

RECORD = SPIKE / "reflect" / "out" / "reflection.json"
PIN = SPIKE / "lean" / "captures" / "source-pin.txt"
OPEN_JSON = SPIKE / "views" / "out" / "open.json"

EXPECTATION = "I have a signed real measurement. Squaring it and taking the square root should give the measurement back."


@pytest.fixture(scope="module")
def opening():
    return open_record.build_open(RECORD, PIN)


def test_the_users_expectation_is_verbatim(opening):
    assert opening["expectation"] == EXPECTATION
    assert opening["expectation_source"] == "user"


def test_the_domain_is_all_real_numbers_with_no_added_assumption(opening):
    assert opening["domain"] == "all real numbers"
    assert opening["assumptions_added"] == []
    assert opening["hypotheses"] == []


def test_the_four_values_are_exact_rationals(opening):
    control = opening["control"]
    assert control["input"] == "-3"
    assert control["square"] == "9"
    assert control["nonnegative_square_root"] == "3"
    assert control["expected_by_cancellation"] == "-3"
    assert [Fraction(control[k]) for k in ("input", "square", "nonnegative_square_root", "expected_by_cancellation")] == [
        Fraction(-3),
        Fraction(9),
        Fraction(3),
        Fraction(-3),
    ]
    assert opening["control_kind"] == "exact rationals"
    assert control["sample_id"] == "k=-6"  # the same row the exploration holds, so the opening and the table agree


def test_the_values_come_from_the_reflected_expression_not_from_typed_numbers(tmp_path):
    """Plant a reflected expression whose right side is x (so the square root is not |x|): the opening must follow the record."""
    record = json.loads(RECORD.read_text())
    record = copy.deepcopy(record)
    # the left side stays sqrt(x^2); a planted radicand x^2 -> x^4 changes the square, so the opening must say 81 not 9
    record["relation"]["args"][0]["args"][0]["args"][1]["value"] = 4
    sealed = loader.seal(record)
    path = tmp_path / "planted.json"
    path.write_text(json.dumps(sealed))
    planted = open_record.build_open(path, PIN)
    if planted.get("state") == "not established":
        assert planted["cause"]  # refused by a guard: acceptable, and never shown as the typed 9
        assert "control" not in planted or planted["control"] is None
    else:
        assert planted["control"]["square"] == "81"
        assert planted["control"]["nonnegative_square_root"] == "9"


def test_the_narration_is_assistant_supplementary_and_never_a_source(opening):
    narration = opening["narration"]
    assert narration["source"] == "assistant"
    assert narration["supplementary"] is True
    assert narration["supplies_values"] is False
    assert isinstance(narration["text"], str) and narration["text"]
    assert not re.search(r"\d", narration["text"]), "narration must carry no number a reader could take for a value"
    # the authoritative content is the reflection, shown with its id
    assert opening["authoritative"]["source"] == "reflection"
    assert opening["authoritative"]["reflection_id"] == json.loads(RECORD.read_text())["reflection_id"]
    assert opening["authoritative"]["expression"] == "Eq(sqrt(x**2), Abs(x))"


def test_the_values_do_not_depend_on_the_narration(opening):
    changed = copy.deepcopy(opening)
    changed["narration"]["text"] = "something else"
    assert open_record.values_of(changed) == open_record.values_of(opening)
    assert "narration" not in open_record.VALUE_SOURCES


def _plain_subclass(name):
    import sympy

    class Tagged(sympy.Symbol):
        pass

    return Tagged(name, real=True)  # the same assumptions as a plain real symbol, but another class


_BAD_SYMBOLS = {
    "nonnegative": lambda n: __import__("sympy").Symbol(n, real=True, nonnegative=True),
    "dummy": lambda n: __import__("sympy").Dummy(n, real=True),
    "subclass": _plain_subclass,
    "extended_real_only": lambda n: __import__("sympy").Symbol(n, extended_real=True),
}


@pytest.mark.parametrize("kind", sorted(_BAD_SYMBOLS))
def test_the_opening_refuses_a_loaded_symbol_with_an_assumption_beyond_real(monkeypatch, kind):
    """Second look in build_open, independent of the loader's own refusal (U11, F1): the loader is handed a symbol it let through."""
    import dataclasses

    from explore import provenance

    real_load = provenance.load_reflection

    def lax(path):
        loaded, meta = real_load(path)
        bad = _BAD_SYMBOLS[kind]("x")
        return dataclasses.replace(loaded, variables=(bad,)), meta

    monkeypatch.setattr(provenance, "load_reflection", lax)
    opening = open_record.build_open(RECORD, PIN)
    assert opening["state"] == "not established" and opening["control"] is None
    assert "the initial domain was altered" in opening["cause"]


def test_the_opening_refuses_a_record_that_carries_a_hypothesis_the_user_did_not_state(tmp_path):
    record = loader.seal({**json.loads(RECORD.read_text()), "hypotheses": [
        {"tree": {"op": "Le", "args": [{"op": "num", "value": 0}, {"op": "var", "name": "x"}]}, "sympy": "Le(0, x)"}]})
    path = tmp_path / "reflection.json"
    path.write_text(json.dumps(record, ensure_ascii=False))
    opening = open_record.build_open(path, PIN)
    assert opening["state"] == "not established" and opening["control"] is None and "initial domain was altered" in opening["cause"]


def test_the_delivered_open_json_is_what_the_code_generates():
    """`run.sh views` writes views/out/open.json; it must be byte-equal to a fresh build."""
    if not OPEN_JSON.exists():
        pytest.fail("views/out/open.json has not been generated: run `run.sh views`")
    assert OPEN_JSON.read_bytes() == open_record.dump(open_record.build_open(RECORD, PIN))
