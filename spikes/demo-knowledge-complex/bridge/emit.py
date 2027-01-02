"""THROWAWAY SPIKE (S0/WP25-U3, R6): the restricted emitter.

Reads a knowledge complex's Turtle with rdflib and SPARQL only (never through `KnowledgeComplex.load`, which re-creates a
kc:Complex node), resolves element names to 0-based indices, and writes ONLY data: the module
`lean/KC/Data/<Name>.lean` with `def cx : KC.Cx := { ... }`. It never writes a proposition, a definition of a claim, a
theorem or a `sorry`; `check_module_text` is the closed grammar every emitted file must match before it is written.
It imports no Lean-side code and no language-model client.

Order (the one convention shared by both worlds): the names of each kind are sorted naturally, a text prefix and then the
integer suffix (e9 < e10); the index of an element is its position in that order. An edge's endpoints and a face's edges are
written in ascending index.

Anything it does not understand gives an explicit `Unsupported` naming the element, and no file.

CLI: `emit.py TTL NAME OUT_DIR` prints one JSON line; exit 0 when written, 3 when unsupported, 2 on a usage error.
"""

import hashlib
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from rdflib import Graph, URIRef

NS = {
    "kc": "https://w3id.org/kc#",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
}
# Closed alphabets, always used with fullmatch (`$` would accept a trailing newline).
NAME_RE = re.compile(r"[A-Za-z][A-Za-z0-9_]*")  # element names
MODULE_RE = re.compile(r"[A-Z][A-Za-z0-9]*")  # the Lean module name
NUM = r"(?:0|[1-9][0-9]*)"  # a numeral: ASCII digits, no leading zero

Q_COMPLEXES = "SELECT ?c WHERE { ?c a kc:Complex }"
Q_MEMBERS = "SELECT ?x WHERE { ?c kc:hasElement ?x }"
Q_KINDS = (
    "SELECT DISTINCT ?x ?k WHERE { ?x a ?t . ?t rdfs:subClassOf* ?k . VALUES ?k { kc:Vertex kc:Edge kc:Face } }"
)
Q_TYPES = "SELECT DISTINCT ?x ?t WHERE { ?x a ?t }"
Q_BOUNDARY = "SELECT DISTINCT ?x ?b WHERE { ?x kc:boundedBy ?b }"


def natural_key(name):
    """Natural order: text prefix, then the integer suffix, then the name itself (a total order)."""
    m = re.fullmatch(r"(.*?)([0-9]+)", name, re.DOTALL)
    return (m.group(1), int(m.group(2)), name) if m else (name, -1, name)


@dataclass(frozen=True)
class Model:
    vertices: tuple
    edges: tuple
    faces: tuple
    ends: tuple  # per edge: (a, b), ascending vertex indices
    face_edges: tuple  # per face: (a, b, c), ascending edge indices


@dataclass(frozen=True)
class Unsupported:
    element: object  # the element's name, or None when no element is the cause
    code: str
    reason: str
    problems: tuple = ()

    def message(self):
        return f"unsupported: {self.element!r}: {self.reason}" if self.element else f"unsupported: {self.reason}"


@dataclass(frozen=True)
class Emitted:
    path: Path
    sha256: str
    model: Model


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _load(ttl):
    g = Graph()
    g.parse(str(ttl), format="turtle")
    return g


def count_complex_nodes(ttl):
    """The number of kc:Complex nodes in the Turtle, by SPARQL."""
    g = _load(ttl)
    return len(list(g.query(Q_COMPLEXES, initNs=NS)))


def _local(node, ns):
    """(name, None) for an IRI in the complex's namespace with a name from the closed alphabet, else (shown, reason)."""
    if not isinstance(node, URIRef):
        return str(node), "not an IRI: a name cannot be resolved"
    s = str(node)
    if not s.startswith(ns):
        return s, "outside the complex's namespace: a name cannot be resolved"
    name = s[len(ns) :]
    if not NAME_RE.fullmatch(name):
        return name, "a name outside the closed alphabet [A-Za-z][A-Za-z0-9_]*"
    return name, None


def read_model(ttl):
    """Model, or Unsupported naming the first (natural order) offending element."""
    g = _load(ttl)
    complexes = sorted(str(r[0]) for r in g.query(Q_COMPLEXES, initNs=NS))
    if not complexes:
        return Unsupported(None, "no_complex", "no kc:Complex node in the graph: there is no complex to emit")
    if len(complexes) > 1:
        return Unsupported(complexes[0], "several_complexes", "more than one kc:Complex node: which complex is meant is not decided")
    cnode = URIRef(complexes[0])
    ns = complexes[0][: max(complexes[0].rfind("#"), complexes[0].rfind("/")) + 1]

    members = {r[0] for r in g.query(Q_MEMBERS, initNs=NS, initBindings={"c": cnode})}
    kinds = {}
    for x, k in g.query(Q_KINDS, initNs=NS):
        kinds.setdefault(x, set()).add(str(k).rsplit("#", 1)[1].lower())
    types = {}
    for x, t in g.query(Q_TYPES):
        types.setdefault(x, set()).add(str(t))
    bound = {}
    for x, b in g.query(Q_BOUNDARY, initNs=NS):
        bound.setdefault(x, set()).add(b)

    problems = []  # (name, code, reason)

    def show(node):
        return _local(node, ns)[0]

    def problem(node, code, reason):
        problems.append((show(node), code, reason))

    for m in members:
        name, bad = _local(m, ns)
        if bad:
            problems.append((name, "bad_name", bad))
    for x in kinds:
        if x not in members:
            problem(x, "not_in_complex", "typed as an element but not an element of the complex")
    for x, bs in bound.items():
        if x not in members and x not in kinds:
            problem(x, "not_in_complex", "has a boundary but is not an element of the complex")
        for b in bs:
            if b not in members:
                problem(b, "dangling", "cited in a boundary but not an element of the complex: the name cannot be resolved")
    for m in members:
        k = kinds.get(m, set())
        if len(k) == 0:
            if types.get(m):
                problem(m, "unknown_type", "its type is not a vertex, edge or face class: " + ", ".join(sorted(types[m])))
            else:
                problem(m, "no_type", "an element of the complex with no type")
        elif len(k) > 1:
            problem(m, "several_kinds", "typed as more than one of vertex, edge, face")

    def kind(node):
        k = kinds.get(node, set())
        return next(iter(k)) if len(k) == 1 else None

    for m in members:
        k, bs = kind(m), bound.get(m, set())
        if k == "vertex" and bs:
            problem(m, "vertex_with_boundary", "typed as a vertex class but has a boundary: its type is not an edge type")
        elif k in ("edge", "face"):
            want, child = (2, "vertex") if k == "edge" else (3, "edge")
            if len(bs) != want:
                problem(m, f"{k}_boundary_count", f"a {k} needs exactly {want} boundary elements, found {len(bs)}")
            for b in bs:
                if b in members and kind(b) not in (child, None):
                    problem(m, f"{k}_boundary_kind", f"cites {show(b)}, which is not a {child}")

    if problems:
        problems = sorted(set(problems), key=lambda p: (natural_key(p[0]), p[1]))
        name, code, reason = problems[0]
        return Unsupported(name, code, reason, tuple(problems))

    names = {k: sorted((show(m) for m in members if kind(m) == k), key=natural_key) for k in ("vertex", "edge", "face")}
    index = {k: {n: i for i, n in enumerate(v)} for k, v in names.items()}

    def idx(k, node):
        return index[k][show(node)]

    ends = []
    for e in names["edge"]:
        node = URIRef(ns + e)
        ends.append(tuple(sorted(idx("vertex", b) for b in bound[node])))
    fes = []
    for f in names["face"]:
        node = URIRef(ns + f)
        fes.append(tuple(sorted(idx("edge", b) for b in bound[node])))
    return Model(tuple(names["vertex"]), tuple(names["edge"]), tuple(names["face"]), tuple(ends), tuple(fes))


# ---- the text


def _lst(rows):
    return "![" + ", ".join("![" + ", ".join(str(i) for i in r) + "]" for r in rows) + "]"


def render(name, model):
    head = (
        "/- GENERATED by bridge/emit.py: data only (0-based indices, natural order of names). "
        f"vertices:{''.join(' ' + n for n in model.vertices)}; "
        f"edges:{''.join(' ' + n for n in model.edges)}; "
        f"faces:{''.join(' ' + n for n in model.faces)} -/\n"
    )
    return (
        head
        + "import KC.Cx\n\n"
        + f"namespace KC.Data.{name}\n\n"
        + "def cx : KC.Cx :=\n"
        + f"  {{ V := {len(model.vertices)}\n"
        + f"    E := {len(model.edges)}\n"
        + f"    F := {len(model.faces)}\n"
        + f"    ends := {_lst(model.ends)}\n"
        + f"    faces := {_lst(model.face_edges)} }}\n\n"
        + f"end KC.Data.{name}\n"
    )


_N = r"[A-Za-z][A-Za-z0-9_]*"


def _grammar(name):
    names = rf"((?: {_N})*)"
    row = lambda k: r"!\[" + NUM + (", " + NUM) * (k - 1) + r"\]"  # noqa: E731
    lst = lambda k: r"!\[(?:" + row(k) + "(?:, " + row(k) + ")*)?\\]"  # noqa: E731
    return re.compile(
        r"/- GENERATED by bridge/emit\.py: data only \(0-based indices, natural order of names\)\. "
        rf"vertices:{names}; edges:{names}; faces:{names} -/\n"
        r"import KC\.Cx\n\n"
        rf"namespace KC\.Data\.{re.escape(name)}\n\n"
        r"def cx : KC\.Cx :=\n"
        rf"  \{{ V := ({NUM})\n    E := ({NUM})\n    F := ({NUM})\n"
        rf"    ends := ({lst(2)})\n    faces := ({lst(3)}) \}}\n\n"
        rf"end KC\.Data\.{re.escape(name)}\n"
    )


def check_module_text(text, name):
    """The closed grammar of an emitted module. [] when the text is exactly header, import, `def cx` data, and nothing
    else, with the counts equal to the list lengths, every index in range and the names in the header matching."""
    if not isinstance(name, str) or not MODULE_RE.fullmatch(name):
        return [f"module name {name!r} is outside the closed alphabet"]
    m = _grammar(name).fullmatch(text)
    if not m:
        return ["the text is not exactly the emitted data module (header, import KC.Cx, def cx, nothing else)"]
    vn, en, fn, V, E, F, ends, faces = m.groups()
    V, E, F = int(V), int(E), int(F)
    rows = lambda s: [tuple(int(x) for x in r.split(", ")) for r in re.findall(r"!\[([0-9]+(?:, [0-9]+)*)\]", s[2:-1])]  # noqa: E731
    er, fr = rows(ends), rows(faces)
    out = []
    if len(vn.split()) != V or len(en.split()) != E or len(fn.split()) != F:
        out.append("the names in the header do not match the counts")
    if len(er) != E:
        out.append("E does not equal the number of ends rows")
    if len(fr) != F:
        out.append("F does not equal the number of faces rows")
    if any(i >= V for r in er for i in r):
        out.append("a vertex index is out of range")
    if any(i >= E for r in fr for i in r):
        out.append("an edge index is out of range")
    return out


def emit(ttl, name, out_dir):
    """Emitted (file written) or Unsupported (nothing written, nothing touched)."""
    if not isinstance(name, str) or not MODULE_RE.fullmatch(name):
        raise ValueError(f"module name {name!r} is outside the closed alphabet [A-Z][A-Za-z0-9]*")
    model = read_model(ttl)
    if isinstance(model, Unsupported):
        return model
    text = render(name, model)
    bad = check_module_text(text, name)
    if bad:
        return Unsupported(None, "output_outside_grammar", "; ".join(bad))
    out_dir = Path(out_dir)
    dest = out_dir / f"{name}.lean"
    if dest.is_symlink():
        raise OSError(f"{dest} is a symlink: refusing to write through it")
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp = out_dir / f".{name}.lean.tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0), 0o644)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, dest)
    return Emitted(dest, hashlib.sha256(text.encode("utf-8")).hexdigest(), model)


def main(argv):
    if len(argv) != 4:
        print("usage: emit.py TTL NAME OUT_DIR", file=sys.stderr)
        return 2
    try:
        r = emit(argv[1], argv[2], argv[3])
    except (ValueError, OSError) as e:
        print(f"emit: {e}", file=sys.stderr)
        return 2
    if isinstance(r, Unsupported):
        print(json.dumps({"result": "unsupported", "element": r.element, "code": r.code, "message": r.message()}))
        return 3
    print(json.dumps({"result": "emitted", "file": str(r.path), "sha256": r.sha256}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
