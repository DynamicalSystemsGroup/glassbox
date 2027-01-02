"""THROWAWAY SPIKE (S0/WP23-U11): the loader refuses any symbol whose assumptions differ from `Symbol(name, real=True)` (finding F1).

Run: UV_PYTHON_PREFERENCE=only-managed uv run --offline --project spikes/demo-sign-loss pytest spikes/demo-sign-loss/reflect/tests/test_symbol_assumptions.py
Each plant replaces the loader's `Symbol` with a maker of the defective symbol; the loader must refuse with a named error.
The reflection records are read, never changed.
"""

import json
import pathlib
from functools import partial

import pytest
import sympy
from sympy import Symbol

import loader

RECORD = pathlib.Path(__file__).resolve().parent.parent / "out" / "reflection.json"


def _record() -> dict:
    return json.loads(RECORD.read_text())


@pytest.mark.parametrize("extra", [{"nonnegative": True}, {"positive": True}, {"integer": True}, {"nonpositive": True}, {"zero": False}])
def test_a_symbol_with_an_assumption_beyond_real_is_refused(monkeypatch, extra):
    monkeypatch.setattr(loader, "Symbol", partial(Symbol, real=True, **extra))
    with pytest.raises(loader.SymbolAssumptionError):
        loader.load(_record())


def test_the_plants_really_carry_the_assumption(monkeypatch):
    assert Symbol("x", real=True, nonnegative=True).is_nonnegative is True
    assert Symbol("x", real=True, positive=True).is_positive is True
    assert Symbol("x", real=True, integer=True).is_integer is True


def test_real_passed_twice_is_the_same_symbol_and_loads(monkeypatch):
    def twice(name, **kw):
        return Symbol(name, **{**kw, "real": True}, extended_real=True)  # `real` given twice, in two spellings

    monkeypatch.setattr(loader, "Symbol", twice)
    assert loader.load(_record()).variables[0].assumptions0 == Symbol("x", real=True).assumptions0


def test_a_symbol_spelled_differently_but_with_the_same_assumptions_loads(monkeypatch):
    monkeypatch.setattr(loader, "Symbol", lambda name, **kw: Symbol(name, extended_real=True, finite=True))
    assert loader.load(_record()).variables[0].assumptions0 == Symbol("x", real=True).assumptions0


def test_a_symbol_with_no_assumptions_is_refused(monkeypatch):
    monkeypatch.setattr(loader, "Symbol", lambda name, **kw: Symbol(name))  # complex: `real` is not carried
    with pytest.raises(loader.SymbolAssumptionError):
        loader.load(_record())


def test_a_dummy_is_refused(monkeypatch):
    monkeypatch.setattr(loader, "Symbol", lambda name, **kw: sympy.Dummy(name, real=True))
    with pytest.raises(loader.SymbolAssumptionError):
        loader.load(_record())


def test_the_error_says_the_initial_domain_was_altered(monkeypatch):
    monkeypatch.setattr(loader, "Symbol", partial(Symbol, real=True, nonnegative=True))
    with pytest.raises(loader.SymbolAssumptionError, match="initial domain was altered"):
        loader.load(_record())


def test_the_delivered_records_load_with_plain_real_symbols():
    assert all(v.assumptions0 == Symbol(v.name, real=True).assumptions0 for v in loader.load(_record()).variables)
