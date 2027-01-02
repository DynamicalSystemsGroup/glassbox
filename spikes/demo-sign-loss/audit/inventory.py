"""THROWAWAY SPIKE (S0/WP23-U7): the export audit's reading side (route b). Standard library only; run as
`UV_PYTHON_PREFERENCE=only-managed uv run --project spikes/demo-sign-loss python -I audit/inventory.py ...`.

It reads lean4export 3.1.0 NDJSON exports. It never runs Lean, never parses notation, and never matches prose for a verdict.

  inventory(path, names)   membership of each name in the export and the axioms its dependency closure reaches, taken from the
                           export itself (names, expressions and declaration lines), never from a Lean process
  structural(...)          the exported TYPE (and for definitions the VALUE) of a declaration against that of another export,
                           by the canonical form of lean/compare/compare.py (U1's comparer, read, not edited)
  classify_tool(...)       one replay tool's result from its exit code and its own report
  build_report(...)        the verdict: per tool, per declaration, overall
  comparator_document(...) the comparator record, labelled evidence only

Sub-commands used by steps/audit.sh and steps/comparator.sh: freshness, hashcheck, finish, comparator.
"""
import hashlib
import importlib.util
import json
import os
import re
import sys

ALLOWED_AXIOMS = ("propext", "Classical.choice", "Quot.sound")
TOOL_ORDER = ("leanchecker", "leanchecker-paranoid", "lean4lean")
SPIKE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

U1_CLAIMS = ("magnitude", "negative_counterexample", "cancellation", "unrestricted_false")
U3_THEOREMS = ("reconstructed", "roundtrip", "abs_semantics", "broken_mapping_refuted", "broken_mapping_not_general", "imported_resolves")
IMPORTED = ("Real.sqrt_sq_eq_abs",)
NAMES = U1_CLAIMS + U3_THEOREMS + IMPORTED

CAVEAT = (
    "Route (b): independent kernel replay of an export. It shows that the exported declarations named here, with their "
    "dependencies, were replayed by three separate checkers (leanchecker --from-export, leanchecker-paranoid --from-export, "
    "lean4lean --import) in containers that ran no claim code, that each named declaration is a member of the export, which axioms "
    "its dependency closure reaches (read from the export), and that its exported type is structurally equal to the type the source "
    "gives. It closes the forged-.olean, skipKernelTC and #axioms_json holes (the P2 holes) that route (a) leaves open for U1's claims "
    "and U3's theorems: those belong to the build, and the replay re-checks the exported terms with kernels that did not build them. The "
    "exporter (leanexport) and the replay kernels remain trusted. The replay is all-or-nothing: each tool checks the whole export, so "
    "one bad declaration fails every row. The structural check against the recipe statements (U1's claims) and against Mathlib's own "
    "theorem (Real.sqrt_sq_eq_abs) reads reference exports produced in containers that ran no artefact code and mounted only their own "
    "inputs read-only. The U3 comparison reads an export recompiled from the artefact's own Roundtrip.lean: it shows the export "
    "matches the source, not that the source is right. It does NOT certify the whole library, the reflector, the compiler, SymPy, the "
    "plots, the user's intent, or any modified artefact (which must be re-exported). nanoda, con-leche and con-ron are not part of "
    "route (b)."
)

_BASE_NOTE = ("route (b) closes the forged-.olean, skipKernelTC and #axioms_json holes for this declaration: the replay re-checks the "
              "exported term with kernels that did not build it. The exporter and the replay kernels remain trusted.")
SCOPE_NOTE = {
    "U1 claim": _BASE_NOTE + " Its statement is compared with the recipe statement, exported by a container that ran no artefact code.",
    "U3 theorem": _BASE_NOTE + " Its export is compared with the source recompiled from Roundtrip.lean in a separate container: that "
                  "shows the export matches the source, not that the source is right.",
    "imported Mathlib theorem": _BASE_NOTE + " Its type is compared with Mathlib's own theorem, exported from the pinned volume by a "
                                "container that mounted no artefact code.",
}

ACCEPTANCE_BASIS = {
    "leanchecker": "exit 0, a non-empty report, the export hash re-checked before this replay, and membership of the declaration in the "
                   "export; the tool reports no declaration count",
    "leanchecker-paranoid": "exit 0, a non-empty report, the export hash re-checked before this replay, and membership of the declaration "
                            "in the export; the tool reports no declaration count",
    "lean4lean": "exit 0, a non-empty report, the export hash re-checked before this replay, membership of the declaration, and its own "
                 "declaration count equal to the export's",
}

REFERENCE_EXPORTS = [
    {"label": "trusted", "container": "statements", "ran_artefact_code": False,
     "mounts": ["Statements.lean alone (read-only)", "audit/inside scripts (read-only)", "Mathlib volume (read-only)", "its own empty output directory"],
     "shows": "the recipe statements U1's claims must have (the type of each axiom stmt_<name>)"},
    {"label": "mathlib", "container": "mathlibref", "ran_artefact_code": False,
     "mounts": ["audit/inside scripts (read-only)", "Mathlib volume (read-only)", "its own empty output directory"],
     "shows": "Mathlib's own type of Real.sqrt_sq_eq_abs, from the pinned volume"},
    {"label": "source", "container": "source", "ran_artefact_code": True,
     "mounts": ["Roundtrip.lean alone (read-only)", "audit/inside scripts (read-only)", "Mathlib volume (read-only)", "its own empty output directory"],
     "shows": "the types and definition values the artefact's Roundtrip.lean gives; the export matches the source, not that the source is right"},
]


def group_of(name):
    if name in U1_CLAIMS:
        return "U1 claim"
    if name in U3_THEOREMS:
        return "U3 theorem"
    return "imported Mathlib theorem"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ------------------------------------------------------------------------------------------------ reading an export

_DECL_KINDS = ("def", "thm", "axiom", "opaque", "inductive", "quot")
_DECL_PREFIXES = tuple('{"%s":' % k for k in _DECL_KINDS)


class Reader:
    """One pass over an export: name table, expression references, declaration units."""

    def __init__(self, path, names_only=False):
        self.names_raw = {}
        self.refs = {}       # expression id -> (constant name id or None, child expression ids)
        self.units = []      # (kind, [entity name ids], [expression ids])
        self.by_name = {}    # name id -> unit index
        self.meta = None
        self.bad_lines = 0
        self._tmemo = {0: ()}
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if names_only and not line.startswith('{"in":'):
                    continue
                if line.startswith('{"in":'):
                    try:
                        o = json.loads(line)
                        self.names_raw[o["in"]] = o
                    except (ValueError, KeyError):
                        self.bad_lines += 1
                elif line.startswith('{"il":'):
                    continue
                elif line.startswith('{"meta"'):
                    try:
                        self.meta = json.loads(line)["meta"]
                    except (ValueError, KeyError):
                        self.bad_lines += 1
                elif line.startswith(_DECL_PREFIXES):
                    try:
                        self._unit(json.loads(line))
                    except (ValueError, TypeError, AttributeError):
                        self.bad_lines += 1
                elif '"ie":' in line:
                    try:
                        self._expr(json.loads(line))
                    except (ValueError, KeyError, TypeError):
                        self.bad_lines += 1
                elif line.strip():
                    self.bad_lines += 1

    def _expr(self, o):
        ie = o["ie"]
        const, kids = None, ()
        if "const" in o:
            const = o["const"]["name"]
        elif "app" in o:
            kids = (o["app"]["fn"], o["app"]["arg"])
        elif "lam" in o:
            kids = (o["lam"]["type"], o["lam"]["body"])
        elif "forallE" in o:
            kids = (o["forallE"]["type"], o["forallE"]["body"])
        elif "letE" in o:
            b = o["letE"]
            kids = (b["type"], b["value"], b["body"])
        elif "proj" in o:
            const = o["proj"]["typeName"]
            kids = (o["proj"]["struct"],)
        elif "mdata" in o:
            kids = (o["mdata"]["expr"],)
        self.refs[ie] = (const, kids)

    def _unit(self, rec):
        (kind, body), = rec.items()
        names, exprs = [], []

        def walk(o):
            if isinstance(o, dict):
                if isinstance(o.get("name"), int):
                    names.append(o["name"])
                for k, v in o.items():
                    if k in ("type", "value", "rhs") and isinstance(v, int):
                        exprs.append(v)
                    else:
                        walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)

        walk(body)
        idx = len(self.units)
        self.units.append((kind, names, exprs))
        for n in names:
            self.by_name.setdefault(n, idx)

    def parts(self, i):
        """The name's COMPONENT TUPLE: strings for string components, ints for numeric ones. Names are keyed by this, never by the
        rendered dotted string, because X.b (components X, b) and «X.b» (one component) render the same."""
        if i in self._tmemo:
            return self._tmemo[i]
        o = self.names_raw[i]
        if "str" in o:
            pre, comp = o["str"]["pre"], o["str"]["str"]
        else:
            pre, comp = o["num"]["pre"], o["num"]["i"]
        t = self.parts(pre) + (comp,)
        self._tmemo[i] = t
        return t

    def name(self, i):
        """The rendered dotted string, for display only."""
        return ".".join(str(c) for c in self.parts(i))

    def ambiguous(self):
        """Rendered strings that two or more different component tuples share (for example X.b and «X.b»)."""
        seen = {}
        for i in self.names_raw:
            try:
                t = self.parts(i)
            except (KeyError, RecursionError):
                self.bad_lines += 1
                continue
            seen.setdefault(".".join(str(c) for c in t), set()).add(t)
        return sorted(s for s, ts in seen.items() if len(ts) > 1)


def inventory(path, names):
    """{declarations: number of declaration lines, ambiguous_names, names: {name: {member, kind, axioms, closure_size, unresolved}}}.
    A requested name is split at the dots into string components and looked up by that tuple."""
    r = Reader(path)
    ids = {}
    for i in r.names_raw:
        try:
            ids[r.parts(i)] = i
        except (KeyError, RecursionError):
            r.bad_lines += 1
    out = {}
    for n in names:
        nid = ids.get(tuple(n.split(".")))
        if nid is None or nid not in r.by_name:
            out[n] = {"member": False, "kind": None, "axioms": [], "closure_size": 0, "unresolved": []}
            continue
        start = r.by_name[nid]
        seen_units, seen_expr, unresolved = {start}, set(), set()
        stack = [start]
        axioms = set()
        while stack:
            u = stack.pop()
            kind, ents, exprs = r.units[u]
            if kind == "axiom":
                for e in ents:
                    axioms.add(r.name(e))
            work = list(exprs)
            while work:
                e = work.pop()
                if e in seen_expr:
                    continue
                seen_expr.add(e)
                const, kids = r.refs.get(e, (None, ()))
                if const is not None:
                    v = r.by_name.get(const)
                    if v is None:
                        unresolved.add(r.name(const))
                    elif v not in seen_units:
                        seen_units.add(v)
                        stack.append(v)
                work.extend(kids)
        out[n] = {
            "member": True,
            "kind": r.units[start][0],
            "axioms": sorted(axioms),
            "closure_size": len(seen_units),
            "unresolved": sorted(unresolved),
        }
    # lean4lean counts the quotient package (the `quot` lines: Quot, Quot.mk, Quot.lift, Quot.ind) as one declaration
    quot = sum(1 for u in r.units if u[0] == "quot")
    return {"declarations": len(r.units) - quot + (1 if quot else 0), "bad_lines": r.bad_lines,
            "exporter": exporter_of(r.meta), "ambiguous_names": r.ambiguous(), "names": out}


def exporter_of(meta):
    try:
        e = meta["exporter"]
        return "%s %s" % (e["name"], e["version"])
    except (TypeError, KeyError):
        return None


def axioms_allowed(axioms):
    return all(a in ALLOWED_AXIOMS for a in axioms)


# ------------------------------------------------------------------------------------------------ structural comparison

_CMP = None
_CACHE = {}


def _comparer():
    """U1's comparer, loaded by path (read only): its canonical form, hash-consed, so structure equality is id equality."""
    global _CMP
    if _CMP is None:
        p = os.environ.get("AUDIT_COMPARER", os.path.join(SPIKE, "lean", "compare", "compare.py"))
        spec = importlib.util.spec_from_file_location("signloss_compare", p)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _CMP = mod
    return _CMP


def _export(path):
    key = (path, os.path.getmtime(path), os.path.getsize(path))
    if key not in _CACHE:
        _CACHE[key] = _comparer().Export(path)
    return _CACHE[key]


_AMB = {}


def _ambiguous(path):
    key = (path, os.path.getmtime(path), os.path.getsize(path))
    if key not in _AMB:
        _AMB[key] = Reader(path, names_only=True).ambiguous()
    return _AMB[key]


def structural(path_a, name_a, path_b, name_b):
    """('equal' | 'different' | 'no result', reason). Types are compared; when both sides are definitions the values are too.
    A missing side, an unreadable export or a declaration of a kind that cannot be compared is 'no result', never 'equal'."""
    try:
        a, b = _export(path_a), _export(path_b)
    except Exception as e:  # unreadable export: no result
        return "no result", "export unreadable: %s" % e
    # compare.py (U1's, wrapped not edited) renders names as dotted strings: refuse an export in which two names render the same
    for p in (path_a, path_b):
        amb = _ambiguous(p)
        if amb:
            return "no result", "export %s is ambiguous (different names render as %s)" % (os.path.basename(p), ", ".join(amb[:3]))
    try:
        if name_a not in a.decls:
            return "no result", "%s not in %s" % (name_a, os.path.basename(path_a))
        if name_b not in b.decls:
            return "no result", "%s not in %s" % (name_b, os.path.basename(path_b))
        if a.type_of(name_a) != b.type_of(name_b):
            return "different", "exported types differ (canonical forms)"
        ka, kb = a.decls[name_a][0], b.decls[name_b][0]
        if ka in ("def", "opaque") and kb in ("def", "opaque"):
            if a.expr(a.decls[name_a][1]["value"]) != b.expr(b.decls[name_b][1]["value"]):
                return "different", "types equal, exported values differ (canonical forms)"
        return "equal", ""
    except Exception as e:
        return "no result", "comparison failed: %s" % e


# ------------------------------------------------------------------------------------------------ replay classification

_COUNT = re.compile(r"^checked (\d+) declarations$", re.M)


def parse_checked_count(text):
    """The number in lean4lean's own `checked N declarations` line; None when the line is not there."""
    m = _COUNT.search(text or "")
    return int(m.group(1)) if m else None


def classify_tool(t, export_declarations):
    """(result, cause) from the exit code and the tool's own report. An exit code 0 on an export that holds no declarations, or
    without a report, is not an acceptance. Vocabulary: accepted | rejected | no result (cause)."""
    if not t.get("hash_verified", True):
        return "no result (export hash mismatch)", "the export's SHA-256 differs from the one its exporting container recorded; no replay was run"
    rc = t.get("exit_code")
    if not t.get("ran", True) or rc is None:
        return "no result (did not run)", "no replay was run"
    if rc == 124:
        return "no result (timeout)", "killed by the time limit"
    if rc in (125, 126, 127):
        return "no result (could not run)", "the replay command could not start (exit %d)" % rc
    if rc >= 128:
        return "no result (crash)", "terminated by a signal or the kernel (exit %d)" % rc
    if rc != 0:
        return "rejected", "rejected or unreadable: the tool refused the export (exit %d); its report says why, and the tools use exit 1 both for a kernel rejection and for a malformed export" % rc
    if export_declarations == 0:
        return "no result (export holds no declarations)", "exit 0, but there was nothing to replay"
    if not t.get("report_bytes"):
        return "no result (empty report)", "exit 0 with no report"
    if t.get("tool") == "lean4lean":
        n = t.get("reported_declarations")
        if n is None:
            return "no result (no declaration count in the report)", "lean4lean's own `checked N declarations` line is missing"
        if n != export_declarations:
            return "no result (declaration count mismatch)", "lean4lean checked %d declarations; the export holds %d" % (n, export_declarations)
    return "accepted", ""


# ------------------------------------------------------------------------------------------------ the verdict

def build_report(rec, comparator=None):
    """The report from the gathered records. `comparator` is accepted and deliberately never read: route (c) and the trial are
    evidence only and cannot enter a formal status."""
    del comparator
    n_decl = rec.get("export_declarations", 0)
    tools = []
    for t in rec["tools"]:
        res, cause = classify_tool(t, n_decl)
        x = dict(t)
        x.update(route="b", result=res, cause=cause, acceptance_basis=ACCEPTANCE_BASIS.get(t["tool"], ""))
        tools.append(x)
    by_tool = {t["tool"]: t for t in tools}
    exports = {}
    for label, e in rec["exports"].items():
        x = dict(e)
        x["sha256"] = e.get("sha256_recorded")
        x.pop("sha256_recorded", None)
        x["hash_verified"] = bool(e.get("sha256_recorded")) and e.get("sha256_recorded") == e.get("sha256_host")
        exports[label] = x
    audit_ok = exports.get("audit", {}).get("exit_code") == 0 and exports.get("audit", {}).get("hash_verified")
    decls = []
    for n in rec["names"]:
        inv = rec["inventory"].get(n, {"member": False, "kind": None, "axioms": [], "closure_size": 0, "unresolved": []})
        st = rec["structural"].get(n, {"result": "no result", "reason": "not checked", "against": None})
        reasons = []
        if rec.get("ambiguous_names"):
            reasons.append("export is ambiguous: different names render as %s" % ", ".join(rec["ambiguous_names"][:5]))
        if not inv["member"]:
            reasons.append("not a member of the export")
        ax_ok = axioms_allowed(inv["axioms"])
        if inv["member"] and not ax_ok:
            reasons.append("axioms outside the allowlist: %s" % ", ".join(a for a in inv["axioms"] if a not in ALLOWED_AXIOMS))
        if inv["unresolved"]:
            reasons.append("constants in its closure with no declaration in the export: %s" % ", ".join(inv["unresolved"]))
        if st["result"] != "equal":
            reasons.append("structural type check: %s%s" % (st["result"], " (%s)" % st["reason"] if st.get("reason") else ""))
        accepted_by = []
        for tn in TOOL_ORDER:
            t = by_tool.get(tn)
            if t is not None and t["result"] == "accepted" and inv["member"]:
                accepted_by.append(tn)
            elif t is None or t["result"] != "accepted":
                reasons.append("replay %s: %s" % (tn, t["result"] if t else "not run"))
        if not audit_ok:
            reasons.append("export: exit code or hash check failed")
        decls.append({
            "name": n,
            "route": "b",
            "scope": group_of(n),
            "p2_note": SCOPE_NOTE[group_of(n)],
            "member": inv["member"],
            "kind": inv["kind"],
            "axioms": inv["axioms"],
            "axioms_within_allowlist": ax_ok,
            "closure_size": inv["closure_size"],
            "structural_type": {"result": st["result"], "reason": st.get("reason", ""), "against": st.get("against")},
            "accepted_by": accepted_by,
            "reasons": reasons,
            "result": "accepted" if not reasons else "not accepted",
        })
    if not rec["freshness"]["fresh"]:
        result = "stale export: re-export required"
    elif all(d["result"] == "accepted" for d in decls):
        result = "pass"
    else:
        result = "fail"
    return {
        "schema": "s0-wp23-audit-1",
        "route": "b",
        "result": result,
        "scope": "this artefact only: the declarations listed, with their dependencies, exported by leanexport",
        "caveat": CAVEAT + ("" if not rec["freshness"].get("unhashed") else
                            " These inputs could not be hashed for the freshness check, so a change to them is not detected: %s."
                            % ", ".join(rec["freshness"]["unhashed"])),
        "replay_semantics": "The replay is all-or-nothing: each tool checks the WHOLE export, so one bad declaration makes a tool reject "
                            "the file and every declaration row then fails together. A row's 'not accepted' does not say which declaration "
                            "is the bad one; the reasons and the inventory do.",
        "reference_exports": [dict(r, sha256=(rec["exports"].get(r["label"]) or {}).get("sha256_recorded")) for r in REFERENCE_EXPORTS],
        "allowed_axioms": list(ALLOWED_AXIOMS),
        "freshness": rec["freshness"],
        "exports": exports,
        "export_declarations": n_decl,
        "tools": tools,
        "declarations": decls,
        "formal_status": {
            "route_b_replay": "accepted" if result == "pass" else "not established",
            "comparator_consulted": False,
            "statement": "This status comes from the route (b) records above only. Route (c) and the direct trial are evidence only and "
                         "are never read here.",
        },
    }


# ------------------------------------------------------------------------------------------------ the comparator record

def comparator_result(kind, rc):
    """accepted | rejected | could not run, from the exit code alone (lake comparator: 0 accepted, 1 rejected, 2 could not start;
    con-leche: 0 accepted, 1 rejected, 2 declined, 3 error)."""
    if rc == 0:
        return "accepted"
    if rc == 1:
        return "rejected"
    return "could not run"


def comparator_document(lake, trial):
    attempts = []
    for ident, route, rec in (("lake", "c", lake), ("con-leche", "trial (evidence only)", trial)):
        a = dict(rec)
        a.update(id=ident, route=route, formal_checked=False)
        a.setdefault("result", comparator_result(ident, a.get("exit_code")))
        attempts.append(a)
    return {
        "schema": "s0-wp23-comparator-1",
        "evidence_only": True,
        "formal_checked": False,
        "note": "Route (c) and the direct con-leche trial are evidence about Lean's statement-versus-solution tooling in this image. "
                "Neither result is a product claim and neither is read by the audit or copied into any formal-checked status.",
        "attempts": attempts,
    }


# ------------------------------------------------------------------------------------------------ sub-commands

def harvest(scratch, dest, names, max_bytes):
    """Copy the NAMED files out of a directory a container wrote into a directory only the host writes. Each name must be a flat file
    name; the entry must be a regular file (never a symlink or a directory), the scratch directory must not itself be a symlink, and
    its parent must resolve inside the scratch directory. The source is opened with O_NOFOLLOW and the destination is created fresh
    (O_EXCL|O_NOFOLLOW) after any old host file is unlinked. Nothing else in the scratch directory is read. Returns name -> status."""
    import stat
    res = {}
    try:
        scratch_is_link = stat.S_ISLNK(os.lstat(scratch).st_mode)
    except OSError:
        scratch_is_link = True
    root = os.path.realpath(scratch)
    for name in names:
        if scratch_is_link:
            res[name] = "refused: the scratch directory is a symlink or unreadable"
            continue
        if name in ("", ".", "..") or "/" in name or "\0" in name:
            res[name] = "refused: not a flat file name"
            continue
        src = os.path.join(scratch, name)
        try:
            st = os.lstat(src)
        except FileNotFoundError:
            res[name] = "missing"
            continue
        except OSError as e:
            res[name] = "refused: %s" % e.strerror
            continue
        if not stat.S_ISREG(st.st_mode):
            res[name] = "refused: not a regular file (a symlink, directory or special file)"
            continue
        if os.path.realpath(os.path.dirname(src)) != root:
            res[name] = "refused: resolves outside the scratch directory"
            continue
        try:
            fd = os.open(src, os.O_RDONLY | os.O_NOFOLLOW)
        except OSError as e:
            res[name] = "refused: %s" % e.strerror
            continue
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                res[name] = "refused: not a regular file"
                continue
            dst = os.path.join(dest, name)
            try:
                os.unlink(dst)
            except FileNotFoundError:
                pass
            dfd = os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
            try:
                left = max_bytes
                while left > 0:
                    chunk = os.read(fd, min(1 << 20, left))
                    if not chunk:
                        break
                    view = memoryview(chunk)
                    while view:
                        view = view[os.write(dfd, view):]
                    left -= len(chunk)
                truncated = left == 0 and os.read(fd, 1) != b""
                res[name] = "ok (truncated at %d bytes)" % max_bytes if truncated else "ok"
            finally:
                os.close(dfd)
        finally:
            os.close(fd)
    return res


def try_lock(fd):
    """A non-blocking exclusive flock on an open file descriptor: True if taken, False if another open file description holds it."""
    import fcntl
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def cmd_lock(a):
    """Take the lock on the descriptor the calling shell opened (the lock belongs to the open file description, which the shell keeps
    for the whole run). Exit 0 taken, 6 held by another run."""
    return 0 if try_lock(int(a["fd"])) else 6


def cmd_harvest(a):
    res = harvest(a["scratch"], a["dest"], a["files"].split(), int(a.get("max_bytes") or 1048576))
    for n, s in res.items():
        print("%s: %s" % (n, s))
    return 5 if any(v.startswith("refused") for v in res.values()) else 0


def _read_json(p):
    with open(p, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _write_json(p, d):
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(d, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


SOURCE_FILES = ("Claims.lean", "Refutation.lean", "Roundtrip.lean")


def source_paths(claims_src, roundtrip_src):
    return {
        "Claims.lean": os.path.join(claims_src, "Claims.lean"),
        "Refutation.lean": os.path.join(claims_src, "Refutation.lean"),
        "Roundtrip.lean": roundtrip_src,
    }


INPUT_KEYS = ("statements.sh", "Audit.lean", "Statements.lean", "image")


def freshness(manifest, claims_src, roundtrip_src, inputs=None):
    """Every input of the export is hashed: the three sources, lean/inside/statements.sh, the generated Audit.lean and Statements.lean,
    the image digest, and the names list (the manifest's names must equal NAMES). An input that cannot be hashed is "unavailable" and is
    listed in `unhashed` (the report's caveat says so)."""
    cur = {}
    for label, p in source_paths(claims_src, roundtrip_src).items():
        cur[label] = sha256_file(p) if os.path.isfile(p) else None
    rec = manifest.get("sources", {})
    sources = {k: {"current": cur[k], "recorded": rec.get(k)} for k in SOURCE_FILES}
    inputs = inputs or {}
    rin = manifest.get("inputs") or {}
    ins = {k: {"current": inputs.get(k), "recorded": rin.get(k)} for k in INPUT_KEYS}
    names = {"current": list(NAMES), "recorded": manifest.get("names")}
    fresh = (all(v["current"] is not None and v["current"] == v["recorded"] for v in sources.values())
             and all(v["current"] is not None and v["current"] == v["recorded"] for v in ins.values())
             and names["current"] == names["recorded"])
    return {"fresh": fresh, "sources": sources, "inputs": ins, "names": names,
            "unhashed": [k for k in INPUT_KEYS if inputs.get(k) == "unavailable"]}


def _inputs_of(a):
    p = a.get("inputs")
    return _read_json(p) if p and os.path.isfile(p) else {}


def cmd_freshness(a):
    mp = os.path.join(a["work"], ".exports", "manifest.json")
    if not os.path.isfile(mp):
        print("no export: %s is missing" % "manifest.json")
        return 4
    fr = freshness(_read_json(mp), a["claims_src"], a["roundtrip_src"], _inputs_of(a))
    print(json.dumps(fr, sort_keys=True))
    return 0 if fr["fresh"] else 3


def cmd_hashcheck(a):
    x = os.path.join(a["work"], ".exports")
    m = _read_json(os.path.join(x, "manifest.json"))
    out = {}
    for label, e in m["exports"].items():
        p = os.path.join(x, e["file"])
        host = sha256_file(p) if os.path.isfile(p) else None
        out[label] = {"recorded": e.get("sha256"), "host": host, "ok": host is not None and host == e.get("sha256")}
    print(json.dumps(out, sort_keys=True))
    return 0 if out.get("audit", {}).get("ok") else 1


def _read_text(p):
    try:
        with open(p, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def tool_records(work, hashcheck):
    """One record per replay tool from the raw files audit.sh left in .exports/replay/<tool>/."""
    recs = []
    for tn in TOOL_ORDER:
        d = os.path.join(work, ".exports", "replay", tn)
        rc_text = _read_text(os.path.join(d, "rc")).strip()
        ran = rc_text.lstrip("-").isdigit()
        report = _read_text(os.path.join(d, "report.txt"))
        ver = {}
        for line in _read_text(os.path.join(d, "version.txt")).splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                ver[k] = v
        secs = _read_text(os.path.join(d, "secs")).strip()
        # the host re-hashed the export immediately before THIS replay and wrote hash_ok (1 or 0); without the file, the run-level check
        own = _read_text(os.path.join(d, "hash_ok")).strip()
        recs.append({
            "tool": tn,
            "version": ("%s; the tool has no safe --version flag, identified by its binary SHA-256" % ver["toolchain"]) if "toolchain" in ver else None,
            "binary_sha256": ver.get("binary_sha256"),
            "command": _read_text(os.path.join(d, "command.txt")).strip() or None,
            "ran": ran,
            "hash_verified": (own == "1") if own in ("0", "1") else bool(hashcheck.get("audit", {}).get("ok")),
            "exit_code": int(rc_text) if ran else None,
            "seconds": int(secs) if secs.isdigit() else None,
            "report_file": "reports/%s.txt" % tn if ran else None,
            "report_sha256": hashlib.sha256(report.encode("utf-8")).hexdigest() if ran else None,
            "report_bytes": len(report.encode("utf-8")) if ran else 0,
            "reported_declarations": parse_checked_count(report) if tn == "lean4lean" else None,
        })
        if ran:
            os.makedirs(os.path.join(work, "reports"), exist_ok=True)
            with open(os.path.join(work, "reports", tn + ".txt"), "w", encoding="utf-8") as fh:
                fh.write(report)
    return recs


def cmd_finish(a):
    work = a["work"]
    x = os.path.join(work, ".exports")
    m = _read_json(os.path.join(x, "manifest.json"))
    fr = freshness(m, a["claims_src"], a["roundtrip_src"], _inputs_of(a))
    hc_path = os.path.join(x, "replay", "hashcheck.json")
    hc = _read_json(hc_path) if os.path.isfile(hc_path) else {}
    exports = {}
    for label, e in m["exports"].items():
        p = os.path.join(x, e["file"])
        d = {k: e.get(k) for k in ("file", "exit_code", "seconds", "bytes", "command", "names")}
        d["sha256_recorded"] = e.get("sha256")
        d["sha256_host"] = sha256_file(p) if os.path.isfile(p) else None
        exports[label] = d
    names = list(NAMES)
    rec = {"names": names, "freshness": fr, "exports": exports, "tools": tool_records(work, hc), "export_declarations": 0,
           "inventory": {}, "structural": {}}
    audit_p = os.path.join(x, m["exports"]["audit"]["file"])
    audit_hash_ok = exports["audit"]["sha256_recorded"] == exports["audit"]["sha256_host"] and exports["audit"]["sha256_host"] is not None
    if fr["fresh"] and audit_hash_ok:
        inv = inventory(audit_p, names)
        rec["export_declarations"] = inv["declarations"]
        rec["inventory"] = inv["names"]
        exports["audit"]["exporter"] = inv["exporter"]
        exports["audit"]["unparsed_lines"] = inv["bad_lines"]
        rec["ambiguous_names"] = inv["ambiguous_names"]
        for n in names:
            label = "trusted" if n in U1_CLAIMS else ("mathlib" if n in IMPORTED else "source")
            e = exports.get(label)
            if e is None or e["sha256_recorded"] != e["sha256_host"] or e["exit_code"] != 0:
                rec["structural"][n] = {"result": "no result", "reason": "%s export missing, failed or hash mismatch" % label, "against": label}
                continue
            ref = os.path.join(x, m["exports"][label]["file"])
            res, why = structural(ref, ("stmt_" + n) if label == "trusted" else n, audit_p, n)  # a wrong-kind or missing name is "no result"
            against = {
                "trusted": "recipe statement (export 'trusted' of stmt_%s, from a container that ran no artefact code)" % n,
                "mathlib": "Mathlib's own theorem (export 'mathlib', from the pinned volume by a container that ran no artefact code)",
                "source": "source recompiled in a separate container (export 'source'): shows the export matches the source, not that the source is right",
            }[label]
            rec["structural"][n] = {"result": res, "reason": why, "against": against}
    report = build_report(rec)
    report["exports_dir_note"] = "audit/.exports/ is git-ignored; exports are cited by SHA-256"
    _write_json(os.path.join(work, "report.json"), report)
    print("audit: result: %s" % report["result"])
    for d in report["declarations"]:
        print("  %-28s %-12s %s" % (d["name"], d["result"], "; ".join(d["reasons"])[:160]))
    return 0 if report["result"] == "pass" else (3 if report["result"].startswith("stale") else 1)


def cmd_exportsha(a):
    x = os.path.join(a["work"], ".exports")
    print(_read_json(os.path.join(x, "manifest.json"))["exports"]["audit"].get("sha256") or "")
    return 0


def cmd_exportpath(a):
    x = os.path.join(a["work"], ".exports")
    print(os.path.join(x, _read_json(os.path.join(x, "manifest.json"))["exports"]["audit"]["file"]))
    return 0


def cmd_manifest(a):
    """Write .exports/manifest.json after an export: the SHA-256 of the STAGED sources (which must equal the live sources: a source
    edited while the export ran is an error) and each export's row, recorded by the container that made it."""
    x = os.path.join(a["work"], ".exports")
    stage = os.path.join(x, "stage")
    staged = source_paths(os.path.join(stage, "SignLoss"), os.path.join(stage, "Roundtrip.lean"))
    live = source_paths(a["claims_src"], a["roundtrip_src"])
    sources = {k: sha256_file(p) for k, p in staged.items()}
    for k in SOURCE_FILES:
        if sources[k] != sha256_file(live[k]):
            print("audit: %s changed while the export was running: re-run" % k, file=sys.stderr)
            return 1
    exports = {}
    for label in ("audit", "trusted", "source", "mathlib"):
        rp = os.path.join(x, label, "row.tsv")
        txt = _read_text(rp).rstrip("\n")
        cols = txt.split("\t", 7)
        fixed = "%s/%s.ndjson" % (label, label)   # the file name is the host's, never the row's (a row is container-written text)
        try:
            if len(cols) != 8:
                raise ValueError("no row")
            exports[label] = {"file": fixed, "exit_code": int(cols[2]), "seconds": int(cols[3]), "sha256": cols[4], "bytes": int(cols[5]),
                              "names": cols[6], "command": cols[7]}
        except ValueError:
            exports[label] = {"file": fixed, "exit_code": None, "seconds": None, "sha256": None, "bytes": None,
                              "names": "", "command": "no usable row: the exporting container did not finish"}
    _write_json(os.path.join(x, "manifest.json"), {"schema": "s0-wp23-audit-manifest-2", "sources": sources, "names": list(NAMES),
                                                   "inputs": _inputs_of(a), "exports": exports})
    print("audit: manifest written")
    return 0


def cmd_stale(a):
    """Write the stale-export report without reading any export (no replay ran)."""
    mp = os.path.join(a["work"], ".exports", "manifest.json")
    m = _read_json(mp)
    fr = freshness(m, a["claims_src"], a["roundtrip_src"], _inputs_of(a))
    tools = [{"tool": t, "ran": False, "hash_verified": True, "exit_code": None, "report_bytes": 0, "seconds": None, "command": None,
              "version": None, "report_sha256": None, "binary_sha256": None, "reported_declarations": None} for t in TOOL_ORDER]
    exports = {}
    for label, e in m["exports"].items():
        exports[label] = {k: e.get(k) for k in ("file", "exit_code", "seconds", "bytes", "command", "names")}
        exports[label]["sha256_recorded"] = e.get("sha256")
        exports[label]["sha256_host"] = None
    rec = {"names": list(NAMES), "freshness": fr, "exports": exports, "tools": tools, "export_declarations": 0, "inventory": {}, "structural": {}}
    report = build_report(rec)
    _write_json(os.path.join(a["work"], "report.json"), report)
    print("audit: stale export: re-export required")
    for k, v in fr["sources"].items():
        if v["current"] != v["recorded"]:
            print("  %s: source hash %s, export was made from %s" % (k, v["current"], v["recorded"]))
    for k, v in fr["inputs"].items():
        if v["current"] != v["recorded"]:
            print("  input %s: hash %s, export was made from %s" % (k, v["current"], v["recorded"]))
    if fr["names"]["current"] != fr["names"]["recorded"]:
        print("  the names list differs from the one the export was made with")
    return 3


def cmd_comparator(a):
    """Assemble comparator.json from the records comparator.sh wrote (raw files only)."""
    d = a.get("cdir") or os.path.join(a["work"], ".exports", "comparator", "out")

    def rec(tag, cmd_file):
        rc_text = _read_text(os.path.join(d, tag + ".rc")).strip()
        rc = int(rc_text) if rc_text.lstrip("-").isdigit() else None
        out = _read_text(os.path.join(d, tag + ".out"))
        err = _read_text(os.path.join(d, tag + ".err"))
        r = {
            "command": _read_text(os.path.join(d, cmd_file)).strip(),
            "exit_code": rc,
            "seconds": int(_read_text(os.path.join(d, tag + ".secs")).strip() or 0) if os.path.isfile(os.path.join(d, tag + ".secs")) else None,
            "stdout_sha256": hashlib.sha256(out.encode("utf-8")).hexdigest(),
            "stderr_sha256": hashlib.sha256(err.encode("utf-8")).hexdigest(),
            "stderr_first_line": (err.strip().splitlines() or [""])[0][:300],
            "stdout_first_line": (out.strip().splitlines() or [""])[0][:300],
        }
        note = _read_text(os.path.join(d, tag + ".note")).strip()
        if note:
            r["note"] = note
        r["result"] = comparator_result(tag, rc)
        return r

    lake, trial = rec("lake", "lake.cmd"), rec("con-leche", "con-leche.cmd")
    lake["what"] = "lake comparator with the recipe statement as the challenge export and the audit export as the solution export; no sandbox-disabling option"
    trial["what"] = "direct con-leche --compare CHALLENGE SOLUTION: the challenge holds `magnitude` with the recipe statement (sorry), the solution is the audit export"
    doc = comparator_document(lake, trial)
    _write_json(os.path.join(a["work"], "comparator.json"), doc)
    for x in doc["attempts"]:
        print("comparator: %-9s route %-22s %-13s exit %s" % (x["id"], x["route"], x["result"], x["exit_code"]))
    return 0


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd = argv[1]
    a = {}
    it = iter(argv[2:])
    for k in it:
        a[k.lstrip("-").replace("-", "_")] = next(it, None)
    a.setdefault("work", os.path.join(SPIKE, "audit"))
    a.setdefault("claims_src", os.path.join(SPIKE, "lean", "SignLoss"))
    a.setdefault("roundtrip_src", os.path.join(SPIKE, "reconstruct", "out", "Roundtrip.lean"))
    fn = {"freshness": cmd_freshness, "hashcheck": cmd_hashcheck, "finish": cmd_finish, "stale": cmd_stale, "manifest": cmd_manifest, "harvest": cmd_harvest, "lock": cmd_lock, "exportsha": cmd_exportsha, "exportpath": cmd_exportpath, "comparator": cmd_comparator}.get(cmd)
    if fn is None:
        print("unknown command %r" % cmd, file=sys.stderr)
        return 2
    return fn(a)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
