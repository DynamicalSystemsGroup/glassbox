"""R2: the clean complex and the defects. Counts are read from the Turtle by SPARQL (rdflib directly), never from the
builder's objects; each defect differs from the clean file by exactly its recorded edit."""

import json
import os
import subprocess
from importlib.metadata import version
from pathlib import Path

import pytest
from rdflib import BNode, Graph

SPIKE = Path(__file__).resolve().parents[1]
BASE = "https://example.org/demo#"
COMMITTED = SPIKE / "complex" / "out"

# The fixed complex (SCOPE R2 and the unit brief): a disk, shared edge e3, Euler characteristic 1.
VERTICES = {"v1", "v2", "v3", "v4"}
EDGES = {
    "e1": {"v1", "v2"},
    "e2": {"v2", "v3"},
    "e3": {"v1", "v3"},
    "e4": {"v3", "v4"},
    "e5": {"v1", "v4"},
}
FACES = {"f1": {"e1", "e2", "e3"}, "f2": {"e3", "e4", "e5"}}
DEFECT_NAMES = [
    "open_triangle",
    "degenerate",
    "mistyped_edge",
    "dangling_boundary",
    "vacuous_no_complex",
    "vacuous_empty",
]

PREFIXES = """PREFIX kc: <https://w3id.org/kc#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX demo: <https://example.org/demo#>
"""


def _run_build(out: Path, **env):
    e = dict(os.environ, COMPLEX_OUT=str(out), **env)
    e.pop("PYTHONDONTWRITEBYTECODE", None)
    return subprocess.run(
        ["bash", str(SPIKE / "run.sh"), "build"], capture_output=True, text=True, env=e, timeout=900
    )


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    a = tmp_path_factory.mktemp("build-a")
    b = tmp_path_factory.mktemp("build-b")
    pa = _run_build(a)
    pb = _run_build(b, PYTHONHASHSEED="12345")
    return a, b, pa, pb


def _load(p):
    g = Graph()
    g.parse(str(p), format="turtle")
    return g


def _ids(g, cls):
    q = PREFIXES + f"SELECT DISTINCT ?x WHERE {{ ?x a ?t . ?t rdfs:subClassOf* kc:{cls} }}"
    return {str(r.x).removeprefix(BASE) for r in g.query(q)}


def _incidence(g):
    q = PREFIXES + "SELECT ?x ?y WHERE { ?x kc:boundedBy ?y }"
    out = {}
    for r in g.query(q):
        out.setdefault(str(r.x).removeprefix(BASE), set()).add(str(r.y).removeprefix(BASE))
    return out


def _ground(g):
    return {t for t in g if not any(isinstance(x, BNode) for x in t)}


def test_run_sh_build_exits_0_twice_with_the_same_turtle_hash(built):
    a, b, pa, pb = built
    assert pa.returncode == 0, pa.stdout + pa.stderr
    assert pb.returncode == 0, pb.stdout + pb.stderr
    ja = json.loads((a / "build.json").read_text())
    jb = json.loads((b / "build.json").read_text())
    assert ja["turtle_sha256"] == jb["turtle_sha256"]
    assert (a / "clean.ttl").read_bytes() == (b / "clean.ttl").read_bytes()
    for name in DEFECT_NAMES:
        assert (a / "defects" / f"{name}.ttl").read_bytes() == (b / "defects" / f"{name}.ttl").read_bytes()


def test_record_names_hash_and_library_version(built):
    import hashlib

    a = built[0]
    rec = json.loads((a / "build.json").read_text())
    assert rec["turtle_sha256"] == hashlib.sha256((a / "clean.ttl").read_bytes()).hexdigest()
    assert rec["knowledgecomplex_version"] == version("knowledgecomplex")
    assert rec["rdflib_version"] == version("rdflib")


def test_counts_4_5_2_read_from_the_turtle_by_sparql(built):
    g = _load(built[0] / "clean.ttl")
    assert len(_ids(g, "Vertex")) == 4
    assert len(_ids(g, "Edge")) == 5
    assert len(_ids(g, "Face")) == 2
    assert _ids(g, "Vertex") == VERTICES
    assert _ids(g, "Edge") == set(EDGES)
    assert _ids(g, "Face") == set(FACES)


def test_incidence_is_the_fixed_complex(built):
    inc = _incidence(_load(built[0] / "clean.ttl"))
    for e, vs in EDGES.items():
        assert inc[e] == vs
    for f, es in FACES.items():
        assert inc[f] == es
    assert set(inc) == set(EDGES) | set(FACES)  # vertices have an empty boundary


def test_euler_characteristic_is_1_from_the_turtle(built):
    g = _load(built[0] / "clean.ttl")
    assert len(_ids(g, "Vertex")) - len(_ids(g, "Edge")) + len(_ids(g, "Face")) == 1


def test_two_vertex_types_two_edge_types_one_face_type(built):
    g = _load(built[0] / "clean.ttl")
    q = PREFIXES + """SELECT ?k (COUNT(DISTINCT ?t) AS ?n) WHERE {
        ?t rdfs:subClassOf ?k . FILTER(?k IN (kc:Vertex, kc:Edge, kc:Face)) } GROUP BY ?k"""
    n = {str(r.k).removeprefix("https://w3id.org/kc#"): int(r.n) for r in g.query(q)}
    assert n == {"Vertex": 2, "Edge": 2, "Face": 1}


def test_one_complex_node_holding_all_eleven_elements(built):
    g = _load(built[0] / "clean.ttl")
    q = PREFIXES + "SELECT ?c (COUNT(?e) AS ?n) WHERE { ?c a kc:Complex ; kc:hasElement ?e } GROUP BY ?c"
    rows = list(g.query(q))
    assert len(rows) == 1 and int(rows[0].n) == 11


def test_defects_json_names_all_six_with_recorded_edits(built):
    rec = json.loads((built[0] / "defects.json").read_text())
    assert [d["name"] for d in rec["defects"]] == DEFECT_NAMES
    clean_hash = json.loads((built[0] / "build.json").read_text())["turtle_sha256"]
    assert rec["clean_turtle_sha256"] == clean_hash
    for d in rec["defects"]:
        assert d["edits"], d["name"]
        assert d["description"]


@pytest.mark.parametrize("name", DEFECT_NAMES)
def test_each_defect_differs_from_clean_by_exactly_its_recorded_edit(built, name):
    import hashlib

    a = built[0]
    clean = _load(a / "clean.ttl")
    rec = {d["name"]: d for d in json.loads((a / "defects.json").read_text())["defects"]}[name]
    dpath = a / "defects" / f"{name}.ttl"
    defect = _load(dpath)
    assert rec["turtle_sha256"] == hashlib.sha256(dpath.read_bytes()).hexdigest()
    assert rec["turtle_sha256"] != json.loads((a / "build.json").read_text())["turtle_sha256"]

    removed = {e["triple"] for e in rec["edits"] if e["op"] == "remove"}
    added = {e["triple"] for e in rec["edits"] if e["op"] == "add"}
    parse = lambda s: next(iter(_parse_nt(s)))  # noqa: E731
    removed_t = {parse(s) for s in removed}
    added_t = {parse(s) for s in added}

    if any(e["op"] == "clear_graph" for e in rec["edits"]):
        assert len(defect) == 0
        assert [e for e in rec["edits"] if e["op"] == "clear_graph"][0]["triples_removed"] == len(clean)
        return
    cg, dg = _ground(clean), _ground(defect)
    assert cg - dg == removed_t
    assert dg - cg == added_t
    # the schema part (blank-node triples) is untouched
    assert len(clean) - len(cg) == len(defect) - len(dg)


def _parse_nt(s):
    g = Graph()
    g.parse(data=s, format="nt")
    return g


def test_open_triangle_edit_is_f2_boundary_e5_replaced_by_e1(built):
    inc = _incidence(_load(built[0] / "defects" / "open_triangle.ttl"))
    assert inc["f2"] == {"e1", "e3", "e4"}
    assert inc["f1"] == FACES["f1"]


def test_degenerate_adds_e6_e7_over_v1_v2_and_face_f3(built):
    g = _load(built[0] / "defects" / "degenerate.ttl")
    inc = _incidence(g)
    assert inc["e6"] == {"v1", "v2"} and inc["e7"] == {"v1", "v2"}
    assert inc["f3"] == {"e1", "e6", "e7"}
    assert _ids(g, "Edge") == set(EDGES) | {"e6", "e7"}
    assert _ids(g, "Face") == set(FACES) | {"f3"}


def test_mistyped_edge_is_e5_typed_as_a_vertex_class(built):
    g = _load(built[0] / "defects" / "mistyped_edge.ttl")
    assert "e5" in _ids(g, "Vertex")
    assert "e5" not in _ids(g, "Edge")
    assert _incidence(g)["e5"] == {"v1", "v4"}


def test_dangling_boundary_f1_cites_an_edge_not_in_the_complex(built):
    g = _load(built[0] / "defects" / "dangling_boundary.ttl")
    assert _incidence(g)["f1"] == {"e1", "e2", "e9"}
    q = PREFIXES + "SELECT ?e WHERE { ?c kc:hasElement ?e }"
    members = {str(r.e).removeprefix(BASE) for r in g.query(q)}
    assert "e9" not in members
    assert not list(g.triples((__import__("rdflib").URIRef(BASE + "e9"), None, None)))


def test_vacuous_defects_have_no_complex_node(built):
    q = PREFIXES + "SELECT ?c WHERE { ?c a kc:Complex }"
    assert len(list(_load(built[0] / "clean.ttl").query(q))) == 1
    nc = _load(built[0] / "defects" / "vacuous_no_complex.ttl")
    assert len(list(nc.query(q))) == 0
    assert _ids(nc, "Vertex") == VERTICES and _ids(nc, "Face") == set(FACES)  # the elements remain
    assert len(_load(built[0] / "defects" / "vacuous_empty.ttl")) == 0


def test_committed_outputs_are_what_a_fresh_build_gives(built):
    """Freshness: the committed record and files equal a rebuild (U3's emitter reads the committed ones)."""
    a = built[0]
    assert (COMMITTED / "clean.ttl").read_bytes() == (a / "clean.ttl").read_bytes()
    assert (COMMITTED / "build.json").read_text() == (a / "build.json").read_text()
    assert (COMMITTED / "defects.json").read_text() == (a / "defects.json").read_text()
    for name in DEFECT_NAMES:
        assert (COMMITTED / "defects" / f"{name}.ttl").read_bytes() == (a / "defects" / f"{name}.ttl").read_bytes()


def test_no_complex_file_is_large():
    for p in SPIKE.rglob("*"):
        if p.is_file() and ".venv" not in p.parts and "__pycache__" not in p.parts:
            assert p.stat().st_size <= 1_048_576, p


# ---- the recorded edits checked against the fixed defect definitions, with no uv and no run.sh ----------------------
# The expected edits below are written from the scope's defect definitions, not read from make_defects.py's own record.

_KC = "https://w3id.org/kc#"
_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"


def _ns(n):
    return f"{BASE}{n}"


# name: (triples removed from clean, triples added to clean), each (subject, predicate, object) as full IRIs
EXPECTED_EDITS = {
    "open_triangle": (
        {(_ns("f2"), _KC + "boundedBy", _ns("e5"))},
        {(_ns("f2"), _KC + "boundedBy", _ns("e1"))},
    ),
    "degenerate": (
        set(),
        {(_ns(e), _TYPE, _ns("relates")) for e in ("e6", "e7")}
        | {(_ns(e), _KC + "boundedBy", _ns(v)) for e in ("e6", "e7") for v in ("v1", "v2")}
        | {(_ns("f3"), _TYPE, _ns("cluster"))}
        | {(_ns("f3"), _KC + "boundedBy", _ns(e)) for e in ("e1", "e6", "e7")}
        | {(_ns("_complex"), _KC + "hasElement", _ns(x)) for x in ("e6", "e7", "f3")},
    ),
    "mistyped_edge": (
        {(_ns("e5"), _TYPE, _ns("cites"))},
        {(_ns("e5"), _TYPE, _ns("concept"))},
    ),
    "dangling_boundary": (
        {(_ns("f1"), _KC + "boundedBy", _ns("e3"))},
        {(_ns("f1"), _KC + "boundedBy", _ns("e9"))},
    ),
}


def _spo(t):
    return tuple(str(x) for x in t)


def _check_recorded_edits(out: Path):
    clean = _ground(_load(COMMITTED / "clean.ttl"))
    rec = {d["name"]: d for d in json.loads((out / "defects.json").read_text())["defects"]}
    for name, (want_removed, want_added) in EXPECTED_EDITS.items():
        d = rec[name]
        rec_removed = {_spo(next(iter(_parse_nt(e["triple"])))) for e in d["edits"] if e["op"] == "remove"}
        rec_added = {_spo(next(iter(_parse_nt(e["triple"])))) for e in d["edits"] if e["op"] == "add"}
        assert rec_removed == want_removed, name
        assert rec_added == want_added, name
        defect = _ground(_load(out / d["file"]))
        assert {_spo(t) for t in clean - defect} == want_removed, name
        assert {_spo(t) for t in defect - clean} == want_added, name


def test_committed_recorded_edits_are_the_fixed_defect_definitions():
    _check_recorded_edits(COMMITTED)


def test_make_defects_in_process_records_the_fixed_defect_definitions(tmp_path):
    """The same check on a fresh make() run in this process (no run.sh, no uv), so an edit applied to the wrong
    element in make_defects.py is seen even where the committed files are not regenerated."""
    from complex import make_defects

    make_defects.make(COMMITTED / "clean.ttl", tmp_path)
    _check_recorded_edits(tmp_path)
