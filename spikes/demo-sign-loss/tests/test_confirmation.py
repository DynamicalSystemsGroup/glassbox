"""THROWAWAY SPIKE (S0/WP23-U5): tests for the confirmation store (R17). Written before the code.

Run: UV_PYTHON_PREFERENCE=only-managed uv run --project spikes/demo-sign-loss pytest spikes/demo-sign-loss/tests/test_confirmation.py

Nothing is confirmed by default, by a commit, by an assistant or by a test: every test that writes a confirmation writes to a
temporary store, and the delivered store `intent/store/` is checked before and after each test to be unchanged.
"""

import copy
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

import loader  # noqa: E402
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
WORDS = "I meant the magnitude, but for x ≥ 0 only -- keep the assumption explicit.\n  (EXAMPLE words, not a user's)"


def _listing(root):
    return sorted(str(p.relative_to(root)) for p in pathlib.Path(root).rglob("*"))


@pytest.fixture(autouse=True)
def delivered_store_untouched():
    before = _listing(DELIVERED_STORE)
    yield
    assert _listing(DELIVERED_STORE) == before


@pytest.fixture
def scratch(tmp_path):
    for rel in EVIDENCE:
        dest = tmp_path / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(SPIKE / rel, dest)
    return status.Paths.under(tmp_path)


def confirm_current(scratch, *, words=WORDS, identity="chief-engineer", now="2027-01-01T00:00:00+00:00", claim=None):
    evidence = store.evidence_links(scratch.root, ["reflect/out/cancellation.json", "lean/captures/results.json"])
    return store.confirm(scratch.store, scratch, identity=identity, words=words, claim=claim, evidence=evidence, now=now)


def revise_to_cancellation(scratch):
    result = choices.choose(scratch, "cancellation")
    store.record_revision(scratch.store, result, record="reflect/out/cancellation.json", now="2027-01-01T00:00:00+00:00")
    return result


# ---- the delivered state -------------------------------------------------------------------------------------------


def test_the_delivered_store_holds_no_confirmation():
    assert DELIVERED_STORE.is_dir()
    files = [p for p in DELIVERED_STORE.rglob("*") if p.is_file()]
    assert [p.name for p in files] == ["README.md"]
    for p in files:
        assert "glassbox.intent.confirmation" not in p.read_text()
    confirmations, revisions, problems = store.load_history(DELIVERED_STORE)
    assert confirmations == [] and revisions == [] and problems == []


def test_the_delivered_intent_status_is_pending():
    got = status.intent_status(status.Paths.under(SPIKE))
    assert got["state"] == labels.PENDING
    assert got["text"] == labels.INTENT_PENDING
    assert got["history"] == []


def test_the_designated_user_is_a_role_not_a_name():
    config = json.loads((SPIKE / "intent" / "designated_user.json").read_text())
    assert config["role"] == "chief-engineer"
    assert store.designated_role(SPIKE / "intent" / "designated_user.json") == "chief-engineer"


def test_the_identity_check_is_labelled_honestly():
    assert "does not authenticate a person" in labels.IDENTITY_CHECK
    assert "asserted identity" in labels.IDENTITY_CHECK and "configured role" in labels.IDENTITY_CHECK


# ---- refusals ------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("identity", [None, "", "   ", "assistant", "user", "claude", "Chief-Engineer", "chief-engineer "])
def test_a_confirmation_without_the_designated_identity_is_refused(scratch, identity):
    with pytest.raises(store.ConfirmationRefused):
        confirm_current(scratch, identity=identity)
    assert store.load_history(scratch.store)[0] == []
    assert status.intent_status(scratch)["state"] == labels.PENDING


@pytest.mark.parametrize("words", [None, "", "  \n"])
def test_a_confirmation_without_the_users_words_is_refused(scratch, words):
    with pytest.raises(store.ConfirmationRefused):
        confirm_current(scratch, words=words)
    assert store.load_history(scratch.store)[0] == []


def test_a_confirmation_without_evidence_links_is_refused(scratch):
    for bad in ([], None, [{"path": "x"}], [{"path": "x", "sha256": "nothex"}]):
        with pytest.raises(store.ConfirmationRefused):
            store.confirm(scratch.store, scratch, identity="chief-engineer", words=WORDS, evidence=bad)
    assert store.load_history(scratch.store)[0] == []


def test_a_designated_file_without_a_role_refuses_everyone(scratch):
    scratch.designated.write_text(json.dumps({"role": ""}))
    with pytest.raises(store.ConfirmationRefused):
        confirm_current(scratch)
    with pytest.raises(store.ConfirmationRefused):
        store.designated_role(scratch.designated)


# ---- a confirmation ------------------------------------------------------------------------------------------------


def test_a_confirmation_keeps_words_ids_versions_assumptions_time_and_links(scratch):
    revise_to_cancellation(scratch)
    claim = choices.current_claim(scratch, scratch.store)
    record = confirm_current(scratch)
    assert record["words"] == WORDS  # verbatim: same bytes, including the newline and the indent
    assert record["claim"]["claim_id"] == claim["claim_id"] and record["claim"]["claim_version"] == claim["claim_version"]
    assert record["reflection"] == claim["reflection"]
    assert record["claim"]["assumptions"] == ["0 ≤ x"]
    assert record["timestamp"] == "2027-01-01T00:00:00+00:00"
    assert [e["path"] for e in record["evidence"]] == ["reflect/out/cancellation.json", "lean/captures/results.json"]
    assert all(len(e["sha256"]) == 64 for e in record["evidence"])
    assert record["confirmed_by"] == {"identity": "chief-engineer", "role": "chief-engineer", "check": labels.IDENTITY_CHECK}
    got = status.intent_status(scratch)
    assert got["state"] == labels.CONFIRMED
    assert got["confirmed"]["claim_id"] == claim["claim_id"]
    # the record is on disk, exactly once, and reads back
    confirmations, _, problems = store.load_history(scratch.store)
    assert problems == [] and [c["words"] for c in confirmations] == [WORDS]


def test_a_confirmed_history_record_carries_the_evidence_check(scratch):
    """U12 (F12): each history record says, per link, whether the linked file is still the one recorded."""
    confirm_current(scratch)
    old = status.intent_status(scratch)["history"][0]
    assert old["evidence_changed"] is False
    assert [(c["path"], c["changed"]) for c in old["evidence_check"]] == [(e["path"], False) for e in old["evidence"]]


def test_the_timestamp_defaults_to_now_in_utc(scratch):
    record = confirm_current(scratch, now=None)
    assert record["timestamp"].endswith("+00:00")


def test_an_earlier_record_is_never_overwritten(scratch):
    first = confirm_current(scratch, words="one (EXAMPLE, not a user's)")
    second = confirm_current(scratch, words="two (EXAMPLE, not a user's)")
    confirmations, _, problems = store.load_history(scratch.store)
    assert problems == [] and [c["words"] for c in confirmations] == [first["words"], second["words"]]
    assert first["seq"] != second["seq"]


# ---- a change makes the status not confirmed -----------------------------------------------------------------------


def _changed(claim, field):
    claim = copy.deepcopy(claim)
    if field == "expression":
        claim["expression"] = "Eq(sqrt(x**2), 2*x)"
    elif field == "domain":
        claim["domain"] = "NonnegativeReal"
    elif field == "assumptions":
        claim["assumptions"] = claim["assumptions"] + ["x ≤ 10"]
    elif field == "reflection version":
        claim["reflection"]["version"] = "glassbox-reflect/0.2+0000000000000000"
    elif field == "claim version":
        claim["claim_version"] = "0000000000000000"
    return claim


@pytest.mark.parametrize("field", ["expression", "domain", "assumptions", "reflection version", "claim version"])
def test_after_a_planted_change_the_status_is_not_confirmed_and_the_old_record_remains(scratch, field):
    revise_to_cancellation(scratch)
    claim = choices.current_claim(scratch, scratch.store)
    record = confirm_current(scratch, claim=claim)
    assert status.intent_status(scratch)["state"] == labels.CONFIRMED
    planted = _changed(claim, field)
    got = status.intent_status(scratch, claim=planted)
    assert got["state"] == labels.NOT_CONFIRMED
    assert "new confirmation" in got["text"]
    assert len(got["history"]) == 1
    old = got["history"][0]
    assert old["seq"] == record["seq"] and old["matches_current"] is False
    assert old["claim_id"] == claim["claim_id"] and old["reflection_id"] == claim["reflection"]["id"]
    assert old["evidence"] == record["evidence"]
    # the old record is still on disk, unchanged
    confirmations, _, problems = store.load_history(scratch.store)
    assert problems == [] and confirmations[0]["words"] == WORDS


def test_a_changed_reflection_record_on_disk_makes_the_status_not_confirmed(scratch):
    """The real path: the record the claim was loaded from changes (resealed, so it loads)."""
    revise_to_cancellation(scratch)
    confirm_current(scratch)
    assert status.intent_status(scratch)["state"] == labels.CONFIRMED
    path = scratch.root / "reflect/out/cancellation.json"
    record = json.loads(path.read_text())
    record["reflection_version"] = "glassbox-reflect/0.2"
    path.write_text(json.dumps(loader.seal(record)))
    got = status.intent_status(scratch)
    assert got["state"] == labels.NOT_CONFIRMED and len(got["history"]) == 1


def test_choosing_a_different_claim_after_confirming_is_not_confirmed_and_reconfirming_works(scratch):
    revise_to_cancellation(scratch)
    confirm_current(scratch)
    magnitude = choices.choose(scratch, "magnitude")
    store.record_revision(scratch.store, magnitude, record="reflect/out/magnitude.json", now="2027-01-02T00:00:00+00:00")
    assert status.intent_status(scratch)["state"] == labels.NOT_CONFIRMED
    confirm_current(scratch, words="again (EXAMPLE, not a user's)", now="2027-01-02T00:00:00+00:00")
    got = status.intent_status(scratch)
    assert got["state"] == labels.CONFIRMED and len(got["history"]) == 2
    assert [h["matches_current"] for h in got["history"]] == [False, True]


def test_a_neither_choice_records_nothing(scratch):
    with pytest.raises(ValueError):
        store.record_revision(scratch.store, choices.choose(scratch, "neither"), record="reflect/out/cancellation.json")
    assert not scratch.store.exists() or store.load_history(scratch.store)[1] == []


# ---- a tampered or planted store -----------------------------------------------------------------------------------


def test_a_record_changed_after_it_was_written_is_not_established(scratch):
    confirm_current(scratch)
    path = next((scratch.store / "confirmations").glob("*.json"))
    data = json.loads(path.read_text())
    data["words"] = "different words"
    path.write_text(json.dumps(data))
    got = status.intent_status(scratch)
    assert got["state"] == labels.NOT_ESTABLISHED and "record_sha256" in got["cause"]


def test_a_stray_entry_in_the_store_is_not_established(scratch):
    confirm_current(scratch)
    (scratch.store / "confirmations" / "notes.txt").write_text("x")
    assert status.intent_status(scratch)["state"] == labels.NOT_ESTABLISHED


def test_a_symlinked_confirmations_directory_is_refused_and_its_target_untouched(scratch, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    scratch.store.mkdir(parents=True)
    os.symlink(elsewhere, scratch.store / "confirmations")
    with pytest.raises(store.ConfirmationRefused):
        confirm_current(scratch)
    assert list(elsewhere.iterdir()) == []


def test_a_symlinked_store_is_refused(scratch, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    scratch.store.parent.mkdir(parents=True, exist_ok=True)
    os.symlink(elsewhere, scratch.store)
    with pytest.raises(store.ConfirmationRefused):
        confirm_current(scratch)
    assert list(elsewhere.iterdir()) == []


def test_a_planted_symlink_at_the_next_record_name_is_not_written_through(scratch, tmp_path):
    first = confirm_current(scratch)
    victim = tmp_path / "victim.json"
    victim.write_text("precious")
    name = f"{first['seq'] + 1:04d}-"
    os.symlink(victim, scratch.store / "confirmations" / (name + "0" * 12 + ".json"))
    # the planted entry is a problem in the history; a new confirmation is refused rather than written through it
    assert status.intent_status(scratch)["state"] == labels.NOT_ESTABLISHED
    with pytest.raises(store.ConfirmationRefused):
        confirm_current(scratch)
    assert victim.read_text() == "precious"


def test_a_planted_hard_link_in_the_store_is_a_problem(scratch, tmp_path):
    first = confirm_current(scratch)
    files = list((scratch.store / "confirmations").glob("*.json"))
    os.link(files[0], tmp_path / "alias.json")
    confirmations, _, problems = store.load_history(scratch.store)
    assert problems and "link" in problems[0]
    assert first["seq"] == 1


# ---- the example transcript ----------------------------------------------------------------------------------------

TRANSCRIPT_DIR = SPIKE / "transcript"


def _transcripts():
    return sorted(TRANSCRIPT_DIR.glob("*EXAMPLE*"))


def test_the_example_transcript_exists_and_its_name_and_first_line_say_example():
    found = _transcripts()
    assert len(found) == 1 and "EXAMPLE" in found[0].name
    first = found[0].read_text().splitlines()[0]
    assert first.startswith("EXAMPLE") and "not a record of any user's intent" in first


def test_the_example_words_are_marked_as_not_a_users():
    text = _transcripts()[0].read_text()
    assert text.count("[EXAMPLE WORDS, NOT A USER'S]") >= 3
    for stage in ("revision", "confirmation", "not confirmed"):
        assert stage in text.lower()
    assert "new confirmation" in text
    assert labels.IDENTITY_CHECK in text


def test_the_example_names_the_live_claims_and_no_record_of_it_sits_in_the_store():
    text = _transcripts()[0].read_text()
    paths = status.Paths.under(SPIKE)
    cancellation = choices.choose(paths, "cancellation")
    assert cancellation["claim"]["claim_id"] in text
    assert cancellation["claim"]["claim_version"] in text
    assert cancellation["original"]["claim_id"] in text
    # nothing from it is in the delivered store (which holds only its README)
    for p in DELIVERED_STORE.rglob("*"):
        if p.is_file():
            assert cancellation["claim"]["claim_version"] not in p.read_text()
    assert not list(DELIVERED_STORE.rglob("*.json"))


def test_the_label_is_in_the_transcript_dir_only_as_an_example():
    names = [p.name for p in TRANSCRIPT_DIR.iterdir()]
    assert all("EXAMPLE" in n for n in names)


def test_every_status_and_id_line_of_the_transcript_is_marked_example():
    """A line that states a status or an id or version must say `(example)` itself, so it cannot be lifted out as a fact."""
    import re

    lines = _transcripts()[0].read_text().splitlines()
    pattern = re.compile(r"Status of|`claim:|`reflect:|claim version|claim id|reflection `|version `")
    hits = [line for line in lines if pattern.search(line)]
    assert len(hits) >= 6
    for line in hits:
        assert line.lstrip(" -*").startswith("(example)") or "[EXAMPLE WORDS" in line, line


# ---- fix pass 5: the read path does not trust a record because it is sealed ---------------------------------------------


def _seal_into(scratch, record, kind="confirmations"):
    record = {k: v for k, v in record.items() if k not in ("record_sha256", "_file")}
    record["record_sha256"] = store.record_hash(record)
    directory = scratch.store / kind
    directory.mkdir(parents=True, exist_ok=True)
    name = f"{record['seq']:04d}-{record['record_sha256'][:12]}.json"
    (directory / name).write_text(json.dumps(record, indent=1, ensure_ascii=False))


def _forge(scratch, record, fn):
    """Re-write a legitimately written record with `fn` applied and a fresh, valid self-hash (what a forger can do)."""
    path = scratch.store / record["_file"]
    data = json.loads(path.read_text())
    os.remove(path)
    fn(data)
    _seal_into(scratch, data)


def _not_established(scratch, *words):
    got = status.intent_status(scratch)
    assert got["state"] == "not established", got
    for w in words:
        assert w in got["cause"], (w, got["cause"])
    assert "confirmed" not in got["text"].replace("not established", "")
    return got


def test_a_self_sealed_assistant_record_with_empty_words_is_not_established(scratch):
    revise_to_cancellation(scratch)
    record = confirm_current(scratch)
    assert status.intent_status(scratch)["state"] == "confirmed"

    def forge(d):
        d["confirmed_by"] = {"identity": "assistant", "role": "assistant", "check": ""}
        d["words"] = ""

    _forge(scratch, record, forge)
    _not_established(scratch, "designated")


@pytest.mark.parametrize(
    "fn, word",
    [
        (lambda d: d["confirmed_by"].update(identity="assistant"), "identity"),
        (lambda d: d["confirmed_by"].update(role="assistant"), "role"),
        (lambda d: d.update(words="  \n"), "words"),
        (lambda d: d.update(evidence=[]), "evidence"),
        (lambda d: d.update(evidence=[{"path": "x", "sha256": "zz"}]), "evidence"),
        (lambda d: d.update(timestamp="not a time"), "timestamp"),
    ],
)
def test_each_field_of_a_stored_record_is_checked_on_read(scratch, fn, word):
    revise_to_cancellation(scratch)
    record = confirm_current(scratch)
    _forge(scratch, record, fn)
    _not_established(scratch, word)


def test_a_stale_body_carrying_the_current_binding_is_not_established(scratch):
    revise_to_cancellation(scratch)
    record = confirm_current(scratch)
    current_digest = record["binding_sha256"]

    def forge(d):  # the body now says something else; the digest still is the current claim's
        d["claim"]["assumptions"] = []
        d["claim"]["expression"] = "Eq(sqrt(x**2), Abs(x))"
        d["binding_sha256"] = current_digest

    _forge(scratch, record, forge)
    _not_established(scratch, "binding_sha256")


def test_a_deleted_first_record_is_not_established(scratch):
    revise_to_cancellation(scratch)
    first = confirm_current(scratch, now="2027-01-01T00:00:00+00:00")
    confirm_current(scratch, now="2027-01-01T00:01:00+00:00", words="second (EXAMPLE, not a user's)")
    os.remove(scratch.store / first["_file"])
    _not_established(scratch, "seq")


def test_a_gap_in_the_sequence_is_not_established(scratch):
    confirm_current(scratch, now="2027-01-01T00:00:00+00:00")
    second = confirm_current(scratch, now="2027-01-01T00:01:00+00:00", words="two (EXAMPLE, not a user's)")
    _forge(scratch, second, lambda d: d.update(seq=3))
    _not_established(scratch, "seq")


def test_a_back_dated_timestamp_is_not_established(scratch):
    confirm_current(scratch, now="2027-01-02T00:00:00+00:00")
    second = confirm_current(scratch, now="2027-01-03T00:00:00+00:00", words="two (EXAMPLE, not a user's)")
    assert status.intent_status(scratch)["state"] == "confirmed"
    _forge(scratch, second, lambda d: d.update(timestamp="2026-12-31T00:00:00+00:00"))
    _not_established(scratch, "timestamp")


def test_a_timestamp_with_no_zone_is_not_established(scratch):
    """Mutant (a): the time-zone check in `_check_time` switched off."""
    revise_to_cancellation(scratch)
    record = confirm_current(scratch)
    _forge(scratch, record, lambda d: d.update(timestamp="2027-01-01T00:00:00"))
    _not_established(scratch, "timestamp", "zone")


def test_a_mix_of_naive_and_aware_timestamps_fails_closed_and_does_not_raise(scratch):
    confirm_current(scratch, now="2027-01-01T00:00:00+00:00")
    second = confirm_current(scratch, now="2027-01-02T00:00:00+00:00", words="two (EXAMPLE, not a user's)")
    _forge(scratch, second, lambda d: d.update(timestamp="2027-01-02T00:00:00"))
    confirmations, revisions, problems = store.load_history(scratch.store)  # must not raise
    assert problems
    _not_established(scratch, "zone")


def test_confirm_refuses_a_time_with_no_zone(scratch):
    with pytest.raises(store.ConfirmationRefused):
        confirm_current(scratch, now="2027-01-01T00:00:00")
    assert not scratch.store.exists() or store.load_history(scratch.store)[0] == []


def test_confirm_refuses_a_time_before_the_last_record(scratch):
    confirm_current(scratch, now="2027-01-02T00:00:00+00:00")
    with pytest.raises(store.ConfirmationRefused):
        confirm_current(scratch, now="2027-01-01T00:00:00+00:00", words="two (EXAMPLE, not a user's)")
    assert len(store.load_history(scratch.store)[0]) == 1


def test_confirm_refuses_an_arbitrary_claim_and_derives_the_current_one(scratch):
    revise_to_cancellation(scratch)
    current = choices.current_claim(scratch, scratch.store)
    for field in ("expression", "domain", "assumptions", "reflection version"):
        with pytest.raises(store.ConfirmationRefused):
            confirm_current(scratch, claim=_changed(current, field))
    assert store.load_history(scratch.store)[0] == []
    record = confirm_current(scratch)  # no claim given: the current one is derived
    assert record["claim"]["claim_id"] == current["claim_id"] and record["claim"]["claim_version"] == current["claim_version"]
    assert record["binding_sha256"] == store.binding_digest(current)


def test_a_forged_confirmation_is_not_established_even_when_sealed_for_the_current_claim(scratch):
    """A record written straight into the store for the current claim, by something that is not the designated user."""
    revise_to_cancellation(scratch)
    current = choices.current_claim(scratch, scratch.store)
    body = {k: current[k] for k in store.CLAIM_FIELDS}
    _seal_into(
        scratch,
        {
            "record_type": store.CONFIRMATION,
            "schema": "s0-wp23-confirmation-1",
            "seq": 1,
            "confirmed_by": {"identity": "assistant", "role": "chief-engineer", "check": labels.IDENTITY_CHECK},
            "words": "I confirm.",
            "claim": body,
            "reflection": current["reflection"],
            "binding_sha256": store.binding_digest(current),
            "timestamp": "2027-01-01T00:00:00+00:00",
            "evidence": [{"path": "x", "sha256": "0" * 64}],
        },
    )
    _not_established(scratch, "identity")


def test_a_pending_or_confirmed_state_needs_a_readable_designated_role(scratch):
    confirm_current(scratch)
    scratch.designated.write_text("{}")
    _not_established(scratch, "designated")


def test_the_state_words_are_literal_in_the_store_results(scratch):
    assert status.intent_status(scratch)["state"] == "pending"
    revise_to_cancellation(scratch)
    confirm_current(scratch)
    assert status.intent_status(scratch)["state"] == "confirmed"
    claim = choices.current_claim(scratch, scratch.store)
    assert status.intent_status(scratch, claim=_changed(claim, "domain"))["state"] == "not confirmed"


# ---- fix pass 9: the confirm command-line tool ------------------------------------------------------------------------


import io  # noqa: E402

from intent import confirm as confirm_cli  # noqa: E402


class FakeTTY(io.StringIO):
    def isatty(self):
        return True


def _run_cli(scratch, typed, *extra, tty=True):
    stdin = (FakeTTY if tty else io.StringIO)(typed)
    out, err = io.StringIO(), io.StringIO()
    code = confirm_cli.run(["--store", str(scratch.store), "--root", str(scratch.root), *extra], stdin, out, err)
    return code, out.getvalue(), err.getvalue()


def test_the_cli_requires_an_explicit_store():
    with pytest.raises(SystemExit) as exc:
        confirm_cli.run(["--root", str(SPIKE)], FakeTTY(""), io.StringIO(), io.StringIO())
    assert exc.value.code == 2


@pytest.mark.parametrize("option", ["--yes", "-y", "--words-file", "--words"])
def test_the_cli_offers_no_way_to_skip_the_prompt_or_read_words_from_a_file(scratch, option):
    with pytest.raises(SystemExit) as exc:
        confirm_cli.run(["--store", str(scratch.store), option, "x"], FakeTTY(""), io.StringIO(), io.StringIO())
    assert exc.value.code == 2
    source = (SPIKE / "intent" / "confirm.py").read_text()
    for banned in ("--yes", "words-file", "words_file", "os.environ", "getenv", "getpass", "git config", "subprocess"):
        assert banned not in source, banned


def test_the_cli_refuses_when_stdin_is_not_a_terminal_and_writes_nothing(scratch):
    code, out, err = _run_cli(scratch, "chief-engineer\nmy words\n\nyes\n", "--identity", "chief-engineer", tty=False)
    assert code != 0 and "not a terminal" in err
    assert not scratch.store.exists()


def test_the_cli_refuses_a_non_designated_identity(scratch):
    code, out, err = _run_cli(scratch, "some words of mine\n\nyes\n", "--identity", "assistant")
    assert code != 0 and "designated" in err
    assert not scratch.store.exists() or store.load_history(scratch.store)[0] == []


def test_the_cli_takes_the_identity_only_from_the_argument_or_the_prompt(scratch, monkeypatch):
    for name in ("USER", "LOGNAME", "GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME", "IDENTITY", "GLASSBOX_IDENTITY"):
        monkeypatch.setenv(name, "chief-engineer")
    code, out, err = _run_cli(scratch, "\nsome words of mine\n\nyes\n")  # the prompt is answered with nothing
    assert code != 0 and not scratch.store.exists()


def test_the_cli_shows_the_claim_statuses_and_label_then_writes_the_typed_words_verbatim(scratch):
    revise_to_cancellation(scratch)
    typed = "Yes, this claim.\n  Indented second line (EXAMPLE, not a user's).\n\nyes\n"
    code, out, err = _run_cli(scratch, typed, "--identity", "chief-engineer")
    assert code == 0, err
    claim = choices.current_claim(scratch, scratch.store)
    assert claim["claim_id"] in out and claim["reflection"]["id"] in out and claim["reflection"]["version"] in out
    assert "0 ≤ x" in out
    for title in labels.STATUS_TITLES.values():
        assert title in out
    assert labels.IDENTITY_CHECK in out and labels.CONFIRM_ACTION in out
    confirmations, _, problems = store.load_history(scratch.store)
    assert problems == [] and len(confirmations) == 1
    assert confirmations[0]["words"] == "Yes, this claim.\n  Indented second line (EXAMPLE, not a user's)."
    assert confirmations[0]["claim"]["claim_id"] == claim["claim_id"]
    assert status.intent_status(scratch)["state"] == "confirmed"


def test_status_json_carries_the_words_time_and_evidence_whenever_intent_reads_confirmed(scratch, tmp_path):
    from intent import run_intent

    revise_to_cancellation(scratch)
    record = confirm_current(scratch, now="2027-01-01T00:00:00+00:00")
    out = tmp_path / "out"
    assert run_intent.main(["--root", str(scratch.root), "--out-dir", str(out)]) == 0
    doc = json.loads((out / "status.json").read_text())
    intent = {s["key"]: s for s in doc["statuses"]}["intent"]
    assert intent["state"] == "confirmed"
    assert intent["confirmed"]["words"] == WORDS
    assert intent["confirmed"]["timestamp"] == "2027-01-01T00:00:00+00:00"
    assert intent["confirmed"]["evidence"] == record["evidence"]
    assert doc["confirm_action"] == labels.CONFIRM_ACTION
    assert {"source": None, "field": "confirm_action", "text": labels.CONFIRM_ACTION} in intent["labels"]
    # and when it is pending, there is no confirmed block to mistake
    empty = tmp_path / "empty"
    shutil.copytree(scratch.root, empty, ignore=shutil.ignore_patterns("store"))
    run_intent.main(["--root", str(empty), "--out-dir", str(tmp_path / "out2")])
    pending = {s["key"]: s for s in json.loads((tmp_path / "out2" / "status.json").read_text())["statuses"]}["intent"]
    assert pending["state"] == "pending" and pending["confirmed"] is None


def test_the_cli_writes_nothing_unless_the_user_types_yes(scratch):
    code, out, err = _run_cli(scratch, "my words\n\nno\n", "--identity", "chief-engineer")
    assert code != 0
    assert not scratch.store.exists() or store.load_history(scratch.store)[0] == []


def test_the_cli_refuses_empty_words(scratch):
    code, out, err = _run_cli(scratch, "\nyes\n", "--identity", "chief-engineer")
    assert code != 0 and not scratch.store.exists()


def test_the_cli_is_not_reachable_from_a_run_target():
    steps = SPIKE.glob("*/steps/*.sh")
    for f in steps:
        assert f.stem != "confirm", f
        assert "confirm.py" not in f.read_text(), f
    assert not (SPIKE.parent.parent / ".github").exists() or "confirm.py" not in "".join(
        p.read_text() for p in (SPIKE.parent.parent / ".github").rglob("*") if p.is_file()
    )
