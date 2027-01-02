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


class Export:
    def __init__(self, data: bytes):
        self.sha256 = hashlib.sha256(data).hexdigest()
        self.size = len(data)
        self._names: dict[int, tuple[int, str]] = {}
        self._expr: dict[int, bytes] = {}
        self._levels: dict[int, bytes] = {}
        self._decls: list[tuple[str, dict]] = []
        self._memo: dict[int, tuple] = {}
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
            elif line.startswith(_SKIP):
                continue
            else:
                idx = line.rfind(b'"ie":')
                if idx >= 0:
                    self._expr[int(line[idx + 5 : -1])] = line
        if first:
            raise ExportError("the export is empty")

    def name(self, nid: int) -> str:
        parts = []
        while nid != 0:
            pre, text = self._names[nid]
            parts.append(text)
            nid = pre
        return ".".join(reversed(parts))

    def statement(self, decl: str) -> tuple:
        """The expression tree of the TYPE of the declaration `decl`, as Lean checked it."""
        for _kind, body in self._decls:
            if self.name(body["name"]) == decl:
                return self.expr(body["type"])
        raise ExportError(f"declaration {decl} is not in the export")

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
            r = ("const", self.name(o["const"]["name"]), tuple(o["const"]["us"]))
        elif "app" in o:
            r = ("app", self.expr(o["app"]["fn"]), self.expr(o["app"]["arg"]))
        elif "lam" in o or "forallE" in o:
            tag = "lam" if "lam" in o else "forallE"
            b = o[tag]
            r = ("lam" if tag == "lam" else "pi", self.name(b["name"]), b["binderInfo"], self.expr(b["type"]), self.expr(b["body"]))
        elif "letE" in o:
            b = o["letE"]
            r = ("let", self.name(b["name"]), self.expr(b["type"]), self.expr(b["value"]), self.expr(b["body"]))
        elif "natVal" in o:
            r = ("lit", "nat", o["natVal"])
        elif "strVal" in o:
            r = ("lit", "str", o["strVal"])
        elif "proj" in o:
            b = o["proj"]
            r = ("proj", self.name(b["typeName"]), b["idx"], self.expr(b["struct"]))
        else:
            raise ExportError(f"an expression form this reader does not know: {sorted(o)}")
        self._memo[eid] = r
        return r
