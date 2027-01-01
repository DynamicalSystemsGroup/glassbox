"""The prose-document file-name rule (S0/WP2a R13): names in the prose documents resolve or are allow-listed."""

import pytest
from dhelpers import ALLOW, ROOT, allow_text, check, make_tree, rule
from recordslib.check import all_rule_ids
from recordslib.yamlio import load_yaml

CASES = load_yaml((ROOT / "org/tools/tests/documents/cases.yaml").read_text("utf-8"))


def test_every_prose_rule_has_a_case():
    ours = {r for r in all_rule_ids() if r.startswith("prose-")}
    assert ours == {c["rule"] for c in CASES["cases"]}


def test_clean_tree_passes(tmp_path):
    assert check(make_tree(tmp_path, CASES["clean"]["tree"])) == (0, [])


@pytest.mark.parametrize("case", CASES["cases"], ids=lambda c: c["id"])
def test_planted_defect_is_refused(tmp_path, case):
    code, lines = check(make_tree(tmp_path, case["tree"]))
    assert code == case["exit"]
    assert case["message"] in lines


def tree(tmp_path, files, allow=()):
    files = dict(files)
    files.setdefault(ALLOW, allow_text(*allow))
    return make_tree(tmp_path, files)


def test_fenced_blocks_are_skipped_and_unfenced_are_not(tmp_path):
    t = tree(tmp_path, {"README.md": "~~~\n`docs/a.md`\n~~~\n`docs/b.md`\n"})
    _, lines = check(t)
    assert [ln.split(":")[0] for ln in rule(lines, "prose-missing-path")] == [
        "prose-missing-path README.md"
    ]
    assert "docs/b.md" in rule(lines, "prose-missing-path")[0]


def test_every_listed_document_is_read(tmp_path):
    docs = ["AGENTS.md", "CLAUDE.md", "org/X.md", "ops/README.md", "docs/y.md"]
    t = tree(tmp_path, {d: "`docs/zz.md`\n" for d in docs})
    _, lines = check(t)
    assert len(rule(lines, "prose-missing-path")) == len(docs)


def test_consultations_and_spikes_and_other_documents_are_skipped(tmp_path):
    t = tree(
        tmp_path,
        {
            "ops/consultations/c.md": "`docs/zz.md`\n",
            "spikes/s/NOTES.md": "`docs/zz.md`\n",
            "docs/design/d.md": "`docs/zz.md`\n",
        },
    )
    assert check(t) == (0, [])


def test_a_catalogue_md_record_is_read(tmp_path):
    t = tree(tmp_path, {"ops/state.md": "`docs/zz.md`\n"})
    _, lines = check(t)
    assert rule(lines, "prose-missing-path")


def test_placeholders_and_wildcards_and_other_prefixes_are_skipped(tmp_path):
    t = tree(
        tmp_path,
        {
            "README.md": "`docs/*.md` `docs/<x>.md` `docs/{a,b}.md` `src/lib.rs` `other/x.md` `docs`\n"
            "`docs/WPn.md`\n"
        },
    )
    _, lines = check(t)
    assert rule(lines, "prose-missing-path") == [
        "prose-missing-path README.md:1: `src/lib.rs` does not exist and is not planned or allow-listed"
    ]


def test_trailing_punctuation_line_and_anchor_are_stripped(tmp_path):
    t = tree(
        tmp_path,
        {
            "README.md": "`org/ORG.md`, `org/ORG.md:12`, `org/ORG.md#a`, (`org/`).\n",
            "org/ORG.md": "x",
        },
    )
    assert check(t) == (0, [])


def test_a_command_in_a_span_names_its_path(tmp_path):
    t = tree(tmp_path, {"README.md": "`uv run docs/gone.py check`\n"})
    _, lines = check(t)
    assert "docs/gone.py" in rule(lines, "prose-missing-path")[0]


def test_planned_by_catalogue_deliverable_and_shared_file(tmp_path):
    scope = (
        "---\nid: S9/WP1\ndeliverables:\n- {id: S9/WP1-D1, path: docs/planned.md, serves: [x]}\n"
        "- {id: S9/WP1-D2, path: docs/dir/, serves: [x]}\n---\nbody\n"
    )
    t = tree(
        tmp_path,
        {
            "ops/work-packages/S9/WP1-scope-of-work.md": scope,
            "README.md": "`docs/planned.md` `docs/dir/a.md` `docs/design/baseline.yaml` `org/schemas/new.yaml` `org/other.md`\n",
        },
    )
    _, lines = check(t)
    assert rule(lines, "prose-missing-path") == [
        "prose-missing-path README.md:1: `org/other.md` does not exist and is not planned or allow-listed"
    ]


def test_plan_yaml_deliverables_are_planned(tmp_path):
    plan = "subsystem: S9\nwork_packages:\n- {id: S9/WP1, deliverables: [{id: d, path: docs/p.md, serves: [x]}]}\n"
    t = tree(
        tmp_path, {"ops/work-packages/S9/plan.yaml": plan, "README.md": "`docs/p.md`\n"}
    )
    _, lines = check(t)
    assert not rule(lines, "prose-missing-path")


def test_allow_listed_path_passes_and_covers_files_under_a_directory(tmp_path):
    t = tree(
        tmp_path,
        {"README.md": "`docs/a.md` `docs/d/b.md`\n"},
        allow=[("docs/a.md", "later", "S1"), ("docs/d/", "later", "S2")],
    )
    assert check(t) == (0, [])


def test_unreadable_allow_list_is_a_finding_not_a_skip(tmp_path):
    t = make_tree(
        tmp_path, {"README.md": "`docs/zz.md`\n", ALLOW: "allow: [unclosed\n"}
    )
    code, lines = check(t)
    assert code == 1
    assert rule(lines, "prose-allow-invalid")


def test_no_documents_runs_nothing(tmp_path):
    assert check(make_tree(tmp_path)) == (0, [])


def test_a_document_naming_no_path_needs_no_allow_list(tmp_path):
    assert check(make_tree(tmp_path, {"README.md": "no paths here\n"})) == (0, [])
