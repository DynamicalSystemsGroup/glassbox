"""History availability (S0/WP2a R18): a shallow clone is detected, not guessed."""

import ghelpers  # noqa: F401  (puts org/tools on sys.path before the rules are imported)
from ghelpers import check, clone, commit, new_repo, put, rule


def load():
    from recordslib.rules import history

    return history


def test_history_module_names_its_rule():
    assert "history-unavailable" in load().RULES


def test_full_repository_has_history(tmp_path):
    repo = new_repo(tmp_path)
    assert load().unavailable_reason(repo, None) is None


def test_shallow_clone_is_detected(tmp_path):
    repo = new_repo(tmp_path)
    put(repo, "a.txt", "1")
    commit(repo, "second")
    shallow = clone(repo, tmp_path / "s", depth=1)
    reason = load().unavailable_reason(shallow, None)
    assert reason and "shallow" in reason


def test_clone_depth_deeper_than_history_is_still_shallow_flagged_by_git(tmp_path):
    repo = new_repo(tmp_path)
    shallow = clone(
        repo, tmp_path / "s", depth=1
    )  # one commit only: git calls it shallow
    assert load().unavailable_reason(shallow, None) is not None


def test_directory_that_is_not_a_repository(tmp_path):
    (tmp_path / "plain").mkdir()
    reason = load().unavailable_reason(tmp_path / "plain", None)
    assert reason and "git repository" in reason


def test_directory_inside_another_repository_is_not_its_own_repository(tmp_path):
    repo = new_repo(tmp_path)
    inner = repo / "sub"
    inner.mkdir()
    reason = load().unavailable_reason(inner, None)
    assert reason and "git repository" in reason


def test_missing_base_is_unavailable(tmp_path):
    repo = new_repo(tmp_path)
    reason = load().unavailable_reason(repo, "feedface")
    assert reason and "feedface" in reason


def test_known_base_is_available(tmp_path):
    repo = new_repo(tmp_path)
    assert load().unavailable_reason(repo, "HEAD") is None


def test_check_on_a_clean_full_repository_has_no_history_message(tmp_path):
    repo = new_repo(tmp_path)
    code, lines, err = check(repo, "--strict-history", "--base", "HEAD")
    assert (code, lines) == (0, []) and "history-unavailable" not in err
    assert not rule(lines, "history-unavailable")
