"""Build the clean complex with the library (S0/WP25-U1, R2) and write it as canonical Turtle.

Usage: build_complex.py OUTDIR   -> OUTDIR/clean.ttl and OUTDIR/build.json (the SHA-256 and the library version).
Every element is added with the library's write-time check on; the complex is not hand-written Turtle."""

import json
import sys
from importlib.metadata import version
from pathlib import Path

from knowledgecomplex import KnowledgeComplex
from rdflib import Graph

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from complex import schema  # noqa: E402
from complex.canon import canonical_turtle, sha256_hex  # noqa: E402


def build_kc() -> KnowledgeComplex:
    kc = KnowledgeComplex(schema=schema.make_schema())
    for vid, vtype in schema.VERTICES:
        kc.add_vertex(vid, type=vtype)
    for eid, etype, ends in schema.EDGES:
        kc.add_edge(eid, type=etype, vertices=set(ends))
    for fid, ftype, edges in schema.FACES:
        kc.add_face(fid, type=ftype, boundary=list(edges))
    return kc


def build(out_dir: Path) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    kc = build_kc()
    g = Graph()
    g.parse(data=kc.dump_graph(), format="turtle")
    ttl = canonical_turtle(g)
    (out_dir / "clean.ttl").write_text(ttl, encoding="utf-8")
    rec = {
        "schema": "s0-wp25-build-1",
        "file": "clean.ttl",
        "turtle_sha256": sha256_hex(ttl),
        "knowledgecomplex_version": version("knowledgecomplex"),
        "rdflib_version": version("rdflib"),
        "pyshacl_version": version("pyshacl"),
        "namespace": schema.NAMESPACE,
        "types": {
            "vertex": list(schema.VERTEX_TYPES),
            "edge": list(schema.EDGE_TYPES),
            "face": list(schema.FACE_TYPES),
        },
        "built_with": "SchemaBuilder + KnowledgeComplex, write-time verification on for every element",
    }
    (out_dir / "build.json").write_text(json.dumps(rec, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return rec


if __name__ == "__main__":
    r = build(Path(sys.argv[1]))
    print(f"clean.ttl sha256 {r['turtle_sha256']} (knowledgecomplex {r['knowledgecomplex_version']})")
