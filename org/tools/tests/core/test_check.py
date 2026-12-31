"""`check`: exit codes, findings, the loader and per-record validation (S0/WP2a R1, R17)."""

import subprocess
import sys

import pytest
import yaml
from conftest import (
    KNOWN_DEFECT,
    ROOT,
    WORKLOG_LINE,
    jl,
    put,
    real_tree_findings,
    run_check,
)

PLAN_OK = "{}\n"


def test_merged_tree_has_no_finding_but_the_flagged_one():
    assert real_tree_findings()[1] == []


@pytest.mark.xfail(
    strict=True,
    reason="flagged: ops/logs/worklog.jsonl:56 planned est 4; see conftest.KNOWN_DEFECT",
)
def test_real_tree_exits_zero():
    assert run_check(ROOT) == (0, [])


def test_script_runs_as_a_command():
    r = subprocess.run(
        [
            sys.executable,
            str(ROOT / "org/tools/records.py"),
            "check",
            "--root",
            str(ROOT),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert [l for l in r.stdout.splitlines() if l != KNOWN_DEFECT] == [], r.stderr
    assert r.returncode in (0, 1)


def test_empty_tree_is_clean(tree):
    assert run_check(tree) == (0, [])


def test_schema_violation_names_file_and_path(tree):
    put(tree, "ops/work-packages/S1/plan.yaml", "nonsense: 1\n")
    code, lines = run_check(tree)
    assert code == 1
    assert lines and all(
        l.startswith("schema ops/work-packages/S1/plan.yaml") for l in lines
    )


def test_schema_violation_in_jsonl_names_line(tree):
    good = dict(WORKLOG_LINE)
    bad = dict(WORKLOG_LINE, subsystem="S11")
    put(tree, "ops/logs/worklog.jsonl", jl(good, bad))
    code, lines = run_check(tree)
    assert code == 1
    assert len(lines) == 1
    assert lines[0].startswith("schema ops/logs/worklog.jsonl:2: ")
    assert "subsystem" in lines[0]


def test_valid_jsonl_line_passes(tree):
    put(tree, "ops/logs/worklog.jsonl", jl(WORKLOG_LINE))
    assert run_check(tree) == (0, [])


def test_unknown_record_path(tree):
    put(tree, "ops/stray/notes.txt", "x")
    code, lines = run_check(tree)
    assert code == 1
    assert lines == [
        "record-unknown ops/stray/notes.txt: no record in org/records.yaml has this path"
    ]


def test_readme_is_not_a_record(tree):
    put(tree, "ops/README.md", "# x\n")
    assert run_check(tree) == (0, [])


def test_missing_schema_file(tree):
    cat = yaml.safe_load((tree / "org/records.yaml").read_text())
    for rec in cat["records"]:
        if rec["path"] == "ops/limits.yaml":
            rec["schema"] = "nope.schema.yaml"
    put(tree, "org/records.yaml", yaml.safe_dump(cat))
    put(tree, "ops/limits.yaml", "a: 1\n")
    code, lines = run_check(tree)
    assert code == 1
    assert lines == [
        "schema-missing ops/limits.yaml: org/schemas/nope.schema.yaml does not exist"
    ]


def test_malformed_jsonl_line(tree):
    text = jl(WORKLOG_LINE) + "{not json\n" + jl(WORKLOG_LINE)
    put(tree, "ops/logs/worklog.jsonl", text)
    code, lines = run_check(tree)
    assert code == 1
    assert len(lines) == 1
    assert lines[0].startswith("jsonl-malformed ops/logs/worklog.jsonl:2: ")


def test_blank_jsonl_line_is_malformed_but_trailing_newline_is_not(tree):
    put(tree, "ops/logs/worklog.jsonl", jl(WORKLOG_LINE) + "\n")
    code, lines = run_check(tree)
    assert code == 1
    assert lines[0].startswith("jsonl-malformed ops/logs/worklog.jsonl:2")


def test_unreadable_yaml(tree):
    put(tree, "ops/limits.yaml", "a: [unclosed\n")
    code, lines = run_check(tree)
    assert code == 1
    assert lines[0].startswith("yaml-unreadable ops/limits.yaml")


def test_frontmatter_missing_and_validated(tree):
    put(tree, "ops/work-packages/S0/WP1a-scope-of-work.md", "no front matter\n")
    code, lines = run_check(tree)
    assert code == 1
    assert lines[0].startswith(
        "frontmatter-missing ops/work-packages/S0/WP1a-scope-of-work.md"
    )
    put(tree, "ops/work-packages/S0/WP1a-scope-of-work.md", "---\nid: 5\n---\nbody\n")
    code, lines = run_check(tree)
    assert code == 1
    assert lines[0].startswith("schema ops/work-packages/S0/WP1a-scope-of-work.md")


def test_findings_in_order_of_files(tree):
    put(tree, "ops/work-packages/S2/plan.yaml", "x: 1\n")
    put(tree, "ops/work-packages/S1/plan.yaml", "x: 1\n")
    put(tree, "ops/aaa.txt", "x")
    _, lines = run_check(tree)
    paths = [l.split()[1].split(":")[0] for l in lines]
    assert paths == sorted(paths)


def test_every_finding_has_the_stated_form(tree):
    import re

    put(tree, "ops/work-packages/S1/plan.yaml", "x: 1\n")
    put(tree, "ops/logs/worklog.jsonl", "{bad\n")
    put(tree, "ops/stray.txt", "x")
    _, lines = run_check(tree)
    assert lines
    for l in lines:
        assert re.match(r"^[a-z][a-z0-9-]* [^ :]+(:[0-9]+)?: .+", l), l


def test_unreadable_catalogue_exits_two(tree):
    (tree / "org/records.yaml").unlink()
    code, _lines = run_check(tree)
    assert code == 2


def test_broken_catalogue_yaml_exits_two(tree):
    put(tree, "org/records.yaml", "records: [unclosed\n")
    assert run_check(tree)[0] == 2


def test_missing_schemas_dir_exits_two(tree):
    import shutil

    shutil.rmtree(tree / "org/schemas")
    assert run_check(tree)[0] == 2


def test_bad_root_exits_two(tmp_path):
    assert run_check(tmp_path / "nowhere")[0] == 2


def test_catalogue_is_validated_against_its_schema(tree):
    cat = yaml.safe_load((tree / "org/records.yaml").read_text())
    cat["records"][0]["kind"] = "bogus"
    put(tree, "org/records.yaml", yaml.safe_dump(cat))
    code, lines = run_check(tree)
    assert code == 1
    assert lines[0].startswith("schema org/records.yaml")
