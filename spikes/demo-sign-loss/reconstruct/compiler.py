"""THROWAWAY SPIKE (S0/WP23-U3): the restricted SymPy-to-Lean compiler (R11).

It walks a SymPy object by class and args (the structure `srepr` would show), never by its printed form, and never calls
`doit`, `simplify`, `subs`, `evalf` or `sympify` on it. It imports nothing Lean-side: `Abs` is translated on its PYTHON-side
meaning, `(if 0 ≤ a then a else -a)`, and is never looked up from Lean (`|a|` does not occur in its output).

Fragment (anything else returns `Unsupported(node_class, detail)` and no Lean text, partial or guessed):
  relations  Eq, Le, Lt (at the top only)
  terms      real Symbol (bound by the definition); non-negative Integer (typed `(k : ℝ)`); Add (including the encodings
             `Add(a, Mul(-1, b))` for a - b); Mul (including `Mul(-1, a)` for -a, at most one -1 factor); Pow with a
             non-negative Integer exponent (the exponent is a Lean natural number, untyped); `Pow(r, 1/2)` as `Real.sqrt r`
             and nothing else; Abs.

Negative coefficients other than `Mul(-1, ·)` (for example `Mul(-2, x)`, or a bare negative Integer) are outside the fragment and
give Unsupported.

Operand order: SymPy may reorder the operands of Add and Mul. The reconstruction is checked by Lean as an EQUIVALENCE with the
imported statement, so a reordering is harmless (it could only make the Lean check fail, never pass it wrongly).

Trust: the compiler is ordinary Python; Lean's check of its output shows that the generated instance is equivalent to the
imported statement, not that the compiler is correct in general.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import sympy
from sympy import Abs, Add, Integer, Mul, Pow, Rational, Symbol

COMPILER_VERSION = "glassbox-reconstruct/0.1"

# precedence classes (Lean's own: application binds tighter than ^, ^ tighter than *, * tighter than +, which binds tighter than
# the relations). A child is wrapped in parentheses when its class is below what its position needs.
ATOM, APP, POW, MUL, ADD, REL = 100, 90, 75, 70, 65, 50

_PLAIN = re.compile(r"[A-Za-z][A-Za-z0-9_]*\Z")
_RESERVED = frozenset(
    [
        "fun",
        "if",
        "then",
        "else",
        "let",
        "in",
        "at",
        "do",
        "by",
        "from",
        "have",
        "show",
        "match",
        "with",
        "where",
        "open",
        "end",
        "section",
        "namespace",
        "theorem",
        "lemma",
        "def",
        "example",
        "instance",
        "structure",
        "class",
        "inductive",
        "import",
        "universe",
        "variable",
        "axiom",
        "abbrev",
        "opaque",
        "partial",
        "unsafe",
        "mutual",
        "deriving",
        "forall",
        "exists",
        "true",
        "false",
        "Type",
        "Prop",
        "Sort",
    ]
)


@dataclass(frozen=True)
class Compiled:
    """Lean text for a definition. Only a fully compiled tree produces one."""

    text: str


@dataclass(frozen=True)
class Unsupported:
    """A node outside the fragment, named. There is no `text`: nothing is generated."""

    node_class: str
    detail: str

    def __str__(self) -> str:
        return f"unsupported node {self.node_class}: {self.detail}"


class _Stop(Exception):
    def __init__(self, node_class: str, detail: str):
        self.result = Unsupported(node_class, detail)


def _cls(expr) -> str:
    return type(expr).__name__


def _wrap(piece: tuple[str, int], need: int) -> str:
    text, prec = piece
    return text if prec >= need else f"({text})"


class _Compiler:
    def __init__(self, variables: tuple):
        self.variables = tuple(variables)

    # ---- the rules -----------------------------------------------------------------------------------------------------

    def neg(self, piece: tuple[str, int]) -> tuple[str, int]:
        """-a, the rule for Mul(-1, a); also the else-branch of Abs."""
        return f"-{_wrap(piece, APP)}", POW  # MUT:neg

    def abs_(self, a: tuple[str, int]) -> tuple[str, int]:
        """Abs(a) on its Python-side meaning, as a conditional; never Lean's |a|."""
        cond = _wrap(a, REL + 1)
        then = a[0]
        other = self.neg(a)[0]
        return f"(if 0 ≤ {cond} then {then} else {other})", ATOM  # MUT:abs

    def symbol(self, e) -> tuple[str, int]:
        if type(e) is not Symbol:
            raise _Stop(_cls(e), "not a plain Symbol")
        if e.is_real is not True:
            raise _Stop("Symbol", f"{e.name} is not a real Symbol")
        if e not in self.variables:
            raise _Stop("Symbol", f"{e.name} is not a variable bound by the definition")
        if not _PLAIN.match(e.name) or e.name in _RESERVED:
            raise _Stop("Symbol", f"{e.name} is not a usable Lean identifier")
        return e.name, ATOM

    def integer(self, e) -> tuple[str, int]:
        if e.p < 0:
            raise _Stop("Integer", "negative integer literal outside Mul(-1, ·)")
        return f"({e.p} : ℝ)", ATOM

    def power(self, e) -> tuple[str, int]:
        base, exp = e.args
        if isinstance(exp, Rational) and not isinstance(exp, Integer):
            if exp.p == 1 and exp.q == 2:
                return f"Real.sqrt {_wrap(self.term(base), ATOM)}", APP
            raise _Stop(
                "Pow",
                f"rational exponent {exp.p}/{exp.q}: only Pow(r, 1/2) as Real.sqrt is in the fragment",
            )
        if isinstance(exp, Integer):
            if exp.p < 0:
                raise _Stop("Pow", "negative exponent")
            return f"{_wrap(self.term(base), ATOM)} ^ {exp.p}", POW  # MUT:pow
        raise _Stop(
            "Pow",
            f"exponent of class {_cls(exp)}: only a non-negative Integer (or 1/2 as Real.sqrt) is in the fragment",
        )

    def mul(self, e) -> tuple[str, int]:
        factors = list(e.args)
        minus = [f for f in factors if isinstance(f, Integer) and f.p == -1]
        if len(minus) > 1:
            raise _Stop("Mul", "more than one -1 factor")
        rest = [f for f in factors if not (isinstance(f, Integer) and f.p == -1)]
        if not rest:
            raise _Stop("Mul", "a product of only -1")
        body = self._product(rest)
        return self.neg(body) if minus else body

    def _product(self, rest: list) -> tuple[str, int]:
        if len(rest) == 1:
            return self.term(rest[0])
        return " * ".join(_wrap(self.term(f), APP) for f in rest), MUL

    def add(self, e) -> tuple[str, int]:
        out = ""
        for i, t in enumerate(e.args):
            negated = False
            body = None
            if type(t) is Mul and any(
                isinstance(f, Integer) and f.p == -1 for f in t.args
            ):
                minus = [f for f in t.args if isinstance(f, Integer) and f.p == -1]
                if len(minus) > 1:
                    raise _Stop("Mul", "more than one -1 factor")
                rest = [f for f in t.args if not (isinstance(f, Integer) and f.p == -1)]
                if not rest:
                    raise _Stop("Mul", "a product of only -1")
                negated, body = True, self._product(rest)
            else:
                body = self.term(t)
            if negated:
                out += (
                    (f" - {_wrap(body, ADD + 1)}") if i else f"-{_wrap(body, APP)}"
                )  # MUT:sub
            else:
                out += (f" + {_wrap(body, ADD + 1)}") if i else _wrap(body, ADD + 1)
        return out, ADD

    # ---- the walk ------------------------------------------------------------------------------------------------------

    def term(self, e) -> tuple[str, int]:
        t = type(e)
        if t is Symbol:
            return self.symbol(e)
        if isinstance(e, Integer):
            return self.integer(e)
        if t is Add:
            return self.add(e)
        if t is Mul:
            return self.mul(e)
        if t is Pow:
            return self.power(e)
        if t is Abs:
            if len(e.args) != 1:
                raise _Stop("Abs", "not a one-argument Abs")
            return self.abs_(self.term(e.args[0]))
        if isinstance(e, Rational):
            raise _Stop("Rational", "a non-integer rational literal")
        raise _Stop(_cls(e), "outside the compiler's fragment")

    def relation(self, e) -> str:
        table = {sympy.Equality: "=", sympy.LessThan: "≤", sympy.StrictLessThan: "<"}
        sym = table.get(type(e))
        if sym is None:
            raise _Stop(_cls(e), "not a relation in the fragment (Eq, Le, Lt)")
        if len(e.args) != 2:
            raise _Stop(_cls(e), "a relation takes two sides")
        left, right = (_wrap(self.term(a), REL + 1) for a in e.args)
        return f"{left} {sym} {right}"


def compile_expression(expr, variables) -> str | Unsupported:
    """Lean text of one term (no relation), or Unsupported."""
    try:
        return _wrap(_Compiler(variables).term(expr), 0)
    except _Stop as stop:
        return stop.result


def compile_definition(relation, variables) -> Compiled | Unsupported:
    """`def reconstructed (x : ℝ) : Prop := <relation>` for the relation over the given real Symbols, or Unsupported."""
    try:
        binder_names = []
        for v in variables:
            if type(v) is not Symbol or v.is_real is not True:
                raise _Stop(_cls(v), "a bound variable must be a real Symbol")
            binder_names.append(v.name)
        body = _Compiler(variables).relation(relation)
    except _Stop as stop:
        return stop.result
    return Compiled(
        f"def reconstructed ({' '.join(binder_names)} : ℝ) : Prop := {body}"
    )


def compile_statement(hypotheses, relation, variables) -> Compiled | Unsupported:
    """U10: `def reconstructed (x : ℝ) : Prop := h1 → ... → <relation>` for a claim with hypotheses (an implication chain, each
    hypothesis a relation in the fragment), or Unsupported. With no hypothesis it is exactly `compile_definition`'s text, so a record
    whose hypotheses were dropped compiles to the unrestricted statement (which Lean then refuses against the restricted constant)."""
    try:
        binder_names = []
        for v in variables:
            if type(v) is not Symbol or v.is_real is not True:
                raise _Stop(_cls(v), "a bound variable must be a real Symbol")
            binder_names.append(v.name)
        comp = _Compiler(variables)
        parts = [comp.relation(h) for h in hypotheses] + [comp.relation(relation)]
    except _Stop as stop:
        return stop.result
    return Compiled(
        f"def reconstructed ({' '.join(binder_names)} : ℝ) : Prop := {' → '.join(parts)}"
    )
