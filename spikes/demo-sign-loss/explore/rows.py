"""THROWAWAY SPIKE (S0/WP23-U4): the 33 exact rows (R9), generated from the loaded, guarded reflection.

The expression is never written here: the relation is the loaded SymPy object (`loaded.relation`), its two sides are read by
type (`Eq.lhs`, `Eq.rhs`) and the variable is the loaded real Symbol. Each side is evaluated at the exact rational k/2 by
substitution and must come out a `sympy.Rational`; anything else is refused, so no verdict rests on a float or a symbolic
leftover. Theorem agreement (left equals right) and agreement with the user's expectation (left equals x) are separate
fields. Sample agreement is evidence about this grid, never a proof.
"""

from __future__ import annotations

import sympy
from sympy import Eq, Rational

K_MIN, K_MAX = -16, 16

EVIDENCE_NOTE = (
    "Sample agreement is evidence about this grid of points, never a proof. It does not establish a claim and does not "
    "stand in for Lean's own results; it shows what the reflected expression does at these exact points."
)


class ExactnessError(Exception):
    """A reflected side did not evaluate to an exact rational at a sample point."""


def sample_ks() -> tuple[int, ...]:
    return tuple(range(K_MIN, K_MAX + 1))


def population_label(ks=None) -> str:
    ks = sample_ks() if ks is None else ks
    return f"{len(ks)} exact points k/2, k = {ks[0]}..{ks[-1]}"


def _exact(value, what: str) -> Rational:
    if not isinstance(value, sympy.Rational):
        raise ExactnessError(f"{what} is {value!r} ({type(value).__name__}), not an exact rational")
    return value


def build_rows(loaded, provenance: dict, links: dict | None = None) -> list[dict]:
    """One row per k/2, from the loaded relation. `provenance` (and `links`, when given) are copied into every row."""
    relation = loaded.relation
    if not isinstance(relation, Eq):
        raise ExactnessError(f"the reflected claim is a {type(relation).__name__}, not an Eq: no left and right side")
    if len(loaded.variables) != 1:
        raise ExactnessError(f"rows need one variable, the record has {len(loaded.variables)}")
    var = loaded.variables[0]
    left, right = relation.lhs, relation.rhs
    rows = []
    for k in sample_ks():
        x = Rational(k, 2)
        lhs = _exact(left.xreplace({var: x}), f"left side at x = {x}")
        rhs = _exact(right.xreplace({var: x}), f"right side at x = {x}")
        row = {
            "sample_id": f"k={k}",
            "input": x,
            "lhs": lhs,
            "rhs": rhs,
            "gap": lhs - x,  # the gap from the expected cancellation: left side minus x
            "theorem_agrees": bool(lhs == rhs),
            "expectation_agrees": bool(lhs == x),
            "provenance": dict(provenance),
        }
        if links is not None:
            row["links"] = dict(links)
        rows.append(row)
    return rows


def summarise(rows: list[dict]) -> dict:
    """Counts, computed from the rows."""
    negative = [r for r in rows if r["input"] < 0]
    nonnegative = [r for r in rows if r["input"] >= 0]
    return {
        "rows": len(rows),
        "theorem_agreements": sum(1 for r in rows if r["theorem_agrees"]),
        "expectation_agreements": sum(1 for r in rows if r["expectation_agrees"]),
        "negative_inputs": len(negative),
        "negative_inputs_failing_cancellation": sum(1 for r in negative if not r["expectation_agrees"]),
        "nonnegative_inputs": len(nonnegative),
        "nonnegative_inputs_satisfying_cancellation": sum(1 for r in nonnegative if r["expectation_agrees"]),
    }


def exact_text(value) -> str:
    """An exact rational as text: `3`, `-3/2`."""
    value = _exact(value, "a value to write")
    return str(value.p) if value.q == 1 else f"{value.p}/{value.q}"


def row_to_json(row: dict) -> dict:
    out = dict(row)
    for key in ("input", "lhs", "rhs", "gap"):
        out[key] = exact_text(row[key])
    return out


def gap_bins(rows: list[dict], width: int = 1) -> list[dict]:
    """Exact histogram of the gaps: bin [lo, hi) holds the rows with lo <= gap < hi; the bin is found by integer floor."""
    floors = [r["gap"].p // (r["gap"].q * width) for r in rows]
    lo, hi = min(floors), max(floors)
    return [{"lo": b * width, "hi": (b + 1) * width, "count": floors.count(b)} for b in range(lo, hi + 1)]
