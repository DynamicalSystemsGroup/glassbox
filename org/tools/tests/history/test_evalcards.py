"""Runs before cards (S0/WP2a R10) and shallow-clone detection for it (R18), on git repositories built per test."""

import shutil

from ghelpers import (
    CARD,
    ROOT,
    TRIGGERS,
    check,
    clone,
    commit,
    new_repo,
    put,
    rule,
)

RUN = "evaluation/runs/2027-01-04-TC-1/report.md"


def card_then_run(tmp_path, triggers=TRIGGERS):
    repo = new_repo(tmp_path)
    put(repo, "evaluation/cards/TC-1.md", CARD)
    put(repo, "evaluation/triggers.yaml", triggers)
    commit(repo, "card")
    put(repo, RUN, "data\n")
    commit(repo, "run")
    return repo


def test_card_first_run_second_passes(tmp_path):
    repo = card_then_run(tmp_path)
    code, lines, _ = check(repo)
    assert (code, lines) == (0, [])


def test_run_committed_before_its_card_is_refused(tmp_path):
    repo = new_repo(tmp_path)
    put(repo, RUN, "data\n")
    commit(repo, "run first")
    put(repo, "evaluation/cards/TC-1.md", CARD)
    put(repo, "evaluation/triggers.yaml", TRIGGERS)
    commit(repo, "card second")
    code, lines, _ = check(repo)
    assert code == 1
    assert len(rule(lines, "run-before-card")) == 1
    assert "evaluation/runs/2027-01-04-TC-1" in lines[0]


def test_run_and_card_in_one_commit_is_not_earlier(tmp_path):
    repo = new_repo(tmp_path)
    put(repo, RUN, "data\n")
    put(repo, "evaluation/cards/TC-1.md", CARD)
    put(repo, "evaluation/triggers.yaml", TRIGGERS)
    commit(repo, "both")
    code, lines, _ = check(repo)
    assert code == 1 and rule(lines, "run-before-card")


def test_card_never_committed_does_not_precede_a_run(tmp_path):
    repo = new_repo(tmp_path)
    put(repo, RUN, "data\n")
    commit(repo, "run")
    put(repo, "evaluation/cards/TC-1.md", CARD)
    put(repo, "evaluation/triggers.yaml", TRIGGERS)
    code, lines, _ = check(repo)
    assert code == 1 and rule(lines, "run-before-card")


def test_run_with_no_card_file_is_refused(tmp_path):
    repo = new_repo(tmp_path)
    put(repo, "evaluation/triggers.yaml", TRIGGERS)
    put(repo, RUN, "data\n")
    commit(repo, "run")
    code, lines, _ = check(repo)
    assert code == 1 and rule(lines, "run-no-card")


def test_card_without_a_triggers_row_is_refused(tmp_path):
    repo = card_then_run(tmp_path, triggers="- card: TC-2\n  fail_line: f\n")
    code, lines, _ = check(repo)
    assert code == 1
    assert len(rule(lines, "card-no-trigger")) == 1
    assert "evaluation/cards/TC-1.md" in lines[0]


def test_card_with_triggers_file_missing_is_a_finding_not_silence(tmp_path):
    repo = new_repo(tmp_path)
    put(repo, "evaluation/cards/TC-1.md", CARD)
    commit(repo, "card")
    code, lines, _ = check(repo)
    assert code == 1 and rule(lines, "card-no-trigger")


def test_card_with_triggers_file_unreadable_is_a_finding(tmp_path):
    repo = new_repo(tmp_path)
    put(repo, "evaluation/cards/TC-1.md", CARD)
    put(repo, "evaluation/triggers.yaml", "- card: [unclosed\n")
    commit(repo, "card")
    code, lines, _ = check(repo)
    assert code == 1 and rule(lines, "card-no-trigger")


def test_card_one_is_not_card_ten(tmp_path):
    repo = new_repo(tmp_path)
    put(repo, "evaluation/cards/TC-1.md", CARD)
    put(repo, "evaluation/triggers.yaml", "- card: TC-10\n  fail_line: f\n")
    commit(repo, "card")
    code, lines, _ = check(repo)
    assert code == 1 and rule(lines, "card-no-trigger")


def test_no_cards_and_no_runs_needs_nothing(tmp_path):
    repo = new_repo(tmp_path)
    code, lines, err = check(repo, "--base", "HEAD")
    assert (code, lines) == (0, []) and "history-unavailable" not in err


def test_shallow_clone_warns_and_exits_zero(tmp_path):
    src = card_then_run(tmp_path)
    shallow = clone(src, tmp_path / "shallow", depth=1)
    code, lines, err = check(shallow)
    assert code == 0 and lines == []
    assert "history-unavailable" in err and "run-before-card" in err


def test_shallow_clone_under_strict_history_is_a_finding(tmp_path):
    src = card_then_run(tmp_path)
    shallow = clone(src, tmp_path / "shallow", depth=1)
    code, lines, _ = check(shallow, "--strict-history")
    assert code == 1
    assert rule(lines, "history-unavailable")


def test_full_clone_runs_the_rule_with_no_warning(tmp_path):
    src = card_then_run(tmp_path)
    full = clone(src, tmp_path / "full")
    code, lines, err = check(full, "--strict-history", "--base", "HEAD")
    assert (code, lines) == (0, []) and "history-unavailable" not in err


def test_full_clone_still_catches_a_run_before_its_card(tmp_path):
    repo = new_repo(tmp_path)
    put(repo, RUN, "data\n")
    commit(repo, "run first")
    put(repo, "evaluation/cards/TC-1.md", CARD)
    put(repo, "evaluation/triggers.yaml", TRIGGERS)
    commit(repo, "card second")
    full = clone(repo, tmp_path / "full")
    code, lines, _ = check(full)
    assert code == 1 and rule(lines, "run-before-card")


def test_tree_with_runs_and_no_git_at_all_is_history_unavailable(tmp_path):
    tree = tmp_path / "plain"
    (tree / "org").mkdir(parents=True)
    shutil.copy(ROOT / "org/records.yaml", tree / "org/records.yaml")
    shutil.copytree(ROOT / "org/schemas", tree / "org/schemas")
    for rel, text in (
        ("evaluation/cards/TC-1.md", CARD),
        ("evaluation/triggers.yaml", TRIGGERS),
        (RUN, "data\n"),
    ):
        put(tree, rel, text)
    code, lines, _ = check(tree, "--strict-history")
    assert code == 1 and rule(lines, "history-unavailable")
