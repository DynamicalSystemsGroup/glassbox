"""Contract tests of `lean-status` v0 (S0/WP26-U0): the provider's side and the consumers' side meet here.

The schema, the fake's fixtures and the index are under docs/design/contracts/. Each test states what a pass certifies.
Run: UV_PYTHON_PREFERENCE=only-managed uv run pytest tests/contracts -q -n 2
"""

import copy
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "docs" / "design" / "contracts"
SCHEMA_PATH = CONTRACTS / "lean-status.schema.json"
FAKE = CONTRACTS / "lean-status-fake"
INDEX_PATH = FAKE / "index.json"

FLOOR_KINDS = {
    "sorry",
    "axiom",
    "native_decide",
    "decide_native",
    "partial",
    "implemented_by",
    "extern",
    "unsafe",
    "opaque",
    "debug_skip_kernel_tc",
    "macro_introduced_axiom",
}
CAUSES = {
    "spawn_failure",
    "timeout",
    "cancel",
    "crash",
    "malformed_output",
    "unknown_status_word",
    "artefact_missing_or_mismatched",
    "declaration_absent",
    "not_a_claim",
    "resource_limit",
}
EXPORT_CAUSES = {
    "timeout",
    "crash",
    "malformed_output",
    "declaration_absent",
    "artefact_missing_or_mismatched",
    "resource_limit",
    "not_run",
}
DISPOSITIONS = {"all_proved", "proved_with_floor_items", "open", "failed", "no_result"}
STATUSES = {"proved", "open", "failed", "no_result"}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def canonical(obj):
    return (
        json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        + "\n"
    )


@pytest.fixture(scope="module")
def schema():
    return load(SCHEMA_PATH)


@pytest.fixture(scope="module")
def index():
    return load(INDEX_PATH)


def validates(schema, ref, instance):
    """True when `instance` is valid against the definition `ref` ("reply" or "request") of the schema."""
    root = {
        "$schema": schema.get("$schema"),
        "$ref": f"#/$defs/{ref}",
        "$defs": schema.get("$defs", {}),
    }
    return not list(Draft202012Validator(root).iter_errors(instance))


def fixture_files(index):
    return [FAKE / e["file"] for e in index["fixtures"]]


# ---- (a) every fixture validates -------------------------------------------------------------------------------------


def test_schema_is_a_valid_json_schema(schema):
    """A pass certifies the schema file is itself a valid 2020-12 JSON Schema with the two entry points."""
    Draft202012Validator.check_schema(schema)
    assert {"reply", "request"} <= set(schema.get("$defs", {}))


def test_every_fixture_is_a_valid_reply(schema, index):
    """A pass certifies each fixture of the fake is a valid v0 reply, the thing the library's output must equal."""
    assert index["fixtures"], "the index lists no fixture"
    for path in fixture_files(index):
        assert validates(schema, "reply", load(path)), path.name


def test_fixtures_are_the_canonical_bytes(index):
    """A pass certifies each fixture file is compact JSON, keys sorted, UTF-8, one trailing LF: the byte-identity form."""
    for path in fixture_files(index):
        assert path.read_bytes().decode("utf-8") == canonical(load(path)), path.name


def test_every_file_in_the_fake_is_indexed(index):
    """A pass certifies the fake holds no fixture the index does not name (a consumer finds every fixture by the index)."""
    on_disk = {p.name for p in FAKE.glob("*.json")} - {"index.json"}
    assert on_disk == {e["file"] for e in index["fixtures"]}


def test_a_plant_for_every_floor_kind_and_a_fixture_for_every_cause(index):
    """A pass certifies R4's closed floor list and the closed cause list are each covered by a fixture, none extra."""
    plants = {
        e["name"]: load(FAKE / e["file"])
        for e in index["fixtures"]
        if e["kind"] == "plant"
    }
    seen_kinds = {
        fi["kind"]
        for r in plants.values()
        for c in r.get("claims", [])
        for fi in c["floor_items"]
    }
    assert seen_kinds == FLOOR_KINDS
    causes = {e["cause"] for e in index["fixtures"] if e["kind"] == "cause"}
    assert causes == CAUSES
    for e in index["fixtures"]:
        if e["kind"] == "cause":
            r = load(FAKE / e["file"])
            claims = r.get("claims", [])
            found = (
                r["no_result"]["cause"]
                if "no_result" in r
                else claims[0]["no_result"]["cause"]
            )
            assert found == e["cause"], e["file"]


def test_every_status_member_appears_in_a_fixture(index):
    """A pass certifies the four LD1 members are all exercised by the fake."""
    seen = {
        c["status"] for p in fixture_files(index) for c in load(p).get("claims", [])
    }
    assert seen == STATUSES


def test_a_fixture_never_reads_plain_proved_with_a_floor_item(index):
    """A pass certifies no fixture pairs the all_proved disposition with a floor item (R4's no-plain-proved rule)."""
    for path in fixture_files(index):
        r = load(path)
        if r["disposition"] == "all_proved":
            assert all(
                c["status"] == "proved" and not c["floor_items"] for c in r["claims"]
            ), path.name


def test_no_fixture_holds_an_absolute_or_host_path(index):
    """A pass certifies the public fake names no host path."""
    for path in fixture_files(index):
        text = path.read_text(encoding="utf-8")
        assert "/Users/" not in text and "/home/" not in text, path.name


# ---- (b) a deliberately invalid reply for each rule ------------------------------------------------------------------


def _base(index, name):
    entry = next(e for e in index["fixtures"] if e["name"] == name)
    return load(FAKE / entry["file"])


def _mut_unknown_status(r):
    r["claims"][0]["status"] = "maybe"


def _mut_no_binding(r):
    del r["claims"][0]["binding"]


def _mut_wrong_binding(r):
    r["claims"][0]["binding"] = "by_type"


def _mut_no_statement(r):
    del r["claims"][0]["elaborated_statement"]


def _mut_floor_with_all_proved(r):
    r["disposition"] = "all_proved"


def _mut_unknown_cause_claim(r):
    r["claims"][0]["no_result"]["cause"] = "sunspots"


def _mut_unknown_cause_reply(r):
    r["no_result"]["cause"] = "sunspots"


def _mut_no_version(r):
    del r["version"]


def _mut_wrong_version(r):
    r["version"] = "1"


def _mut_unknown_floor_kind(r):
    r["claims"][0]["floor_items"][0]["kind"] = "trust_me"


def _mut_no_caption(r):
    del r["claims"][0]["caption"]


def _mut_wrong_caption(r):
    r["claims"][0]["caption"] = "the status is of the statement you meant"


def _mut_unknown_disposition(r):
    r["disposition"] = "mostly_proved"


def _mut_all_proved_with_failed_claim(r):
    r["disposition"] = "all_proved"
    r["claims"][0]["status"] = "failed"
    r["claims"][0].pop("binding", None)
    r["claims"][0].pop("elaborated_statement", None)


def _mut_no_result_without_cause(r):
    r["claims"][0]["no_result"] = {}


def _mut_extra_field(r):
    r["claims"][0]["confidence"] = 0.9


def _mut_bad_export_value(r):
    r["claims"][0]["export_check"]["value"] = "probably"


def _mut_no_export_check(r):
    del r["claims"][0]["export_check"]


def _mut_no_messages(r):
    del r["claims"][0]["messages"]


def _mut_reply_no_result_and_claims(r):
    r["claims"] = []


def _mut_reply_fault_not_no_result_disposition(r):
    r["disposition"] = "all_proved"


def test_the_fake_exercises_detail_concerns_and_the_presence_condition(index):
    """A pass certifies the fake uses floor-item detail, no_result concerns and declaration_in_export (F10's carried fields)."""
    replies = [load(p) for p in fixture_files(index)]
    claims = [c for r in replies for c in r.get("claims", [])]
    assert any("detail" in fi for c in claims for fi in c["floor_items"])
    assert any("concerns" in c.get("no_result", {}) for c in claims)
    assert any("concerns" in r.get("no_result", {}) for r in replies)
    assert any(c["export_check"].get("declaration_in_export") is True for c in claims)


def _mut_accepted_without_presence(r):
    del r["claims"][0]["export_check"]["declaration_in_export"]


def _mut_accepted_with_absent_declaration(r):
    r["claims"][0]["export_check"]["declaration_in_export"] = False


def _mut_presence_on_no_result_export(r):
    r["claims"][0]["export_check"]["declaration_in_export"] = True


def _mut_presence_not_boolean(r):
    r["claims"][0]["export_check"]["declaration_in_export"] = "yes"


def _mut_detail_not_string(r):
    r["claims"][0]["floor_items"][0]["detail"] = 7


def _mut_concerns_not_array(r):
    r["claims"][0]["no_result"]["concerns"] = "status"


def _mut_reply_concerns_not_strings(r):
    r["no_result"]["concerns"] = [1]


def _mut_no_result_claim_without_object(r):
    del r["claims"][0]["no_result"]


def _mut_binding_on_failed(r):
    r["claims"][0]["binding"] = "as_written"


def _mut_statement_on_failed(r):
    r["claims"][0]["elaborated_statement"] = "1 = 1"


def _mut_failed_over_no_result(r):
    r["claims"].append(copy.deepcopy(_NO_RESULT_CLAIM))


def _mut_no_result_disposition_over_all_proved(r):
    r["disposition"] = "no_result"


def _mut_maybe_status_under_no_result(r):
    r["claims"].append(copy.deepcopy(_NO_RESULT_CLAIM))
    r["claims"][1]["status"] = "maybe"
    r["disposition"] = "no_result"


def _mut_emitted_by_library(r):
    r["no_result"]["emitted_by"] = "library"


def _mut_provenance_model(r):
    r["claims"][0]["export_check"]["provenance"] = "model"


def test_schema_closed_lists_equal_the_tests_constants(schema):
    """A pass certifies the schema's closed lists equal this file's own: a member added to the schema alone is a new version."""
    defs = schema["$defs"]
    assert set(defs["floor_kind"]["enum"]) == FLOOR_KINDS
    assert set(defs["cause"]["enum"]) == CAUSES
    assert set(defs["export_check"]["properties"]["cause"]["enum"]) == (EXPORT_CAUSES)
    assert set(defs["claim"]["properties"]["status"]["enum"]) == STATUSES
    assert set(defs["file_reply"]["properties"]["disposition"]["enum"]) == DISPOSITIONS
    assert set(defs["export_check"]["properties"]["value"]["enum"]) == {
        "accepted",
        "rejected",
        "no_result",
    }


def _mut_open_over_failed(r):
    r["disposition"] = "open"


def _mut_floor_disposition_without_floor_item(r):
    r["disposition"] = "proved_with_floor_items"


def _mut_open_disposition_hides_no_result(r):
    r["claims"].append(copy.deepcopy(_NO_RESULT_CLAIM))


_NO_RESULT_CLAIM = load(FAKE / "plant-abbrev_alias.json")["claims"][0]


REPLY_CASES = [
    (
        "abbrev_alias",
        _mut_no_result_claim_without_object,
        "a no_result claim with no no_result object",
    ),
    ("falsified", _mut_binding_on_failed, "binding beside a failed claim"),
    (
        "falsified",
        _mut_statement_on_failed,
        "elaborated_statement beside a failed claim",
    ),
    (
        "falsified",
        _mut_failed_over_no_result,
        "the failed disposition over a no_result claim",
    ),
    (
        "smoke",
        _mut_no_result_disposition_over_all_proved,
        "the no_result disposition over all-proved claims",
    ),
    (
        "multi_claim",
        _mut_maybe_status_under_no_result,
        "a status word outside the enum under a no_result disposition",
    ),
    ("cause_timeout", _mut_emitted_by_library, "emitted_by other than relay"),
    ("smoke", _mut_provenance_model, "export_check provenance other than lean_library"),
    ("smoke", _mut_accepted_without_presence, "accepted without declaration_in_export"),
    (
        "smoke",
        _mut_accepted_with_absent_declaration,
        "accepted with the declaration absent from the export",
    ),
    (
        "falsified",
        _mut_presence_on_no_result_export,
        "declaration_in_export on a no_result export_check",
    ),
    ("smoke", _mut_presence_not_boolean, "declaration_in_export that is not a boolean"),
    (
        "implemented_by",
        _mut_detail_not_string,
        "a floor item detail that is not a string",
    ),
    ("abbrev_alias", _mut_concerns_not_array, "concerns that is not an array"),
    (
        "cause_timeout",
        _mut_reply_concerns_not_strings,
        "reply-level concerns that are not strings",
    ),
    ("falsified", _mut_open_over_failed, "the open disposition over a failed claim"),
    (
        "smoke",
        _mut_floor_disposition_without_floor_item,
        "proved_with_floor_items with no floor item",
    ),
    (
        "multi_claim",
        _mut_open_disposition_hides_no_result,
        "the open disposition over a no_result claim",
    ),
    ("smoke", _mut_unknown_status, "an unknown status word"),
    ("smoke", _mut_no_binding, "a proved without binding"),
    ("smoke", _mut_wrong_binding, "a binding other than as_written"),
    ("smoke", _mut_no_statement, "a proved without the elaborated statement"),
    (
        "axiom",
        _mut_floor_with_all_proved,
        "floor items with the all-proved disposition",
    ),
    ("abbrev_alias", _mut_unknown_cause_claim, "an unknown cause on a claim"),
    ("cause_timeout", _mut_unknown_cause_reply, "an unknown reply-level cause"),
    ("smoke", _mut_no_version, "a version missing"),
    ("smoke", _mut_wrong_version, "a version other than 0"),
    ("axiom", _mut_unknown_floor_kind, "a floor kind outside the closed list"),
    ("smoke", _mut_no_caption, "the caption missing"),
    ("smoke", _mut_wrong_caption, "a caption other than the fixed one"),
    ("smoke", _mut_unknown_disposition, "a disposition outside the closed list"),
    (
        "smoke",
        _mut_all_proved_with_failed_claim,
        "the all-proved disposition over a failed claim",
    ),
    ("abbrev_alias", _mut_no_result_without_cause, "a no_result claim without a cause"),
    ("smoke", _mut_extra_field, "a field the contract does not define"),
    ("smoke", _mut_bad_export_value, "an export_check value outside the closed list"),
    ("smoke", _mut_no_export_check, "export_check missing"),
    ("smoke", _mut_no_messages, "Lean's messages missing"),
    (
        "cause_timeout",
        _mut_reply_no_result_and_claims,
        "a reply-level no_result that also carries claims",
    ),
    (
        "cause_timeout",
        _mut_reply_fault_not_no_result_disposition,
        "a reply-level no_result with another disposition",
    ),
]


@pytest.mark.parametrize(
    ("base", "mutate", "why"), REPLY_CASES, ids=[c[2] for c in REPLY_CASES]
)
def test_invalid_reply_is_refused(schema, index, base, mutate, why):
    """A pass certifies the schema refuses a reply with: see the test id (each starts from a valid fixture)."""
    r = copy.deepcopy(_base(index, base))
    assert validates(schema, "reply", r), "the starting fixture must be valid"
    mutate(r)
    assert not validates(schema, "reply", r), why


REQUEST_OK = {
    "version": "0",
    "claim_path": "claims/Smoke.lean",
    "declaration": "smoke",
    "limits": {"timeout_seconds": 60, "memory_mib": 2048, "pids": 256},
}


@pytest.mark.parametrize("declaration", ["*", "smoke", "Ns.plant_sorry"])
def test_declaration_is_star_or_one_name(schema, declaration):
    """A pass certifies `declaration` is either `*` (every top-level theorem of the file) or one name."""
    r = copy.deepcopy(REQUEST_OK)
    r["declaration"] = declaration
    assert validates(schema, "request", r)


def test_the_floor_list_is_exactly_the_eleven_kinds(schema, index):
    """A pass certifies 11 kinds each have a real plant, and the removed `lean_of_reduce_bool` (no such constant in Lean 4.37.0) is refused."""
    assert len(FLOOR_KINDS) == 11
    assert "lean_of_reduce_bool" not in set(schema["$defs"]["floor_kind"]["enum"])
    r = copy.deepcopy(_base(index, "axiom"))
    assert validates(schema, "reply", r)
    r["claims"][0]["floor_items"][0]["kind"] = "lean_of_reduce_bool"
    assert not validates(schema, "reply", r)


def test_fixture_messages_have_the_lean_437_shape(index):
    """A pass certifies every quoted message carries the keys Lean 4.37's --json emits (isSilent, kind), from a real run."""
    seen = 0
    for path in fixture_files(index):
        for c in load(path).get("claims", []):
            for m in c["messages"]:
                seen += 1
                assert {"isSilent", "kind", "severity", "data", "pos", "endPos"} <= set(
                    m
                ), path.name
    assert seen


def test_fixture_statements_are_in_raw_form(index):
    """A pass certifies no elaborated statement uses notation: the library's environment loads no notation extension."""
    for path in fixture_files(index):
        for c in load(path).get("claims", []):
            s = c.get("elaborated_statement", "")
            assert not any(op in s for op in (" = ", " + ", " - ", " < ", " ≤ ")), (
                path.name,
                s,
            )


def test_the_unsafe_plant_is_the_real_one(index):
    """A pass certifies the unsafe plant is `v` implemented_by an unsafe `u`: both floor items, as Lean 4.37 allows."""
    r = load(FAKE / next(e["file"] for e in index["fixtures"] if e["name"] == "unsafe"))
    items = {
        (f["kind"], f["declaration"], f.get("detail"))
        for f in r["claims"][0]["floor_items"]
    }
    assert items == {("implemented_by", "v", "u"), ("unsafe", "u", None)}


def test_a_valid_request_is_accepted(schema):
    """A pass certifies the request shape the relay and the binary agree on validates."""
    assert validates(schema, "request", REQUEST_OK)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("claim_path", "-rf"),
        ("claim_path", "--help"),
        ("claim_path", ""),
        ("declaration", "-x"),
        ("claim_path", "x\n"),
        ("declaration", "a\n"),
        ("declaration", "a b"),
        ("declaration", "a,b"),
        ("declaration", "-*"),
        ("declaration", "*a"),
        ("declaration", "a*"),
        ("declaration", "**"),
        ("declaration", ","),
        ("version", "1"),
        ("limits", {"timeout_seconds": 0, "memory_mib": 2048, "pids": 256}),
        ("limits", {"timeout_seconds": 60}),
    ],
)
def test_invalid_request_is_refused(schema, field, value):
    """A pass certifies a path or declaration starting with `-`, an empty path, a bad version or bad limits are refused."""
    r = copy.deepcopy(REQUEST_OK)
    r[field] = value
    assert not validates(schema, "request", r)


def test_request_refuses_an_unknown_field(schema):
    """A pass certifies the request carries no field the contract does not define (no argv smuggling)."""
    r = copy.deepcopy(REQUEST_OK)
    r["extra_args"] = ["--run"]
    assert not validates(schema, "request", r)


def test_request_requires_every_field(schema):
    """A pass certifies each of version, claim_path, declaration and limits is required."""
    for field in REQUEST_OK:
        r = copy.deepcopy(REQUEST_OK)
        del r[field]
        assert not validates(schema, "request", r), field
