"""The API route against the raw route (S0/WP25-U1, R4). A difference is recorded as a finding, never resolved.

(a) API route: the library's own calls. The graph is built with `add_vertex` / `add_edge` / `add_face` with the
    write-time check on; if the library refuses an element, the same graph is built again under
    `deferred_verification()` (used only for that, because the write-time check would refuse the defect), and then
    `KnowledgeComplex.audit()` gives the verdict.
(b) Raw route: pyshacl directly on the Turtle file with the library's packaged shapes and ontology
    (`semweb.shacl_record.run_shacl`).
Both routes are also asked for their graph's canonical hash, so that "the same defect graph" is checked, not assumed."""

from pathlib import Path

from knowledgecomplex import KnowledgeComplex
from knowledgecomplex.exceptions import ValidationError
from rdflib import Graph

from complex import schema
from complex.canon import canonical_turtle, sha256_hex
from semweb.shacl_record import _complex_nodes, run_shacl, status_of_record

CASES = (
    "clean",
    "open_triangle",
    "degenerate",
    "mistyped_edge",
    "dangling_boundary",
    "vacuous_no_complex",
    "vacuous_empty",
)

# Steps: ("vertex", id, type, None) ("edge", id, type, (v, v)) ("face", id, type, (e, e, e)).
# The edits mirror complex/make_defects.py, made through the library's calls instead of on triples; that the two
# give the same graph is what `same_graph_as_file` checks.


def _clean_ops():
    ops = [("vertex", i, t, None) for i, t in schema.VERTICES]
    ops += [("edge", i, t, ends) for i, t, ends in schema.EDGES]
    ops += [("face", i, t, edges) for i, t, edges in schema.FACES]
    return ops


def ops_for(name: str) -> list:
    ops = _clean_ops()
    if name in ("clean", "vacuous_no_complex"):
        return ops
    if name == "open_triangle":
        return [o if o[1] != "f2" else ("face", "f2", "cluster", ("e1", "e3", "e4")) for o in ops]
    if name == "degenerate":
        return ops + [
            ("edge", "e6", "relates", ("v1", "v2")),
            ("edge", "e7", "relates", ("v1", "v2")),
            ("face", "f3", "cluster", ("e1", "e6", "e7")),
        ]
    if name == "mistyped_edge":
        return [o if o[1] != "e5" else ("edge", "e5", "concept", ("v1", "v4")) for o in ops]
    if name == "dangling_boundary":
        return [o if o[1] != "f1" else ("face", "f1", "cluster", ("e1", "e2", "e9")) for o in ops]
    if name == "vacuous_empty":
        return []
    raise ValueError(name)


def _apply(kc: KnowledgeComplex, op) -> None:
    kind, i, t, arg = op
    if kind == "vertex":
        kc.add_vertex(i, type=t)
    elif kind == "edge":
        kc.add_edge(i, type=t, vertices=set(arg))
    else:
        kc.add_face(i, type=t, boundary=list(arg))


def _fresh() -> KnowledgeComplex:
    return KnowledgeComplex(schema=schema.make_schema())


def _canon_graph(kc: KnowledgeComplex) -> Graph:
    g = Graph()
    g.parse(data=kc.dump_graph(), format="turtle")
    return g


def api_route(name: str, ttl_path, auditor=None) -> dict:
    """The API route's record. A crash anywhere is `no result` with its cause, never a verdict."""
    ttl_path = Path(ttl_path)
    rec = {
        "status": "no result",
        "cause": None,
        "write_time": {"outcome": "not applicable", "first_refused_element": None, "refusal": None},
        "deferred_verification_used": False,
        "deferred_exit_raised": None,
        "complex_nodes_targeted": None,
        "graph_sha256": None,
        "same_graph_as_file": None,
        "violations": [],
        "note": None,
    }
    try:
        ops = ops_for(name)
        kc = _fresh()
        refused_at, refusal = None, None
        for op in ops:
            try:
                _apply(kc, op)
            except ValidationError as ex:
                refused_at, refusal = op[1], " ".join(str(ex).split())[:200]
                break
        if ops:
            rec["write_time"] = {
                "outcome": "refused" if refused_at else "accepted",
                "first_refused_element": refused_at,
                "refusal": refusal,
            }
        if refused_at:
            kc = _fresh()
            rec["deferred_verification_used"] = True
            try:
                with kc.deferred_verification():
                    for op in ops:
                        _apply(kc, op)
                rec["deferred_exit_raised"] = False
            except ValidationError:
                rec["deferred_exit_raised"] = True  # the closing verification pass refused the graph, as expected
        if name == "vacuous_no_complex":
            kc.remove_element(schema.COMPLEX_ID)  # public API; removes the kc:Complex node and its hasElement links
            rec["write_time"] = {"outcome": "not applicable", "first_refused_element": None, "refusal": None}
            rec["note"] = "the kc:Complex node was removed with remove_element('_complex'), which performs no check"
        if name == "vacuous_empty":
            rec["note"] = (
                "an empty KnowledgeComplex: the library always creates the kc:Complex node and loads the schema, "
                "so the API cannot hold an empty graph"
            )
        g = _canon_graph(kc)
        rec["graph_sha256"] = sha256_hex(canonical_turtle(g))
        rec["same_graph_as_file"] = rec["graph_sha256"] == sha256_hex(ttl_path.read_bytes())
        rec["complex_nodes_targeted"] = _complex_nodes(g)
        report = (auditor or (lambda k: k.audit()))(kc)
        conforms = report.conforms
        viol = [
            {"element_id": v.element_id, "constraint": v.constraint, "message": v.message} for v in report.violations
        ]
        rec["violations"] = sorted(viol, key=lambda v: (str(v["element_id"]), v["constraint"], v["message"]))
        rec["status"] = status_of_record({"conforms": conforms, "violations": viol if conforms else []})
        if rec["status"] == "no result":
            rec["cause"] = "the audit verdict did not type-check"
    except Exception as ex:
        rec["status"] = "no result"
        rec["cause"] = f"{type(ex).__name__}: {ex}"
    return rec


def raw_route(name: str, ttl_path) -> dict:
    r = run_shacl(ttl_path, label=name)
    return {
        "status": r["status"],
        "cause": r["cause"],
        "complex_nodes_targeted": r["complex_nodes_targeted"],
        "data_sha256": r["data"]["sha256"],
        "shapes_sha256": r["shapes"]["sha256"],
        "violations": [
            {
                "focus_node": (v["focus_node"] or "").rsplit("#", 1)[-1],
                "source_shape": (v["source_shape"] or "").rsplit("#", 1)[-1],
            }
            for v in r["violations"]
        ],
    }


def compare(name: str, ttl_path, auditor=None) -> dict:
    api = api_route(name, ttl_path, auditor=auditor)
    raw = raw_route(name, ttl_path)
    agree = api["status"] == raw["status"]
    notes = []
    if not agree:
        notes.append(f"statuses differ: API route '{api['status']}', raw route '{raw['status']}'")
    if api["complex_nodes_targeted"] != raw["complex_nodes_targeted"]:
        notes.append(
            f"kc:Complex nodes targeted differ: API route {api['complex_nodes_targeted']}, "
            f"raw route {raw['complex_nodes_targeted']}"
        )
    api_focus = sorted({str(v["element_id"]) for v in api["violations"]})
    raw_focus = sorted({v["focus_node"] for v in raw["violations"]})
    detail = []
    if api_focus != raw_focus:
        detail.append(f"violation focus nodes differ: API route {api_focus}, raw route {raw_focus}")
    if len(api["violations"]) != len(raw["violations"]):
        detail.append(
            f"violation counts differ: API route audit() lists {len(api['violations'])}, "
            f"raw route reports {len(raw['violations'])}"
        )
    return {
        "name": name,
        "api": api,
        "raw": raw,
        "agree": agree,
        "finding": "; ".join(notes) if notes else None,
        "detail_differences": detail,
    }


def compare_all(complex_out) -> list:
    complex_out = Path(complex_out)
    out = []
    for name in CASES:
        path = complex_out / "clean.ttl" if name == "clean" else complex_out / "defects" / f"{name}.ttl"
        out.append(compare(name, path))
    return out
