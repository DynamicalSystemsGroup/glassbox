"""The SPARQL tables (S0/WP25-U1, R3): what the graph says, kept as result tables.

The library's named queries (`vertices`, `skeleton`, `boundary`, `coboundary`) run through the library's surface on the
Turtle loaded as a `KnowledgeComplex`; the counts and the one query of our own (each face's six boundary-vertex slots)
run through rdflib directly on the Turtle. A query result says what the graph says, not that the graph is well formed."""

from pathlib import Path

from rdflib import Graph

from complex.schema import BASE
from semweb.kc_load import load_kc

KC = "https://w3id.org/kc#"
PFX = f"PREFIX kc: <{KC}> PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#> "

COUNT_Q = PFX + "SELECT (COUNT(DISTINCT ?x) AS ?n) WHERE {{ ?x a ?t . ?t rdfs:subClassOf* kc:{cls} }}"
COMPLEX_Q = PFX + "SELECT (COUNT(DISTINCT ?x) AS ?n) WHERE { ?x a kc:Complex }"
IDS_Q = PFX + "SELECT DISTINCT ?x WHERE {{ ?x a ?t . ?t rdfs:subClassOf* kc:{cls} }} ORDER BY ?x"
# our own query: each face's boundary slots, three edges with two vertex slots each
SLOTS_Q = (
    PFX
    + """SELECT ?face ?edge ?vertex WHERE {
    ?face a ?ft . ?ft rdfs:subClassOf* kc:Face .
    ?face kc:boundedBy ?edge .
    ?edge kc:boundedBy ?vertex
} ORDER BY ?face ?edge ?vertex"""
)


def short(iri) -> str:
    s = str(iri)
    if s.startswith(BASE):
        return s[len(BASE) :]
    if s.startswith(KC):
        return "kc:" + s[len(KC) :]
    return s


def _frame_rows(df) -> list:
    return [[short(v) if v is not None else None for v in row] for row in df.values.tolist()]


def tables(ttl_path) -> dict:
    ttl_path = Path(ttl_path)
    g = Graph()
    g.parse(str(ttl_path), format="turtle")
    n = lambda q: int(next(iter(g.query(q)))[0])  # noqa: E731
    counts = {
        "vertices": n(COUNT_Q.format(cls="Vertex")),
        "edges": n(COUNT_Q.format(cls="Edge")),
        "faces": n(COUNT_Q.format(cls="Face")),
        "complexes": n(COMPLEX_Q),
    }
    ids = {c: [short(r[0]) for r in g.query(IDS_Q.format(cls=c))] for c in ("Vertex", "Edge", "Face")}
    kc = load_kc(ttl_path)
    vdf = kc.query("vertices")
    out = {
        "source": ttl_path.name,
        "counts": counts,
        "counts_query": "SELECT COUNT(DISTINCT ?x) over ?x a ?t . ?t rdfs:subClassOf* kc:<Vertex|Edge|Face>; rdflib on the Turtle",
        "vertices": {
            "query": "library named query `vertices`",
            "columns": list(vdf.columns),
            "rows": sorted(_frame_rows(vdf)),
        },
        "skeleton": {
            "query": "library named query `skeleton` via KnowledgeComplex.skeleton(k)",
            **{str(k): sorted(kc.skeleton(k)) for k in (0, 1, 2)},
        },
    }
    allids = sorted(ids["Vertex"] + ids["Edge"] + ids["Face"])
    brow, crow = [], []
    for x in allids:
        iri = f"<{BASE}{x}>"
        bdf = kc.query("boundary", simplex=iri, type_filter="")
        cdf = kc.query("coboundary", simplex=iri)
        brow.append([x, sorted(short(v[0]) for v in bdf.values.tolist())])
        crow.append([x, sorted(short(v[0]) for v in cdf.values.tolist())])
    out["boundary"] = {
        "query": "library named query `boundary` (topology word: the boundary operator)",
        "columns": ["element", "boundary_elements"],
        "rows": brow,
    }
    out["coboundary"] = {
        "query": "library named query `coboundary`",
        "columns": ["element", "coboundary_elements"],
        "rows": crow,
    }
    rows = [[short(r.face), short(r.edge), short(r.vertex)] for r in g.query(SLOTS_Q)]
    per_face = {}
    for f, _e, v in rows:
        d = per_face.setdefault(f, {"slots": 0, "vs": set()})
        d["slots"] += 1
        d["vs"].add(v)
    out["face_vertex_slots"] = {
        "query": "our own query: for each face, each boundary edge and each of that edge's boundary vertices",
        "sparql": " ".join(SLOTS_Q.split()),
        "columns": ["face", "edge", "vertex"],
        "rows": rows,
        "per_face": {f: {"slots": d["slots"], "distinct_vertices": len(d["vs"])} for f, d in sorted(per_face.items())},
    }
    return out
