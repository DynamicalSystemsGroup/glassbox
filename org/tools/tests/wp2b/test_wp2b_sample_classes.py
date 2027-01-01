"""S0/WP2b-R8: entries are classified by the stated rules, one test per rule, on the planted register and scopes.

The rules (S0/WP2b-R8): trust-touching = reviewers include trust-reviewer or trust-auditor, or the package's scope has
type T7 or lists a boundary in `factoring.boundaries`; PM self-approval = `by: PM` with `decision: approved`; contract =
`contract-decided`; scope = approved, scope-revised or team-addition (not by PM); other = the rest; a merged unit = a
worklog line with `event: done`, a non-empty `unit`, on the day; a package with no scope file is classified on its
reviewers alone. Entries by `auditor` are not classified at all. (The rule-change rule is tested in test_wp2b_sample_ace.)
"""

import pytest
from wp2bhelpers import (
    AUDITOR,
    CONTRACT,
    DAY,
    DECISION_CLASS,
    MERGED_UNITS,
    OTHER,
    PENDING_SAMPLE,
    SCOPE,
    SELFAPP,
    Reg,
    auditors_args,
    by_reason,
    doc,
    entries,
    make_plant,
    note_of,
    sample,
    unit_of,
    units,
    why,
)

pytestmark = PENDING_SAMPLE


@pytest.fixture(scope="module")
def plant(tmp_path_factory):
    return make_plant(tmp_path_factory.mktemp("plant"))


def at_rate(plant, rate, seed=1, **kw):
    lim = plant.limits_file(register=rate, unit=rate)
    return doc(sample(auditors_args(plant, seed=seed, limits=lim, **kw), plant.root))


def notes_of(d, reason):
    return set(by_reason(d, reason))


def test_trust_by_reviewers_trust_reviewer_or_trust_auditor(plant):
    d = at_rate(plant, 0)
    got = notes_of(d, "always-trust")
    for n in (
        "trust:reviewer-tr",  # trust-reviewer, in a scope that is not trust
        "trust:reviewer-ta",  # trust-auditor, in a package with no scope file
        "trust:call-reviewer",  # a call
        "trust:null-pkg-reviewer",  # no package at all
    ):
        assert n in got, f"{n} touches trust by its reviewers but was not always-in"


def test_trust_by_a_scope_of_type_T7(plant):
    got = notes_of(at_rate(plant, 0), "always-trust")
    assert "trust:t7" in got, "an approval in a T7 package, reviewed by no trust role"
    assert "trust:contract-t7" in got, "a contract decision in a T7 package"


def test_trust_by_a_boundary_listed_in_the_scope(plant):
    got = notes_of(at_rate(plant, 0), "always-trust")
    assert "trust:boundary" in got, "a team-addition in a package whose scope lists B3"
    assert "selfapp+trust:boundary" in got


def test_a_package_with_no_scope_file_is_classified_on_its_reviewers_alone(plant):
    d = at_rate(plant, 0)
    got = notes_of(d, "always-trust")
    assert "trust:reviewer-ta" in got  # S4/WP1, trust-auditor
    for n in (
        "scope:no-scope-file",
        "contract:6",
        "other:accepted-2",
    ):  # S4/WP1, no trust reviewer
        assert n not in got, f"{n}: no scope file and no trust reviewer, so not trust"
    assert "selfapp:s4" not in got, "a self-approval in S4/WP1 is a self-approval only"


def test_a_scope_of_type_T4_with_no_boundary_is_not_trust(plant):
    got = notes_of(at_rate(plant, 0), "always-trust")
    assert "scope:t4-no-boundary" not in got
    assert not {n for n in got if n.startswith(("scope:", "contract:", "other:"))}


def test_the_scope_files_are_what_decides_it_not_the_package_name(tmp_path):
    """The same register with an empty scopes directory: T7 and boundary packages lose their trust, nothing else moves."""
    p = make_plant(tmp_path / "p")
    empty = tmp_path / "empty-scopes"
    empty.mkdir()
    d = doc(
        sample(
            auditors_args(
                p, seed=1, scopes=empty, limits=p.limits_file(register=0, unit=0)
            ),
            p.root,
        )
    )
    got = notes_of(d, "always-trust")
    assert got == {
        "trust:reviewer-tr",
        "trust:reviewer-ta",
        "trust:call-reviewer",
        "trust:null-pkg-reviewer",
    }, got
    assert "selfapp+trust:boundary" in notes_of(d, "always-self-approval")
    assert "selfapp+trust:boundary" not in got


def test_a_pm_self_approval_is_by_pm_with_decision_approved(plant):
    d = at_rate(plant, 0)
    got = notes_of(d, "always-self-approval")
    assert got == {"selfapp:s3", "selfapp:s4", "selfapp:s3b", "selfapp+trust:boundary"}
    # an approval by the ACE or the office is not a self-approval, whatever the package
    assert not {n for n in got if n.startswith(("scope:", "trust:"))}


def test_a_contract_entry_is_contract_decided(plant):
    off, on = at_rate(plant, 0), at_rate(plant, 1)
    assert not [n for n in map(note_of, entries(off)) if n.startswith("contract:")]
    assert doc_pop(on)[CONTRACT] == 7
    drawn = {n for n in map(note_of, entries(on)) if n.startswith("contract:")}
    assert drawn == {f"contract:{i}" for i in range(1, 8)}
    assert "trust:contract-t7" not in drawn, (
        "a trust entry is not also a contract entry"
    )


def test_a_scope_entry_is_approved_scope_revised_or_team_addition_and_not_by_pm(plant):
    off, on = at_rate(plant, 0), at_rate(plant, 1)
    assert not [n for n in map(note_of, entries(off)) if n.startswith("scope:")]
    assert doc_pop(on)[SCOPE] == 9
    decisions = {
        e["decision"] for e in plant.reg.entries if e["note"].startswith("scope:")
    }
    assert decisions == {"approved", "scope-revised", "team-addition"}, (
        "the plant covers all three"
    )
    drawn = {n for n in map(note_of, entries(on)) if n.startswith("scope:")}
    assert len(drawn) == 9


def test_the_other_class_is_everything_else(plant):
    on = at_rate(plant, 1)
    assert doc_pop(on)[OTHER] == 11
    drawn = {n for n in map(note_of, entries(on)) if n.startswith("other:")}
    assert len(drawn) == 11
    assert {
        e["decision"] for e in plant.reg.entries if e["note"].startswith("other:")
    } == {
        "accepted",
        "returned",
        "dropped",
        "overturned",
        "call",
        "audit-exception",
    }


def doc_pop(d):
    return d["population"]


def test_a_merged_unit_is_a_done_line_with_a_unit_on_the_day(plant):
    on = at_rate(plant, 1)
    assert sorted(unit_of(i) for i in units(on)) == sorted(MERGED_UNITS)
    for decoy in (
        "S3/WP2-U1",
        "S3/WP2-U2",
        "S3/WP3-U1",
        "S3/WP3-U2",
        "S3/WP3-U3",
        "S3/WP3-U4",
        "",
    ):
        assert decoy not in {unit_of(i) for i in units(on)}, (
            f"{decoy!r} is not a merged unit of {DAY}"
        )


def test_a_unit_merged_the_day_before_is_that_days_not_this_days(plant):
    d = at_rate(plant, 1, day="2026-12-19")
    assert [unit_of(i) for i in units(d)] == ["S3/WP2-U1"]
    d = at_rate(plant, 1, day="2026-12-21")
    assert [unit_of(i) for i in units(d)] == ["S3/WP2-U2"]


@pytest.mark.parametrize("decision", sorted(DECISION_CLASS))
def test_each_decision_falls_in_exactly_one_class(tmp_path, decision):
    r = Reg()
    by = {"audit-exception": "office", "audit-held": "auditor"}.get(decision, "ACE")
    r.add(f"d:{decision}", DECISION_CLASS[decision], decision, by=by)
    p = make_plant(tmp_path / "p", reg=r, worklog=[])
    d = doc(
        sample(
            auditors_args(p, seed=1, limits=p.limits_file(register=1, unit=1)), p.root
        )
    )
    pop = d["population"]
    counts = {c: pop[c] for c in (CONTRACT, SCOPE, OTHER)}
    if (
        DECISION_CLASS[decision] == AUDITOR
    ):  # an auditor's own line is in no class and never drawn
        assert counts == {c: 0 for c in counts} and entries(d) == []
        return
    assert counts == {c: int(c == DECISION_CLASS[decision]) for c in counts}, (
        f"{decision}: {counts}"
    )
    assert [why(i) for i in entries(d)] == [{"sampled"}], (
        "and it is not an always-in entry"
    )


def test_a_pm_approval_is_a_self_approval_and_in_no_other_class(tmp_path):
    r = Reg()
    r.add("pm:approved", SELFAPP, "approved", by="PM")
    p = make_plant(tmp_path / "p", reg=r, worklog=[])
    d = doc(
        sample(
            auditors_args(p, seed=1, limits=p.limits_file(register=0, unit=0)), p.root
        )
    )
    assert [why(i) for i in entries(d)] == [{"always-self-approval"}]
    assert {c: d["population"][c] for c in (CONTRACT, SCOPE, OTHER)} == {
        CONTRACT: 0,
        SCOPE: 0,
        OTHER: 0,
    }


def test_the_always_entries_are_not_counted_in_the_populations(plant):
    pop = at_rate(plant, 0)["population"]
    assert (pop[CONTRACT], pop[SCOPE], pop[OTHER]) == (7, 9, 11)
