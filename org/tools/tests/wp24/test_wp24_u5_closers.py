"""S0/WP24-R6 (unit U5): the closers are shown where a writer looks.

What a pass means: a writer who reads only `append --help` or the refusal learns, for the alarm at hand, who may close
it and what to write (the `--as` and the `raised_by` of the closing record, which are spelled differently for S0's
gate PM). The help is read from the tree's org/signals.yaml when it is printed. Throwaway trees only.
"""

import io
import json
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[4]
APPEND_TESTS = ROOT / "org" / "tools" / "tests" / "append"
if str(APPEND_TESTS) not in sys.path:
    sys.path.insert(0, str(APPEND_TESTS))

from ahelpers import ALARMS, make_tree, put, run

RAISED_BY_OF = {"S0-gate": "S0", "ACE": "ACE"}


def help_text(tree):
    from recordslib.cli import main

    out = io.StringIO()
    with (
        redirect_stdout(out),
        redirect_stderr(io.StringIO()),
        pytest.raises(SystemExit) as e,
    ):
        main(["append", "--help", "--root", str(tree)])
    assert e.value.code == 0
    return " ".join(out.getvalue().split())


def signals(tree):
    return yaml.safe_load((tree / "org/signals.yaml").read_text())["alarms"]


@pytest.fixture
def tree(tmp_path):
    return make_tree(tmp_path)


def test_help_lists_every_trigger_of_the_real_file_with_its_closers_in_both_spellings(
    tree,
):
    text = help_text(tree)
    for a in signals(ROOT):
        assert a["id"] in text
        for closer in a["closers"]:
            assert f"--as {closer} (raised_by: {RAISED_BY_OF[closer]})" in text


def test_help_follows_a_changed_closer_in_the_tree_it_is_asked_about(tree):
    assert "--as S0-gate" not in help_text_for(tree, "spend")
    path = tree / "org/signals.yaml"
    doc = yaml.safe_load(path.read_text())
    for a in doc["alarms"]:
        if a["id"] == "spend":
            a["closers"] = ["S0-gate"]
    path.write_text(yaml.safe_dump(doc, sort_keys=False))
    assert "--as S0-gate" in help_text_for(tree, "spend")


def help_text_for(tree, trigger):
    """The part of the help that is about one trigger: from its name to the next trigger's."""
    text = help_text(tree)
    ids = [a["id"] for a in signals(tree)]
    start = text.index(trigger + ":")
    ends = [
        text.index(i + ":", start + 1) for i in ids if text.find(i + ":", start + 1) > 0
    ]
    return text[start : min(ends, default=len(text))]


def raised(**kw):
    base = {
        "ts": "2027-01-05T11:30:00Z",
        "id": "A-S0-1",
        "raised_by": "S0",
        "trigger": "dev-red",
        "scope": "S0",
        "text": "dev is red",
        "state": "open",
    }
    base.update(kw)
    return base


def close(**kw):
    base = {
        "id": "A-S0-2",
        "raised_by": "S0",
        "scope": "S0",
        "text": "fixed",
        "state": "closed",
        "closes": "A-S0-1",
    }
    base.update(kw)
    return base


def test_the_raiser_closing_its_own_alarm_is_told_who_may(tree):
    put(tree, ALARMS, json.dumps(raised()) + "\n")
    before = (tree / ALARMS).read_bytes()
    code, _, err = run(tree, ALARMS, close(), "S0")
    assert code == 3
    for needle in (
        "dev-red",
        "--as S0-gate (raised_by: S0)",
        "--as ACE (raised_by: ACE)",
        "raiser is not a closer unless listed",
    ):
        assert needle in err, (needle, err)
    assert (tree / ALARMS).read_bytes() == before


def test_a_mismatched_raised_by_is_told_the_right_pair(tree):
    put(tree, ALARMS, json.dumps(raised()) + "\n")
    code, _, err = run(tree, ALARMS, close(raised_by="ACE"), "S0-gate")
    assert code == 3
    # the pair: S0-gate is typed after --as and its close carries raised_by: S0 (not S0-gate)
    assert "--as S0-gate" in err and err.rstrip().endswith("carries raised_by: S0"), err
