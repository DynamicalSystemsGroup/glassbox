"""The schema and the fixed complex (S0/WP25-U1, R2).

Two vertex types, two edge types, one face type. The complex is fixed so that the Lean side can match it: a disk of
two triangles on the shared edge e3 (4 vertices, 5 edges, 2 faces, Euler characteristic 1)."""

from knowledgecomplex import SchemaBuilder

NAMESPACE = "demo"
BASE = f"https://example.org/{NAMESPACE}#"
COMPLEX_ID = "_complex"  # the library's own local name for its kc:Complex node

VERTEX_TYPES = ("concept", "source")
EDGE_TYPES = ("relates", "cites")
FACE_TYPES = ("cluster",)

# (id, type)
VERTICES = [("v1", "concept"), ("v2", "concept"), ("v3", "source"), ("v4", "source")]
# (id, type, endpoints); endpoints are unordered, listed sorted
EDGES = [
    ("e1", "relates", ("v1", "v2")),
    ("e2", "relates", ("v2", "v3")),
    ("e3", "relates", ("v1", "v3")),
    ("e4", "cites", ("v3", "v4")),
    ("e5", "cites", ("v1", "v4")),
]
# (id, type, edges)
FACES = [
    ("f1", "cluster", ("e1", "e2", "e3")),
    ("f2", "cluster", ("e3", "e4", "e5")),
]


def make_schema() -> SchemaBuilder:
    sb = SchemaBuilder(namespace=NAMESPACE)
    for t in VERTEX_TYPES:
        sb.add_vertex_type(t)
    for t in EDGE_TYPES:
        sb.add_edge_type(t)
    for t in FACE_TYPES:
        sb.add_face_type(t)
    return sb
