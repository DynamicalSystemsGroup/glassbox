"""User input, as given at Ask (pass 1), plus the narration. Kept unevaluated.

Note (spike 3): parse_expr("Eq(...)", evaluate=False) still evaluates Eq and returns
True for this claim, so each side is parsed unevaluated and Eq built with evaluate=False.
"""
from sympy import Symbol, Eq
from sympy.parsing.sympy_parser import parse_expr

NARRATION = (
    "n is a count of samples, so a nonnegative integer. "
    "Removing one and adding it back should give n."
)
n = Symbol("n", integer=True, nonnegative=True)
_ld = {"n": n}
CLAIM = Eq(parse_expr("n - 1 + 1", local_dict=_ld, evaluate=False),
           parse_expr("n", local_dict=_ld, evaluate=False), evaluate=False)
