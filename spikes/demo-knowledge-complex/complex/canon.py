"""Canonical Turtle (S0/WP25-U1): the same graph always gives the same bytes, whatever the process or hash seed.

Blank nodes (the schema's OWL restrictions) are relabelled by rdflib's canonical-graph algorithm, then the graph is
written by rdflib's Turtle serialiser, which orders subjects, predicates and objects deterministically."""

import hashlib

from rdflib import Graph
from rdflib.compare import to_canonical_graph

PREFIXES = {
    "kc": "https://w3id.org/kc#",
    "demo": "https://example.org/demo#",
    "owl": "http://www.w3.org/2002/07/owl#",
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "sh": "http://www.w3.org/ns/shacl#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
}


def canonical_turtle(graph: Graph) -> str:
    canon = to_canonical_graph(graph)
    out = Graph()
    for prefix, iri in sorted(PREFIXES.items()):
        out.bind(prefix, iri, override=True)
    for triple in canon:
        out.add(triple)
    return out.serialize(format="turtle")


def sha256_hex(data: bytes | str) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()
