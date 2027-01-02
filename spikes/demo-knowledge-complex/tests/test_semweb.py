"""R3: the SHACL record, the SPARQL tables and the OWL RL pass. The expected values are written here, before the run.

Status words are exactly: "conforms", "does not conform", "no result"."""

import hashlib
import json
import os
import subprocess
from importlib.metadata import version
from pathlib import Path

import pytest
from rdflib import Graph, Namespace

SPIKE = Path(__file__).resolve().parents[1]
CLEAN = SPIKE / "complex" / "out" / "clean.ttl"
DEFECTS = SPIKE / "complex" / "out" / "defects"
SEMWEB_OUT = SPIKE / "semweb" / "out"
WORDS = {"conforms", "does not conform", "no result"}
SH = Namespace("http://www.w3.org/ns/shacl#")

# expected SHACL result per defect: (status, {(focus node, shape)}, complex nodes targeted)
EXPECTED = {
    "clean": ("conforms", set(), 1),
    "open_triangle": ("does not conform", {("f2", "FaceShape")}, 1),
    "degenerate": ("conforms", set(), 1),  # knowledgecomplex issue 16: a shapes result; Lean's refutation is U2's
    "mistyped_edge": ("does not conform", {("f2", "FaceShape")}, 1),
    "dangling_boundary": ("does not conform", {("f1", "FaceShape"), ("_complex", "ComplexShape")}, 1),
    "vacuous_no_complex": ("conforms", set(), 0),
    "vacuous_empty": ("conforms", set(), 0),
}


def _path(name):
    return CLEAN if name == "clean" else DEFECTS / f"{name}.ttl"


def _local(iri):
    return iri.rsplit("#", 1)[-1].rsplit("/", 1)[-1]


@pytest.fixture(scope="module")
def shacl():
    from semweb.shacl_record import run_shacl

    return {n: run_shacl(_path(n), label=n) for n in EXPECTED}


@pytest.mark.parametrize("name", list(EXPECTED))
def test_shacl_result_per_graph(shacl, name):
    status, viol, targeted = EXPECTED[name]
    rec = shacl[name]
    assert rec["status"] == status
    assert {(_local(v["focus_node"]), _local(v["source_shape"])) for v in rec["violations"]} == viol
    assert rec["complex_nodes_targeted"] == targeted
    for v in rec["violations"]:
        assert v["message"] and v["constraint_component"]


def test_clean_complex_conforms(shacl):
    assert shacl["clean"]["status"] == "conforms"
    assert shacl["clean"]["conforms"] is True


def test_record_carries_its_inputs_and_versions(shacl):
    from semweb.shapes_pkg import packaged

    rec = shacl["clean"]
    pk = packaged()
    assert rec["shapes"]["sha256"] == pk["shapes_sha256"]
    assert rec["ontology"]["sha256"] == pk["ontology_sha256"]
    assert rec["data"]["sha256"] == hashlib.sha256(CLEAN.read_bytes()).hexdigest()
    assert rec["pyshacl_version"] == version("pyshacl")
    assert rec["rdflib_version"] == version("rdflib")
    assert rec["inference"] == "rdfs" and rec["abort_on_first"] is False
    assert rec["shapes"]["source"].startswith("packaged:")


def test_packaged_shapes_are_read_from_the_library_and_not_copied_into_the_tree():
    import knowledgecomplex

    for p in SPIKE.rglob("*.ttl"):
        if ".venv" in p.parts:
            continue
        assert "kc_core_shapes" not in p.name and "kc_core" != p.stem
        assert "kcs:FaceShape" not in p.read_text(), p
    res = Path(knowledgecomplex.__file__).parent / "resources"
    from semweb.shapes_pkg import packaged

    assert packaged()["shapes_sha256"] == hashlib.sha256((res / "kc_core_shapes.ttl").read_bytes()).hexdigest()


# ---- the reviewer's likely plants, as failing tests first ----


def test_a_checker_crash_is_no_result_never_conforms():
    from semweb.shacl_record import run_shacl

    def boom(**kwargs):
        raise RuntimeError("pyshacl blew up")

    rec = run_shacl(CLEAN, label="clean", validator=boom)
    assert rec["status"] == "no result"
    assert "pyshacl blew up" in rec["cause"]
    assert rec["conforms"] is None and rec["violations"] == []


@pytest.mark.parametrize("bad", ["True", 1, None, "conforms"])
def test_a_conforms_that_is_not_a_bool_is_no_result(bad):
    from semweb.shacl_record import run_shacl

    def odd(**kwargs):
        return bad, Graph(), ""

    assert run_shacl(CLEAN, label="x", validator=odd)["status"] == "no result"


def test_a_validator_that_says_conforms_but_reports_a_violation_is_no_result():
    from semweb.shacl_record import run_shacl

    def inconsistent(**kwargs):
        g = Graph()
        r = g.resource(__import__("rdflib").BNode())
        r.add(__import__("rdflib").RDF.type, SH.ValidationResult)
        return True, g, ""

    assert run_shacl(CLEAN, label="x", validator=inconsistent)["status"] == "no result"


def test_a_missing_data_file_is_no_result_not_a_default_success(tmp_path):
    from semweb.shacl_record import run_shacl

    rec = run_shacl(tmp_path / "absent.ttl", label="absent")
    assert rec["status"] == "no result" and rec["cause"]


def test_unparseable_data_is_no_result(tmp_path):
    from semweb.shacl_record import run_shacl

    p = tmp_path / "bad.ttl"
    p.write_text("this is not turtle {{{")
    assert run_shacl(p, label="bad")["status"] == "no result"


def test_status_is_computed_from_the_record_not_a_row_name(shacl):
    from semweb.shacl_record import status_of_record

    rec = dict(shacl["open_triangle"])
    assert status_of_record(rec) == "does not conform"
    rec["label"] = "clean"  # renaming the row changes nothing
    assert status_of_record(rec) == "does not conform"
    rec["conforms"] = True  # a conforming verdict that still lists a violation contradicts itself
    assert status_of_record(rec) == "no result"
    rec["violations"] = []
    assert status_of_record(rec) == "conforms"
    rec.pop("conforms")  # a missing field is no result, never a default success
    assert status_of_record(rec) == "no result"
    assert status_of_record({}) == "no result"
    assert status_of_record(None) == "no result"


def _weak_shapes(tmp_path):
    """A scratch copy of the packaged shapes with the closed-triangle constraint removed."""
    from semweb.shapes_pkg import packaged

    g = Graph()
    g.parse(data=packaged()["shapes_text"], format="turtle")
    face = next(g.subjects(SH.targetClass, __import__("rdflib").URIRef("https://w3id.org/kc#Face")))
    for c in list(g.objects(face, SH.sparql)):
        g.remove((face, SH.sparql, c))
    text = g.serialize(format="turtle")
    p = tmp_path / "weak_shapes.ttl"
    p.write_text(text)
    return text


def test_planted_weaker_shapes_are_detected_by_the_shapes_hash(tmp_path):
    from semweb.shacl_record import check_provenance, run_shacl

    weak = _weak_shapes(tmp_path)
    rec = run_shacl(_path("open_triangle"), label="open_triangle", shapes_text=weak)
    # the weaker shapes let the open triangle through ...
    assert rec["status"] == "conforms"
    # ... and only the hash says so
    problems = check_provenance(rec, _path("open_triangle"))
    assert any("shapes" in p for p in problems), problems
    assert rec["shapes"]["sha256"] != __import__("semweb.shapes_pkg", fromlist=["x"]).packaged()["shapes_sha256"]


def test_planted_weaker_ontology_is_detected_by_the_ontology_hash():
    from semweb.shacl_record import check_provenance, run_shacl
    from semweb.shapes_pkg import packaged

    rec = run_shacl(CLEAN, label="clean", ont_text=packaged()["ontology_text"] + "\n# edited\n")
    assert any("ontology" in p for p in check_provenance(rec, CLEAN))


def test_genuine_record_has_no_provenance_problem(shacl):
    from semweb.shacl_record import check_provenance

    assert check_provenance(shacl["clean"], CLEAN) == []


def test_data_changed_after_the_record_is_detected(shacl, tmp_path):
    from semweb.shacl_record import check_provenance

    p = tmp_path / "clean.ttl"
    p.write_bytes(CLEAN.read_bytes() + b"\n# changed after the record\n")
    assert any("data" in x for x in check_provenance(shacl["clean"], p))


def test_a_record_without_a_hash_field_is_a_problem(shacl):
    from semweb.shacl_record import check_provenance

    rec = json.loads(json.dumps(shacl["clean"]))
    del rec["shapes"]["sha256"]
    assert check_provenance(rec, CLEAN)


# ---- SPARQL tables ----


@pytest.fixture(scope="module")
def tables():
    from semweb.sparql_tables import tables as make

    return make(CLEAN)


def test_sparql_counts_4_5_2(tables):
    assert tables["counts"] == {"vertices": 4, "edges": 5, "faces": 2, "complexes": 1}
    assert len(tables["vertices"]["rows"]) == 4  # the library's named query `vertices`
    assert {r[0] for r in tables["vertices"]["rows"]} == {"v1", "v2", "v3", "v4"}
    assert tables["skeleton"]["0"] == ["v1", "v2", "v3", "v4"]
    assert len(tables["skeleton"]["1"]) == 9
    assert len(tables["skeleton"]["2"]) == 11


def test_boundary_and_coboundary_tables(tables):
    b = {r[0]: r[1] for r in map(tuple, tables["boundary"]["rows"])}
    assert b["f1"] == ["e1", "e2", "e3"] and b["f2"] == ["e3", "e4", "e5"]
    assert b["e3"] == ["v1", "v3"] and b["v1"] == []
    co = {r[0]: r[1] for r in map(tuple, tables["coboundary"]["rows"])}
    assert co["e3"] == ["f1", "f2"]  # the shared edge
    assert co["v1"] == ["e1", "e3", "e5"]
    assert co["f1"] == []


def test_face_slots_table_six_slots_each_three_distinct_vertices(tables):
    rows = tables["face_vertex_slots"]["rows"]
    assert len(rows) == 12
    per_face = tables["face_vertex_slots"]["per_face"]
    assert per_face == {
        "f1": {"slots": 6, "distinct_vertices": 3},
        "f2": {"slots": 6, "distinct_vertices": 3},
    }


def test_face_slots_on_the_degenerate_face_show_two_distinct_vertices():
    from semweb.sparql_tables import tables as make

    t = make(_path("degenerate"))
    assert t["face_vertex_slots"]["per_face"]["f3"] == {"slots": 6, "distinct_vertices": 2}
    assert t["face_vertex_slots"]["per_face"]["f1"] == {"slots": 6, "distinct_vertices": 3}


# ---- OWL RL ----


@pytest.fixture(scope="module")
def owl():
    from semweb.owl_pass import owl_record

    return {"clean": owl_record(CLEAN), "mistyped_edge": owl_record(_path("mistyped_edge"))}


def test_owl_pass_records_what_it_infers_and_whether_it_reports(owl):
    for rec in owl.values():
        assert rec["semantics"] == "OWLRL_Semantics"
        assert rec["triples_after"] > rec["triples_before"]
        assert rec["inferred_triples"] == rec["triples_after"] - rec["triples_before"]
        assert isinstance(rec["reported_messages"], list)
        assert "status" not in rec  # an inference pass gives no conformance status
    # the prediction written before the run: it infers, and reports nothing
    assert owl["clean"]["reported_messages"] == []
    assert owl["mistyped_edge"]["reported_messages"] == []


def test_owl_does_not_retype_the_mistyped_edge_as_an_edge(owl):
    kc = "https://w3id.org/kc#"
    assert kc + "Edge" in owl["clean"]["element_types_after"]["e5"]
    after = owl["mistyped_edge"]["element_types_after"]["e5"]
    assert kc + "Vertex" in after and kc + "Element" in after
    assert kc + "Edge" not in after
    assert owl["mistyped_edge"]["e5_typed_as_edge_by_inference"] is False


# ---- the records on disk and the status words ----


def _statuses(x, found):
    if isinstance(x, dict):
        for k, v in x.items():
            if k == "status" or k.endswith("_status"):
                found.append(v)
            _statuses(v, found)
    elif isinstance(x, list):
        for v in x:
            _statuses(v, found)
    return found


@pytest.fixture(scope="module")
def ran(tmp_path_factory):
    out = tmp_path_factory.mktemp("semweb")
    env = dict(os.environ, SEMWEB_OUT=str(out))
    env.pop("PYTHONDONTWRITEBYTECODE", None)
    p = subprocess.run(
        ["bash", str(SPIKE / "run.sh"), "semweb"], capture_output=True, text=True, env=env, timeout=1800
    )
    return out, p


def test_run_sh_semweb_exits_0_and_writes_the_records(ran):
    out, p = ran
    assert p.returncode == 0, p.stdout + p.stderr
    for f in ("shacl_record.json", "sparql_tables.json", "owl_rl.json", "api_vs_raw.json"):
        assert (out / f).is_file(), f
        json.loads((out / f).read_text())


def test_no_status_string_outside_the_three_words(ran):
    out, _ = ran
    found = []
    for f in ("shacl_record.json", "sparql_tables.json", "owl_rl.json", "api_vs_raw.json"):
        _statuses(json.loads((out / f).read_text()), found)
    assert found, "no status found at all: the scan saw nothing"
    assert set(found) <= WORDS, set(found) - WORDS


def test_no_forbidden_status_words_anywhere_in_the_records(ran):
    out, _ = ran
    for f in out.glob("*.json"):
        text = f.read_text().lower()
        for bad in ('"valid"', '"verified"', '"proved"', '"confirmed"'):
            assert bad not in text, (f.name, bad)


def test_shacl_record_on_disk_matches_the_in_process_results(ran, shacl):
    out, _ = ran
    rec = json.loads((out / "shacl_record.json").read_text())
    assert {r["label"]: r["status"] for r in rec["records"]} == {n: shacl[n]["status"] for n in EXPECTED}
    assert rec["provenance_problems"] == []


def test_run_semweb_fails_when_the_clean_complex_does_not_conform(tmp_path):
    """A bad clean complex must not be reported as an exit-0 run."""
    from semweb.run_semweb import main

    (tmp_path / "defects").mkdir()
    bad = tmp_path / "complex"
    (bad / "defects").mkdir(parents=True)
    (bad / "clean.ttl").write_bytes(_path("open_triangle").read_bytes())
    for f in DEFECTS.glob("*.ttl"):
        (bad / "defects" / f.name).write_bytes(f.read_bytes())
    assert main(bad, tmp_path / "o") != 0


def test_committed_semweb_records_are_fresh(ran):
    out, _ = ran
    for f in ("shacl_record.json", "sparql_tables.json", "owl_rl.json", "api_vs_raw.json"):
        assert (SEMWEB_OUT / f).read_text() == (out / f).read_text(), f
