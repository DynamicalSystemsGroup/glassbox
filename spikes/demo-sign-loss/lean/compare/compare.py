"""THROWAWAY SPIKE (S0/WP23-U1): the structural statement comparer.

Reads lean4export 3.1.0 NDJSON exports (made from compiled .olean files, never from a live claim environment) and decides, per
declaration, whether the type of the claim's declaration `<name>` is STRUCTURALLY EQUAL to the statement held by the trusted
module, i.e. the TYPE of its axiom `stmt_<name>` (elaborated in a process that imports only Mathlib; an axiom, because a def value
would have nested proofs abstracted into auxiliary lemmas, while a theorem or axiom type is the plain header elaboration).

Canonical form: every expression, level and name is rebuilt from the export's interned tables as a nested tuple, then
hash-consed, so equality is id equality. Nothing here prints or parses notation; no pretty-printed string is compared.
Rules: `mdata` nodes are stripped; binder NAMES and binder INFO are ignored; constant names, universe levels and literals
are kept exactly. Why binder info is ignored: lean4export interns expressions up to `Expr.eqv`, which ignores binder info and names, so an
exported node may carry the binder info of whichever equal node was written first (observed: `cancellation`'s type exported with
an implicit `x` taken from `Real.sqrt_sq`). It does not change typing or truth, only elaboration. An export that cannot be read or
lacks a declaration gives "no result", never "equal".

Usage: compare.py EXPORTS_TSV EXPORT_ROOT DISPLAY_PREFIX OUT_TSV OUT_JSON
File columns of EXPORTS_TSV are relative to EXPORT_ROOT; DISPLAY_PREFIX (repo-relative) is what OUT_JSON shows. No absolute path is written.
EXPORTS_TSV columns: label, file, exit_code, seconds, sha256, bytes, names (space separated), command.
The row labelled `trusted` holds the stmt_ exports; every other row is a claim module whose `names` are compared.
Standard library only.
"""
import hashlib
import json
import os
import re
import sys

sys.setrecursionlimit(50000)

_INTERN = {}


def intern(key):
    """Hash-cons a canonical node: equal structure -> equal integer."""
    i = _INTERN.get(key)
    if i is None:
        i = len(_INTERN)
        _INTERN[key] = i
    return i


_RE_N = re.compile(r'^\{"in":(\d+)')
_RE_L = re.compile(r'^\{"il":(\d+)')
_RE_E = re.compile(r'"ie":(\d+)')
_DECL_PREFIXES = ('{"def":', '{"thm":', '{"axiom":', '{"opaque":')


class Export:
    def __init__(self, path):
        self.names_raw, self.levels_raw, self.exprs_raw = {}, {}, {}
        self.decls = {}  # name string -> (kind, record), filled after names are readable
        self._decl_lines = []
        self._name_memo, self._level_memo, self._expr_memo = {0: ""}, {0: intern(("zero",))}, {}
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith('{"in":'):
                    self.names_raw[int(_RE_N.match(line).group(1))] = line
                elif line.startswith('{"il":'):
                    self.levels_raw[int(_RE_L.match(line).group(1))] = line
                elif line.startswith(_DECL_PREFIXES):
                    self._decl_lines.append(line)
                elif line.startswith('{"meta"'):
                    self.meta = json.loads(line)
                else:
                    m = _RE_E.search(line)
                    if m and not line.startswith('{"inductive"') and not line.startswith('{"quot"'):
                        self.exprs_raw[int(m.group(1))] = line
        for line in self._decl_lines:
            rec = json.loads(line)
            (kind, body), = rec.items()
            self.decls[self.name(body["name"])] = (kind, body)

    def name(self, i):
        if i in self._name_memo:
            return self._name_memo[i]
        o = json.loads(self.names_raw[i])
        if "str" in o:
            pre, comp = o["str"]["pre"], o["str"]["str"]
        else:
            pre, comp = o["num"]["pre"], str(o["num"]["i"])
        p = self.name(pre)
        s = comp if p == "" else p + "." + comp
        self._name_memo[i] = s
        return s

    def level(self, i):
        if i in self._level_memo:
            return self._level_memo[i]
        o = json.loads(self.levels_raw[i])
        if "succ" in o:
            k = ("succ", self.level(o["succ"]))
        elif "max" in o:
            k = ("max", self.level(o["max"][0]), self.level(o["max"][1]))
        elif "imax" in o:
            k = ("imax", self.level(o["imax"][0]), self.level(o["imax"][1]))
        elif "param" in o:
            k = ("param", self.name(o["param"]))
        else:
            raise ValueError("unknown level node: %r" % (o,))
        r = intern(k)
        self._level_memo[i] = r
        return r

    def expr(self, i):
        if i in self._expr_memo:
            return self._expr_memo[i]
        o = json.loads(self.exprs_raw[i])
        if "bvar" in o:
            k = ("bvar", o["bvar"])
        elif "sort" in o:
            k = ("sort", self.level(o["sort"]))
        elif "const" in o:
            c = o["const"]
            k = ("const", self.name(c["name"]), tuple(self.level(u) for u in c["us"]))
        elif "app" in o:
            k = ("app", self.expr(o["app"]["fn"]), self.expr(o["app"]["arg"]))
        elif "lam" in o:
            b = o["lam"]  # binder name and binder info ignored (see the module docstring)
            k = ("lam", self.expr(b["type"]), self.expr(b["body"]))
        elif "forallE" in o:
            b = o["forallE"]
            k = ("pi", self.expr(b["type"]), self.expr(b["body"]))
        elif "letE" in o:
            b = o["letE"]
            k = ("let", bool(b["nondep"]), self.expr(b["type"]), self.expr(b["value"]), self.expr(b["body"]))
        elif "natVal" in o:
            k = ("nat", o["natVal"])
        elif "strVal" in o:
            k = ("str", o["strVal"])
        elif "proj" in o:
            p = o["proj"]
            k = ("proj", self.name(p["typeName"]), p["idx"], self.expr(p["struct"]))
        elif "mdata" in o:
            r = self.expr(o["mdata"]["expr"])  # mdata stripped
            self._expr_memo[i] = r
            return r
        else:
            raise ValueError("unknown expression node: %r" % (o,))
        r = intern(k)
        self._expr_memo[i] = r
        return r

    def stmt_value(self, name):
        kind, body = self.decls[name]
        if kind != "def":
            raise ValueError("%s is not a definition" % name)
        return self.expr(body["value"])

    def type_of(self, name):
        return self.expr(self.decls[name][1]["type"])


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv):
    tsv, root, display, out_tsv, out_json = argv[1:6]
    rows = []
    with open(tsv, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if line:
                rows.append(line.split("\t", 7))
    by_label = {
        r[0]: dict(label=r[0], file=r[1], rc=int(r[2]), secs=r[3], sha=r[4], size=r[5], names=r[6].split(), cmd=r[7])
        for r in rows
    }
    results = {}  # name -> (status, reason)

    def set_all(label, status, reason):
        for n in by_label[label]["names"]:
            results[n] = (status, reason)

    # Bad rows: a file that is absolute or climbs out of the export root with `..`, or a label that appears twice. Every
    # declaration in such a row (every row, for a duplicate label) is "no result (bad export row)"; nothing is read from it.
    labels = [r[0] for r in rows]
    duplicated = len(labels) != len(set(labels))
    bad_rows = {
        label
        for label, row in by_label.items()
        if duplicated or os.path.isabs(row["file"]) or ".." in row["file"].split("/") or row["file"] == ""
    }
    if duplicated:  # nothing is trusted: every declaration named in any row is "no result"
        for r in rows:
            for n in r[6].split():
                if r[0] != "trusted":
                    results[n] = ("no result", "bad export row")
        by_label = {}

    # Tripwire: every input file is re-hashed against the SHA-256 its export container recorded. Any difference (or a missing
    # file) makes every declaration of that export "no result (export hash mismatch)". The real protection is that the exports
    # are written in containers that no claim code ran in; this only catches a change made afterwards.
    bad = set()
    for label, row in by_label.items():
        if label in bad_rows:
            continue
        path = os.path.join(root, row["file"])
        try:
            ok = row["rc"] != 0 or sha256_of(path) == row["sha"]
        except OSError:
            ok = False
        if not ok:
            bad.add(label)

    trusted = by_label.get("trusted")
    texp = None
    if "trusted" in bad_rows:
        reason = "bad export row"
    elif trusted is None or trusted["rc"] != 0:
        reason = "trusted export missing or failed"
    elif "trusted" in bad:
        reason = "export hash mismatch"
    else:
        try:
            texp = Export(os.path.join(root, trusted["file"]))
            reason = ""
        except Exception as e:  # unreadable export: no result, never equal
            reason = "trusted export unreadable: %s" % e
    for label, row in by_label.items():
        if label == "trusted":
            continue
        if label in bad_rows:
            set_all(label, "no result", "bad export row")
            continue
        if texp is None:
            set_all(label, "no result", reason)
            continue
        if label in bad:
            set_all(label, "no result", "export hash mismatch")
            continue
        if row["rc"] != 0:
            set_all(label, "no result", "claim export failed (exit %d)" % row["rc"])
            continue
        try:
            cexp = Export(os.path.join(root, row["file"]))
        except Exception as e:
            set_all(label, "no result", "claim export unreadable: %s" % e)
            continue
        for n in row["names"]:
            try:
                if ("stmt_" + n) not in texp.decls:
                    results[n] = ("no result", "stmt_%s not in the trusted export" % n)
                elif texp.decls["stmt_" + n][0] != "axiom":
                    results[n] = ("no result", "stmt_%s is not an axiom in the trusted export" % n)
                elif n not in cexp.decls:
                    results[n] = ("no result", "%s not in the claim export" % n)
                elif cexp.decls[n][0] != "thm":
                    results[n] = ("no result", "%s is not a theorem in the claim export" % n)
                else:
                    a, b = texp.type_of("stmt_" + n), cexp.type_of(n)
                    results[n] = ("equal", "") if a == b else ("different", "canonical forms differ")
            except Exception as e:
                results[n] = ("no result", "comparison failed: %s" % e)
    with open(out_tsv, "w", encoding="utf-8") as fh:
        for n, (s, why) in sorted(results.items()):
            fh.write("%s\t%s\t%s\n" % (n, s, why))
    doc = {
        "comparer": "lean/compare/compare.py",
        "rules": "mdata stripped; binder names and binder info ignored (lean4export interns up to Expr.eqv); constant names, universe levels and literals kept; hash-consed nested tuples; no pretty-printed string is compared. Inputs are re-hashed against the recorded SHA-256 first (tripwire only).",
        "exports": [
            {
                "label": r["label"],
                "file": display.rstrip("/") + "/" + r["file"],
                "exit_code": r["rc"],
                "seconds": r["secs"],
                "sha256": r["sha"],
                "bytes": r["size"],
                "hash_verified": r["label"] not in bad,
                "names": r["names"],
                "command": r["cmd"],
            }
            for r in by_label.values()
        ],
        "results": {n: {"structural_check": s, "reason": why} for n, (s, why) in sorted(results.items())},
    }
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
