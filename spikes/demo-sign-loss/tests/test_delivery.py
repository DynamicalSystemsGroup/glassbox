"""THROWAWAY SPIKE (S0/WP23-U8): tests over DELIVERY.md, the package-level note (R4, R20, R21). Written before the note.

Run: UV_PYTHON_PREFERENCE=only-managed uv run --offline --project spikes/demo-sign-loss pytest spikes/demo-sign-loss/tests/test_delivery.py

The note is checked against the records it describes, not against itself: every hash in it is recomputed, every status and label
is compared with `intent/labels.py` and `intent/out/status.json`, every failure-test row with `failures/out/results.json`.
"""

import hashlib
import json
import pathlib
import re
import sys

import pytest

SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (SPIKE, SPIKE / "reflect"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from failures import hygiene  # noqa: E402
from intent import labels  # noqa: E402

DELIVERY = SPIKE / "DELIVERY.md"
LABEL = "desk and builder evidence, never counted toward R-30 or the user tests"
U3_LIMIT = "generated instance only"


@pytest.fixture(scope="module")
def text():
    assert DELIVERY.is_file(), "spikes/demo-sign-loss/DELIVERY.md does not exist"
    return DELIVERY.read_text(encoding="utf-8")


def sections(text):
    parts = re.split(r"(?m)^## ", text)
    return [("(top)", parts[0])] + [(p.split("\n", 1)[0], p) for p in parts[1:]]


def test_the_label_is_on_the_first_lines_and_repeated_on_the_evidence_sections(text):
    assert LABEL in "\n".join(text.splitlines()[:12])
    for title, body in sections(text):
        if re.search(r"(?i)failure|status|observation|check", title):
            assert LABEL in body, f"section {title!r} does not carry the label"


def test_every_deliverable_of_the_scope_is_listed(text):
    front = (SPIKE / "SCOPE.md").read_text().split("---")[1]
    paths = re.findall(r"path: (spikes/demo-sign-loss/[^,}]+)", front)
    assert len(paths) == 13
    for p in paths:
        assert p.removeprefix("spikes/demo-sign-loss/") in text or p in text, f"deliverable {p} is not listed"


def test_the_exact_observations_are_stated(text):
    for needle in (
        "33 exact points",
        "k/2",
        "k = -16..16",
        "16 negative",
        "17 nonnegative",
        "-3",
        "both sides",
        "gap 6",
        "square 9",
        "nonnegative square root 3",
        "expected by cancellation -3",
        "∀ x : ℝ, Real.sqrt (x ^ 2) = |x|",
        "Real.sqrt_sq_eq_abs",
    ):
        assert needle in text, f"the note does not state {needle!r}"
    rows = json.loads((SPIKE / "explore/out/rows.json").read_text())
    counts = rows["counts"]
    assert counts["rows"] == 33 and counts["negative_inputs_failing_cancellation"] == 16 and counts["nonnegative_inputs_satisfying_cancellation"] == 17


def test_the_counterexample_is_stated_with_its_lean_statement_and_its_refutation(text):
    assert "negative_counterexample" in text and "(-3 : ℝ)" in text
    assert "unrestricted_false" in text and labels.REFUTED in text


def test_every_hash_in_the_note_is_the_hash_of_the_file_beside_it(text):
    rows = re.findall(r"\|\s*`([^`|]+)`\s*\|\s*`([0-9a-f]{64})`", text)
    assert len(rows) >= 6, rows
    seen = set()
    for rel, digest in rows:
        path = SPIKE / rel
        assert path.is_file(), f"{rel} is listed with a hash but is not a file"
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, f"{rel}: the hash in the note is not the file's"
        seen.add(rel)
    for must in (
        "reconstruct/out/Roundtrip.lean",
        "reconstruct/out/Axioms.lean",
        "lean/SignLoss/Claims.lean",
        "lean/SignLoss/Refutation.lean",
        "failures/out/row1-injected-Roundtrip.lean",
    ):
        assert must in seen, f"the generated or checked Lean {must} is not listed with its hash"


def test_the_five_statuses_are_listed_exactly_as_the_records_give_them(text):
    doc = json.loads((SPIKE / "intent/out/status.json").read_text())
    for s in doc["statuses"]:
        assert labels.STATUS_TITLES[s["key"]] in text
        assert re.search(re.escape(s["title"]) + r"\s*\|\s*" + re.escape(s["state"]) + r"\s*\|", text), f"{s['title']}: {s['state']} is not in the note"
    for key in labels.STATUS_KEYS:
        assert labels.STATUS_TITLES[key] in text
    assert "pending" in text and "user intent confirmed" in text
    assert labels.INTENT_PENDING in text


def test_the_refutation_label_is_never_shortened_and_the_claim_is_never_called_proved(text):
    assert labels.REFUTED in text
    assert not re.search(r"(?i)refuted(?! \(negation checked\))", text), "a bare 'refuted' appears"
    for line in text.splitlines():
        if re.search(r"(?i)\bproved\b", line):
            assert re.search(r"(?i)\b(never|not|no)\b", line), f"'proved' without a negation: {line}"


def test_route_c_reads_exactly_as_the_labels_module_gives_it(text):
    assert labels.ROUTE_C in text
    assert "evidence only (`formal_checked: false`)" in text.lower().replace("Evidence only", "evidence only")


def test_every_lean_check_statement_names_its_route_and_the_p2_holes_are_stated(text):
    for n, line in enumerate(text.splitlines(), 1):
        if re.search(r"(?i)(checked by lean|lean checked|lean accepted|lean rejected|lean rejects)", line):
            assert re.search(r"route[s]? \([abc]\)|route [abc]\b", line), f"line {n} says Lean checked something without a route: {line}"
    assert "a claim file is code" in text
    assert "route (a)" in text and "route (b)" in text and "route (c)" in text


def test_the_u3_limit_is_shown_wherever_the_round_trip_appears(text):
    hits = [(t, b) for t, b in sections(text) if re.search(r"(?i)round ?trip", b)]
    assert hits
    for title, body in hits:
        assert U3_LIMIT in body, f"section {title!r} shows the round trip without the U3 limit"
    assert labels.U3_THEOREMS in text


def test_the_failure_results_are_the_runners_and_the_ten_cases_are_listed(text):
    doc = json.loads((SPIKE / "failures/out/results.json").read_text())
    for r in doc["rows"]:
        assert re.search(rf"\|\s*{r['n']}\s*\|", text), f"row {r['n']} is not in the note's failure table"
        assert r["result"] in text
    assert "not triggered" in text and doc["rows"][9]["result"] == "not triggered"
    assert text.count("caught") >= 9


def test_row_1_of_the_failure_table_shows_the_u3_limit(text):
    (line,) = [ln for ln in text.splitlines() if re.match(r"\|\s*1\s*\|", ln)]
    assert U3_LIMIT in line, line


def test_row_2_of_the_failure_table_says_it_injects_the_literal_defect_and_checks_the_hypothesis_form_too(text):
    (line,) = [ln for ln in text.splitlines() if re.match(r"\|\s*2\s*\|", ln)]
    assert "literal" in line and "hypothesis form" in line, line
    assert "F1" in text and "U11" in text
    f1 = text.split("**F1", 1)[1].split("**F2", 1)[0]
    assert "xfail" not in f1 and "expected failure" not in f1, "F1 is fixed: its test is a plain passing test, not an expected failure"


def test_the_failure_section_states_the_caveats_the_results_file_states(text):
    doc = json.loads((SPIKE / "failures/out/results.json").read_text())
    assert doc["caveats"] and doc["all_nine_caught_means"]
    section = text.split("## Failure tests", 1)[1].split("\n## ", 1)[0]
    assert "P2" in section and "route (a)" in section
    assert "F2" in section and "U10" in section
    assert doc["all_nine_caught_means"] in text or "only the nine rows as worded" in section


def test_no_phrase_is_repeated_in_parentheses_right_after_itself(text):
    for m in re.finditer(r"\(([^()`]{4,80})\)", text):
        before = text[max(0, m.start() - len(m.group(1)) - 2): m.start()].rstrip()
        assert not before.endswith(m.group(1)), f"duplicated parenthetical: {m.group(1)!r}"


def test_the_checks_and_the_targets_are_named(text):
    for target in ("env", "lean", "lean-negative", "reflect", "roundtrip", "audit", "explore", "intent", "views", "failures", "hygiene", "all"):
        assert f"run.sh {target}" in text, f"run.sh {target} is not named"


def test_the_overrun_section_is_filled_by_the_pm_with_points_and_causes(text):
    section = text.split("## Points overran", 1)[1]
    assert "PLACEHOLDER" not in section
    assert "| Unit | Estimate | Realized | Cause of the difference |" in section
    for unit in ("U0", "U5", "U8", "U10 (new)", "U11 (new)", "U12 (new)"):
        assert f"| {unit} |" in section, unit
    assert "| **Total** | **29** |" in section


def test_the_note_carries_f12_and_the_forgery_limit(text):
    assert "**F12: fixed by U12.**" in text
    assert "integrity, not authenticity" in text


def test_the_note_names_no_model_vendor_and_holds_no_forbidden_text(text):
    assert not re.search(r"(?i)\b(anthropic|openai|claude|gpt|gemini)\b", text)
    assert hygiene.scan_text("DELIVERY.md", text) == []
