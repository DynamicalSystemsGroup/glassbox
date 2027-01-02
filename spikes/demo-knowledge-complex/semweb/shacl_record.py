"""The SHACL record (S0/WP25-U1, R3): pyshacl exactly as the library runs it, as a structured record.

The library calls `pyshacl.validate(data_graph=, shacl_graph=, ont_graph=, inference="rdfs", abort_on_first=False)`
(`KnowledgeComplex.verify`, `.audit`, `._validate`). This module makes the same call with the library's packaged core
shapes and core ontology, and reads the verdict from the structured result (the boolean and the results graph), never
from prose. A status is one of exactly "conforms", "does not conform", "no result"; a crash, a missing file or a
verdict that does not type-check is "no result" with its cause, never "conforms"."""

from importlib.metadata import version
from pathlib import Path

import pyshacl
from rdflib import RDF, BNode, Graph, Namespace

from complex.canon import sha256_hex
from semweb.shapes_pkg import packaged

SH = Namespace("http://www.w3.org/ns/shacl#")
KC = Namespace("https://w3id.org/kc#")

STATUS_WORDS = ("conforms", "does not conform", "no result")
INFERENCE = "rdfs"
ABORT_ON_FIRST = False


def status_of_record(rec) -> str:
    """The status, computed from the record's own fields only (never from its label or any name)."""
    if not isinstance(rec, dict):
        return "no result"
    c = rec.get("conforms")
    violations = rec.get("violations")
    if not isinstance(violations, list):
        return "no result"
    if c is True:
        return "conforms" if not violations else "no result"
    if c is False:
        return "does not conform"
    return "no result"


def _named_shape(shapes_graph, node):
    """A property shape is a blank node whose label changes from run to run: name the node shape that owns it."""
    seen = set()
    while isinstance(node, BNode) and node not in seen:
        seen.add(node)
        owner = next(iter(sorted(shapes_graph.subjects(SH.property, node))), None)
        if owner is None:
            break
        node = owner
    return None if node is None or isinstance(node, BNode) else str(node)


def _parse_results(results_graph, shapes_graph) -> list:
    out = []
    for r in results_graph.subjects(RDF.type, SH.ValidationResult):

        def one(p, r=r):
            v = results_graph.value(r, p)
            return None if v is None else str(v)

        src = results_graph.value(r, SH.sourceShape)
        out.append(
            {
                "focus_node": one(SH.focusNode),
                "source_shape": _named_shape(shapes_graph, src) if src is not None else None,
                "constraint_component": one(SH.sourceConstraintComponent),
                "message": one(SH.resultMessage),
                "path": one(SH.resultPath),
                "value": one(SH.value),
            }
        )
    out.sort(key=lambda v: tuple(str(x) for x in v.values()))
    return out


def _complex_nodes(data: Graph) -> int:
    q = (
        "PREFIX kc: <https://w3id.org/kc#> "
        "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#> "
        "SELECT (COUNT(DISTINCT ?c) AS ?n) WHERE { ?c a/rdfs:subClassOf* kc:Complex }"
    )
    return int(next(iter(data.query(q)))[0])


def run_shacl(data_path, *, label, shapes_text=None, ont_text=None, validator=None) -> dict:
    """One SHACL record. `shapes_text` / `ont_text` default to the library's packaged files (read and hashed here)."""
    pk = packaged()
    shapes_src = pk["shapes_source"] if shapes_text is None else "supplied text (not the packaged file)"
    ont_src = pk["ontology_source"] if ont_text is None else "supplied text (not the packaged file)"
    shapes_text = pk["shapes_text"] if shapes_text is None else shapes_text
    ont_text = pk["ontology_text"] if ont_text is None else ont_text
    data_path = Path(data_path)
    rec = {
        "schema": "s0-wp25-shacl-1",
        "label": label,
        "status": "no result",
        "cause": None,
        "conforms": None,
        "violations": [],
        "complex_nodes_targeted": None,
        "inference": INFERENCE,
        "abort_on_first": ABORT_ON_FIRST,
        "shapes": {"source": shapes_src, "sha256": sha256_hex(shapes_text)},
        "ontology": {"source": ont_src, "sha256": sha256_hex(ont_text)},
        "data": {"path": data_path.name, "sha256": None},
        "pyshacl_version": version("pyshacl"),
        "rdflib_version": version("rdflib"),
    }
    try:
        raw = data_path.read_bytes()
        rec["data"]["sha256"] = sha256_hex(raw)
        data = Graph()
        data.parse(data=raw.decode("utf-8"), format="turtle")
        shapes = Graph()
        shapes.parse(data=shapes_text, format="turtle")
        ont = Graph()
        ont.parse(data=ont_text, format="turtle")
        rec["complex_nodes_targeted"] = _complex_nodes(data)
        call = validator or pyshacl.validate
        conforms, results_graph, _text = call(
            data_graph=data,
            shacl_graph=shapes,
            ont_graph=ont,
            inference=INFERENCE,
            abort_on_first=ABORT_ON_FIRST,
        )
        if type(conforms) is not bool:
            raise TypeError(f"the validator returned conforms={conforms!r} ({type(conforms).__name__}), not a bool")
        violations = _parse_results(results_graph, shapes)
        rec["conforms"] = conforms
        rec["violations"] = violations
    except Exception as ex:  # a checker crash is "no result" with its cause
        rec["conforms"] = None
        rec["violations"] = []
        rec["cause"] = f"{type(ex).__name__}: {ex}"
    rec["status"] = status_of_record(rec)
    if rec["status"] == "no result" and rec["cause"] is None:
        rec["cause"] = "the verdict contradicts itself: conforms with a reported violation"
    return rec


def check_provenance(rec, data_path) -> list:
    """Problems that make the record not a statement about the named inputs. Empty list: none found."""
    problems = []
    pk = packaged()
    try:
        if rec["shapes"]["sha256"] != pk["shapes_sha256"]:
            problems.append("shapes hash differs from the library's packaged shapes")
    except (KeyError, TypeError):
        problems.append("record lacks shapes.sha256")
    try:
        if rec["ontology"]["sha256"] != pk["ontology_sha256"]:
            problems.append("ontology hash differs from the library's packaged ontology")
    except (KeyError, TypeError):
        problems.append("record lacks ontology.sha256")
    try:
        on_disk = sha256_hex(Path(data_path).read_bytes())
        if rec["data"]["sha256"] != on_disk:
            problems.append("data hash no longer matches the data file")
    except (KeyError, TypeError):
        problems.append("record lacks data.sha256")
    except OSError as ex:
        problems.append(f"data file unreadable: {ex}")
    for key, pkg in (("pyshacl_version", "pyshacl"), ("rdflib_version", "rdflib")):
        if rec.get(key) != version(pkg):
            problems.append(f"{key} differs from the installed {pkg}")
    return problems
