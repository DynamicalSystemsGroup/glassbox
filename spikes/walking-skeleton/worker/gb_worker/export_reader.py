"""THROWAWAY SPIKE (S0/WP7-U5): a reader of Lean's own export of a declaration (`leanexport`, format lean4export 3.1.0, newline-delimited JSON), standard library
only. It is the ONLY input of the reflection: the claim's source text is never read. It indexes the file in one pass (names, levels, expressions and declarations
by id) and builds the expression tree of one declaration's type on demand. It decides nothing about the claim: it reads what Lean wrote.

Expression forms (tuples): ("bvar", i) ("sort", level_id) ("const", name, (level_id,)) ("app", f, a) ("lam", name, binder_info, type, body)
("pi", name, binder_info, type, body) ("let", name, type, value, body) ("lit", "nat"|"str", value) ("proj", type_name, index, struct)
"""

from __future__ import annotations

import hashlib
import json
import sys

sys.setrecursionlimit(20000)

_DECL_KEYS = (b'{"thm":', b'{"def":', b'{"axiom":', b'{"opaque":')
_SKIP = (b'{"inductive":', b'{"quot":', b'{"ctor":', b'{"rec":')


class ExportError(Exception):
    pass


def escape(s: str) -> str:
    """Escape every character that is not printable (control characters, line and paragraph separators, format characters) as \\u{hex}; the rest is carried through unchanged."""
    return "".join(c if c.isprintable() and c not in "\u2028\u2029" else f"\\u{{{ord(c):04x}}}" for c in s)


class Export:
    def __init__(self, data: bytes):
        self.sha256 = hashlib.sha256(data).hexdigest()
        self.size = len(data)
        self._names: dict[int, tuple[int, str]] = {}
        self._expr: dict[int, bytes] = {}
        self._levels: dict[int, bytes] = {}
        self._decls: list[tuple[str, dict]] = []
        self._memo: dict[int, tuple] = {}
        self._inductive_lines: list[bytes] = []
        self._inductive_names: set[str] | None = None
        self._decl_types: dict[str, int] | None = None
        self._inst_cache: dict[str, frozenset[int] | None] = {}
        first = True
        for line in data.split(b"\n"):
            if not line:
                continue
            if first:
                first = False
                try:
                    meta = json.loads(line)
                except ValueError as e:
                    raise ExportError("the first line is not JSON") from e
                if "meta" not in meta:
                    raise ExportError("the first line is not the export's meta line")
                self.meta = meta["meta"]
                continue
            if line.startswith(b'{"in":'):
                o = json.loads(line)
                if "str" in o:
                    self._names[o["in"]] = (o["str"]["pre"], o["str"]["str"])
                else:
                    self._names[o["in"]] = (o["num"]["pre"], str(o["num"]["i"]))
            elif line.startswith(b'{"il":'):
                self._levels[int(line[6 : line.index(b",", 6)])] = line
            elif line.startswith(_DECL_KEYS):
                ((kind, body),) = json.loads(line).items()
                self._decls.append((kind, body))
            elif line.startswith(b'{"ie":'):
                self._expr[int(line[6 : line.index(b",", 6)])] = line
            elif line.startswith(b'{"inductive":'):
                self._inductive_lines.append(line)
            elif line.startswith(_SKIP):
                continue
            else:
                idx = line.rfind(b'"ie":')
                if idx >= 0:
                    self._expr[int(line[idx + 5 : -1])] = line
        if first:
            raise ExportError("the export is empty")

    def name_parts(self, nid: int) -> tuple[str, ...]:
        """The components of a name (a component may itself contain a dot: «a.b» is one component)."""
        parts = []
        steps = 0
        while nid != 0:
            steps += 1
            if steps > 512 or nid not in self._names:
                raise ExportError("the name table is cyclic or incomplete")
            pre, text = self._names[nid]
            parts.append(text)
            nid = pre
        return tuple(reversed(parts))

    def name(self, nid: int) -> str:
        return ".".join(self.name_parts(nid))

    def safe_name(self, nid: int) -> str:
        """A name as it is shown: names are the DRAFTER's text, so control characters are escaped and can never make a line or a field of their own."""
        return ".".join(escape(p) for p in self.name_parts(nid))

    def is_inductive(self, name: str) -> bool:
        if self._inductive_names is None:
            names: set[str] = set()
            for line in self._inductive_lines:
                for t in json.loads(line)["inductive"]["types"]:
                    names.add(self.name(t["name"]))
            self._inductive_names = names
        return name in self._inductive_names

    def inst_positions(self, shown_name: str) -> frozenset[int] | None:
        """The argument positions of the constant `shown_name` (as printed: components escaped) whose binder in the constant's own type, as the export records it, is instance-implicit.
        None when the constant has no declaration in the export (nothing is then elided: an argument is hidden only on the export's own word, never by a name)."""
        if self._decl_types is None:
            self._decl_types = {}
            for _kind, body in self._decls:
                self._decl_types.setdefault(self.safe_name(body["name"]), body["type"])
            self._inst_cache = {}
        if shown_name not in self._inst_cache:
            tid = self._decl_types.get(shown_name)
            if tid is None:
                self._inst_cache[shown_name] = None
            else:
                e, i, pos = self.expr(tid), 0, set()
                while e[0] == "pi":
                    if e[2] == "instImplicit":
                        pos.add(i)
                    e, i = e[4], i + 1
                self._inst_cache[shown_name] = frozenset(pos)
        return self._inst_cache[shown_name]

    def statement(self, decl: str | list[str]) -> tuple:
        """The expression tree of the TYPE of the declaration `decl`, as Lean checked it. `decl` is a dotted string or a list of name components; a dotted string that more than one
        distinct name renders as (for example «a.b» and a.b) is AMBIGUOUS and refused."""
        want = tuple(decl) if isinstance(decl, list) else None
        hits = []
        for _kind, body in self._decls:
            parts = self.name_parts(body["name"])
            if (parts == want) if want is not None else (".".join(parts) == decl):
                hits.append(body)
        label = ".".join(want) if want is not None else decl
        if not hits:
            raise ExportError(f"declaration {label} is not in the export")
        if len(hits) > 1:
            raise ExportError(f"declaration {label} is ambiguous: {len(hits)} distinct names render as it; give the name as a list of components")
        return self.expr(hits[0]["type"])

    def level_kind(self, lid: int) -> str:
        if lid == 0:
            return "zero"
        o = json.loads(self._levels[lid])
        if "succ" in o:
            return "one" if o["succ"] == 0 else "succ"
        return "other"

    def expr(self, eid: int) -> tuple:
        got = self._memo.get(eid)
        if got is not None:
            return got
        o = json.loads(self._expr[eid])
        if "bvar" in o:
            r: tuple = ("bvar", o["bvar"])
        elif "sort" in o:
            r = ("sort", o["sort"])
        elif "const" in o:
            r = ("const", self.safe_name(o["const"]["name"]), tuple(o["const"]["us"]))
        elif "app" in o:
            r = ("app", self.expr(o["app"]["fn"]), self.expr(o["app"]["arg"]))
        elif "lam" in o or "forallE" in o:
            tag = "lam" if "lam" in o else "forallE"
            b = o[tag]
            r = ("lam" if tag == "lam" else "pi", self.safe_name(b["name"]), b["binderInfo"], self.expr(b["type"]), self.expr(b["body"]))
        elif "letE" in o:
            b = o["letE"]
            r = ("let", self.safe_name(b["name"]), self.expr(b["type"]), self.expr(b["value"]), self.expr(b["body"]))
        elif "natVal" in o:
            r = ("lit", "nat", o["natVal"])
        elif "strVal" in o:
            r = ("lit", "str", o["strVal"])
        elif "proj" in o:
            b = o["proj"]
            r = ("proj", self.safe_name(b["typeName"]), b["idx"], self.expr(b["struct"]))
        else:
            raise ExportError(f"an expression form this reader does not know: {sorted(o)}")
        self._memo[eid] = r
        return r
