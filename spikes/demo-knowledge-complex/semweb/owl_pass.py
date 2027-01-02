"""One OWL RL pass (S0/WP25-U1, R3): what owlrl infers and whether it reports anything.

owlrl adds what follows under OWL RL and collects inconsistency messages if its rules find one. It does not check the
complex against the shapes (open world: inference adds, it does not refuse), so this record has no conformance status."""

from importlib.metadata import version
from pathlib import Path

import owlrl
from rdflib import RDF, BNode, Graph, URIRef

from complex.canon import sha256_hex
from complex.schema import BASE
from semweb.sparql_tables import short

KC = "https://w3id.org/kc#"
HAS_ELEMENT = URIRef(KC + "hasElement")


ANON = "(anonymous class expression)"  # a blank node's label changes from run to run; the record must not carry it


def _term(t) -> str:
    return ANON if isinstance(t, BNode) else str(t)


def _types(g: Graph, elements) -> dict:
    """Each element's named types (full IRIs), sorted; anonymous (restriction) types are counted, not named."""
    out = {}
    for e in sorted(elements):
        ts = list(g.objects(e, RDF.type))
        out[short(e)] = sorted(str(t) for t in ts if not isinstance(t, BNode))
        anon = sum(1 for t in ts if isinstance(t, BNode))
        if anon:
            out[short(e)].append(f"{ANON} x{anon}")
    return out


def owl_record(ttl_path) -> dict:
    ttl_path = Path(ttl_path)
    raw = ttl_path.read_bytes()
    g = Graph()
    g.parse(data=raw.decode("utf-8"), format="turtle")
    elements = set(g.objects(None, HAS_ELEMENT))
    before = set(g)
    types_before = _types(g, elements)
    sem = owlrl.OWLRL_Semantics(g, False, False, rdfs=False)  # what DeductiveClosure(OWLRL_Semantics).expand runs
    sem.closure()
    after = set(g)
    inferred = after - before
    about_elements = sorted(
        [short(s), short(p), ANON if isinstance(o, BNode) else short(o)]
        for (s, p, o) in inferred
        if str(s).startswith(BASE) and s in elements
    )
    types_after = _types(g, elements)
    e5 = URIRef(BASE + "e5")
    return {
        "schema": "s0-wp25-owlrl-1",
        "source": ttl_path.name,
        "data_sha256": sha256_hex(raw),
        "owlrl_version": version("owlrl"),
        "rdflib_version": version("rdflib"),
        "semantics": "OWLRL_Semantics",
        "axiomatic_triples": False,
        "datatype_axioms": False,
        "triples_before": len(before),
        "triples_after": len(after),
        "inferred_triples": len(inferred),
        "reported_messages": sorted(str(m) for m in sem.error_messages),
        "inferred_about_elements": about_elements,
        "element_types_before": types_before,
        "element_types_after": types_after,
        "e5_typed_as_edge_by_inference": (
            (e5, RDF.type, URIRef(KC + "Edge")) in inferred if e5 in elements else None
        ),
    }
