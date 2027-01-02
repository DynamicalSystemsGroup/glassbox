"""THROWAWAY SPIKE (S0/WP23-U10): the corrected claim's formal status is bound to the statement its record states (finding F2).

`intent/status.corrected_formal` reads `reconstruct/out/corrected.json` (the binding record `run.sh corrected` writes after Lean checked
the record's compiled statement against `cancellation`). These are the plants on the records: each plant changes one thing in a copy of the
delivered evidence and the corrected claim must stop reading "established". No Lean or docker runs here (the Lean-backed plants are in
`reconstruct/test_corrected.sh`); the delivered binding is the product of a real run of `run.sh corrected`.

Run: UV_PYTHON_PREFERENCE=only-managed uv run --offline --project spikes/demo-sign-loss pytest spikes/demo-sign-loss/tests/test_corrected_binding.py
"""

import json
import pathlib
import shutil
import sys

import pytest

SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (SPIKE, SPIKE / "reflect"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import loader  # noqa: E402
from intent import choices, labels, status  # noqa: E402

# the records the statuses read, as the failure runner's evidence copy (files only)
GLOBS = (
    "lean/captures/*", "lean/SignLoss/*.lean", "lean/inside/statements.sh", "lean/lean-toolchain", "lean/lake-manifest.json",
    "audit/report.json", "audit/comparator.json", "reconstruct/out/*", "reflect/out/*", "explore/out/*", "intent/designated_user.json",
)  # fmt: skip


@pytest.fixture
def paths(tmp_path):
    for pattern in GLOBS:
        for src in sorted(SPIKE.glob(pattern)):
            if src.is_file() and not src.is_symlink():
                target = tmp_path / src.relative_to(SPIKE)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, target)
    return status.Paths.under(tmp_path)


def formal(paths):
    return choices.choose(paths, "cancellation")["formal"]


def edit_binding(paths, fn):
    data = json.loads(paths.corrected_binding.read_text())
    fn(data)
    paths.corrected_binding.write_text(json.dumps(data, indent=1))


def reseal_record(paths, fn):
    data = json.loads(paths.cancellation_record.read_text())
    fn(data)
    paths.cancellation_record.write_text(json.dumps(loader.seal(data)))


def not_established(row, *words):
    assert row["state"] == labels.NOT_ESTABLISHED, row
    assert row["text"] == labels.NOT_ESTABLISHED
    assert row["binding"]["bound"] is False
    for w in words:
        assert w in row["cause"], (w, row["cause"])


def test_the_delivered_binding_lets_the_corrected_claim_read_established(paths):
    row = formal(paths)
    assert row["state"] == labels.ESTABLISHED and row["text"] == labels.CHECKED
    assert row["binding"]["bound"] is True and row["binding"]["route"] == "a" and row["binding"]["exit_code"] == 0
    assert row["binding"]["result"] == "accepted"
    assert {"source": "reconstruct/out/corrected.json", "field": "caveat", "text": row["binding"]["caveat"]} in row["labels"]


def test_the_binding_names_the_claim_the_record_states(paths):
    binding = json.loads(paths.corrected_binding.read_text())
    claim = choices.choose(paths, "cancellation")["claim"]
    assert binding["input"]["claim_id"] == claim["claim_id"] and binding["input"]["claim_version"] == claim["claim_version"]
    assert binding["declaration"] == "cancellation" == claim["declaration"]
    assert binding["generated_statement"] == "def reconstructed (x : ℝ) : Prop := (0 : ℝ) ≤ x → Real.sqrt (x ^ 2) = x"


def test_the_record_with_its_hypothesis_dropped_and_resealed_is_not_established(paths):
    reseal_record(paths, lambda r: r.update(hypotheses=[]))
    row = formal(paths)
    assert choices.choose(paths, "cancellation")["claim"]["hypotheses"] == []
    not_established(row, "not bound to its declaration", "stale")


def test_the_record_with_its_relation_flipped_and_resealed_is_not_established(paths):
    def flip(r):
        r["relation"]["args"][1] = {"op": "neg", "args": [{"op": "var", "name": "x"}]}  # sqrt(x**2) = -x

    reseal_record(paths, flip)
    loaded = loader.load_file(paths.cancellation_record)
    assert str(loaded.relation) == "Eq(sqrt(x**2), -x)"  # the defect is in, and the record loads
    not_established(formal(paths), "stale")


def test_a_flipped_record_whose_binding_is_a_real_rejection_is_not_established(paths):
    """What `run.sh corrected` writes for a flipped record is result 'rejected' (Lean refused both theorems): never established."""

    def flip(r):
        r["relation"]["args"][1] = {"op": "neg", "args": [{"op": "var", "name": "x"}]}

    reseal_record(paths, flip)
    edit_binding(paths, lambda b: b.update(result="rejected", exit_code=1))
    not_established(formal(paths), "'rejected'", "not 'accepted'")


@pytest.mark.parametrize("victim", ["magnitude", "unrestricted_false", "negative_counterexample"])
def test_a_correct_record_whose_binding_names_another_declaration_is_not_established(paths, victim):
    def other(b):
        b["declaration"] = victim
        b["input"]["declaration"] = victim

    edit_binding(paths, other)
    not_established(formal(paths), f"declaration '{victim}'")


def test_a_binding_that_names_only_the_outer_declaration_is_not_established(paths):
    edit_binding(paths, lambda b: b["input"].update(declaration="magnitude"))
    not_established(formal(paths), "declaration")


@pytest.mark.parametrize("other", ["reflect/out/magnitude.json", "reflect/out/reflection.json"])
def test_a_correct_record_whose_binding_carries_another_records_hash_is_not_established(paths, other):
    other_hash = json.loads((paths.root / other).read_text())["record_sha256"]
    edit_binding(paths, lambda b: b["input"].update(record_sha256=other_hash))
    not_established(formal(paths), "record hash")


def test_a_binding_for_another_claim_version_is_not_established(paths):
    edit_binding(paths, lambda b: b["input"].update(claim_version="0" * 16))
    not_established(formal(paths), "not the one shown")


def test_a_binding_for_another_claim_id_is_not_established(paths):
    edit_binding(paths, lambda b: b["input"].update(claim_id="claim:magnitude"))
    not_established(formal(paths), "not the one shown")


def test_a_record_changed_after_the_binding_was_written_is_stale(paths):
    reseal_record(paths, lambda r: r.update(reflection_version="glassbox-reflect/9.9"))  # a resealed change the Lean text does not show
    not_established(formal(paths), "stale")


def test_a_record_rewritten_byte_differently_is_stale(paths):
    data = json.loads(paths.cancellation_record.read_text())
    paths.cancellation_record.write_text(json.dumps(data, indent=4))  # same content, other bytes
    not_established(formal(paths), "record file hash")


def test_a_changed_generated_lean_hash_is_stale(paths):
    edit_binding(paths, lambda b: b.update(generated_file_sha256="0" * 64))
    not_established(formal(paths), "generated Lean hash")


def test_a_changed_claim_file_after_the_check_is_not_established(paths):
    claims = paths.root / "lean/SignLoss/Claims.lean"
    claims.write_text(claims.read_text() + "\n-- changed after the check\n")
    row = formal(paths)
    assert row["state"] == labels.NOT_ESTABLISHED and "claim file" in row["binding"]["problems"][0]


@pytest.mark.parametrize(
    "plant, words",
    [
        (lambda b: b.update(result="rejected"), "'rejected'"),
        (lambda b: b.update(result="no result (timeout after 900 s)"), "no result"),
        (lambda b: b.update(result=None), "None"),
        (lambda b: b.update(exit_code=0.0), "0.0"),
        (lambda b: b.update(exit_code=False), "False"),
        (lambda b: b.update(exit_code="0"), "'0'"),
        (lambda b: b.update(exit_code=1), "exit_code"),
        (lambda b: b.update(exit_code=None), "exit_code"),
        (lambda b: b.pop("exit_code"), "exit_code"),
        (lambda b: b.update(axioms_exit_code=0.0), "axiom inventory"),
        (lambda b: b["theorems"][0].update(result="rejected"), "binding theorem"),
        (lambda b: b["theorems"][1].update(exit_code=0.0), "binding theorem"),
        (lambda b: b["theorems"][1].update(axioms=["propext", "cheat"]), "allowlist"),
        (lambda b: b["theorems"][0].update(route="b"), "route"),
        (lambda b: b["theorems"].pop(), "theorems"),
        (lambda b: b.update(lean_version=None), "Lean version"),
        (lambda b: b.update(lean_version="Lean (version 4.0.0, x, commit 0, Release)"), "pin"),
        (lambda b: b.update(mathlib_rev="0" * 40), "pin"),
        (lambda b: b.update(version_problem="the Lean version text is not the pinned toolchain"), "version"),
        (lambda b: b.pop("image_digest"), "image digest"),
        (lambda b: b.update(image_digest="sha256:short"), "image digest"),
        (lambda b: b.update(caveat="Lean checked it."), "caveat"),
        (lambda b: b.pop("caveat"), "caveat"),
        (lambda b: b.update(record_type="glassbox.roundtrip"), "record_type"),
    ],
)
def test_a_binding_that_is_not_an_accepted_exit_zero_check_is_not_established(paths, plant, words):
    edit_binding(paths, plant)
    not_established(formal(paths), words)


def test_a_missing_binding_is_not_established(paths):
    paths.corrected_binding.unlink()
    not_established(formal(paths), "corrected.json", "missing")


def test_an_unreadable_binding_is_not_established(paths):
    paths.corrected_binding.write_text("{not json")
    not_established(formal(paths), "corrected.json", "unreadable")


def test_a_binding_that_is_not_an_object_is_not_established(paths):
    paths.corrected_binding.write_text("[]")
    not_established(formal(paths), "corrected.json")


def test_an_unestablished_declaration_stays_unestablished_with_a_good_binding(paths):
    data = json.loads(paths.results.read_text())
    data["declarations"] = [d for d in data["declarations"] if d["name"] != "cancellation"]
    paths.results.write_text(json.dumps(data))
    row = formal(paths)
    assert row["state"] == labels.NOT_ESTABLISHED and row["binding"]["bound"] is True


def _page(paths):
    from views import build

    return build.build_page(root=paths.root, record_path=SPIKE / "reflect/out/reflection.json", pin_path=SPIKE / "lean/captures/source-pin.txt").html


def test_the_page_shows_the_route_a_limit_beside_the_corrected_claims_check(paths):
    import html

    row = formal(paths)
    page = _page(paths)
    start = page.index('id="corrected-binding"')
    block = page[start : page.index("</div>", page.index('data-label="caveat"', start))]
    assert html.escape(row["binding"]["caveat"]) in block or row["binding"]["caveat"] in block
    assert "route (a)" in block and "this one generated text only" in block


def test_the_page_claims_nothing_about_the_check_when_the_record_is_not_bound(paths):
    reseal_record(paths, lambda r: r.update(hypotheses=[]))  # the F2 record
    page = _page(paths)
    assert 'id="corrected-binding"' not in page
    assert "not bound to its declaration by a Lean check" in page  # the row's own cause, from the status


def test_the_unrestricted_claim_and_the_other_formal_rows_are_untouched(paths):
    """Only the corrected claim reads the binding: the declaration rows of the formal status and the original claim do not."""
    paths.corrected_binding.unlink()
    assert status.declaration_formal(paths, "cancellation")["state"] == labels.ESTABLISHED
    assert choices.choose(paths, "cancellation")["original_formal"]["state"] == labels.ESTABLISHED
    assert choices.choose(paths, "magnitude")["formal"]["state"] == labels.ESTABLISHED
