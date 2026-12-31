"""The planted-defect corpus and its coverage (S0/WP2a R15, R17).

Every rule id the tool can raise has a case that plants its defect and expects the exact finding; every case's rule
exists; every case raises its finding; and with any one rule switched off the cases of that rule fail, so each case can
catch. The cases are in `org/tools/tests/**/cases.yaml` (see corpus_runner.py).
"""

import pytest
from corpus_runner import (
    cases_of_unknown_rule,
    load_cases,
    malformed_cases,
    rule_disabled,
    rules_without_case,
    run_case,
)
from recordslib.check import all_rule_ids

CASES = load_cases()
RULE_IDS = sorted(all_rule_ids())


def ids(case):
    return case["name"]


# ---- the coverage test


def test_every_rule_has_a_case():
    assert rules_without_case(CASES, RULE_IDS) == []


def test_every_case_names_a_rule_that_exists():
    assert cases_of_unknown_rule(CASES, RULE_IDS) == []


def test_every_case_has_the_stated_form():
    assert malformed_cases(CASES) == []


def test_there_is_a_clean_tree_and_it_is_the_real_one():
    clean = [c for c in CASES if not c["defect"]]
    assert any(c.get("real") for c in clean)


def test_rule_ids_are_what_discovery_finds():
    assert len(RULE_IDS) == len(set(RULE_IDS)) >= 52


@pytest.mark.parametrize("case", CASES, ids=ids)
def test_case_raises_its_finding(tmp_path, case):
    run_case(case, tmp_path)


@pytest.mark.parametrize("rule_id", RULE_IDS)
def test_with_the_rule_disabled_its_cases_fail(tmp_path, rule_id):
    mine = [c for c in CASES if c["defect"] and c["rule"] == rule_id]
    assert mine, f"no case for {rule_id}"
    for n, case in enumerate(mine):
        with rule_disabled(rule_id), pytest.raises(AssertionError):
            run_case(case, tmp_path / str(n))


# ---- tests of the coverage test: it fails on what it says it fails on


def _case(name, rule="r-one", **kw):
    c = {
        "area": "a",
        "name": f"a/{name}",
        "defect": True,
        "rule": rule,
        "exit": 1,
        "message": f"{rule} x: m",
    }
    c.update(kw)
    return c


def test_a_rule_with_no_case_is_reported():
    assert rules_without_case([_case("c1")], ["r-one", "r-two"]) == ["r-two"]


def test_a_clean_tree_does_not_cover_a_rule():
    clean = {"area": "a", "name": "a/clean", "defect": False}
    assert rules_without_case([clean], ["r-one"]) == ["r-one"]


def test_a_case_of_a_rule_that_does_not_exist_is_reported():
    assert cases_of_unknown_rule([_case("c1", rule="gone")], ["r-one"]) == ["a/c1"]


def test_a_message_that_is_not_that_rules_is_reported():
    assert malformed_cases([_case("c1", message="r-two x: m")])
    assert malformed_cases([_case("c1")]) == []


def test_a_case_that_passes_clean_fails(tmp_path):
    clean_tree = _case("c1", rule="schema", message="schema ops/x.yaml: boom")
    with pytest.raises(AssertionError):
        run_case(clean_tree, tmp_path)


def test_a_wrong_exit_code_fails(tmp_path):
    case = _case(
        "c1",
        rule="record-unknown",
        exit=0,
        message="record-unknown ops/stray/notes.txt: no record in org/records.yaml has this path",
        tree={"ops/stray/notes.txt": "x"},
    )
    with pytest.raises(AssertionError):
        run_case(case, tmp_path)


def test_a_planted_defect_that_is_caught_passes(tmp_path):
    case = _case(
        "c1",
        rule="record-unknown",
        message="record-unknown ops/stray/notes.txt: no record in org/records.yaml has this path",
        tree={"ops/stray/notes.txt": "x"},
    )
    run_case(case, tmp_path / "on")
    with rule_disabled("record-unknown"), pytest.raises(AssertionError):
        run_case(case, tmp_path / "off")
