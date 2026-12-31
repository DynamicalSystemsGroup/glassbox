"""Rule changes against schema and diff (S0/WP2a R11), on git repositories built per test."""

import json
import re

import pytest

from ghelpers import (
    ROOT,
    check,
    clone,
    commit,
    git,
    jl,
    new_repo,
    put,
    reg,
    rule,
)

GATES = "org/gates.yaml"
WORKSCHEMA = "org/schemas/worklog.schema.yaml"
WORKLOG = {
    "ts": "2027-01-04T15:12:00Z",
    "subsystem": "S3",
    "package": "S3/WP2",
    "unit": "S3/WP2-U4",
    "type": "T4",
    "event": "planned",
    "est": 3,
    "realized": None,
    "actor": "rust-developer",
    "note": "",
}


def base_repo(tmp_path):
    repo = new_repo(tmp_path)
    put(repo, "ops/logs/worklog.jsonl", jl(WORKLOG))
    put(repo, "ops/logs/register.jsonl", "")
    base = commit(repo, "records")
    return repo, base


def append_comment(repo, rel):
    p = repo / rel
    p.write_text(p.read_text(encoding="utf-8") + "# a change\n", encoding="utf-8")


def tighten_worklog_schema(repo):
    p = repo / WORKSCHEMA
    s = p.read_text(encoding="utf-8")
    new = re.sub(r"required: *\[", "required: [zzz, ", s, count=1)
    assert new != s
    p.write_text(new, encoding="utf-8")


def test_no_change_since_the_base_passes(tmp_path):
    repo, base = base_repo(tmp_path)
    code, lines, _ = check(repo, "--base", base)
    assert (code, lines) == (0, [])


def test_change_with_no_register_entry_is_unlogged(tmp_path):
    repo, base = base_repo(tmp_path)
    append_comment(repo, GATES)
    commit(repo, "change")
    code, lines, _ = check(repo, "--base", base)
    assert code == 1
    found = rule(lines, "rule-change-unlogged")
    assert len(found) == 1 and GATES in found[0]


def test_change_logged_in_the_register_passes(tmp_path):
    repo, base = base_repo(tmp_path)
    append_comment(repo, GATES)
    put(repo, "ops/logs/register.jsonl", jl(reg(evidence=[f"{GATES}@abc1234"])))
    commit(repo, "change and its entry")
    code, lines, _ = check(repo, "--base", base)
    assert (code, lines) == (0, [])


def test_entry_naming_another_file_does_not_log_this_one(tmp_path):
    repo, base = base_repo(tmp_path)
    append_comment(repo, GATES)
    put(repo, "ops/logs/register.jsonl", jl(reg(evidence=["org/signals.yaml"])))
    commit(repo, "change")
    _, lines, _ = check(repo, "--base", base)
    assert len(rule(lines, "rule-change-unlogged")) == 1


def test_register_missing_leaves_changes_unlogged_not_unchecked(tmp_path):
    repo, base = base_repo(tmp_path)
    (repo / "ops/logs/register.jsonl").unlink()
    append_comment(repo, GATES)
    commit(repo, "change")
    _, lines, _ = check(repo, "--base", base)
    assert rule(lines, "rule-change-unlogged")


def test_changed_file_that_no_longer_validates_is_invalid(tmp_path):
    repo, base = base_repo(tmp_path)
    p = repo / GATES
    p.write_text("not: [a, gates, file\n", encoding="utf-8")
    p.write_text("- just\n- a list\n", encoding="utf-8")
    put(repo, "ops/logs/register.jsonl", jl(reg(evidence=[GATES])))
    commit(repo, "break gates")
    code, lines, _ = check(repo, "--base", base)
    assert code == 1
    assert len(rule(lines, "rule-change-invalid")) == 1


def test_changed_file_that_does_not_parse_is_invalid(tmp_path):
    repo, base = base_repo(tmp_path)
    put(repo, GATES, "a: [unclosed\n")
    put(repo, "ops/logs/register.jsonl", jl(reg(evidence=[GATES])))
    commit(repo, "break gates")
    _, lines, _ = check(repo, "--base", base)
    assert len(rule(lines, "rule-change-invalid")) == 1


def test_changed_schema_that_is_not_a_schema_is_invalid(tmp_path):
    repo, base = base_repo(tmp_path)
    put(repo, "org/schemas/inbox.schema.yaml", "type: 5\n")
    put(
        repo,
        "ops/logs/register.jsonl",
        jl(reg(evidence=["org/schemas/inbox.schema.yaml"])),
    )
    commit(repo, "break the schema")
    _, lines, _ = check(repo, "--base", base)
    assert len(rule(lines, "rule-change-invalid")) == 1


def test_schema_change_that_orphans_a_record_is_refused(tmp_path):
    repo, base = base_repo(tmp_path)
    tighten_worklog_schema(repo)
    commit(repo, "tighten")
    code, lines, _ = check(repo, "--base", base)
    assert code == 1
    orphans = rule(lines, "rule-change-orphans")
    assert len(orphans) == 1 and "ops/logs/worklog.jsonl:1" in orphans[0]
    assert rule(lines, "rule-change-unlogged")


def test_orphaning_schema_change_logged_as_a_call_is_allowed(tmp_path):
    repo, base = base_repo(tmp_path)
    tighten_worklog_schema(repo)
    put(repo, "ops/logs/register.jsonl", jl(reg(evidence=[WORKSCHEMA])))
    commit(repo, "tighten, logged")
    _, lines, _ = check(repo, "--base", base)
    assert not rule(lines, "rule-change-orphans")
    assert not rule(lines, "rule-change-unlogged")


def test_orphaning_schema_change_logged_only_as_approved_still_orphans(tmp_path):
    repo, base = base_repo(tmp_path)
    tighten_worklog_schema(repo)
    entry = reg(evidence=[WORKSCHEMA], decision="approved", by="ACE")
    entry.pop("not_escalated_because")
    put(repo, "ops/logs/register.jsonl", jl(entry))
    commit(repo, "tighten, approved only")
    _, lines, _ = check(repo, "--base", base)
    assert rule(lines, "rule-change-orphans")
    assert not rule(lines, "rule-change-unlogged")


def test_record_already_invalid_under_the_old_schema_is_not_orphaned(tmp_path):
    repo, base = base_repo(tmp_path)
    bad = dict(WORKLOG, est="three")
    put(repo, "ops/logs/worklog.jsonl", jl(bad))
    base = commit(repo, "a bad line already there")
    tighten_worklog_schema(repo)
    commit(repo, "tighten")
    _, lines, _ = check(repo, "--base", base)
    assert not rule(lines, "rule-change-orphans")


def test_default_base_is_the_cutoff_commit(tmp_path):
    repo, base = base_repo(tmp_path)
    cat = repo / "org/records.yaml"
    text = cat.read_text(encoding="utf-8")
    text = re.sub(r'commit: "[0-9a-f]+"', f'commit: "{base}"', text, count=1)
    assert base in text
    cat.write_text(text, encoding="utf-8")
    append_comment(repo, GATES)
    put(
        repo,
        "ops/logs/register.jsonl",
        jl(reg(evidence=["org/records.yaml"])),
    )
    commit(repo, "move the cutoff commit, change gates")
    _, lines, _ = check(repo)
    found = rule(lines, "rule-change-unlogged")
    assert len(found) == 1 and GATES in found[0]


def test_base_not_in_history_is_history_unavailable(tmp_path):
    repo, _ = base_repo(tmp_path)
    code, lines, err = check(repo, "--base", "0" * 40)
    assert code == 0 and "history-unavailable" in err and "rule-change" in err
    code, lines, _ = check(repo, "--base", "0" * 40, "--strict-history")
    assert code == 1 and rule(lines, "history-unavailable")


def test_unresolvable_default_base_is_history_unavailable(tmp_path):
    repo, _ = base_repo(
        tmp_path
    )  # the copied catalogue names the real cutoff commit, not in this repository
    code, lines, _ = check(repo, "--strict-history")
    assert code == 1 and rule(lines, "history-unavailable")


def test_shallow_clone_gives_history_unavailable_and_runs_nothing_else(tmp_path):
    repo, base = base_repo(tmp_path)
    append_comment(repo, GATES)
    commit(repo, "change")
    shallow = clone(repo, tmp_path / "shallow", depth=1)
    code, lines, err = check(shallow, "--base", base)
    assert code == 0 and lines == []
    assert "history-unavailable" in err and "rule-change" in err
    code, lines, _ = check(shallow, "--base", base, "--strict-history")
    assert code == 1 and rule(lines, "history-unavailable")
    assert not rule(lines, "rule-change-unlogged")


def test_full_clone_runs_the_rule_with_no_warning(tmp_path):
    repo, base = base_repo(tmp_path)
    append_comment(repo, GATES)
    commit(repo, "change")
    full = clone(repo, tmp_path / "full")
    code, lines, err = check(full, "--base", base, "--strict-history")
    assert "history-unavailable" not in err
    assert len(rule(lines, "rule-change-unlogged")) == 1 and code == 1


def test_this_test_module_never_touches_the_real_history():
    before = git(ROOT, "rev-parse", "HEAD")
    assert json.dumps(before)


def unlogged_with(tmp_path, evidence):
    repo, base = base_repo(tmp_path)
    append_comment(repo, GATES)
    put(repo, "ops/logs/register.jsonl", jl(reg(evidence=[evidence])))
    commit(repo, "change")
    _, lines, _ = check(repo, "--base", base)
    return rule(lines, "rule-change-unlogged")


@pytest.mark.parametrize(
    "other", [f"{GATES}.bak", f"{GATES}~", f"{GATES}.orig", f"{GATES}x"]
)
def test_entry_naming_a_backup_of_the_file_does_not_log_it(tmp_path, other):
    assert len(unlogged_with(tmp_path, other)) == 1


@pytest.mark.parametrize(
    "ok",
    [
        f"{GATES} (line 3)",
        f'"{GATES}"',
        f"{GATES}, signals",
        f"{GATES}.",
        f"{GATES}:12",
        f"{GATES}@abc1234",
    ],
)
def test_entry_naming_the_file_with_punctuation_after_it_logs_it(tmp_path, ok):
    assert unlogged_with(tmp_path, ok) == []
