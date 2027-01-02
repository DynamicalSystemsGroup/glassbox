"""THROWAWAY SPIKE (S0/WP25-U3, R7): the agreement check. A check, not a proof.

The sentence a result "agrees" certifies: the counts, the edge endpoints and the face edges printed from the elaborated Lean
constant in the container equal the lists SPARQL returns for this Turtle (names resolved to indices in the natural order),
and this Turtle's SHA-256 equals the hash the build recorded. It does not certify that either world is right, and it is never
inferred from a Lean proof or from SHACL conformance.

"not established" (with every cause listed and each differing element named) when any list differs, the hash differs, the
Lean print is missing, crashed, timed out, unsafe or malformed, either side has nothing to compare, or the RDF side is not a
complex the emitter supports (this includes a graph with no kc:Complex node). There is no default to "agrees".

The RDF-side lists here come from their own SPARQL queries, separate from the emitter's; the emitter is used only to say
whether the Turtle is a supported complex at all. The Lean lists come only from `leanprint` (the elaborated constant).
"""

import hashlib
import json
from pathlib import Path

from rdflib import Graph

from bridge import emit, leanprint

CERTIFIES = (
    "Lists read from the elaborated Lean constant (printed in the container) equal the lists SPARQL returns for this Turtle, "
    "and the Turtle's SHA-256 equals the recorded one; the data module is exactly the emitter's closed grammar, and every Lean "
    "input behind the print (KC/Cx.lean, the harness template and script) has the pinned SHA-256. Not certified: that either "
    "world is right, a Lean proof, or SHACL conformance. Still trusted as written: the pinned Cx.lean and harness, the Lean and "
    "Mathlib in the image, and the container's output channel (a forged output is guarded only by the regular-file rule)."
)

Q_KINDS = (
    "SELECT DISTINCT ?x ?k WHERE { ?c a kc:Complex . ?c kc:hasElement ?x . ?x a ?t . ?t rdfs:subClassOf* ?k . "
    "FILTER (?k IN (kc:Vertex, kc:Edge, kc:Face)) }"
)
Q_BOUNDARY = "SELECT DISTINCT ?x ?b WHERE { ?x kc:boundedBy ?b }"


def _name(node):
    s = str(node)
    return s[max(s.rfind("#"), s.rfind("/")) + 1 :]


def rdf_lists(ttl):
    """Named, indexed lists from the Turtle by SPARQL: (vertices, edges, faces, ends, faces_edges). The caller has already
    established (by the emitter) that the complex is a supported one."""
    g = Graph()
    g.parse(str(ttl), format="turtle")
    by = {"Vertex": [], "Edge": [], "Face": []}
    for x, k in g.query(Q_KINDS, initNs=emit.NS):
        by[str(k).rsplit("#", 1)[1]].append(_name(x))
    names = {k: sorted(set(v), key=emit.natural_key) for k, v in by.items()}
    idx = {k: {n: i for i, n in enumerate(v)} for k, v in names.items()}
    bound = {}
    for x, b in g.query(Q_BOUNDARY, initNs=emit.NS):
        bound.setdefault(_name(x), set()).add(_name(b))
    ends = tuple(tuple(sorted(idx["Vertex"][b] for b in bound[e])) for e in names["Edge"])
    fes = tuple(tuple(sorted(idx["Edge"][b] for b in bound[f])) for f in names["Face"])
    return tuple(names["Vertex"]), tuple(names["Edge"]), tuple(names["Face"]), ends, fes


def recorded_hash(complex_out, stem):
    """The SHA-256 the build recorded for the Turtle: build.json for the clean complex, defects.json for a defect."""
    complex_out = Path(complex_out)
    if stem == "clean":
        return json.loads((complex_out / "build.json").read_text())["turtle_sha256"]
    for d in json.loads((complex_out / "defects.json").read_text())["defects"]:
        if d["name"] == stem:
            return d["turtle_sha256"]
    raise KeyError(stem)


def _diffs(kind, names, rdf_rows, lean_count, lean_rows, field):
    out = []
    if lean_count != len(names):
        out.append({"element": f"{kind} count", "field": "count", "lean": lean_count, "rdf": len(names)})
    for i in range(max(len(names), len(lean_rows))):
        nm = names[i] if i < len(names) else f"{kind} at index {i} (no name in the RDF)"
        rdf = list(rdf_rows[i]) if i < len(rdf_rows) else None
        lean = list(lean_rows[i]) if i < len(lean_rows) else None
        if rdf != lean:
            out.append({"element": nm, "field": field, "lean": lean, "rdf": rdf})
    return out


def check(ttl, recorded_sha256, printed, module_problems=(), input_problems=()):
    ttl = Path(ttl)
    sha = emit.sha256_file(ttl)
    causes, differences = [], []
    for p in module_problems:
        causes.append(f"the data module is outside the closed grammar (so what Lean printed cannot be trusted): {p}")
    for p in input_problems:
        causes.append(f"a Lean input behind the print is not the bound one: {p}")
    if sha != recorded_sha256:
        causes.append(f"complex hash differs: the Turtle is {sha}, the recorded hash is {recorded_sha256}")
    model = emit.read_model(ttl)
    rdf = None
    if isinstance(model, emit.Unsupported):
        causes.append(f"the RDF side is not a complex the emitter supports: {model.message()}")
    else:
        rdf = rdf_lists(ttl)
    if printed.status != "ok" or printed.lists is None:
        causes.append(f"lean print {printed.status}: {printed.cause}")
    elif rdf is not None:
        L = printed.lists
        vn, en, fn, ends, fes = rdf
        if len(L.ends) != L.E or len(L.faces) != L.F:
            causes.append("the Lean print is inconsistent: a count differs from the number of rows printed")
        elif L.V == 0 or not vn:
            causes.append("empty lists: there is nothing to compare (no vertices on one side)")
        else:
            if L.V != len(vn):
                differences.append({"element": "vertex count", "field": "count", "lean": L.V, "rdf": len(vn)})
            differences += _diffs("edge", en, ends, L.E, L.ends, "endpoints")
            differences += _diffs("face", fn, fes, L.F, L.faces, "edges")
            if differences:
                causes.append("lists differ: " + ", ".join(str(d["element"]) for d in differences))
    ok = not causes
    return {
        "result": "agrees" if ok else "not established",
        "causes": causes,
        "differences": differences,
        "ttl_sha256": sha,
        "recorded_sha256": recorded_sha256,
        "lean_print": printed.status,
        "lean_print_cause": printed.cause,
        "inputs": dict(printed.inputs),
        "certifies": CERTIFIES,
    }


def run_agreement(name, ttl, recorded_sha256, lean_dir, printer=None, hard_seconds=None):
    """Print from Lean (unless the RDF side is unsupported, when there is nothing to print), then check."""
    model = emit.read_model(ttl)
    if isinstance(model, emit.Unsupported):
        printed = leanprint.PrintResult("not run", "the RDF side is unsupported, so no data module exists", None)
        return dict(check(ttl, recorded_sha256, printed), complex=name)
    # The data module is read as BYTES and decoded strictly, so the text checked is exactly the text Lean elaborates (no
    # newline translation). An imported module can carry a macro or notation that changes what the harness prints; the data
    # module is generated data, so anything but the closed grammar of the emitter is not agreement.
    key = f"KC/Data/{name}.lean"
    got = leanprint.read_inputs(name, lean_dir)
    module_problems, data_sha = [], None
    if isinstance(got, str):
        module_problems = [f"{got} is not a regular file"]
    else:
        data_sha = hashlib.sha256(got[key]).hexdigest()
        try:
            module_problems = emit.check_module_text(got[key].decode("utf-8"), name)
        except UnicodeDecodeError as e:
            module_problems = [f"the data module is not UTF-8: {e}"]
    kw = {} if hard_seconds is None else {"hard_seconds": hard_seconds}
    printed = (printer or leanprint.print_cx)(name, lean_dir, **kw)
    # Bind every Lean input that stands behind the print: what ran must be the pinned definitions and harness, and the data
    # module the print used must be the bytes checked above.
    bound = []
    if printed.status == "ok":
        bound = leanprint.input_problems(name, printed.inputs)
        if printed.inputs.get(key) != data_sha:
            bound.append(f"{key}: the module printed is not the module checked")
    r = check(ttl, recorded_sha256, printed, module_problems, bound)
    r["complex"] = name
    return r
