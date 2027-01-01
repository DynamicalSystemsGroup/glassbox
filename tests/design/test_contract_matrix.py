"""Structure tests for the N-squared contract matrix of S0/WP4a (requirement R8).

These tests prove FORM. The architecture reviewer's reading of the map and the matrix proves CONTENT.

Layout (ops/work-packages/S0/WP4a-scope-of-work.md): docs/design/contract-matrix.yaml is a mapping with

* `pairs`: a list of cells `{provider, consumer, contract, reason, phase}` for every ordered pair of the N
  subsystems that remain after the merges decomposition.md records (`contract` is a contract name from the
  capability map, or `none` with a non-empty `reason`; `phase` defaults to 2);
* `size`: `{count, derivation}`: the number of cells that hold a contract, and how it was counted.

N is read from decomposition.md's verdict column, never from mission.yaml: a merged subsystem drops out, a split one
adds its parts. The contract names come from docs/design/capability-map.yaml's `contract` fields.

Layout fixed by these tests beyond the scope text (the ACE confirms or corrects): the top-level keys `pairs` and
`size`; the cell keys `provider`, `consumer`, `contract` (a string; `none` needs `reason`), `reason`, `phase`
(integer, default 2); the size keys `count` (cells holding a contract) and `derivation` (non-empty text).
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from test_design_record import (
    DESIGN,
    mutated,
    read_verdicts,
    remaining_ids,
    require,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "matrix"
FIXTURE_IDS = ["S1", "S2", "S3"]
FIXTURE_CONTRACTS = {"c-12", "c-21", "c-23"}


def fixture_text(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def check_matrix(doc, ids: list[str], map_contracts: set[str]) -> dict[str, str]:
    """Findings {code: message} for a matrix document against the remaining subsystems and the map's contracts."""
    found: dict[str, str] = {}
    if not isinstance(doc, dict) or not isinstance(doc.get("pairs"), list):
        return {"MATRIX-pairs-missing": "the matrix has no `pairs` list"}
    expected = {(p, c) for p in ids for c in ids if p != c}
    seen: dict[tuple[str, str], dict] = {}
    for cell in doc["pairs"]:
        key = (cell.get("provider"), cell.get("consumer"))
        if key in seen:
            found[f"MATRIX-duplicate-cell:{key[0]}->{key[1]}"] = (
                f"the pair {key} appears twice"
            )
        seen[key] = cell
    for key in sorted(expected - set(seen)):
        found[f"MATRIX-missing-cell:{key[0]}->{key[1]}"] = f"no cell for the pair {key}"
    for key in sorted(set(seen) - expected, key=str):
        found[f"MATRIX-unexpected-cell:{key[0]}->{key[1]}"] = (
            f"a cell for {key}, which is not a pair of the remaining subsystems (merged away, or a self pair)"
        )
    holding: dict[tuple[str, str], str] = {}
    for key, cell in seen.items():
        contract = cell.get("contract")
        if not isinstance(contract, str) or not contract.strip():
            found[f"MATRIX-cell-malformed:{key[0]}->{key[1]}"] = (
                f"the cell {key} has no `contract`"
            )
        elif contract == "none":
            if not str(cell.get("reason") or "").strip():
                found[f"MATRIX-none-without-reason:{key[0]}->{key[1]}"] = (
                    f"the cell {key} is `none` with no reason"
                )
        else:
            holding[key] = contract
            if contract not in map_contracts:
                found[f"MATRIX-undocumented-contract:{contract}"] = (
                    f"{contract!r} is not a `contract` of the capability map"
                )
        phase = cell.get("phase", 2)
        if not isinstance(phase, int) or isinstance(phase, bool) or phase < 1:
            found[f"MATRIX-phase-invalid:{key[0]}->{key[1]}"] = (
                f"the cell {key} has phase {phase!r}"
            )
    for contract in sorted(map_contracts - set(holding.values())):
        found[f"MATRIX-contract-not-in-matrix:{contract}"] = (
            f"the map's contract {contract!r} is in no cell"
        )
    size = doc.get("size")
    if not isinstance(size, dict) or size.get("count") != len(holding):
        found["MATRIX-count-mismatch"] = (
            f"size.count is {size.get('count') if isinstance(size, dict) else None}, "
            f"the cells holding a contract number {len(holding)}"
        )
    if not isinstance(size, dict) or not str(size.get("derivation") or "").strip():
        found["MATRIX-derivation-missing"] = "size.derivation is empty"
    # Rule 3 of org/SCOPES.md section 2: no two subsystems consume each other's contract within a phase.
    for p, c in sorted(holding):
        if (
            p < c
            and (c, p) in holding
            and phase_of(seen[(c, p)]) == phase_of(seen[(p, c)])
        ):
            found[f"MATRIX-mutual-same-phase:{p}<->{c}"] = (
                f"{p} and {c} consume each other's contract in phase {phase_of(seen[(p, c)])}"
            )
    return found


def phase_of(cell: dict) -> int:
    return cell.get("phase", 2)


def load_fixture(name: str):
    return yaml.safe_load(fixture_text(name))


def run_fixture(name: str) -> dict[str, str]:
    return check_matrix(load_fixture(name), FIXTURE_IDS, FIXTURE_CONTRACTS)


PLANTED = [
    ("missing-cell.yaml", "MATRIX-missing-cell:S3->S1"),
    ("undocumented-contract.yaml", "MATRIX-undocumented-contract:c-99"),
    ("none-without-reason.yaml", "MATRIX-none-without-reason:S3->S1"),
    ("mutual-same-phase.yaml", "MATRIX-mutual-same-phase:S1<->S2"),
    ("wrong-count.yaml", "MATRIX-count-mismatch"),
    ("cell-for-merged-away-subsystem.yaml", "MATRIX-unexpected-cell:S1->S4"),
    ("duplicate-cell.yaml", "MATRIX-duplicate-cell:S3->S1"),
]


# ---------------------------------------------------------- the real documents


def read_map_contracts() -> set[str]:
    data = yaml.safe_load(require(DESIGN / "capability-map.yaml"))
    return {c["contract"] for c in data if c.get("contract")}


def test_matrix_real_document_has_every_ordered_pair_of_the_remaining_subsystems():
    """N is read from decomposition.md; the map and the matrix agree on every contract name in both directions."""
    verdicts, _, found = read_verdicts(require(DESIGN / "decomposition.md"))
    assert found == {}, found
    ids = remaining_ids(verdicts)
    assert len(ids) == len(set(ids)) and ids, ids
    doc = yaml.safe_load(require(DESIGN / "contract-matrix.yaml"))
    found = check_matrix(doc, ids, read_map_contracts())
    assert found == {}, found
    n = len(ids)
    assert len(doc["pairs"]) == n * (n - 1)


def test_matrix_real_document_sizes_the_suite_as_one_test_per_contract_pair():
    doc = yaml.safe_load(require(DESIGN / "contract-matrix.yaml"))
    held = [c for c in doc["pairs"] if c["contract"] != "none"]
    assert doc["size"]["count"] == len(held)
    assert str(doc["size"]["derivation"]).strip()


# ------------------------------------------------------------------ fixtures


def test_matrix_good_fixture_passes_and_holds_a_mutual_pair_in_two_phases():
    doc = load_fixture("good.yaml")
    assert run_fixture("good.yaml") == {}
    cells = {(c["provider"], c["consumer"]): c for c in doc["pairs"]}
    assert (
        cells[("S1", "S2")]["contract"] != "none"
        and cells[("S2", "S1")]["contract"] != "none"
    )
    assert cells[("S1", "S2")].get("phase", 2) != cells[("S2", "S1")].get("phase", 2)


@pytest.mark.parametrize(("name", "code"), PLANTED, ids=[p[0] for p in PLANTED])
def test_matrix_planted_fixture_is_refused_with_its_named_message(name, code):
    found = run_fixture(name)
    assert set(found) == {code}, found
    assert found[code]


def test_matrix_pair_count_follows_the_decomposition_not_the_mission_file():
    """Nothing merged gives 90 pairs; a merged subsystem drops out and a split one adds its parts."""
    record = Path(__file__).resolve().parent / "fixtures" / "record"
    none_merged, _, found = read_verdicts(
        (record / "decomp-good.md").read_text(encoding="utf-8")
    )
    assert found == {}
    n = len(remaining_ids(none_merged))
    assert (n, n * (n - 1)) == (10, 90)
    merged, _, found = read_verdicts(
        (record / "decomp-merge-split.md").read_text(encoding="utf-8")
    )
    assert found == {}
    n = len(remaining_ids(merged))
    assert (n, n * (n - 1)) == (9, 72)


def test_matrix_a_cell_for_a_pair_the_merges_removed_is_refused_run_time_variant():
    text = mutated(
        fixture_text("good.yaml"),
        "pairs:\n",
        "pairs:\n  - {provider: S9, consumer: S1, contract: none, reason: merged away}\n",
    )
    found = check_matrix(yaml.safe_load(text), FIXTURE_IDS, FIXTURE_CONTRACTS)
    assert set(found) == {"MATRIX-unexpected-cell:S9->S1"}, found


def test_matrix_a_missing_derivation_is_refused():
    doc = load_fixture("good.yaml")
    doc["size"]["derivation"] = ""
    assert set(check_matrix(doc, FIXTURE_IDS, FIXTURE_CONTRACTS)) == {
        "MATRIX-derivation-missing"
    }


def test_matrix_a_map_contract_missing_from_every_cell_is_refused():
    found = check_matrix(
        load_fixture("good.yaml"), FIXTURE_IDS, FIXTURE_CONTRACTS | {"c-31"}
    )
    assert set(found) == {"MATRIX-contract-not-in-matrix:c-31"}, found
