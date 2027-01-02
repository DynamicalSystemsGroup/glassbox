"""WP25 U0: rerun the two desk observations, with the library API and raw pyshacl.

Usage: observations.py OUTDIR   (writes one .txt per case and a summary line per case to stdout)
"""
import sys
from importlib.resources import files
from pathlib import Path

import pyshacl
from rdflib import Graph, Namespace, RDF, URIRef
from knowledgecomplex import KnowledgeComplex, SchemaBuilder
from knowledgecomplex.exceptions import ValidationError

KC = Namespace("https://w3id.org/kc#")
EX = Namespace("https://example.org/wp25#")
RES = files("knowledgecomplex") / "resources"
SHAPES_PKG = Graph().parse(data=(RES / "kc_core_shapes.ttl").read_text(), format="turtle")
ONT_PKG = Graph().parse(data=(RES / "kc_core.ttl").read_text(), format="turtle")


def schema():
    sb = SchemaBuilder(namespace="ex")
    sb.add_vertex_type("node")
    sb.add_edge_type("link")
    sb.add_face_type("tri")
    return sb


def raw(data, shapes, ont, label, out):
    conforms, _, text = pyshacl.validate(
        data_graph=data, shacl_graph=shapes, ont_graph=ont,
        inference="rdfs", abort_on_first=False)
    out.write(f"## raw pyshacl ({label}): conforms={conforms}\n{text}\n")
    return conforms


def degenerate(out):
    """(a) three distinct edges e1,e2,e3 all joining the same two vertices a,b; one face over them."""
    kc = KnowledgeComplex(schema=schema())
    kc.add_vertex("a", type="node")
    kc.add_vertex("b", type="node")
    for e in ("e1", "e2", "e3"):
        kc.add_edge(e, type="link", vertices={"a", "b"})
    try:
        kc.add_face("f", type="tri", boundary=["e1", "e2", "e3"])
        api = "add_face accepted (no ValidationError)"
    except ValidationError as ex:
        api = f"add_face raised ValidationError: {ex}"
    out.write(f"## library API: {api}\n")
    try:
        kc.verify()
        out.write("## library API verify(): returned (conforms)\n")
    except ValidationError as ex:
        out.write(f"## library API verify(): ValidationError\n{ex.report}\n")
    rep = kc.audit()
    out.write(f"## library API audit(): {rep}\n")
    # raw pyshacl against the library's own merged graphs and against the packaged core files
    g = kc._instance_graph
    r1 = raw(g, kc._shacl_graph, kc._ont_graph, "library-merged shapes + ontology", out)
    r2 = raw(g, SHAPES_PKG, ONT_PKG, "packaged kc_core_shapes.ttl + kc_core.ttl", out)
    # what the face is, read from the graph
    q = """PREFIX kc: <https://w3id.org/kc#>
           SELECT (COUNT(DISTINCT ?e) AS ?edges) (COUNT(DISTINCT ?v) AS ?verts)
           WHERE { ?f a ?t . ?t rdfs:subClassOf* kc:Face . ?f kc:boundedBy ?e . ?e kc:boundedBy ?v }"""
    row = list(g.query(q, initNs={"rdfs": "http://www.w3.org/2000/01/rdf-schema#"}))[0]
    out.write(f"## facts read by SPARQL: face boundary edges={row.edges}, distinct vertices on them={row.verts}\n")
    return api, r1, r2


def anchor(out):
    """(b) no kc:Complex node: built from the library's data graph with the Complex node removed, and empty."""
    kc = KnowledgeComplex(schema=schema())
    kc.add_vertex("a", type="node")
    kc.add_vertex("b", type="node")
    kc.add_edge("e1", type="link", vertices={"a", "b"})
    res = {}
    # control: the same graph with the complex node and the element e1 left OUT of the complex (closure violated)
    g = Graph()
    for t in kc._instance_graph:
        g.add(t)
    cx = kc._complex_iri
    g.remove((cx, KC.hasElement, URIRef(str(kc._ns) + "a")))
    out.write("## control: kc:Complex present, vertex a removed from hasElement (closure should fire)\n")
    res["control_api_shapes"] = raw(g, kc._shacl_graph, kc._ont_graph, "library-merged, control", out)
    res["control_pkg_shapes"] = raw(g, SHAPES_PKG, ONT_PKG, "packaged core, control", out)
    # (b1) same graph with the kc:Complex node's type assertion and all its triples removed
    g2 = Graph()
    for t in kc._instance_graph:
        g2.add(t)
    for t in list(g2.triples((cx, None, None))):
        g2.remove(t)
    for t in list(g2.triples((None, None, cx))):
        g2.remove(t)
    n_complex = len(list(g2.subjects(RDF.type, KC.Complex)))
    out.write(f"## (b1) no-Complex graph: kc:Complex nodes={n_complex}, triples={len(g2)}\n")
    res["nocomplex_api_shapes"] = raw(g2, kc._shacl_graph, kc._ont_graph, "library-merged, no Complex", out)
    res["nocomplex_pkg_shapes"] = raw(g2, SHAPES_PKG, ONT_PKG, "packaged core, no Complex", out)
    # (b2) the empty graph
    e = Graph()
    res["empty_api_shapes"] = raw(e, kc._shacl_graph, kc._ont_graph, "library-merged, empty data graph", out)
    res["empty_pkg_shapes"] = raw(e, SHAPES_PKG, ONT_PKG, "packaged core, empty data graph", out)
    return res


if __name__ == "__main__":
    outdir = Path(sys.argv[1])
    outdir.mkdir(parents=True, exist_ok=True)
    with (outdir / "obs_a_degenerate_face.txt").open("w") as f:
        a = degenerate(f)
    with (outdir / "obs_b_missing_anchor.txt").open("w") as f:
        b = anchor(f)
    print("(a)", a)
    print("(b)", b)
