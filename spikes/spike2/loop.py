# /// script
# requires-python = ">=3.11"
# dependencies = ["sympy==1.13.3"]
# ///
"""Spike (throwaway): one pass of the interpretation loop.

Ask/Ingest: practitioner claims as sympy strings with symbol assumptions.
Conform:    naive projection to Lean text; Lean tries to prove, Plausible looks for
            counterexamples; the metaprogram reflects Lean's exact statement.
Confirm:    compare the reflection (Lean's meaning) with the original (practitioner's
            meaning) on sample points, and report the gap in the practitioner's terms.
"""
import itertools, json, re, subprocess, sys
import sympy as sp
from sympy.parsing.sympy_parser import parse_expr

CLAIMS = [  # (name, statement as written, {symbol: kind}); kind in nat | int
    ("c1", "(a + b)**2 = a**2 + 2*a*b + b**2", {"a": "int", "b": "int"}),
    ("c2", "n - 1 + 1 = n", {"n": "nat"}),
    ("c5", "a / a = 1", {"a": "int"}),
    ("c6", "x + n >= x", {"n": "nat", "x": "int"}),
]

def ingest(text, kinds):
    syms = {k: sp.Symbol(k, integer=True, nonnegative=(v == "nat")) for k, v in kinds.items()}
    lhs, op, rhs = re.split(r"\s*(=|>=|<=)\s*", text, maxsplit=1)
    L = parse_expr(lhs, local_dict=syms, evaluate=False)
    R = parse_expr(rhs, local_dict=syms, evaluate=False)
    # what sympy would have done with default evaluation (the Ingest hazard)
    evaluated = {"=": sp.Eq, ">=": sp.Ge, "<=": sp.Le}[op](parse_expr(lhs, local_dict=syms),
                                                            parse_expr(rhs, local_dict=syms))
    return syms, (L, op, R), evaluated

def to_lean(e):
    if isinstance(e, sp.Symbol): return e.name
    if isinstance(e, sp.Integer): return str(e)
    if isinstance(e, sp.Add):
        out = to_lean(e.args[0])
        for t in e.args[1:]:
            if isinstance(t, sp.Mul) and t.args[0] == -1:
                out += " - " + to_lean(sp.Mul(*t.args[1:], evaluate=False))
            elif isinstance(t, sp.Integer) and t < 0:
                out += f" - {-t}"
            else:
                out += " + " + to_lean(t)
        return f"({out})"
    if isinstance(e, sp.Mul):
        num = [a for a in e.args if not (isinstance(a, sp.Pow) and a.exp == -1)]
        den = [a.base for a in e.args if isinstance(a, sp.Pow) and a.exp == -1]
        s = " * ".join(to_lean(a) for a in num) or "1"
        for d in den: s = f"({s}) / {to_lean(d)}"
        return f"({s})"
    if isinstance(e, sp.Pow): return f"({to_lean(e.base)} ^ {to_lean(e.exp)})"
    raise ValueError(f"cannot project {e!r}")

def project(name, kinds, claim):
    L, op, R = claim
    binders = " ".join(f"({k} : {'Nat' if v == 'nat' else 'Int'})" for k, v in kinds.items())
    lop = {"=": "=", ">=": "≥", "<=": "≤"}[op]
    stmt = f"∀ {binders}, {to_lean(L)} {lop} {to_lean(R)}"
    return stmt

def lean_file(items):
    lines = ["import Spike2.Reflect", "import Plausible", ""]
    for name, stmt in items:
        lines += [f"theorem {name} : {stmt} := by first | omega | (intros; grind) | sorry",
                  f"#glassbox_reflect {name}",
                  f"example : {stmt} := by plausible", ""]
    return "\n".join(lines)

def run_lean(src):
    open("/w/Spike2/Gen.lean", "w").write(src)
    p = subprocess.run(["lake", "env", "lean", "Spike2/Gen.lean"], cwd="/w",
                       capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=600)
    return p.stdout + p.stderr

def meaning_gap(syms, kinds, original, refl):
    """Compare practitioner meaning vs Lean meaning on a small grid."""
    lean_syms = {k: sp.Symbol(k, integer=True) for k in kinds}
    ns = {**lean_syms, "Max": sp.Max, "Piecewise": sp.Piecewise, "floor": sp.floor,
          "sign": sp.sign, "Abs": sp.Abs, "Eq": sp.Eq, "Implies": sp.Implies, "True": True}
    # Strings come from our own Lean metaprogram (local, trusted); parsed with sympy.
    lean_concl = parse_expr(refl["concl"], local_dict=ns, evaluate=False)
    lean_hyps = [parse_expr(h, local_dict=ns, evaluate=False) for h in refl["hyps"]]
    L, op, R = original
    rel = {"=": sp.Eq, ">=": sp.Ge, "<=": sp.Le}[op]
    ranges = {k: (range(0, 5) if v == "nat" else range(-3, 4)) for k, v in kinds.items()}
    gaps = []
    for vals in itertools.product(*ranges.values()):
        env = dict(zip(ranges, vals))
        sub_p = {syms[k]: v for k, v in env.items()}
        sub_l = {lean_syms[k]: v for k, v in env.items()}
        try:
            lv, rv = sp.sympify(L.subs(sub_p).doit()), sp.sympify(R.subs(sub_p).doit())
            mine = "undefined" if (lv.has(sp.zoo, sp.nan) or rv.has(sp.zoo, sp.nan)) else bool(rel(lv, rv))
        except Exception:
            mine = "undefined"
        if not all(bool(h.subs(sub_l)) for h in lean_hyps):
            continue
        leans = bool(lean_concl.subs(sub_l))
        if mine != leans:
            gaps.append({"at": env, "your_meaning": mine, "lean_meaning": leans})
    return gaps

def main():
    items, ingested = [], {}
    for name, text, kinds in CLAIMS:
        syms, claim, evaluated = ingest(text, kinds)
        ingested[name] = (text, kinds, syms, claim, evaluated)
        items.append((name, project(name, kinds, claim)))
    out = run_lean(lean_file(items))
    refl = {}
    for line in out.splitlines():
        if "GLASSBOX " in line:
            j = json.loads(line.split("GLASSBOX ", 1)[1]); refl[j["name"]] = j
    report = []
    for (name, stmt) in items:
        text, kinds, syms, claim, evaluated = ingested[name]
        r = refl[name]
        status = "open" if "sorryAx" in r["axioms"] else "proved"
        cex = re.search(rf"Gen\.lean:(\d+).*?Found a counter-example!\n(.*?)\nissue", out, re.S)
        report.append({
            "claim": text,
            "sympy_default_evaluation": str(evaluated),
            "projected_lean": stmt,
            "lean_status": status,
            "lean_meaning_sympy": r["concl"] + (f"  given {r['hyps']}" if r["hyps"] else ""),
            "attached": r["attached"],
            "axioms": [a for a in r["axioms"] if a != "sorryAx"],
            "junk_lemmas": r["junk_lemmas"],
            "meaning_gap": meaning_gap(syms, kinds, claim, r)[:4],
        })
    # counterexamples, per example line
    report_cex = re.findall(r"Gen\.lean:(\d+):\d+: error: \n=+\nFound a counter-example!\n(.*?)\nissue: (.*?)\n", out)
    print(json.dumps({"claims": report, "plausible": report_cex}, indent=1, ensure_ascii=False))

if __name__ == "__main__":
    main()
