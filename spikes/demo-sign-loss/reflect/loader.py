"""THROWAWAY SPIKE (S0/WP23-U2): the loader (R7). It turns a reflection record into a live, unevaluated SymPy relation.

The relation is built FROM THE TREE in the record (`record["relation"]`), never from the SymPy string: there is no
`sympify`, `parse_expr`, `eval` or `exec` here. Every node is built with `evaluate=False`, because SymPy would otherwise
turn `sqrt(x**2)` over a real symbol into `Abs(x)` and the claim `Eq(sqrt(x**2), Abs(x))` into `True`, and the sign
would be lost before anyone saw it. The guards raise; they are code, not comments.

Binding: the record carries `record_sha256`, the SHA-256 of a canonical dump of the record without that field; the loader
recomputes it and refuses a mismatch. After building, `guard` rebuilds a tree from the SymPy object's own structure and
requires it to equal the record's relation tree (and each hypothesis tree), so a collapse anywhere inside is caught.

Trust: the record is a computed view made by in-process elaborator code (P2); this loader adds no authority to it, and the
hash binds the record's parts to each other, not to a proof. No model client, no network.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import re
from dataclasses import dataclass
from typing import Any

import sympy
from sympy import Abs, Add, Eq, Ge, Gt, Integer, Le, Lt, Mul, Ne, Pow, Rational, Symbol
from sympy.core.relational import Relational
from sympy.logic.boolalg import BooleanAtom


class ReflectionError(Exception):
    """Base class of the loader's named errors."""


class UnsupportedReflection(ReflectionError):
    """The record is an `unsupported` result: the reflector refused, naming the construct. Nothing is loaded."""

    def __init__(self, construct: str, reason: str = "", declaration: str = ""):
        self.construct = construct
        self.reason = reason
        self.declaration = declaration
        super().__init__(f"unsupported construct {construct!r} in {declaration or 'the declaration'}: {reason}")


class MalformedRecord(ReflectionError):
    """The record does not have the shape the reflector writes."""


class ReflectionGuardError(ReflectionError):
    """A guard failed: the loaded object is not the claim the record states."""


class RecordHashMismatch(ReflectionGuardError):
    """`record_sha256` is not the hash of the record's canonical dump: the record was changed after it was written."""


class SymbolAssumptionError(ReflectionGuardError):
    """A variable's symbol carries assumptions other than those of `Symbol(name, real=True)`: the initial domain was altered."""


@dataclass(frozen=True)
class LoadedReflection:
    """The loaded claim and what the record said about it: the quantifier and domain SymPy's Eq does not carry."""

    relation: Any                      # an unevaluated sympy relation (Eq here)
    variables: tuple                   # real Symbols, in the record's order
    domain: str                        # "Real": every variable ranges over all real numbers
    quantifier: str                    # "forall"
    hypotheses: tuple                  # unevaluated relations, () when the declaration has none
    record_id: str                     # the record's reflection_id
    declaration: str = ""
    attachments: tuple = ()            # the record's semantic attachments (R8), as dicts
    tree: Any = None                   # the record's relation tree, kept for the guards
    hypothesis_trees: tuple = ()       # the record's hypothesis trees, kept for the guards


_RELATIONS = {"Eq": Eq, "Ne": Ne, "Le": Le, "Lt": Lt, "Ge": Ge, "Gt": Gt}
_PLAIN = re.compile(r"[A-Za-z][A-Za-z0-9_]*\Z")


# ---- the binding ---------------------------------------------------------------------------------------------------

def _canonical(obj: Any) -> str:
    """Sorted keys, no spaces, no ASCII escaping: the dump the reflector hashes (Reflect.lean: `canon`)."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def record_hash(record: dict) -> str:
    """SHA-256 of the canonical dump of the record without its `record_sha256` field."""
    body = {k: v for k, v in record.items() if k != "record_sha256"}
    return hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()


def seal(record: dict) -> dict:
    """A copy of `record` with `record_sha256` set (for hand-made records in tests; the reflector seals its own)."""
    sealed = {k: v for k, v in record.items() if k != "record_sha256"}
    sealed["record_sha256"] = record_hash(sealed)
    return sealed


# ---- building from the tree ----------------------------------------------------------------------------------------

def _is_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _build(node: dict, symbols: dict) -> Any:
    """Build one SymPy object from a tree node. `evaluate=False` everywhere."""
    if not isinstance(node, dict) or "op" not in node:
        raise MalformedRecord(f"not a tree node: {node!r}")
    op = node["op"]
    if op == "var":
        name = node.get("name")
        if name not in symbols:
            raise MalformedRecord(f"variable {name!r} is not among the record's variables")
        return symbols[name]
    if op == "num":
        value = node.get("value")
        if not _is_count(value):
            raise MalformedRecord(f"num value must be a non-negative int (not a bool, float or string): {value!r}")
        return Integer(value)
    args = [_build(a, symbols) for a in node.get("args", [])]
    want = {"neg": 1, "sqrt": 1, "abs": 1}.get(op, 2)
    if op in _RELATIONS or op in ("add", "mul", "sub", "neg", "pow", "sqrt", "abs"):
        if len(args) != want:
            raise MalformedRecord(f"{op} takes {want} arguments, the record gives {len(args)}")
    if op in _RELATIONS:
        return _RELATIONS[op](*args, evaluate=False)
    if op == "add":
        return Add(*args, evaluate=False)
    if op == "mul":
        return Mul(*args, evaluate=False)
    if op == "sub":
        return Add(args[0], Mul(Integer(-1), args[1], evaluate=False), evaluate=False)
    if op == "neg":
        return Mul(Integer(-1), args[0], evaluate=False)
    if op == "pow":
        return Pow(args[0], args[1], evaluate=False)
    if op == "sqrt":  # Real.sqrt on a radicand the reflector showed nonnegative: Pow(r, 1/2), unevaluated
        return Pow(args[0], Rational(1, 2), evaluate=False)
    if op == "abs":
        return Abs(args[0], evaluate=False)
    raise MalformedRecord(f"unknown tree op {op!r}")


# ---- comparing structure: the record's tree against what SymPy holds -------------------------------------------------

def _key(node: dict) -> str:
    return _canonical(node)


def _norm(node: dict) -> dict:
    """The record's tree in SymPy's own encoding: sub(a, b) = add(a, mul(-1, b)); neg(a) = mul(-1, a); sqrt(a) = pow(a, 1/2);
    the operands of add and mul are an unordered multiset (sorted by canonical dump)."""
    op = node["op"]
    if op in ("var", "num"):
        return node
    args = [_norm(a) for a in node["args"]]
    minus_one = {"op": "num", "value": -1}
    if op == "sub":
        op, args = "add", [args[0], {"op": "mul", "args": sorted([minus_one, args[1]], key=_key)}]
    elif op == "neg":
        op, args = "mul", sorted([minus_one, args[0]], key=_key)
    elif op == "sqrt":
        op, args = "pow", [args[0], {"op": "rat", "p": 1, "q": 2}]
    if op in ("add", "mul"):
        args = sorted(args, key=_key)
    return {"op": op, "args": args}


_RELATION_CLASSES = {
    sympy.Equality: "Eq", sympy.Unequality: "Ne", sympy.LessThan: "Le", sympy.StrictLessThan: "Lt",
    sympy.GreaterThan: "Ge", sympy.StrictGreaterThan: "Gt",
}


def _from_sympy(expr: Any) -> dict:
    """A tree read off the SymPy object's own structure (class and args), never from its printed form."""
    if isinstance(expr, sympy.Symbol):
        return {"op": "var", "name": expr.name}
    if isinstance(expr, sympy.Rational) and not expr.is_Integer:
        return {"op": "rat", "p": int(expr.p), "q": int(expr.q)}
    if isinstance(expr, sympy.Integer):
        return {"op": "num", "value": int(expr)}
    for cls, op in _RELATION_CLASSES.items():
        if type(expr) is cls:
            return {"op": op, "args": [_from_sympy(a) for a in expr.args]}
    if type(expr) is Add:
        return {"op": "add", "args": sorted((_from_sympy(a) for a in expr.args), key=_key)}
    if type(expr) is Mul:
        return {"op": "mul", "args": sorted((_from_sympy(a) for a in expr.args), key=_key)}
    if type(expr) is Pow:
        return {"op": "pow", "args": [_from_sympy(a) for a in expr.args]}
    if type(expr) is Abs:
        return {"op": "abs", "args": [_from_sympy(a) for a in expr.args]}
    return {"op": f"other:{type(expr).__name__}", "args": []}


def _same_structure(record_tree: dict, expr: Any) -> bool:
    return _canonical(_norm(record_tree)) == _canonical(_from_sympy(expr))


def _shape_ok(node: dict, expr: Any) -> bool:
    """Does the SymPy object still have the head the tree node asks for (nothing collapsed)?"""
    op = node["op"]
    if op == "var":
        return isinstance(expr, sympy.Symbol)
    if op == "num":
        return expr.is_Integer
    expected = {"add": Add, "mul": Mul, "pow": Pow, "sqrt": Pow, "abs": Abs,
                "sub": Add, "neg": Mul, **{k: v for k, v in _RELATIONS.items()}}[op]
    if not isinstance(expr, expected):
        return False
    if op == "sqrt" and expr.exp != Rational(1, 2):
        return False
    return True


def check_symbol(symbol: Any) -> None:
    """Raise SymbolAssumptionError unless `symbol` is exactly a plain `sympy.Symbol(name, real=True)`.

    The whole implied assumption set (`assumptions0`) is compared against a fresh reference built from SymPy's own class (not the
    loader's possibly replaced `Symbol`), so another spelling of the same assumption passes and any extra one (nonnegative,
    positive, integer, ...), a missing one (complex), or another symbol class (Dummy, Wild) is refused.
    """
    name = getattr(symbol, "name", None)
    if type(symbol) is not sympy.Symbol or not isinstance(name, str):
        raise SymbolAssumptionError(f"the variable {symbol!r} is a {type(symbol).__name__}, not a plain Symbol: the initial domain was altered")
    reference = sympy.Symbol(name, real=True).assumptions0
    if symbol.assumptions0 != reference:
        extra = sorted(k for k in symbol.assumptions0 if symbol.assumptions0[k] != reference.get(k))
        raise SymbolAssumptionError(
            f"the symbol {name!r} carries assumptions beyond (or other than) real: {extra}: the initial domain was altered"
        )


def guard(loaded: LoadedReflection) -> None:
    """Raise ReflectionGuardError unless `loaded` is the unevaluated claim its record states."""
    rel = loaded.relation
    # 1. the relation must not be True (nor BooleanTrue, nor S.true): that is the claim SymPy made of its own accord
    if rel is True or rel is sympy.true or rel is sympy.S.true or isinstance(rel, BooleanAtom) or type(rel).__name__ == "BooleanTrue":
        raise ReflectionGuardError(f"the relation collapsed to {rel!r}: the claim was evaluated away (True)")
    # 2. both sides inspectable
    if not isinstance(rel, Relational) or not hasattr(rel, "lhs") or not hasattr(rel, "rhs"):
        raise ReflectionGuardError(f"lhs and rhs are not inspectable: {rel!r} is not a relation")
    try:
        lhs, rhs = rel.lhs, rel.rhs
    except Exception as err:  # pragma: no cover
        raise ReflectionGuardError(f"lhs and rhs are not inspectable: {err}") from err
    # 3. the variables are real symbols, and the domain and quantifier are carried
    for v in loaded.variables:
        if not isinstance(v, sympy.Symbol):
            raise ReflectionGuardError(f"variable {v!r} is not a real Symbol")
        check_symbol(v)  # the exact assumption set of Symbol(name, real=True), nothing more, nothing less
        if v.is_real is not True:
            raise ReflectionGuardError(f"variable {v!r} is not a real Symbol")
    if not loaded.domain or not loaded.quantifier:
        raise ReflectionGuardError("the domain and the quantifier of the record are not carried")
    # 4. the left side did not collapse: not a bare variable, not Abs(variable), not what the tree says it is not
    tree = loaded.tree
    if tree is not None and tree.get("op") in _RELATIONS:
        left_node = tree["args"][0]
        if left_node["op"] == "sqrt":
            for v in loaded.variables:
                if lhs == v or lhs == Abs(v):
                    raise ReflectionGuardError(f"the left side collapsed to {lhs!r}: sqrt of a square was replaced on load")
        if not _shape_ok(left_node, lhs):
            raise ReflectionGuardError(f"the left side {lhs!r} does not have the head the record's tree gives ({left_node['op']})")
        if not _shape_ok(tree["args"][1], rhs):
            raise ReflectionGuardError(f"the right side {rhs!r} does not have the head the record's tree gives ({tree['args'][1]['op']})")
        if type(rel) is not _RELATIONS[tree["op"]] and not isinstance(rel, _RELATIONS[tree["op"]]):
            raise ReflectionGuardError(f"the relation is a {type(rel).__name__}, the record says {tree['op']}")
    # 5. the whole tree: rebuilt from the SymPy object's structure, it is the record's tree (relation and each hypothesis)
    if tree is not None and not _same_structure(tree, rel):
        raise ReflectionGuardError(f"the relation's whole tree differs from the record's tree: SymPy holds {rel!r}")
    if len(loaded.hypotheses) != len(loaded.hypothesis_trees):
        raise ReflectionGuardError("the hypotheses loaded are not the hypotheses of the record (hypothesis count differs)")
    for h, htree in zip(loaded.hypotheses, loaded.hypothesis_trees):
        if isinstance(h, BooleanAtom) or not _same_structure(htree, h):
            raise ReflectionGuardError(f"a hypothesis differs from the record's hypothesis tree: SymPy holds {h!r}")


def load(record: dict) -> LoadedReflection:
    """Load a reflection record. Raises RecordHashMismatch if it was altered, UnsupportedReflection on an `unsupported`
    record, MalformedRecord on a bad one."""
    if not isinstance(record, dict):
        raise MalformedRecord(f"a reflection record is a JSON object, not {type(record).__name__}")
    if "record_sha256" not in record:
        raise MalformedRecord("missing field: record_sha256")
    if record["record_sha256"] != record_hash(record):
        raise RecordHashMismatch("record_sha256 is not the hash of the record's canonical dump: the record was altered")
    if "unsupported" in record:
        raise UnsupportedReflection(record["unsupported"], record.get("reason", ""), record.get("declaration", ""))
    try:
        variables = record["variables"]
        tree = record["relation"]
        domains = {v["domain"] for v in variables}
        quantifier = record["quantification"]
        record_id = record["reflection_id"]
        hyp_trees = tuple(h["tree"] for h in record.get("hypotheses", []))
        names = [v["name"] for v in variables]
    except (KeyError, TypeError) as err:
        raise MalformedRecord(f"missing field: {err}") from err
    if quantifier != "forall":
        raise MalformedRecord(f"quantification {quantifier!r}: only \"forall\" is loaded")
    for htree in hyp_trees:
        if not isinstance(htree, dict) or htree.get("op") not in _RELATIONS:
            raise MalformedRecord(f"a hypothesis tree must be a relation (Eq, Ne, Le, Lt, Ge, Gt): {htree!r}")
    if len(set(names)) != len(names):
        raise MalformedRecord(f"duplicate variable names: {names}")
    for name in names:
        if not isinstance(name, str) or not _PLAIN.match(name):
            raise MalformedRecord(f"variable name {name!r} is not a plain identifier")
    if len(domains) > 1:
        raise MalformedRecord(f"more than one domain: {sorted(domains)}")
    domain = domains.pop() if domains else "Real"
    if domain != "Real":
        raise MalformedRecord(f"domain {domain!r}: only Real is supported")
    symbols = {name: Symbol(name, real=True) for name in names}
    relation = _build(tree, symbols)
    hypotheses = tuple(_build(t, symbols) for t in hyp_trees)
    loaded = LoadedReflection(
        relation=relation,
        variables=tuple(symbols[n] for n in names),
        domain=domain,
        quantifier=quantifier,
        hypotheses=hypotheses,
        record_id=record_id,
        declaration=record.get("declaration", ""),
        attachments=tuple(record.get("attachments", [])),
        tree=tree,
        hypothesis_trees=hyp_trees,
    )
    guard(loaded)
    return loaded


def load_file(path: "str | pathlib.Path") -> LoadedReflection:
    return load(json.loads(pathlib.Path(path).read_text()))


if __name__ == "__main__":  # pragma: no cover
    import sys

    for p in sys.argv[1:]:
        print(repr(load_file(p)))
