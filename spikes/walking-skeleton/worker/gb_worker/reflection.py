"""THROWAWAY SPIKE (S0/WP7-U5): the reflection. Deterministic, no model, derived ONLY from Lean's export of the declaration (`export_reader`): the TYPE of the constant Lean
checked, never the source text and never a re-parse of syntax. It lists what the drafter chose that a reader might not see: the types, every cast between number types (an
artefact does not record whether a cast was written or inserted, so every one is listed, and a written cast and an implicit coercion give the same bytes), the numerals and the
type each is read in, the quantifier order, the operations, and the junk-prone ones (division, real powers, natural subtraction, ...). It carries an id and the hash of the
export it was read from. It decides no status; it reads what Lean says. Imports: the standard library and `export_reader` only. THIS MODULE MUST NOT IMPORT PROJECTION (B9).
The FORM is throwaway, not S0/WP4b's representation.
"""

from __future__ import annotations

import hashlib
import json

from .export_reader import Export, escape

FORMAT = "throwaway-reflection-0"
TYPE_NAMES = {"Nat": "ℕ", "Int": "ℤ", "Rat": "ℚ", "Real": "ℝ", "Complex": "ℂ"}
INFIX = {
    "HAdd.hAdd": ("+", 65, "add"),
    "HSub.hSub": ("-", 65, "sub"),
    "HMul.hMul": ("*", 70, "mul"),
    "HDiv.hDiv": ("/", 70, "division"),
    "HMod.hMod": ("%", 70, "mod"),
    "HPow.hPow": ("^", 75, "power"),
}
# relation: name -> (symbol, number of leading type/instance args before the two operands, kind)
REL = {"Eq": ("=", 1, "equality"), "Ne": ("≠", 1, "inequality"), "LE.le": ("≤", 2, "le"), "LT.lt": ("<", 2, "lt"), "GE.ge": ("≥", 2, "ge"), "GT.gt": (">", 2, "gt")}
CASTS = {"Nat.cast": "ℕ", "Int.cast": "ℤ", "Rat.cast": "ℚ"}
UNARY = {"Neg.neg": ("neg", 2), "Inv.inv": ("inverse", 2), "Real.sqrt": ("sqrt", 0), "Real.log": ("log", 0)}
WHY = {
    "division/ring": "x / 0 = 0 for every x (division by zero has a value)",
    "division/nat": "x / 0 = 0, and the quotient of natural numbers or integers is rounded (7 / 2 = 3)",
    "division/other": "division by zero has a value (x / 0 = 0) in Lean and Mathlib",
    "real-power": "a real power x ^ y (Real.rpow) has values by convention: 0 ^ 0 = 1, 0 ^ y = 0 for y ≠ 0, and a negative base has a value by a formula",
    "integer-power": "a power with an integer exponent has a value at 0 ^ (-n): it is 0",
    "nat-subtraction": "a - b = 0 when b > a: natural-number subtraction truncates",
    "inverse": "0⁻¹ = 0: the inverse of zero has a value",
    "modulus": "x % 0 = x: a modulus of zero has a value",
    "sqrt": "the square root of a negative real is 0",
    "log": "log 0 = 0, and log of a negative number is log of its absolute value",
    "deriv": "deriv f x is 0 where f is not differentiable at x",
    "int-to-nat": "the natural number of a negative integer is 0",
}


def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def spine(e):
    args = []
    while e[0] == "app":
        args.append(e[2])
        e = e[1]
    args.reverse()
    return e, args


def has_loose(e, k: int) -> bool:
    t = e[0]
    if t == "bvar":
        return e[1] == k
    if t == "app":
        return has_loose(e[1], k) or has_loose(e[2], k)
    if t in ("lam", "pi"):
        return has_loose(e[3], k) or has_loose(e[4], k + 1)
    if t == "let":
        return has_loose(e[2], k) or has_loose(e[3], k) or has_loose(e[4], k + 1)
    if t == "proj":
        return has_loose(e[3], k)
    return False


def head_name(e) -> str:
    h, _ = spine(e)
    return h[1] if h[0] == "const" else ""


# An instance argument is decided by the EXPORT: the argument position is instance-implicit in the callee's own type (`Export.inst_positions`), never by a name. Such an argument is not
# printed (shown `_`) and is walked QUIETLY (casts, operations and numerals inside it are recorded; its constants and types are not listed). KNOWN BLIND SPOT: an instance that is
# elided is never compared with the library's (a local instance that changes what `*` means is not shown; the operator forms HAdd.hAdd, HMul.hMul ... skip their instance by position).
PROP_HEADS = {"And", "Or", "Not", "Iff", "Exists", "True", "False", "Eq", "Ne", "LE.le", "LT.lt", "GE.ge", "GT.gt", "HasDerivAt"}


def looks_prop(e) -> bool:
    if e[0] == "pi":
        return True
    n = head_name(e)
    return n in PROP_HEADS


class Reader:
    def __init__(self, x: Export):
        self.x = x
        self.quantifiers: list[dict] = []
        self.lambdas: list[dict] = []
        self.casts: list[dict] = []
        self.numerals: dict[tuple, int] = {}
        self.ops: dict[tuple, int] = {}
        self.types: set[str] = set()
        self.constants: set[str] = set()
        self.shadowed: set[str] = set()
        self.quiet = 0

    # ---- printing
    def pp(self, e, ctx, prec=0) -> str:
        k = e[0]
        if k == "bvar":
            return ctx[-1 - e[1]] if e[1] < len(ctx) else f"#{e[1]}"
        if k == "sort":
            lv = self.x.level_kind(e[1])
            return "Prop" if lv == "zero" else "Type" if lv == "one" else "Sort"
        if k == "const":
            if e[1] in TYPE_NAMES:
                # a short name is used only for the library type: a constant of this name that is not an inductive type in the export (a drafter's own axiom named Real) is printed as it is
                if self.x.is_inductive(e[1]):
                    return TYPE_NAMES[e[1]]
                self.shadowed.add(e[1])
            return e[1]
        if k == "lit":
            return e[2] if e[1] == "nat" else escape(json.dumps(e[2], ensure_ascii=False))
        if k == "lam":
            s = f"fun {e[1]} : {self.pp(e[3], ctx)} => {self.pp(e[4], ctx + [e[1]])}"
            return f"({s})" if prec > 0 else s
        if k == "pi":
            if has_loose(e[4], 0):
                b = {"implicit": "{%s : %s}", "strictImplicit": "{{%s : %s}}"}.get(e[2], "%s : %s") % (e[1], self.pp(e[3], ctx))
                s = f"∀ {b}, {self.pp(e[4], ctx + [e[1]])}"
                return f"({s})" if prec > 0 else s
            s = f"{self.pp(e[3], ctx, 26)} → {self.pp(e[4], ctx + [e[1]], 25)}"
            return f"({s})" if prec > 25 else s
        if k == "let":
            s = f"let {e[1]} : {self.pp(e[2], ctx)} := {self.pp(e[3], ctx)}; {self.pp(e[4], ctx + [e[1]])}"
            return f"({s})" if prec > 0 else s
        if k == "proj":
            return f"{self.pp(e[3], ctx, 100)}.{e[2] + 1}"
        return self.pp_app(e, ctx, prec)

    def pp_app(self, e, ctx, prec) -> str:
        h, a = spine(e)
        n = h[1] if h[0] == "const" else ""

        def wrap(s, p):
            return f"({s})" if prec > p else s

        if n in CASTS and len(a) >= 3:
            return wrap(f"↑{self.pp(a[2], ctx, 100)}", 100)
        if n == "OfNat.ofNat" and len(a) >= 3 and a[1][0] == "lit":
            return a[1][2]
        if n in INFIX and len(a) >= 6:
            sym, p, _ = INFIX[n]
            return wrap(f"{self.pp(a[4], ctx, p)} {sym} {self.pp(a[5], ctx, p + 1)}", p)
        if n in REL and len(a) >= 3:
            sym, skip, _ = REL[n]
            return wrap(f"{self.pp(a[skip], ctx, 51)} {sym} {self.pp(a[skip + 1], ctx, 51)}", 50)
        if n in ("And", "Or") and len(a) == 2:
            sym, p = ("∧", 35) if n == "And" else ("∨", 30)
            return wrap(f"{self.pp(a[0], ctx, p + 1)} {sym} {self.pp(a[1], ctx, p)}", p)
        if n == "Not" and len(a) == 1:
            return wrap(f"¬{self.pp(a[0], ctx, 100)}", 100)
        if n == "Exists" and len(a) == 2 and a[1][0] == "lam":
            lam = a[1]
            s = f"∃ {lam[1]} : {self.pp(lam[3], ctx)}, {self.pp(lam[4], ctx + [lam[1]])}"
            return wrap(s, 0)
        if n == "Finset.sum" and len(a) == 5 and a[4][0] == "lam":
            lam = a[4]
            s = f"∑ {lam[1]} ∈ {self.pp(a[3], ctx, 0)}, {self.pp(lam[4], ctx + [lam[1]])}"
            return wrap(s, 0)
        if n == "Finset.range" and len(a) == 1:
            return wrap(f"range {self.pp(a[0], ctx, 100)}", 10)  # an application: parenthesised as an argument (`card ℕ (range n)`, not `card ℕ range n`)
        if n in UNARY and len(a) > UNARY[n][1]:
            kind = UNARY[n][0]
            sym = {"neg": "-", "inverse": "", "sqrt": "√", "log": "log "}[kind]
            x = self.pp(a[UNARY[n][1]], ctx, 100)
            return wrap(f"{x}⁻¹" if kind == "inverse" else f"{sym}{x}", 100)
        if n == "HasDerivAt" and len(a) >= 8:
            return wrap("HasDerivAt " + " ".join(self.pp(x, ctx, 100) for x in a[-3:]), 10)
        head = self.pp(h, ctx, 100)
        inst = self.x.inst_positions(n) if n else None
        shown = ["_" if inst and i in inst else self.pp(x, ctx, 100) for i, x in enumerate(a)]
        return wrap(" ".join([head, *shown]), 10)

    # ---- reading
    def ty(self, e, ctx) -> str:
        s = self.pp(e, ctx)
        if not self.quiet:
            self.types.add(s)
        return s

    def op(self, kind, types):
        key = (kind, tuple(types))
        self.ops[key] = self.ops.get(key, 0) + 1

    def walk(self, e, ctx):
        k = e[0]
        if k == "const":
            if not self.quiet:
                self.constants.add(e[1])
        elif k == "pi":
            t = self.ty(e[3], ctx) if e[2] != "instImplicit" else None
            if has_loose(e[4], 0) and e[2] != "instImplicit":
                self.quantifiers.append({"kind": "∀", "name": e[1], "type": t})
            self.walk(e[3], ctx)
            self.walk(e[4], ctx + [e[1]])
        elif k == "lam":
            self.lambdas.append({"name": e[1], "type": self.ty(e[3], ctx)})
            self.walk(e[3], ctx)
            self.walk(e[4], ctx + [e[1]])
        elif k == "let":
            for s in e[2:4]:
                self.walk(s, ctx)
            self.walk(e[4], ctx + [e[1]])
        elif k == "proj":
            self.walk(e[3], ctx)
        elif k == "app":
            self.walk_app(e, ctx)

    def walk_args(self, args, ctx, head: str = ""):
        inst = self.x.inst_positions(head) if head else None
        for i, x in enumerate(args):
            if inst and i in inst:
                self.quiet += 1
                try:
                    self.walk(x, ctx)
                finally:
                    self.quiet -= 1
            else:
                self.walk(x, ctx)

    def walk_app(self, e, ctx):
        h, a = spine(e)
        n = h[1] if h[0] == "const" else ""
        if n and not self.quiet:
            self.constants.add(n)
        if n in CASTS and len(a) >= 3:
            self.casts.append({"function": n, "from": CASTS[n], "to": self.ty(a[0], ctx), "operand": self.pp(a[2], ctx)})
            if not self.quiet:
                self.types.add(CASTS[n])
            self.walk(a[0], ctx)
            self.walk(a[2], ctx)
        elif n == "Int.toNat" and len(a) == 1:
            self.casts.append({"function": n, "from": "ℤ", "to": "ℕ", "operand": self.pp(a[0], ctx)})
            self.op("int-to-nat", ["ℤ"])
            if not self.quiet:
                self.types.update(["ℤ", "ℕ"])
            self.walk(a[0], ctx)
        elif n == "OfNat.ofNat" and len(a) >= 3 and a[1][0] == "lit":
            key = (a[1][2], self.ty(a[0], ctx))
            self.numerals[key] = self.numerals.get(key, 0) + 1
            self.walk(a[0], ctx)
        elif n in INFIX and len(a) >= 6:
            kind = INFIX[n][2]
            ta, tb = self.ty(a[0], ctx), self.ty(a[1], ctx)
            self.op(kind, [ta, tb] if kind == "power" or ta != tb else [ta])
            self.walk(a[0], ctx)
            self.walk(a[1], ctx)
            self.walk(a[4], ctx)
            self.walk(a[5], ctx)
        elif n in REL and len(a) >= 3:
            skip = REL[n][1]
            self.op(REL[n][2], [self.ty(a[0], ctx)])
            self.walk(a[0], ctx)
            self.walk(a[skip], ctx)
            self.walk(a[skip + 1], ctx)
        elif n == "Exists" and len(a) == 2 and a[1][0] == "lam":
            lam = a[1]
            self.quantifiers.append({"kind": "∃", "name": lam[1], "type": self.ty(lam[3], ctx)})
            self.walk(lam[3], ctx)
            self.walk(lam[4], ctx + [lam[1]])
        elif n == "Finset.sum" and len(a) == 5:
            self.op("sum", [self.ty(a[0], ctx), self.ty(a[1], ctx)])
            self.walk(a[0], ctx)
            self.walk(a[1], ctx)
            self.walk(a[3], ctx)
            self.walk(a[4], ctx)
        elif n == "HasDerivAt" and len(a) >= 8:
            self.op("derivative-at", [self.ty(a[0], ctx), self.ty(a[2], ctx)])
            for x in (a[0], a[2], *a[-3:]):
                self.walk(x, ctx)
        elif n == "deriv" and len(a) >= 7:
            self.op("deriv", [self.ty(a[0], ctx), self.ty(a[2], ctx)])
            for x in (a[0], a[2], *a[-2:]):
                self.walk(x, ctx)
        elif n in UNARY and len(a) > UNARY[n][1]:
            kind, idx = UNARY[n]
            self.op(kind, [self.ty(a[0], ctx)] if idx else ["ℝ"])
            if not self.quiet:
                self.constants.add(n)
            self.walk(a[idx], ctx)
        else:
            if n:
                if not self.quiet:
                    self.constants.add(n)
            else:
                self.walk(h, ctx)
            self.walk_args(a, ctx, n)


def _junk(ops: dict[tuple, int]) -> list[dict]:
    out = []
    for (kind, types), count in ops.items():
        carrier = types[0]
        j = None
        if kind == "division":
            j = ("division", "division/nat" if carrier in ("ℕ", "ℤ") else "division/ring" if carrier in ("ℝ", "ℚ", "ℂ") else "division/other", {})
        elif kind == "power" and types[1] != "ℕ":
            if types[1] == "ℤ":
                j = ("integer-power", "integer-power", {"exponent_type": "ℤ"})
            else:
                j = ("real-power", "real-power", {"exponent_type": types[1]})
        elif kind == "sub" and carrier == "ℕ":
            j = ("nat-subtraction", "nat-subtraction", {})
        elif kind in ("inverse", "mod", "sqrt", "log", "deriv"):
            j = ("modulus" if kind == "mod" else kind, "modulus" if kind == "mod" else kind, {})
        elif kind == "int-to-nat":
            j = ("int-to-nat", "int-to-nat", {})
        if j:
            out.append({"kind": j[0], "carrier": carrier, "count": count, "why": WHY[j[1]], **j[2]})
    return out


def derive(x: Export, decl: str | list[str]) -> dict:
    stmt = x.statement(decl)
    r = Reader(x)
    r.constants.clear()
    telescope = []
    e, ctx = stmt, []
    while e[0] == "pi":
        telescope.append(
            {"name": e[1], "type": r.pp(e[3], ctx), "binder_info": e[2], "role": "variable" if has_loose(e[4], 0) else "hypothesis" if looks_prop(e[3]) else "unused-input"}
        )
        ctx = ctx + [e[1]]
        e = e[4]
    conclusion = e
    r.walk(stmt, [])
    ops = [{"kind": k, "types": list(t), "count": c} for (k, t), c in r.ops.items()]
    numerals = [{"value": v, "type": t, "count": c} for (v, t), c in r.numerals.items()]
    junk = _junk(r.ops)
    statement = r.pp(stmt, [])
    flags = []
    if conclusion[0] == "const" and conclusion[1] == "True":
        flags.append({"kind": "trivial-conclusion", "why": "the statement's conclusion is `True`: the constant Lean checked says nothing, whatever text it was written from"})
    if r.shadowed:
        flags.append({"kind": "shadowed-type-name", "why": "a constant named " + ", ".join(sorted(r.shadowed)) + " is not the library type of that name (it is not an inductive type in the export): it is printed as written, not as ℝ/ℕ/ℤ/ℚ/ℂ"})
    quant = ", ".join(f"{q['kind']} {q['name']} : {q['type']}" for q in r.quantifiers) or "none"
    casts = "; ".join(f"{c['from']} to {c['to']} of {c['operand']}" for c in r.casts) or "none"
    readable = [
        f"Statement, as Lean checked it: {statement}",
        "Inputs (the leading binders; a hypothesis is an input that reads as a proposition and whose value the rest does not use; an unused input is any other input the rest does not use): "
        + ("; ".join(f"{b['name']} : {b['type']}" + {"hypothesis": " (hypothesis)", "unused-input": " (unused input)"}.get(b["role"], "") for b in telescope) or "none"),
        f"Quantifiers, outermost first: {quant}",
        f"Types in play: {', '.join(sorted(r.types)) or 'none'}",
        f"Casts between number types (every one, written or inserted; the artefact does not say which): {casts}",
        "Numerals and the type each is read in: " + ("; ".join(f"{n['value']} in {n['type']} (x{n['count']})" for n in numerals) or "none"),
        "Operations: " + ("; ".join(f"{o['kind']} {' '.join(o['types'])} (x{o['count']})" for o in ops) or "none"),
        "Junk-prone (they have a value where a reader may expect none): "
        + ("; ".join(f"{j['kind']} on {j['carrier']}: {j['why']}" for j in junk) or "none"),
    ]
    readable += [f"FLAG {f['kind']}: {f['why']}" for f in flags]
    return {
        "statement": statement,
        "binders": telescope,
        "quantifiers": r.quantifiers,
        "lambda_binders": r.lambdas,
        "types": sorted(r.types),
        "casts": r.casts,
        "numerals": numerals,
        "operations": ops,
        "junk_prone": junk,
        "flags": flags,
        "constants": sorted(r.constants),
        "readable": readable,
    }


def reflect_export(x: Export, decl: str | list[str]) -> dict:
    content = derive(x, decl)
    rid = "refl-" + hashlib.sha256((x.sha256 + "\n").encode() + canonical(content)).hexdigest()[:16]
    return {"format": FORMAT, "id": rid, "artefact_sha256": x.sha256, **content}


def reflect(export: bytes, declaration: str | list[str]) -> dict:
    return reflect_export(Export(export), declaration)
