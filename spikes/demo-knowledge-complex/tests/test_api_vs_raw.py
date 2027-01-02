"""R4: the library's API route (write-time calls and audit()) against the raw route (pyshacl on the Turtle with the
packaged shapes). The expected pairs are written here, before the run; a difference is a finding, not resolved."""

from pathlib import Path

import pytest

SPIKE = Path(__file__).resolve().parents[1]
CLEAN = SPIKE / "complex" / "out" / "clean.ttl"
DEFECTS = SPIKE / "complex" / "out" / "defects"

# name: (api status, raw status, write-time outcome of the API build, api complex nodes, raw complex nodes)
EXPECTED = {
    "clean": ("conforms", "conforms", "accepted", 1, 1),
    "open_triangle": ("does not conform", "does not conform", "refused", 1, 1),
    "degenerate": ("conforms", "conforms", "accepted", 1, 1),
    "mistyped_edge": ("does not conform", "does not conform", "refused", 1, 1),
    "dangling_boundary": ("does not conform", "does not conform", "refused", 1, 1),
    "vacuous_no_complex": ("conforms", "conforms", "not applicable", 0, 0),
    # the API cannot hold an empty graph: KnowledgeComplex always has its kc:Complex node and the schema
    "vacuous_empty": ("conforms", "conforms", "not applicable", 1, 0),
}
SAME_GRAPH = {n: True for n in EXPECTED}
SAME_GRAPH["vacuous_empty"] = False


@pytest.fixture(scope="module")
def cmp():
    from semweb.api_vs_raw import compare_all

    return {c["name"]: c for c in compare_all(SPIKE / "complex" / "out")}


def test_all_seven_cases_present(cmp):
    assert list(cmp) == list(EXPECTED)


@pytest.mark.parametrize("name", list(EXPECTED))
def test_recorded_pair_for_each_graph(cmp, name):
    api_s, raw_s, wt, api_n, raw_n = EXPECTED[name]
    c = cmp[name]
    assert (c["api"]["status"], c["raw"]["status"]) == (api_s, raw_s)
    assert c["api"]["write_time"]["outcome"] == wt
    assert c["api"]["complex_nodes_targeted"] == api_n
    assert c["raw"]["complex_nodes_targeted"] == raw_n
    assert c["api"]["same_graph_as_file"] is SAME_GRAPH[name]


@pytest.mark.parametrize("name", list(EXPECTED))
def test_deferred_verification_only_where_write_time_refused(cmp, name):
    c = cmp[name]["api"]
    assert c["deferred_verification_used"] == (c["write_time"]["outcome"] == "refused")


def test_first_refused_element_named_where_refused(cmp):
    assert cmp["open_triangle"]["api"]["write_time"]["first_refused_element"] == "f2"
    assert cmp["dangling_boundary"]["api"]["write_time"]["first_refused_element"] == "f1"
    assert cmp["mistyped_edge"]["api"]["write_time"]["first_refused_element"] in {"e5", "f2"}
    assert cmp["clean"]["api"]["write_time"]["first_refused_element"] is None
    assert cmp["degenerate"]["api"]["write_time"]["first_refused_element"] is None


def test_a_difference_is_a_finding_not_resolved(cmp):
    for name, c in cmp.items():
        differs = (
            c["api"]["status"] != c["raw"]["status"]
            or c["api"]["complex_nodes_targeted"] != c["raw"]["complex_nodes_targeted"]
        )
        assert (c["finding"] is not None) == differs, name
        assert c["agree"] == (c["api"]["status"] == c["raw"]["status"])
    assert cmp["vacuous_empty"]["finding"]


def test_degenerate_face_conforms_both_routes_issue_16(cmp):
    assert cmp["degenerate"]["api"]["status"] == "conforms" == cmp["degenerate"]["raw"]["status"]


def test_an_api_crash_is_no_result_not_a_verdict():
    from semweb.api_vs_raw import api_route

    def boom(*a, **k):
        raise RuntimeError("api exploded")

    r = api_route("clean", CLEAN, auditor=boom)
    assert r["status"] == "no result" and "api exploded" in r["cause"]


def test_api_built_graph_is_the_graph_in_the_file(cmp):
    """The two routes validate the same defect graph: the API build's canonical hash equals the file's."""
    for name, c in cmp.items():
        if name != "vacuous_empty":
            assert c["api"]["graph_sha256"] == c["raw"]["data_sha256"], name


def test_a_planted_disagreement_is_recorded_as_a_finding_and_neither_status_is_overwritten():
    """R4's point, tested where the seven real pairs cannot: the API route's auditor reports conforms=True on
    open_triangle, whose raw route does not conform. The two statuses stay as each route gave them and the
    difference is a finding."""
    from types import SimpleNamespace

    from semweb.api_vs_raw import compare

    c = compare(
        "open_triangle",
        DEFECTS / "open_triangle.ttl",
        auditor=lambda kc: SimpleNamespace(conforms=True, violations=[]),
    )
    assert c["api"]["status"] == "conforms"
    assert c["raw"]["status"] == "does not conform"
    assert c["agree"] is False
    assert c["finding"] is not None
    assert "API route 'conforms'" in c["finding"] and "raw route 'does not conform'" in c["finding"]
    # neither is resolved toward the other: the raw route's violations are still its own
    assert c["raw"]["violations"]
    assert c["api"]["violations"] == []
