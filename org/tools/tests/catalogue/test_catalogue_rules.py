"""Catalogue coherence: union marks, schemas that exist, enums that match, thresholds that name a limit (S0/WP2a R4)."""

from chelpers import check, edit, jl, make_tree, put, rule, run_cli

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


def test_clean_tree_passes(tmp_path):
    assert check(make_tree(tmp_path)) == (0, [])


def test_unmarked_union_path_is_refused(tmp_path):
    t = make_tree(tmp_path)
    edit(t, ".gitattributes", "ops/logs/channel.jsonl merge=union\n", "")
    code, lines = check(t)
    assert code == 1
    (ln,) = rule(lines, "catalogue-union-unmarked")
    assert (
        "ops/logs/channel.jsonl" in ln
        and ln.split()[1].rstrip(":") == "org/records.yaml"
    )


def test_stray_mark_is_refused(tmp_path):
    t = make_tree(tmp_path)
    edit(
        t,
        ".gitattributes",
        "ops/logs/worklog.jsonl",
        "ops/state.md merge=union\nops/logs/worklog.jsonl",
    )
    _, lines = check(t)
    (ln,) = rule(lines, "catalogue-union-stray")
    assert "ops/state.md" in ln and ln.split()[1].rstrip(":") == ".gitattributes"


def test_a_mark_that_covers_a_union_path_by_pattern_is_not_stray(tmp_path):
    t = make_tree(tmp_path)
    put(
        t,
        ".gitattributes",
        "ops/logs/*.jsonl merge=union\nops/postboard/answers.jsonl merge=union\n",
    )
    assert check(t) == (0, [])


def test_other_attributes_are_not_union_marks(tmp_path):
    t = make_tree(tmp_path)
    edit(
        t,
        ".gitattributes",
        "ops/logs/channel.jsonl merge=union",
        "ops/logs/channel.jsonl text eol=lf",
    )
    _, lines = check(t)
    assert rule(lines, "catalogue-union-unmarked")


def test_missing_gitattributes_is_silent_with_no_union_record_but_not_with_one(
    tmp_path,
):
    t = make_tree(tmp_path)
    (t / ".gitattributes").unlink()
    assert check(t) == (0, [])
    put(t, "ops/logs/channel.jsonl", jl())
    assert check(t) == (0, [])  # a bare tree of records, no .git: a note only
    (t / ".git").mkdir()
    code, lines = check(t)
    assert code == 1 and rule(lines, "catalogue-data-unreadable")


def test_a_catalogue_schema_that_does_not_exist_is_refused_with_no_record_present(
    tmp_path,
):
    t = make_tree(tmp_path)
    (t / "org/schemas/human-task.schema.yaml").unlink()
    _, lines = check(t)
    (ln,) = rule(lines, "catalogue-schema-missing")
    assert "human-task.schema.yaml" in ln


def test_a_missing_schema_of_a_present_record_is_the_cores_finding_only(tmp_path):
    t = make_tree(tmp_path)
    put(t, "ops/logs/human-tasks.jsonl", jl())
    (t / "org/schemas/human-task.schema.yaml").unlink()
    _, lines = check(t)
    assert rule(lines, "schema-missing") and not rule(lines, "catalogue-schema-missing")


def test_a_schema_named_by_a_data_file_must_exist(tmp_path):
    t = make_tree(tmp_path)
    (t / "org/schemas/lifecycle.schema.yaml").unlink()
    _, lines = check(t)
    (ln,) = rule(lines, "catalogue-schema-missing")
    assert ln.split()[1].rstrip(":") == "org/lifecycle.yaml"


def test_a_state_missing_from_the_enum_is_refused(tmp_path):
    t = make_tree(tmp_path)
    edit(t, "org/schemas/_defs.schema.yaml", "proposed, scoped,", "scoped,")
    code, lines = check(t)
    assert code == 1
    (ln,) = rule(lines, "catalogue-enum-state")
    assert "proposed" in ln


def test_a_state_in_the_enum_and_not_in_the_lifecycle_is_refused(tmp_path):
    t = make_tree(tmp_path)
    edit(
        t,
        "org/schemas/_defs.schema.yaml",
        "unit_state: {enum: [planned,",
        "unit_state: {enum: [paused, planned,",
    )
    _, lines = check(t)
    (ln,) = rule(lines, "catalogue-enum-state")
    assert "paused" in ln


def test_an_event_missing_from_the_worklog_enum_is_refused(tmp_path):
    t = make_tree(tmp_path)
    edit(t, "org/schemas/worklog.schema.yaml", ", watercooler]", "]")
    _, lines = check(t)
    (ln,) = rule(lines, "catalogue-enum-event")
    assert "watercooler" in ln


def test_a_new_lifecycle_state_without_its_enum_entries_is_refused(tmp_path):
    t = make_tree(tmp_path)
    edit(
        t,
        "org/lifecycle.yaml",
        "other_events:",
        "  paused: {event: paused, by: x, next: []}\nother_events:",
    )
    _, lines = check(t)
    assert rule(lines, "catalogue-enum-state") or rule(lines, "catalogue-enum-event")


def test_a_trigger_missing_from_the_enum_is_refused(tmp_path):
    t = make_tree(tmp_path)
    edit(t, "org/schemas/alarm.schema.yaml", ", restarts]", "]")
    _, lines = check(t)
    (ln,) = rule(lines, "catalogue-enum-trigger")
    assert "restarts" in ln and ln.split()[1].rstrip(":") == "org/signals.yaml"


def test_a_trigger_in_the_enum_and_not_in_signals_is_refused(tmp_path):
    t = make_tree(tmp_path)
    edit(t, "org/schemas/alarm.schema.yaml", ", restarts]", ", restarts, noise]")
    _, lines = check(t)
    (ln,) = rule(lines, "catalogue-enum-trigger")
    assert "noise" in ln


def test_a_threshold_naming_no_limit_is_refused(tmp_path):
    t = make_tree(tmp_path)
    edit(t, "org/signals.yaml", "alarms.dev_red_hours", "alarms.dev_red_minutes")
    code, lines = check(t)
    assert code == 1
    (ln,) = rule(lines, "catalogue-threshold-unresolved")
    assert "alarms.dev_red_minutes" in ln


def test_a_threshold_naming_a_limit_whose_value_is_null_passes(tmp_path):
    t = make_tree(tmp_path)
    edit(t, "org/signals.yaml", "alarms.dev_red_hours", "spend.tokens_per_window_guide")
    assert check(t) == (0, [])


def test_limits_missing_while_signals_names_thresholds_is_a_finding(tmp_path):
    t = make_tree(tmp_path)
    (t / ".git").mkdir()
    (t / "ops/limits.yaml").unlink()
    _, lines = check(t)
    assert rule(lines, "catalogue-data-unreadable")


def test_lifecycle_unreadable_with_a_worklog_present_is_a_finding(tmp_path):
    t = make_tree(tmp_path)
    put(t, "ops/logs/worklog.jsonl", jl(WORKLOG))
    put(t, "org/lifecycle.yaml", "work_package: [unclosed\n")
    _, lines = check(t)
    assert rule(lines, "catalogue-data-unreadable")


def test_lifecycle_missing_with_a_worklog_present_is_a_finding(tmp_path):
    t = make_tree(tmp_path)
    (t / ".git").mkdir()
    put(t, "ops/logs/worklog.jsonl", jl(WORKLOG))
    (t / "org/lifecycle.yaml").unlink()
    code, lines = check(t)
    assert code == 1 and rule(lines, "catalogue-data-unreadable")


def test_lifecycle_missing_with_nothing_that_needs_it_says_so_in_verbose(tmp_path):
    t = make_tree(tmp_path)
    (t / "org/lifecycle.yaml").unlink()
    assert check(t) == (0, [])
    # notes go to standard error under -v; the run itself stays clean
    assert run_cli(t, "-v")[0] == 0


def test_signals_missing_with_an_alarm_log_present_is_a_finding(tmp_path):
    t = make_tree(tmp_path)
    (t / ".git").mkdir()
    put(t, "ops/logs/alarms.jsonl", jl())
    (t / "org/signals.yaml").unlink()
    _, lines = check(t)
    assert rule(lines, "catalogue-data-unreadable")
