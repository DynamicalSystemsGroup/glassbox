"""Test helper (S0/WP25-U5): builds small exports in the lean4export 3.1.0 line format (name, level and expression tables, then
declaration records), the same shapes the real exporter writes. Tests only: nothing here runs Lean."""

import json


class Builder:
    def __init__(self):
        self.lines = ['{"meta":{"exporter":{"name":"lean4export","version":"3.1.0"},"format":{"version":"3.1.0"}}}']
        self._names = {"": 0}
        self._exprs = {}
        self._n = 0
        self._e = 0

    def name(self, dotted):
        if dotted in self._names:
            return self._names[dotted]
        pre, _, last = dotted.rpartition(".")
        p = self.name(pre)
        self._n += 1
        self._names[dotted] = self._n
        self.lines.append(json.dumps({"in": self._n, "str": {"pre": p, "str": last}}, sort_keys=True, separators=(",", ":")))
        return self._n

    def _expr(self, key, body):
        k = (key, json.dumps(body, sort_keys=True))
        if k in self._exprs:
            return self._exprs[k]
        self._e += 1
        self._exprs[k] = self._e
        self.lines.append(json.dumps({key: body, "ie": self._e}, sort_keys=True, separators=(",", ":")))
        return self._e

    def const(self, dotted):
        return self._expr("const", {"name": self.name(dotted), "us": []})

    def app(self, f, a):
        return self._expr("app", {"arg": a, "fn": f})

    def nat(self, n):
        return self._expr("natVal", n)

    def _decl(self, kind, body):
        self.lines.append(json.dumps({kind: body}, sort_keys=True, separators=(",", ":")))

    def axiom(self, dotted, type_e):
        n = self.name(dotted)
        self._decl("axiom", {"isUnsafe": False, "levelParams": [], "name": n, "type": type_e})

    def thm(self, dotted, type_e, value_e):
        n = self.name(dotted)
        self._decl("thm", {"all": [n], "levelParams": [], "name": n, "type": type_e, "value": value_e})

    def definition(self, dotted, type_e, value_e):
        n = self.name(dotted)
        self._decl("def", {"all": [n], "hints": "abbrev", "levelParams": [], "name": n, "safety": "safe", "type": type_e, "value": value_e})

    def inductive(self, dotted, type_e, ctor, ctor_type):
        n, c = self.name(dotted), self.name(ctor)
        self._decl("inductive", {
            "ctors": [{"cidx": 0, "induct": n, "isUnsafe": False, "levelParams": [], "name": c, "numFields": 0, "numParams": 0, "type": ctor_type}],
            "recs": [],
            "types": [{"all": [n], "ctors": [c], "isRec": False, "isReflexive": False, "isUnsafe": False, "levelParams": [],
                       "name": n, "numIndices": 0, "numNested": 0, "numParams": 0, "type": type_e}]})

    def text(self):
        return "\n".join(self.lines) + "\n"

    def write(self, path):
        path.write_text(self.text(), encoding="utf-8")
        return path
