"""THROWAWAY SPIKE (S0/WP23-U6): the opening record (R5): the user's words, the domain, and the signed-input control at x = -3.

The four values are computed exactly, as SymPy Rationals, from the guarded reflection record through U4's row code
(`explore.rows.build_rows`, imported, not copied): the square is the radicand of the reflected left side evaluated at the
control input; the nonnegative square root is U4's left-side value at the same input; the value expected by cancellation is
the input itself. Nothing here types a number. The assistant's narration is a supplementary field whose source is
"assistant"; it carries no digit and no value, and no value is read from it. The authoritative content is the reflection,
shown with its id.

No nonnegativity assumption is added: if the reflection carried a hypothesis the user did not state, the opening is refused
("not established", with the cause) and shows no value.
"""

from __future__ import annotations

import json
import pathlib
import sys

_SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (_SPIKE, _SPIKE.joinpath("reflect")):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sympy  # noqa: E402
from sympy import Rational  # noqa: E402

from explore import provenance, rows as rows_mod  # noqa: E402

SCHEMA = "s0-wp23-open-1"
# The user's own words, shown unaltered (recipe section 1). They are input, not a reading of any record.
USER_EXPECTATION = "I have a signed real measurement. Squaring it and taking the square root should give the measurement back."
DOMAIN_WORDS = {"Real": "all real numbers"}
CONTROL_INPUT = Rational(-3)
# The values come from the reflection and from nowhere else (the narration is not among the sources).
VALUE_SOURCES = ("reflection",)
NARRATION_TEXT = (
    "Squaring forgets which side of zero the input was on, and the square root then returns the side at or above zero."
)
NARRATION_NOTE = "supplementary: written by the assistant, never the source of a value; the reflection above is the authoritative content"
CONTROL_KEYS = ("input", "square", "nonnegative_square_root", "expected_by_cancellation")


def dump(obj) -> bytes:
    return (json.dumps(obj, sort_keys=True, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def values_of(opening: dict) -> dict:
    """The four values of an opening record: read from the control block only, never from the narration."""
    control = opening.get("control") or {}
    return {key: control.get(key) for key in CONTROL_KEYS}


def _refused(cause: str) -> dict:
    return {
        "schema": SCHEMA,
        "state": "not established",
        "cause": cause,
        "expectation": USER_EXPECTATION,
        "expectation_source": "user",
        "control": None,
        "narration": _narration(),
    }


def _narration() -> dict:
    return {
        "source": "assistant",
        "supplementary": True,
        "supplies_values": False,
        "text": NARRATION_TEXT,
        "note": NARRATION_NOTE,
    }


def _square_of(loaded, x) -> Rational:
    relation = loaded.relation
    left = relation.lhs
    if not (isinstance(left, sympy.Pow) and left.exp == Rational(1, 2)):
        raise rows_mod.ExactnessError(f"the left side {left!r} is not a square root, so there is no square to show")
    return rows_mod._exact(left.base.xreplace({loaded.variables[0]: x}), f"the radicand at x = {x}")


def build_open(record_path, pin_path) -> dict:
    """The opening record. Never raises on a refused record: it returns `state: not established` with the cause."""
    try:
        loaded, meta = provenance.load_reflection(record_path)
        pin = provenance.read_pin(pin_path)
        prov = provenance.make_provenance(loaded, meta, pin)
        for v in loaded.variables:  # a second look, independent of the loader's own refusal: the symbol is plain `real`, no more
            if type(v) is not sympy.Symbol or v.assumptions0 != sympy.Symbol(v.name, real=True).assumptions0:
                return _refused(f"the symbol {v!r} carries an assumption the user did not state: the initial domain was altered")
        if loaded.hypotheses:
            return _refused("the reflection carries a hypothesis the user did not state: the initial domain was altered")
        if loaded.quantifier != "forall" or loaded.domain not in DOMAIN_WORDS:
            return _refused(f"the reflection's quantifier {loaded.quantifier!r} and domain {loaded.domain!r} are not 'for every real number'")
        rows = rows_mod.build_rows(loaded, prov)
        (row,) = [r for r in rows if r["input"] == CONTROL_INPUT]
        square = _square_of(loaded, CONTROL_INPUT)
    except Exception as err:  # the guarded load, the pin, the exactness check or the row lookup refused
        return _refused(f"{type(err).__name__}: {err}")
    control = {
        "input": rows_mod.exact_text(row["input"]),
        "square": rows_mod.exact_text(square),
        "nonnegative_square_root": rows_mod.exact_text(row["lhs"]),
        "expected_by_cancellation": rows_mod.exact_text(row["input"]),
        "sample_id": row["sample_id"],
    }
    return {
        "schema": SCHEMA,
        "expectation": USER_EXPECTATION,
        "expectation_source": "user",
        "domain": DOMAIN_WORDS[loaded.domain],
        "quantifier": loaded.quantifier,
        "assumptions_added": [],
        "hypotheses": [],
        "control": control,
        "control_kind": "exact rationals",
        "value_sources": list(VALUE_SOURCES),
        "authoritative": {
            "source": "reflection",
            "reflection_id": prov["reflection"]["id"],
            "reflection_version": prov["reflection"]["version"],
            "record_sha256": prov["reflection"]["record_sha256"],
            "expression": prov["expression"],
            "declaration": prov["theorem"],
            "source_pin": prov["source_pin"],
        },
        "narration": _narration(),
    }
