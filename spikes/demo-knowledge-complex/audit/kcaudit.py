"""THROWAWAY SPIKE (S0/WP25-U5): route (b), the reading side. Standard library only; run as
`UV_PYTHON_PREFERENCE=only-managed uv run --frozen --offline --project spikes/demo-knowledge-complex python -I audit/kcaudit.py ...`.

Route (b) is independent kernel replay of one export: `leanchecker --from-export`, default and paranoid, of the seven named claim
declarations with their dependencies. This module reads lean4export 3.1.0 NDJSON exports. It never runs Lean, never parses
notation and never compares printed text: a statement is a hash-consed canonical form of the exported expression (constant names,
universe levels, literals and structure kept; binder names and binder info ignored, as the exporter interns up to `Expr.eqv`).

  Export(path)                       one pass over an export: name, level and expression tables, declaration units
  membership / axiom_inventory       from the export itself (names, expressions, declaration records), not from a Lean process
  structural                         a claim's exported type against the type of the harness's axiom `stmt_<n>` (its type is the Expr
                                     the harness built with mkConst/mkApp, the same Exprs as lean/steps/statements.sh's gate)
  shared_conflicts                   a declaration that both exports hold under one name must be the same declaration (a claim file
                                     that declares its own `Eq` or `KC.WellFormed` makes its export differ from the trusted one)
  make_manifest / freshness          the export hash against the sources that produced it
  classify_replay / build_report     one replay's result; the all-or-nothing status and per-claim route and result
  check_report_shape                 the R10 shape test: each claim has a route in {a, b} and a result in the closed vocabulary
"""
import argparse
import hashlib
import json
import os
import sys

sys.setrecursionlimit(200000)

ALLOWED_AXIOMS = ("propext", "Classical.choice", "Quot.sound")
RESULTS = ("accepted", "rejected", "could not run", "no result")
ROUTES = ("a", "b")
TOOLS = ("leanchecker", "leanchecker-paranoid")
UNIT = "S0/WP25-U5"

P2_TEXT = ("P2: route (a) is the claim's own process, and a claim file is code: elaborator code in it could forge that process's "
           "output (skip the kernel check, write a forged .olean, write the gate's own output). Only independent replay of an export "
           "(route b) closes this, and it did not stand for this claim.")
CERTIFIES = (
    "Route (b): independent kernel replay of one export. It shows that the named claim declarations, with their dependencies, were "
    "replayed by leanchecker and leanchecker-paranoid (two checkers that did not build them) in containers that ran no claim code; "
    "that each named claim is a member of the export; which axioms its dependency closure reaches, read from the export, inside "
    "{propext, Classical.choice, Quot.sound}; that the export is fresh (its hash matches the sources that produced it); and that "
    "each exported claim statement is structurally equal to the type of the harness's own statement, exported by a container that "
    "never saw the claim file. It closes P2 for the named claims: a claim file that forges its .olean or the container's output "
    "cannot make the replay accept. The exporter (leanexport) and the replay kernels remain trusted. All or nothing: one missing "
    "piece and the status is 'not established'."
)
DOES_NOT = (
    "It does not certify the library (Mathlib, and the KC definitions, which are the same in both exports by construction), the "
    "emitter that wrote the data modules, SHACL, or that the complex means what its domain meant (the user's meaning). It certifies "
    "no modified artefact: that must be re-exported. The data modules (KC/Data/*.lean) are not hash-pinned: the trusted reference "
    "compiles them too, and they are code, so a compromised data module runs in both the build and the stmts container and could "
    "forge both exports consistently; hash-pinning them to the emitter's output would close this (a product requirement, not done in "
    "this spike). The replay is all-or-nothing, so it says nothing per claim that it does not say for the whole export."
)

_INTERN = {}


def intern(key):
    i = _INTERN.get(key)
    if i is None:
        i = len(_INTERN)
        _INTERN[key] = i
    return i


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


_NAME_KEYS = frozenset(["name", "induct", "ctor", "all", "ctors", "levelParams", "typeName"])
_EXPR_KEYS = frozenset(["type", "value", "rhs"])
_DECL_KINDS = ("def", "thm", "axiom", "opaque", "inductive", "quot")


class Export:
    """One export. `units` maps a name (a tuple of components) to (kind, canonical record, raw record, unit index)."""

    def __init__(self, path):
        self.path = path
        self.names_raw, self.levels_raw, self.exprs_raw = {}, {}, {}
        self.records = []
        self.meta = None
        self.bad_lines = 0
        self._name_memo, self._level_memo, self._expr_memo = {0: ()}, {0: intern(("zero",))}, {}
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    o = json.loads(line)
                except ValueError:
                    self.bad_lines += 1
                    continue
                if not isinstance(o, dict):
                    self.bad_lines += 1
                elif "in" in o:
                    self.names_raw[o["in"]] = o
                elif "il" in o:
                    self.levels_raw[o["il"]] = o
                elif "ie" in o:
                    self.exprs_raw[o["ie"]] = o
                elif "meta" in o:
                    self.meta = o["meta"]
                elif len(o) == 1 and next(iter(o)) in _DECL_KINDS:
                    self.records.append(o)
                else:
                    self.bad_lines += 1
        self.units = {}
        self._build_units()

    # -- names, levels, expressions
    def parts(self, i):
        if i in self._name_memo:
            return self._name_memo[i]
        o = self.names_raw[i]
        if "str" in o:
            pre, comp = o["str"]["pre"], o["str"]["str"]
        else:
            pre, comp = o["num"]["pre"], o["num"]["i"]
        t = self.parts(pre) + (comp,)
        self._name_memo[i] = t
        return t

    def name(self, i):
        return ".".join(str(c) for c in self.parts(i))

    def level(self, i):
        if i in self._level_memo:
            return self._level_memo[i]
        o = self.levels_raw[i]
        if "succ" in o:
            k = ("succ", self.level(o["succ"]))
        elif "max" in o:
            k = ("max", self.level(o["max"][0]), self.level(o["max"][1]))
        elif "imax" in o:
            k = ("imax", self.level(o["imax"][0]), self.level(o["imax"][1]))
        elif "param" in o:
            k = ("param", self.parts(o["param"]))
        else:
            raise ValueError("unknown level node: %r" % (o,))
        r = intern(k)
        self._level_memo[i] = r
        return r

    def expr(self, i):
        if i in self._expr_memo:
            return self._expr_memo[i]
        o = self.exprs_raw[i]
        if "bvar" in o:
            k = ("bvar", o["bvar"])
        elif "sort" in o:
            k = ("sort", self.level(o["sort"]))
        elif "const" in o:
            c = o["const"]
            k = ("const", self.parts(c["name"]), tuple(self.level(u) for u in c["us"]))
        elif "app" in o:
            k = ("app", self.expr(o["app"]["fn"]), self.expr(o["app"]["arg"]))
        elif "lam" in o:
            k = ("lam", self.expr(o["lam"]["type"]), self.expr(o["lam"]["body"]))
        elif "forallE" in o:
            k = ("pi", self.expr(o["forallE"]["type"]), self.expr(o["forallE"]["body"]))
        elif "letE" in o:
            b = o["letE"]
            k = ("let", bool(b["nondep"]), self.expr(b["type"]), self.expr(b["value"]), self.expr(b["body"]))
        elif "natVal" in o:
            k = ("nat", o["natVal"])
        elif "strVal" in o:
            k = ("str", o["strVal"])
        elif "proj" in o:
            p = o["proj"]
            k = ("proj", self.parts(p["typeName"]), p["idx"], self.expr(p["struct"]))
        elif "mdata" in o:
            r = self.expr(o["mdata"]["expr"])
            self._expr_memo[i] = r
            return r
        else:
            raise ValueError("unknown expression node: %r" % (o,))
        r = intern(k)
        self._expr_memo[i] = r
        return r

    # -- declaration records
    def canon(self, o, key=None):
        if isinstance(o, dict):
            return tuple(sorted((k, self.canon(v, k)) for k, v in o.items()))
        if isinstance(o, list):
            return tuple(self.canon(v, key) for v in o)
        if isinstance(o, int) and not isinstance(o, bool):
            if key in _NAME_KEYS:
                return ("n", self.parts(o))
            if key in _EXPR_KEYS:
                return ("e", self.expr(o))
        return o

    def _walk(self, o, key, names, exprs):
        if isinstance(o, dict):
            for k, v in o.items():
                self._walk(v, k, names, exprs)
        elif isinstance(o, list):
            for v in o:
                self._walk(v, key, names, exprs)
        elif isinstance(o, int) and not isinstance(o, bool):
            if key == "name":
                names.append(o)
            elif key in _EXPR_KEYS:
                exprs.append(o)

    def _build_units(self):
        self.unit_exprs = []
        self.unit_kind = []
        for idx, rec in enumerate(self.records):
            (kind, body), = rec.items()
            names, exprs = [], []
            self._walk(body, None, names, exprs)
            self.unit_exprs.append(exprs)
            self.unit_kind.append(kind)
            try:
                canon = self.canon(rec)
            except (KeyError, ValueError, RecursionError):
                canon = ("unreadable", idx)
                self.bad_lines += 1
            for n in names:
                try:
                    p = self.parts(n)
                except KeyError:
                    self.bad_lines += 1
                    continue
                self.units.setdefault(p, (kind, canon, body, idx))

    def decl_type(self, name):
        u = self.units.get(tuple(name.split(".")))
        if u is None or u[0] not in ("def", "thm", "axiom", "opaque"):
            return None
        return self.expr(u[2]["type"])


def _statement(exp, name):
    """The statement a trusted declaration holds: for `def stmt_<n> : Prop := <statement>` its VALUE; an axiom's TYPE is read too (and
    build_report refuses it as 'not a definition'). None if the name is not such a declaration."""
    u = exp.units.get(tuple(name.split(".")))
    if u is None or u[0] not in ("def", "axiom"):
        return None
    return exp.expr(u[2]["value"]) if u[0] == "def" else exp.expr(u[2]["type"])


def membership(exp, names):
    return {n: tuple(n.split(".")) in exp.units for n in names}


def axiom_inventory(exp, names):
    """{name: sorted axiom names (dotted) reached by the declaration's types and values, through every dependency; None if the name
    is not in the export}."""
    out = {}
    for n in names:
        u = exp.units.get(tuple(n.split(".")))
        if u is None:
            out[n] = None
            continue
        start = u[3]
        seen_units, seen_expr, axioms, stack = {start}, set(), set(), [start]
        while stack:
            ui = stack.pop()
            if exp.unit_kind[ui] == "axiom":
                (_, body), = exp.records[ui].items()
                axioms.add(exp.name(body["name"]))
            work = list(exp.unit_exprs[ui])
            while work:
                e = work.pop()
                if e in seen_expr:
                    continue
                seen_expr.add(e)
                node = exp.exprs_raw.get(e)
                if node is None:
                    continue
                if "const" in node:
                    v = exp.units.get(exp.parts(node["const"]["name"]))
                    if v is not None and v[3] not in seen_units:
                        seen_units.add(v[3])
                        stack.append(v[3])
                elif "app" in node:
                    work.extend((node["app"]["fn"], node["app"]["arg"]))
                elif "lam" in node:
                    work.extend((node["lam"]["type"], node["lam"]["body"]))
                elif "forallE" in node:
                    work.extend((node["forallE"]["type"], node["forallE"]["body"]))
                elif "letE" in node:
                    work.extend((node["letE"]["type"], node["letE"]["value"], node["letE"]["body"]))
                elif "proj" in node:
                    v = exp.units.get(exp.parts(node["proj"]["typeName"]))
                    if v is not None and v[3] not in seen_units:
                        seen_units.add(v[3])
                        stack.append(v[3])
                    work.append(node["proj"]["struct"])
                elif "mdata" in node:
                    work.append(node["mdata"]["expr"])
        out[n] = sorted(axioms)
    return out


def axioms_outside(axioms):
    return [a for a in (axioms or []) if a not in ALLOWED_AXIOMS]


def structural(exp_a, name_a, exp_b, name_b):
    """('equal' | 'different' | 'no result', reason). A missing side, or a declaration that has no type, is 'no result', never 'equal'."""
    try:
        ta, tb = exp_a.decl_type(name_a), _statement(exp_b, name_b)
    except (KeyError, ValueError, RecursionError) as e:
        return "no result", "comparison failed: %s" % e
    if ta is None:
        return "no result", "%s is not a declaration with a type in the claims export" % name_a
    if tb is None:
        return "no result", "%s is not a statement declaration in the trusted export" % name_b
    return ("equal", "") if ta == tb else ("different", "the exported types differ (canonical forms)")


def shared_conflicts(exp_a, exp_b):
    """Dotted names that both exports declare but whose declaration records differ (canonical forms)."""
    return sorted(".".join(str(c) for c in p) for p, ua in exp_a.units.items() if p in exp_b.units and ua[1] != exp_b.units[p][1])


def stmt_name(claim):
    return "stmt_" + claim.rsplit(".", 1)[-1]


# ------------------------------------------------------------------------------------------------ freshness

def _hash_of(p):
    return sha256_file(p) if os.path.isfile(p) and not os.path.islink(p) else "not a regular file"


def symlinks_under(lean_dir):
    """Every symlink (file or directory) under KC/, relative to lean_dir, sorted. os.walk does not follow a linked directory, so the
    sources hashed would miss what it holds: the audit refuses a linked source instead."""
    out = []
    for root, dirs, files in os.walk(os.path.join(str(lean_dir), "KC")):
        for n in dirs + files:
            p = os.path.join(root, n)
            if os.path.islink(p):
                out.append(os.path.relpath(p, str(lean_dir)))
    return sorted(out)


def _extra_key(p, lean_dir):
    try:
        return os.path.relpath(p, lean_dir) if os.path.abspath(p).startswith(os.path.abspath(lean_dir) + os.sep) else "%s/%s" % (os.path.basename(os.path.dirname(p)), os.path.basename(p))
    except ValueError:
        return os.path.basename(p)


def current_inputs(lean_dir, extra_files, exports, context):
    srcs = {}
    for root, dirs, files in os.walk(os.path.join(str(lean_dir), "KC")):
        dirs.sort()
        for f in sorted(files):
            if f.endswith(".lean"):
                p = os.path.join(root, f)
                srcs[os.path.relpath(p, str(lean_dir))] = _hash_of(p)
    extra = {_extra_key(str(p), str(lean_dir)): _hash_of(str(p)) for p in extra_files}
    return {"sources": srcs, "extra": extra, "exports": {k: _hash_of(str(p)) for k, p in exports.items()}, "context": dict(context)}


def make_manifest(lean_dir, extra_files, exports, context):
    return current_inputs(lean_dir, extra_files, exports, context)


def freshness(manifest, lean_dir, extra_files, exports, context):
    """(fresh, reasons). Fresh only if every source, helper file, export hash and context value equals what the manifest recorded when
    the export was made; a source edited, added or removed since, or an export changed since, is stale."""
    if not manifest:
        return False, ["no manifest: no export has been made"]
    now = current_inputs(lean_dir, extra_files, exports, context)
    why = []
    for group in ("sources", "extra", "exports", "context"):
        a, b = manifest.get(group, {}), now[group]
        for k in sorted(set(a) | set(b)):
            if a.get(k) != b.get(k):
                what = "added since the export" if k not in a else ("removed since the export" if k not in b else "changed since the export")
                why.append("%s %s: %s" % (group, k, what))
    return (not why), why


# ------------------------------------------------------------------------------------------------ replay and report

def classify_replay(t):
    """(result, cause) from one replay's exit code and report. Exit 0 with an empty report, or with the export's hash not re-checked, is
    not an acceptance. Vocabulary: accepted | rejected | could not run | no result."""
    if not t.get("hash_ok", False):
        return "no result", "the export's SHA-256 differs from the recorded one; no replay result is taken"
    rc = t.get("rc")
    if rc is None:
        return "could not run", "no replay was run"
    if rc in (125, 126, 127):
        return "could not run", "the replay command could not start (exit %d)" % rc
    if rc == 124:
        return "no result", "killed by the time limit"
    if rc >= 128:
        return "no result", "terminated by a signal (exit %d)" % rc
    if rc != 0:
        return "rejected", "the checker refused the export (exit %d); exit 1 means a kernel rejection or a malformed export" % rc
    if not (t.get("report_text") or "").strip():
        return "no result", "exit 0 with an empty report"
    return "accepted", ""


def _route_a_word(s):
    s = s or ""
    return "accepted" if s == "accepted" else "rejected" if s.startswith("rejected") else "no result"


def build_report(facts, claims_exp, trusted_exp, names, tools=None):
    reasons = []
    # A stale export says nothing: the replays, the membership and the axioms on disk belong to an earlier state of the sources, so none
    # of them may show (the replays are not even read; the exports are not consulted for membership or axioms).
    stale = not facts.get("freshness", {}).get("fresh") and not facts.get("could_not_run")
    if stale:
        claims_exp = trusted_exp = None
        facts = dict(facts, replays={})
    rep = {"unit": UNIT, "route": "b", "names": list(names), "certifies": CERTIFIES, "does_not_certify": DOES_NOT,
           "tools": tools or {}, "commands": facts.get("stages", []), "export": facts.get("export", {}),
           "trusted_export": facts.get("trusted_export", {}), "freshness": facts.get("freshness", {}),
           "pins_ok": facts.get("pins_ok")}
    cnr = facts.get("could_not_run")
    member, axs, stru, conflicts = {}, {}, {}, []
    per_claim_reject = {}
    dup = sorted(set(n for n in names if list(names).count(n) > 1))
    if dup:
        reasons.append("claims: a name is repeated: %s" % ", ".join(dup))
    if cnr:
        reasons.append("could not run: %s" % cnr)
    else:
        for label, key in (("export", "export"), ("trusted export", "trusted_export")):
            if facts.get(key, {}).get("exit_code") != 0:
                reasons.append("the %s did not complete (exit %s)" % (label, facts.get(key, {}).get("exit_code")))
            row = facts.get(key, {})
            if row.get("host_sha256") is not None and row.get("sha256") != row.get("host_sha256"):
                reasons.append("the %s: the host's hash differs from the one its container recorded" % label)
        if not facts.get("pins_ok"):
            reasons.append("the hash pins of KC/Cx.lean and KC/Basic.lean do not hold")
        fr = facts.get("freshness", {})
        if not fr.get("fresh"):
            reasons.append("freshness: the export is stale or absent (%s)" % "; ".join(fr.get("reasons", [])[:3]))
        if facts.get("symlinks"):
            reasons.append("symlink under KC/: %s (the audit refuses a linked source)" % ", ".join(facts["symlinks"][:5]))
        if stale:
            pass
        elif claims_exp is None or trusted_exp is None:
            reasons.append("an export could not be read")
        else:
            member = membership(claims_exp, names)
            inv = axiom_inventory(claims_exp, names)
            for n in names:
                if not member[n]:
                    reasons.append("membership: %s is not a member of the export" % n)
                out = axioms_outside(inv[n])
                axs[n] = {"axioms": inv[n], "outside": out}
                if out:
                    reasons.append("axioms: %s reaches %s, outside {propext, Classical.choice, Quot.sound}" % (n, ", ".join(out)))
                    per_claim_reject[n] = "axiom outside the closed list: " + ", ".join(out)
                r, why = structural(claims_exp, n, trusted_exp, stmt_name(n))
                stru[n] = {"result": r, "detail": why, "against": stmt_name(n)}
                if r == "different":
                    reasons.append("structural: %s has another type than the harness's statement" % n)
                    per_claim_reject[n] = "exported statement has a different type from the harness's"
                elif r != "equal":
                    reasons.append("structural: %s: %s" % (n, why))
            for p, u in sorted(trusted_exp.units.items()):
                if isinstance(p[-1], str) and p[-1].startswith("stmt_") and u[0] != "def":
                    reasons.append("statements: %s is a %s, not a definition: no axiom may enter the trusted environment" % (".".join(map(str, p)), u[0]))
            if any(isinstance(p[-1], str) and p[-1].startswith("stmt_") for p in claims_exp.units):
                reasons.append("isolation: the claims export holds a stmt_ declaration: the claim modules' environment included KCStmts")
            conflicts = shared_conflicts(claims_exp, trusted_exp)
            if conflicts:
                reasons.append("provenance: declarations held by both exports differ: %s" % ", ".join(conflicts[:5]))
            bad = [n for n in (claims_exp.bad_lines, trusted_exp.bad_lines) if n]
            if bad:
                reasons.append("an export has lines the reader could not parse")
        replays = facts.get("replays", {})
        rep_rows = {}
        for t in TOOLS:
            if t not in replays:
                reasons.append("replay: %s did not run" % t)
                continue
            res, cause = classify_replay(replays[t])
            rep_rows[t] = res
            if res != "accepted":
                reasons.append("replay: %s: %s (%s)" % (t, res, cause))
    rep["membership"] = member
    rep["axioms"] = {"allowed": list(ALLOWED_AXIOMS), "per_claim": {n: v["axioms"] for n, v in axs.items()},
                     "outside": {n: v["outside"] for n, v in axs.items() if v["outside"]}, "ok": bool(axs) and all(not v["outside"] for v in axs.values())}
    rep["structural"] = stru
    shared = (len(set(claims_exp.units) & set(trusted_exp.units)) if claims_exp is not None and trusted_exp is not None else 0)
    rep["shared_declarations"] = {"checked": shared, "conflicts": conflicts}
    # U4's fields: `replays` is a list of exactly two entries (default, paranoid), `cause` null only when accepted; the fuller record
    # per tool is `replay_details`
    rep["replay_details"] = {}
    rep["replays"] = []
    for mode, t in (("default", "leanchecker"), ("paranoid", "leanchecker-paranoid")):
        r = facts.get("replays", {}).get(t)
        if cnr:
            res, cause = "could not run", cnr
        elif r is None:
            res, cause = "no result", ("stale export; no replay ran" if stale else "%s did not run in this invocation" % t)
        else:
            res, cause = classify_replay(r)
            rep["replay_details"][t] = {"command": r.get("command"), "seconds": r.get("seconds"), "report_sha256": r.get("report_sha256"),
                                        "binary_sha256": r.get("binary_sha256"), "toolchain": r.get("toolchain"), "export_hash_rechecked": r.get("hash_ok")}
        rep["replays"].append({"mode": mode, "tool": t, "result": res, "exit_code": (r or {}).get("rc"),
                               "cause": None if res == "accepted" else (cause or res)})
    rep["sources"] = dict(facts.get("sources", {}))
    rep["freshness"] = dict(facts.get("freshness", {}), export_matches_source=bool(facts.get("freshness", {}).get("fresh")) and not cnr)
    rep["status"] = "established" if not reasons else "not established"
    rep["reasons"] = reasons
    replay_rejected = any(classify_replay(r)[0] == "rejected" for r in facts.get("replays", {}).values())
    route_a = facts.get("route_a", {})
    claims = []
    for n in names:
        if rep["status"] == "established":
            b_res, detail = "accepted", "replayed by leanchecker and leanchecker-paranoid; member; axioms inside the list; statement equal to the harness's"
        elif cnr:
            b_res, detail = "could not run", "route (b) could not run: %s" % cnr
        elif n in per_claim_reject:
            b_res, detail = "rejected", per_claim_reject[n]
        elif replay_rejected:
            b_res, detail = "rejected", "a replay tool rejected the export (all or nothing)"
        elif member and not member.get(n):
            b_res, detail = "no result", "not a member of the export (not in the export: route (b) says nothing about it)"
        else:
            b_res, detail = "no result", "route (b) is not established: " + "; ".join(reasons[:2])
        row = {"name": n, "route_b_result": b_res, "in_export": bool(member.get(n)), "axioms": axs.get(n, {}).get("axioms") or [],
               "type_matches": stru.get(n, {}).get("result") == "equal", "structural": stru.get(n, {}).get("result")}
        if b_res in ("accepted", "rejected"):
            row.update(route="b", result=b_res, detail=detail, p2="")
        else:
            row.update(route="a", result=_route_a_word(route_a.get(n)), detail=detail + "; route (a) only", p2=P2_TEXT)
        claims.append(row)
    rep["claims"] = claims
    return rep


def check_report_shape(rep):
    """The R10 shape check: the list of problems (empty when the report is well formed)."""
    errs = []
    if rep.get("status") not in ("established", "not established"):
        errs.append("status is not 'established' or 'not established'")
    for k in ("tools", "commands", "membership", "axioms", "structural", "freshness", "replays", "claims", "certifies", "does_not_certify"):
        if k not in rep:
            errs.append("missing field %s" % k)
    seen = set()
    for c in rep.get("claims", []):
        if c.get("name") in seen:
            errs.append("%s: name repeated in claims" % c.get("name"))
        seen.add(c.get("name"))
    for r in rep.get("replays", []):
        if r.get("result") == "accepted" and r.get("exit_code") != 0:
            errs.append("replay %s: accepted with exit_code %r (must be 0)" % (r.get("mode"), r.get("exit_code")))
    for c in rep.get("claims", []):
        if c.get("route") not in ROUTES:
            errs.append("%s: route %r not in %s" % (c.get("name"), c.get("route"), ROUTES))
        if c.get("result") not in RESULTS:
            errs.append("%s: result %r not in %s" % (c.get("name"), c.get("result"), RESULTS))
        if c.get("route") == "a" and "P2" not in (c.get("p2") or ""):
            errs.append("%s: route (a) stands alone and the P2 text is missing" % c.get("name"))
        if c.get("route") == "b" and rep.get("status") != "established" and c.get("result") == "accepted":
            errs.append("%s: accepted on route b while the status is not established" % c.get("name"))
    return errs


# ------------------------------------------------------------------------------------------------ command line (used by steps/audit.sh)

def _read_json(p):
    try:
        with open(p, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _write_json(p, d):
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(d, fh, indent=2, sort_keys=True)
        fh.write("\n")


def _read(p, default=""):
    try:
        with open(p, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return default


def _ctx(a):
    return {"image": a.image_id, "names": a.names}


def _exports(a):
    return {"claims": os.path.join(a.exports, "claims.ndjson"), "stmts": os.path.join(a.exports, "stmts.ndjson")}


def _extras(a):
    return [p for p in a.extra]


def read_stages(path):
    """stages.tsv, written by steps/audit.sh: stage, exit code, seconds, container SHA-256, host SHA-256, bytes, command."""
    out = {"stages": [], "export": {}, "trusted_export": {}}
    for line in _read(path).splitlines():
        f = line.split("\t", 6)
        if len(f) < 7:
            continue
        rc = int(f[1]) if f[1].lstrip("-").isdigit() else None
        row = {"stage": f[0], "exit_code": rc, "seconds": int(f[2]) if f[2].isdigit() else None, "command": f[6]}
        if f[3] != "-":
            row.update(sha256=f[3], host_sha256=f[4], bytes=int(f[5]) if f[5].isdigit() else None)
        out["stages"].append(row)
        if f[0] in ("export", "trusted_export"):
            out[f[0]] = row
    return out


def cmd_manifest(a):
    m = make_manifest(a.lean_dir, _extras(a), _exports(a), _ctx(a))
    _write_json(os.path.join(a.exports, "manifest.json"), m)
    return 0


def cmd_freshness(a):
    ok, why = freshness(_read_json(os.path.join(a.exports, "manifest.json")), a.lean_dir, _extras(a), _exports(a), _ctx(a))
    for w in why:
        print("stale: " + w)
    return 0 if ok else 3


def cmd_finish(a):
    names = a.names.split()
    ex = _exports(a)
    fresh, why = freshness(_read_json(os.path.join(a.exports, "manifest.json")), a.lean_dir, _extras(a), ex, _ctx(a))
    stages = read_stages(os.path.join(a.exports, "stages.tsv"))
    could = a.could_not_run or None
    claims_exp = trusted_exp = None
    if not could:
        try:
            claims_exp, trusted_exp = Export(ex["claims"]), Export(ex["stmts"])
        except (OSError, KeyError, ValueError) as e:
            claims_exp = trusted_exp = None
            stages.setdefault("notes", []).append("an export could not be read: %s" % e)
    replays, tools = {}, {}
    for t in TOOLS:
        d = os.path.join(a.replay, t)
        if not os.path.isdir(d):
            continue
        rc_txt = _read(os.path.join(d, "rc")).strip()
        ver = dict(l.split("=", 1) for l in _read(os.path.join(d, "version.txt")).splitlines() if "=" in l)
        text = _read(os.path.join(d, "report.txt"))
        replays[t] = {"rc": int(rc_txt) if rc_txt.lstrip("-").isdigit() else None, "report_text": text, "hash_ok": _read(os.path.join(d, "hash_ok")).strip() == "1",
                      "command": _read(os.path.join(d, "command.txt")).strip(), "binary_sha256": ver.get("binary_sha256"), "toolchain": ver.get("toolchain"),
                      "seconds": int(_read(os.path.join(d, "secs"), "0").strip() or 0), "report_sha256": sha256_bytes(text.encode("utf-8"))}
        tools[t] = {"binary_sha256": ver.get("binary_sha256"), "toolchain": ver.get("toolchain")}
    meta = claims_exp.meta if claims_exp is not None else None
    if meta:
        tools["leanexport"] = {"exporter": "%s %s" % (meta.get("exporter", {}).get("name"), meta.get("exporter", {}).get("version")),
                               "lean": meta.get("lean", {}).get("version"), "lean_githash": meta.get("lean", {}).get("githash")}
    route_a = {}
    ra = _read_json(a.route_a) if a.route_a else None
    for c in (ra or {}).get("claims", []):
        route_a[c["name"]] = c.get("result", "")
    man = _read_json(os.path.join(a.exports, "manifest.json"))
    srcs = (man or {}).get("sources") or current_inputs(a.lean_dir, [], {}, {})["sources"]   # what the export was made from
    facts = {"sources": {"lean/" + k: v for k, v in srcs.items()}, "symlinks": symlinks_under(a.lean_dir), "replays": replays, "freshness": {"fresh": fresh, "reasons": why}, "pins_ok": a.pins_ok == "1",
             "stages": stages.get("stages", []), "export": stages.get("export", {}), "trusted_export": stages.get("trusted_export", {}),
             "route_a": route_a, "could_not_run": could}
    rep = build_report(facts, claims_exp, trusted_exp, names, tools)
    rep["notes"] = stages.get("notes", [])
    problems = check_report_shape(rep)
    if problems:
        rep["status"] = "not established"
        rep["reasons"] = rep["reasons"] + ["report shape: " + p for p in problems]
    _write_json(a.out, rep)
    print("audit: status: %s" % rep["status"])
    for r in rep["reasons"]:
        print("audit:   " + r)
    for c in rep["claims"]:
        print("audit: %s: route %s, %s" % (c["name"], c["route"], c["result"]))
    return 0 if rep["status"] == "established" else 1


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("manifest", "freshness", "finish"):
        p = sub.add_parser(name)
        p.add_argument("--lean-dir", required=True)
        p.add_argument("--exports", required=True)
        p.add_argument("--extra", action="append", default=[])
        p.add_argument("--image-id", default="")
        p.add_argument("--names", default="")
        if name == "finish":
            p.add_argument("--replay", required=True)
            p.add_argument("--out", required=True)
            p.add_argument("--route-a", default="")
            p.add_argument("--pins-ok", default="1")
            p.add_argument("--could-not-run", default="")
    a = ap.parse_args(argv[1:])
    return {"manifest": cmd_manifest, "freshness": cmd_freshness, "finish": cmd_finish}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
