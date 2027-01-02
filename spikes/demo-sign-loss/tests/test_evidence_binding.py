"""THROWAWAY SPIKE (S0/WP23-U12): a confirmation's linked evidence is rechecked (finding F12). Written before the code.

Run: UV_PYTHON_PREFERENCE=only-managed uv run --offline --project spikes/demo-sign-loss pytest spikes/demo-sign-loss/tests/test_evidence_binding.py

A confirmation records each linked file's SHA-256. Intent reads "confirmed" only if the claim binding matches AND every linked
file's current SHA-256 equals the recorded one. Every test writes to a temporary store, never `intent/store/`.
"""

import json
import os
import pathlib
import shutil
import sys

import pytest

SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (SPIKE, SPIKE / "reflect"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from intent import choices, labels, status, store  # noqa: E402

DELIVERED_STORE = SPIKE / "intent" / "store"
EVIDENCE = (
    "lean/captures/results.json",
    "audit/report.json",
    "explore/out/rows.json",
    "reflect/out/magnitude.json",
    "reflect/out/cancellation.json",
    "intent/designated_user.json",
)
LINKED = ["reflect/out/cancellation.json", "lean/captures/results.json"]
WORDS = "confirmed for the evidence test (EXAMPLE words, not a user's)"
CAUSE = "the evidence this confirmation linked has changed since"
WHEN = "2027-01-01T00:00:00+00:00"


def _listing(root):
    return sorted(str(p.relative_to(root)) for p in pathlib.Path(root).rglob("*"))


@pytest.fixture(autouse=True)
def delivered_store_untouched():
    before = _listing(DELIVERED_STORE)
    yield
    assert _listing(DELIVERED_STORE) == before


@pytest.fixture
def scratch(tmp_path):
    root = tmp_path / "root"
    for rel in EVIDENCE:
        dest = root / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(SPIKE / rel, dest)
    return status.Paths.under(root)


@pytest.fixture
def confirmed(scratch):
    result = choices.choose(scratch, "cancellation")
    store.record_revision(scratch.store, result, record="reflect/out/cancellation.json", now=WHEN)
    links = store.evidence_links(scratch.root, LINKED)
    record = store.confirm(scratch.store, scratch, identity="chief-engineer", words=WORDS, evidence=links, now=WHEN)
    assert status.intent_status(scratch)["state"] == labels.CONFIRMED
    return record


def _assert_not_confirmed_by_evidence(scratch, rel):
    got = status.intent_status(scratch)
    assert got["state"] == labels.NOT_CONFIRMED, got
    assert CAUSE in got["text"]
    assert got["confirmed"] is None
    assert len(got["history"]) == 1  # the old confirmation stays in history
    old = got["history"][0]
    assert old["words"] == WORDS
    changed = [c["path"] for c in old["evidence_check"] if c["changed"]]
    assert changed == [rel]  # which link changed is shown per record
    assert old["evidence_changed"] is True
    return got


def test_control_unchanged_claim_and_evidence_read_confirmed(scratch, confirmed):
    got = status.intent_status(scratch)
    assert got["state"] == labels.CONFIRMED
    assert got["history"][0]["matches_current"] is True
    assert got["history"][0]["evidence_changed"] is False
    assert [c["changed"] for c in got["history"][0]["evidence_check"]] == [False, False]


@pytest.mark.parametrize("rel", LINKED)
def test_a_changed_linked_file_reads_not_confirmed(scratch, confirmed, rel):
    path = scratch.root / rel
    path.write_text(path.read_text() + "\n")
    _assert_not_confirmed_by_evidence(scratch, rel)


def test_the_reviewer_case_a_changed_results_record(scratch, confirmed):
    """F12: the results record a confirmation linked was changed; intent must not stay confirmed."""
    path = scratch.root / "lean/captures/results.json"
    data = json.loads(path.read_text())
    data["_reviewer_change"] = True
    path.write_text(json.dumps(data))
    got = _assert_not_confirmed_by_evidence(scratch, "lean/captures/results.json")
    assert got["history"][0]["matches_current"] is True  # the claim binding alone still matches: the cause is the evidence


@pytest.mark.parametrize("rel", LINKED)
def test_a_removed_linked_file_reads_not_confirmed(scratch, confirmed, rel):
    (scratch.root / rel).unlink()
    got = status.intent_status(scratch)
    assert got["state"] == labels.NOT_CONFIRMED or got["state"] == labels.NOT_ESTABLISHED  # the claim record itself may be gone
    if got["state"] == labels.NOT_CONFIRMED:
        assert CAUSE in got["text"]
        assert [c["path"] for c in got["history"][0]["evidence_check"] if c["changed"]] == [rel]
    else:
        assert rel == "reflect/out/cancellation.json"


def test_a_removed_results_record_reads_not_confirmed(scratch, confirmed):
    (scratch.root / "lean/captures/results.json").unlink()
    _assert_not_confirmed_by_evidence(scratch, "lean/captures/results.json")


@pytest.mark.parametrize("rel", LINKED)
@pytest.mark.parametrize("target", ["itself", "another"])
def test_a_linked_file_replaced_by_a_symlink_is_changed(scratch, confirmed, rel, target):
    path = scratch.root / rel
    content = path.read_bytes()
    other = scratch.root / "elsewhere.json"
    other.write_bytes(content)  # even a symlink to a file with the very same bytes is refused
    path.unlink()
    os.symlink(path.name if target == "itself" else other, path)
    got = status.intent_status(scratch)
    assert got["state"] != labels.CONFIRMED, got
    if got["state"] == labels.NOT_CONFIRMED:
        assert CAUSE in got["text"]
        check = {c["path"]: c for c in got["history"][0]["evidence_check"]}
        assert check[rel]["changed"] is True and "symlink" in check[rel]["reason"]


@pytest.mark.parametrize("rel", LINKED)
def test_a_linked_symlink_to_identical_bytes_is_still_changed_in_the_check(scratch, confirmed, rel):
    """Whatever the claim loader says, the evidence check itself must not follow a symlink."""
    path = scratch.root / rel
    other = scratch.root / "elsewhere.json"
    other.write_bytes(path.read_bytes())
    path.unlink()
    os.symlink(other, path)
    history = store.load_history(scratch.store)[0]
    check = store.check_evidence(scratch.root, history[0]["evidence"])
    assert [c["changed"] for c in check if c["path"] == rel] == [True]


@pytest.mark.parametrize("rel", LINKED)
def test_an_unreadable_linked_file_is_changed(scratch, confirmed, rel):
    path = scratch.root / rel
    path.chmod(0o000)
    try:
        if os.access(path, os.R_OK):
            pytest.skip("this user can read a mode 000 file (root)")
        got = status.intent_status(scratch)
        assert got["state"] != labels.CONFIRMED, got
        history = store.load_history(scratch.store)[0]
        check = store.check_evidence(scratch.root, history[0]["evidence"])
        assert [c["changed"] for c in check if c["path"] == rel] == [True]
    finally:
        path.chmod(0o644)


def test_a_non_regular_linked_file_is_changed(scratch, confirmed):
    path = scratch.root / "lean/captures/results.json"
    path.unlink()
    path.mkdir()
    _assert_not_confirmed_by_evidence(scratch, "lean/captures/results.json")


def test_a_symlinked_directory_component_is_changed(scratch, confirmed):
    real = scratch.root / "lean_real"
    shutil.move(str(scratch.root / "lean"), str(real))
    os.symlink(real, scratch.root / "lean")
    check = store.check_evidence(scratch.root, store.load_history(scratch.store)[0][0]["evidence"])
    assert [c["changed"] for c in check if c["path"] == "lean/captures/results.json"] == [True]
    assert status.intent_status(scratch)["state"] != labels.CONFIRMED


def test_a_linked_path_swapped_to_another_file_with_the_same_name_elsewhere(scratch, confirmed):
    """The file at the linked path is replaced by a different file of the same name (its content differs)."""
    path = scratch.root / "lean/captures/results.json"
    decoy = scratch.root / "decoy" / "results.json"
    decoy.parent.mkdir()
    decoy.write_text('{"same name": "elsewhere"}')
    path.unlink()
    shutil.move(str(decoy), str(path))
    _assert_not_confirmed_by_evidence(scratch, "lean/captures/results.json")


@pytest.mark.parametrize("bad", ["../decoy/results.json", "/etc/hosts", "lean/../lean/captures/results.json", "decoy/../../x"])
def test_a_path_outside_the_root_or_with_dotdot_is_changed(scratch, confirmed, bad):
    """A resealed record whose link names another path, outside the root or with `..`, reads as changed."""
    outside = scratch.root.parent / "decoy"
    outside.mkdir(exist_ok=True)
    (outside / "results.json").write_bytes((scratch.root / "lean/captures/results.json").read_bytes())  # same bytes, outside
    check = store.check_evidence(scratch.root, [{"path": bad, "sha256": store.hashlib.sha256(b"").hexdigest()}])
    assert check[0]["changed"] is True
    same = store.hashlib.sha256((outside / "results.json").read_bytes()).hexdigest()
    check = store.check_evidence(scratch.root, [{"path": bad, "sha256": same}])
    assert check[0]["changed"] is True  # even where the bytes at the outside path match the recorded hash


def _edit_recorded_hash(scratch, *, reseal):
    record_dir = scratch.store / "confirmations"
    (path,) = record_dir.iterdir()
    data = json.loads(path.read_text())
    data["evidence"][1]["sha256"] = "0" * 64
    if reseal:
        data["record_sha256"] = store.record_hash(data)
        path.unlink()
        path = record_dir / f"{data['seq']:04d}-{data['record_sha256'][:12]}.json"
    path.write_text(json.dumps(data, sort_keys=True, indent=1, ensure_ascii=False) + "\n")


def test_a_recorded_hash_edited_in_the_store_fails_the_records_integrity_hash_first(scratch, confirmed):
    """Without resealing, `record_sha256` no longer matches: the store cannot be trusted ('not established')."""
    _edit_recorded_hash(scratch, reseal=False)
    got = status.intent_status(scratch)
    assert got["state"] == labels.NOT_ESTABLISHED
    assert "record_sha256 does not match the content" in got["text"] or "record_sha256 does not match" in str(got.get("cause"))


def test_a_recorded_hash_edited_and_resealed_fails_the_evidence_check(scratch, confirmed):
    """Resealed (the seal is integrity, not a signature), the record loads and the evidence check fires."""
    _edit_recorded_hash(scratch, reseal=True)
    assert store.load_history(scratch.store)[2] == []
    _assert_not_confirmed_by_evidence(scratch, "lean/captures/results.json")


def test_a_later_confirmation_of_the_changed_evidence_confirms_again_and_the_old_stays(scratch, confirmed):
    path = scratch.root / "lean/captures/results.json"
    path.write_text(path.read_text() + "\n")
    assert status.intent_status(scratch)["state"] == labels.NOT_CONFIRMED
    links = store.evidence_links(scratch.root, LINKED)
    store.confirm(scratch.store, scratch, identity="chief-engineer", words="again (EXAMPLE)", evidence=links, now="2027-01-02T00:00:00+00:00")
    got = status.intent_status(scratch)
    assert got["state"] == labels.CONFIRMED and len(got["history"]) == 2
    assert [h["evidence_changed"] for h in got["history"]] == [True, False]


def _reseal_link(scratch, index, **fields):
    """Edit one linked entry of the only record in the store and reseal it, so the record loads."""
    record_dir = scratch.store / "confirmations"
    (path,) = record_dir.iterdir()
    data = json.loads(path.read_text())
    data["evidence"][index].update(fields)
    data["record_sha256"] = store.record_hash(data)
    path.unlink()
    path = record_dir / f"{data['seq']:04d}-{data['record_sha256'][:12]}.json"
    path.write_text(json.dumps(data, sort_keys=True, indent=1, ensure_ascii=False) + "\n")


def test_an_absolute_link_path_is_changed_even_with_the_correct_hash(scratch, confirmed):
    """The absolute path of an in-root file, with that file's own correct hash: the refusal (not the hash) must fire."""
    target = scratch.root / "lean/captures/results.json"
    _reseal_link(scratch, 1, path=str(target), sha256=store.hashlib.sha256(target.read_bytes()).hexdigest())
    got = status.intent_status(scratch)
    assert got["state"] == labels.NOT_CONFIRMED and CAUSE in got["text"]
    check = got["history"][0]["evidence_check"][1]
    assert check["changed"] is True and check["current_sha256"] is None and "absolute" in check["reason"]


def test_an_empty_link_path_is_changed_and_does_not_raise(scratch, confirmed):
    _reseal_link(scratch, 1, path="")
    got = status.intent_status(scratch)
    assert got["state"] == labels.NOT_CONFIRMED and CAUSE in got["text"]
    assert got["history"][0]["evidence_check"][1]["changed"] is True


def _second_confirmation(scratch, rels):
    links = store.evidence_links(scratch.root, rels)
    store.confirm(scratch.store, scratch, identity="chief-engineer", words="second (EXAMPLE)", evidence=links, now="2027-01-02T00:00:00+00:00")


def test_only_the_latest_matching_record_can_stand_older_unchanged_is_not_enough(scratch, confirmed):
    """A links the claim record and results (unchanged); a later B links rows.json, which then changes. Not confirmed."""
    _second_confirmation(scratch, ["explore/out/rows.json"])
    assert status.intent_status(scratch)["state"] == labels.CONFIRMED
    path = scratch.root / "explore/out/rows.json"
    path.write_text(path.read_text() + "\n")
    got = status.intent_status(scratch)
    assert got["state"] == labels.NOT_CONFIRMED and CAUSE in got["text"] and got["confirmed"] is None
    assert [h["evidence_changed"] for h in got["history"]] == [False, True]  # history keeps both


def test_only_the_latest_matching_record_can_stand_b_links_a_superset(scratch, confirmed):
    _second_confirmation(scratch, [*LINKED, "explore/out/rows.json"])
    path = scratch.root / "explore/out/rows.json"
    path.write_text(path.read_text() + "\n")
    got = status.intent_status(scratch)
    assert got["state"] == labels.NOT_CONFIRMED and CAUSE in got["text"]
    assert [h["evidence_changed"] for h in got["history"]] == [False, True]


def test_dot_and_double_slash_paths_normalise_to_the_same_file_and_are_hashed(scratch, confirmed):
    digest = store.hashlib.sha256((scratch.root / "lean/captures/results.json").read_bytes()).hexdigest()
    for spelled in ("./lean/captures/results.json", "lean//captures/results.json"):
        (check,) = store.check_evidence(scratch.root, [{"path": spelled, "sha256": digest}])
        assert check["changed"] is False and check["current_sha256"] == digest


def test_the_labels_stay_verbatim(scratch, confirmed):
    got = status.intent_status(scratch)
    texts = [item["text"] for item in got["labels"]]
    assert labels.IDENTITY_CHECK in texts and labels.CONFIRM_ACTION in texts
