"""Make the planted defects from the clean complex by named edits (S0/WP25-U1, R2).

Usage: make_defects.py CLEAN_TTL OUTDIR   -> OUTDIR/defects/<name>.ttl and OUTDIR/defects.json.
Each defect is the clean graph with a short list of triples removed and added; every edit is recorded as an N-Triples
line in defects.json. Nothing is hand-written Turtle."""

import json
import sys
from pathlib import Path

from rdflib import RDF, Graph, Namespace, URIRef

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from complex import schema  # noqa: E402
from complex.canon import canonical_turtle, sha256_hex  # noqa: E402

KC = Namespace("https://w3id.org/kc#")
D = Namespace(schema.BASE)

DEFECT_NAMES = (
    "open_triangle",
    "degenerate",
    "mistyped_edge",
    "dangling_boundary",
    "vacuous_no_complex",
    "vacuous_empty",
)

DESCRIPTIONS = {
    "open_triangle": "f2's boundary edge e5 is replaced by e1, so f2 = {e1, e3, e4}: the three edges do not close",
    "degenerate": "edges e6 and e7, each joining v1 and v2, and a face f3 = {e1, e6, e7}: three distinct edges over "
    "two vertices",
    "mistyped_edge": "e5 is typed as the vertex class demo:concept instead of the edge class demo:cites; it keeps "
    "its two boundedBy vertices and stays in f2's boundary",
    "dangling_boundary": "f1's boundary edge e3 is replaced by e9, an edge that has no triples and is not in the "
    "complex",
    "vacuous_no_complex": "the kc:Complex node and every triple that mentions it (its type and its hasElement "
    "links) are removed; the elements remain",
    "vacuous_empty": "every triple is removed: the empty graph",
}


def nt(t) -> str:
    return " ".join(x.n3() for x in t) + " ."


def _edit(g: Graph, name: str):
    """Mutate g in place; return the list of edits (dicts)."""
    edits = []

    def remove(t):
        assert t in g, t
        g.remove(t)
        edits.append({"op": "remove", "triple": nt(t)})

    def add(t):
        assert t not in g, t
        g.add(t)
        edits.append({"op": "add", "triple": nt(t)})

    cx = D[schema.COMPLEX_ID]
    if name == "open_triangle":
        remove((D.f2, KC.boundedBy, D.e5))
        add((D.f2, KC.boundedBy, D.e1))
    elif name == "degenerate":
        for e in ("e6", "e7"):
            add((D[e], RDF.type, D.relates))
            add((D[e], KC.boundedBy, D.v1))
            add((D[e], KC.boundedBy, D.v2))
            add((cx, KC.hasElement, D[e]))
        add((D.f3, RDF.type, D.cluster))
        for e in ("e1", "e6", "e7"):
            add((D.f3, KC.boundedBy, D[e]))
        add((cx, KC.hasElement, D.f3))
    elif name == "mistyped_edge":
        remove((D.e5, RDF.type, D.cites))
        add((D.e5, RDF.type, D.concept))
    elif name == "dangling_boundary":
        remove((D.f1, KC.boundedBy, D.e3))
        add((D.f1, KC.boundedBy, D.e9))
    elif name == "vacuous_no_complex":
        for t in sorted(set(g.triples((cx, None, None))) | set(g.triples((None, None, cx)))):
            remove(t)
    elif name == "vacuous_empty":
        n = len(g)
        g.remove((None, None, None))
        edits.append({"op": "clear_graph", "triples_removed": n})
    else:
        raise ValueError(name)
    edits.sort(key=lambda e: (e["op"], e.get("triple", "")))
    return edits


def make(clean_ttl: Path, out_dir: Path) -> dict:
    clean_ttl, out_dir = Path(clean_ttl), Path(out_dir)
    (out_dir / "defects").mkdir(parents=True, exist_ok=True)
    clean_text = clean_ttl.read_text(encoding="utf-8")
    records = []
    for name in DEFECT_NAMES:
        g = Graph()
        g.parse(data=clean_text, format="turtle")
        edits = _edit(g, name)
        ttl = canonical_turtle(g)
        (out_dir / "defects" / f"{name}.ttl").write_text(ttl, encoding="utf-8")
        records.append(
            {
                "name": name,
                "description": DESCRIPTIONS[name],
                "edits": edits,
                "file": f"defects/{name}.ttl",
                "turtle_sha256": sha256_hex(ttl),
            }
        )
    rec = {
        "schema": "s0-wp25-defects-1",
        "clean_turtle_sha256": sha256_hex(clean_text),
        "defects": records,
    }
    (out_dir / "defects.json").write_text(json.dumps(rec, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return rec


if __name__ == "__main__":
    r = make(Path(sys.argv[1]), Path(sys.argv[2]))
    for d in r["defects"]:
        print(f"{d['name']}: {len(d['edits'])} edit(s), sha256 {d['turtle_sha256']}")
