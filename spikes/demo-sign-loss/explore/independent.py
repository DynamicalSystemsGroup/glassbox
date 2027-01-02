"""THROWAWAY SPIKE (S0/WP23-U4): the independent recomputation of the rows (R9): integers only, no SymPy.

For each k, x = k/2; the square is x*x; the exact rational root takes the integer square root of the numerator and of the
denominator and checks that each squares back. This is the nonnegative root, so it equals |x|. Nothing here reads the
reflection: it is the check the reflected rows are compared against.
"""

from __future__ import annotations

import math
from fractions import Fraction


def exact_root(square: Fraction) -> Fraction:
    """The nonnegative rational root of `square`, or ValueError when there is none (or the square is negative)."""
    if square < 0:
        raise ValueError(f"{square} is negative: no real root here")
    p, q = square.numerator, square.denominator  # lowest terms
    rp, rq = math.isqrt(p), math.isqrt(q)
    if rp * rp != p or rq * rq != q:
        raise ValueError(f"{square} is not the square of a rational")
    return Fraction(rp, rq)


def recompute(k_min: int = -16, k_max: int = 16) -> list[dict]:
    rows = []
    for k in range(k_min, k_max + 1):
        x = Fraction(k, 2)
        square = x * x
        root = exact_root(square)
        rows.append({"k": k, "input": x, "square": square, "root": root, "gap": root - x})
    return rows
