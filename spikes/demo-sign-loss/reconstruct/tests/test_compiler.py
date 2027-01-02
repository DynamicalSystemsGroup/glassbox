"""THROWAWAY SPIKE (S0/WP23-U3): tests for reconstruct/compiler.py (R11). Written before the compiler.

Run: UV_PYTHON_PREFERENCE=only-managed uv run --offline --project spikes/demo-sign-loss pytest spikes/demo-sign-loss/reconstruct/tests
No Lean is started here. The record is U2's reflect/out/reflection.json.
"""

import ast
import pathlib
import sys

import pytest
import sympy
from sympy import (
    Abs,
    Add,
    Eq,
    Float,
    Integer,
    Lambda,
    Le,
    Lt,
    Mul,
    Pow,
    Rational,
    Symbol,
    sin,
)

RECON = pathlib.Path(__file__).resolve().parent.parent
SPIKE = RECON.parent
sys.path.insert(0, str(RECON))
sys.path.insert(0, str(SPIKE / "reflect"))

import compiler
import loader

x = Symbol("x", real=True)
y = Symbol("y", real=True)
MINUS_ONE = Integer(-1)


def primary():
    return loader.load_file(SPIKE / "reflect" / "out" / "reflection.json")


def compile_one(rel, variables=(x,)):
    return compiler.compile_definition(rel, variables)


def test_primary_record_generates_the_expected_statement():
    loaded = primary()
    got = compiler.compile_definition(loaded.relation, loaded.variables)
    assert isinstance(got, compiler.Compiled)
    assert (
        got.text
        == "def reconstructed (x : ℝ) : Prop := Real.sqrt (x ^ 2) = (if 0 ≤ x then x else -x)"
    )


def test_abs_is_translated_on_its_python_side_meaning_never_as_lean_bars():
    got = compiler.compile_expression(Abs(x, evaluate=False), (x,))
    assert got == "(if 0 ≤ x then x else -x)"
    assert "|" not in got


def test_sub_and_neg_encodings_and_numerals_are_typed():
    sub = Add(x, Mul(MINUS_ONE, y, evaluate=False), evaluate=False)  # U2's sub(a, b)
    got = compile_one(Le(sub, Integer(3), evaluate=False), (x, y))
    assert got.text == "def reconstructed (x y : ℝ) : Prop := x - y ≤ (3 : ℝ)"
    neg = Mul(MINUS_ONE, x, evaluate=False)  # U2's neg(a)
    assert compile_one(Lt(neg, Integer(0), evaluate=False)).text.endswith(
        ":= -x < (0 : ℝ)"
    )


def test_mul_add_and_integer_powers_parenthesise():
    rel = Eq(
        Mul(Add(x, Integer(1), evaluate=False), x, evaluate=False),
        Pow(x, Integer(3), evaluate=False),
        evaluate=False,
    )
    assert (
        compile_one(rel).text
        == "def reconstructed (x : ℝ) : Prop := (x + (1 : ℝ)) * x = x ^ 3"
    )


def test_sqrt_is_pow_one_half_only():
    rel = Eq(Pow(x, Rational(1, 2), evaluate=False), x, evaluate=False)
    assert (
        compile_one(rel).text == "def reconstructed (x : ℝ) : Prop := Real.sqrt x = x"
    )


@pytest.mark.parametrize(
    "rel, node",
    [
        (Eq(sin(x), x, evaluate=False), "sin"),
        (Eq(Lambda(x, x**2), x, evaluate=False), "Lambda"),
        (Eq(Pow(x, Rational(1, 3), evaluate=False), x, evaluate=False), "Pow"),
        (Eq(x, Float(1.5), evaluate=False), "Float"),
        (Eq(Pow(x, Integer(-2), evaluate=False), x, evaluate=False), "Pow"),
        (Eq(Pow(x, Rational(3, 2), evaluate=False), x, evaluate=False), "Pow"),
        (Eq(Pow(x, y, evaluate=False), x, evaluate=False), "Pow"),
        (Eq(x, Rational(1, 3), evaluate=False), "Rational"),
        (Eq(x, Integer(-4), evaluate=False), "Integer"),
        (Eq(Symbol("z"), x, evaluate=False), "Symbol"),  # not a real symbol
        (
            Eq(Symbol("w", real=True), x, evaluate=False),
            "Symbol",
        ),  # not a bound variable
        (sympy.Ge(x, Integer(0), evaluate=False), "GreaterThan"),
        (sympy.Ne(x, Integer(0), evaluate=False), "Unequality"),
        (Abs(x, evaluate=False), "Abs"),  # not a relation at the top
        (sympy.Eq(sympy.exp(x), x, evaluate=False), "exp"),
    ],
)
def test_unsupported_nodes_name_the_node_and_produce_no_output(rel, node):
    got = compile_one(rel)
    assert isinstance(got, compiler.Unsupported)
    assert got.node_class == node
    assert got.detail
    assert not isinstance(got, str)
    assert not hasattr(got, "text")  # no Lean text, partial or guessed
    assert node in str(got)


def test_a_python_lambda_is_unsupported_and_named():
    got = compiler.compile_definition(lambda t: t, (x,))
    assert isinstance(got, compiler.Unsupported)
    assert got.node_class == "function"


def test_unsupported_deep_inside_gives_no_partial_text():
    rel = Eq(
        Add(x, Mul(Integer(2), sin(x), evaluate=False), evaluate=False),
        x,
        evaluate=False,
    )
    got = compile_one(rel)
    assert isinstance(got, compiler.Unsupported) and got.node_class == "sin"


def test_compiler_is_self_contained_and_uses_no_evaluating_calls():
    source = (RECON / "compiler.py").read_text()
    tree = ast.parse(source)
    imported = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            imported |= {a.name.split(".")[0] for a in n.names}
        if isinstance(n, ast.ImportFrom):
            imported.add((n.module or "").split(".")[0])
    assert imported <= {"__future__", "dataclasses", "re", "sympy", "typing"}, imported
    banned_attrs = {
        "doit",
        "simplify",
        "subs",
        "evalf",
        "srepr",
        "sympify",
        "parse_expr",
        "nsimplify",
        "N",
    }
    called = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            f = n.func
            called.add(f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", ""))
    assert not (called & (banned_attrs | {"str", "eval", "exec", "repr"})), (
        called & banned_attrs
    )
    assert (
        "subprocess" not in source
        and "docker" not in source
        and "Lean." not in source.replace("Lean text", "")
    )


def test_compiler_version_is_named():
    assert compiler.COMPILER_VERSION.startswith("glassbox-reconstruct/")
