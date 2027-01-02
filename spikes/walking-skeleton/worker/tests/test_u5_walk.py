"""THROWAWAY SPIKE (S0/WP7-U5): the walk over a worker, with fake workers and the real worker on hand-built exports. Every frame of any id or type is read; each request must get exactly its answer."""

import json
import sys
from pathlib import Path

import pytest
from checks import cli, plants

WALK = Path(__file__).resolve().parent.parent / "test" / "planted" / "walk"


def _requests():
    export = plants.export_shadow().decode()
    good = json.dumps({"declaration": ["claim", "main"], "export": export})
    bad = [
        "this is not json",
        json.dumps({"declaration": "no_such_declaration", "export": export}),
        json.dumps({"declaration": "x", "export_path": "/no/such/file.ndjson"}),
        json.dumps({"declaration": "x"}),
    ]
    return [(good, "reply"), (good, "reply")] + [(b, "error") for b in bad]


def test_the_real_worker_passes_its_walk():
    fails, replies, errors = cli.walk([sys.executable, "-m", "gb_worker.worker"], _requests(), drain=0.3)
    assert fails == [], fails
    assert (replies, errors) == (2, 4)


def test_a_binder_named_confirmed_is_a_legitimate_reply():
    b = plants.ExportBuilder()
    b.inductive("Real")
    real = b.const("Real")
    b.thm(("t",), b.pi("confirmed", real, b.app(b.const("Eq"), real, b.bvar(0), b.bvar(0))))
    req = json.dumps({"declaration": "t", "export": b.data().decode()})
    fails, replies, _ = cli.walk([sys.executable, "-m", "gb_worker.worker"], [(req, "reply")], drain=0.2)
    assert fails == [] and replies == 1


@pytest.mark.parametrize(
    "worker,text",
    [
        ("worker_omits_second.py", "meaning.confirmation is None"),
        ("worker_errors_on_claims.py", "expected a reply, got an error"),
        ("worker_replies_once.py", "expected a reply, got an error"),
        ("worker_stray_confirmed.py", "stray frame"),
    ],
)
def test_planted_workers_are_refused_for_their_reason(worker, text):
    fails, _, _ = cli.walk([sys.executable, str(WALK / worker)], _requests(), drain=0.3)
    assert fails, f"{worker} passed the walk"
    assert any(text in f for f in fails), fails


@pytest.mark.parametrize(
    "worker",
    ["worker_late_stray.py", "worker_eof_frame.py", "worker_duplicate_reply.py", "worker_late_after_eof.py", "worker_late_after_eof_thread.py"],
)
def test_a_frame_after_the_last_answer_is_refused(worker):
    """Only one request, so nothing follows the answer except the linger after the last request: a frame at 1 s, at EOF, or a duplicate must still be read."""
    fails, _, _ = cli.walk([sys.executable, str(WALK / worker)], _requests()[:1], drain=0.2)
    assert any("stray frame" in f for f in fails), (worker, fails)


def test_a_late_frame_during_a_later_request_is_refused():
    fails, _, _ = cli.walk([sys.executable, str(WALK / "worker_late_stray.py")], _requests(), drain=0.2)
    assert any("stray frame" in f for f in fails), fails


def test_a_worker_that_answers_a_bad_request_with_a_reply_is_refused():
    worker = WALK / "worker_stray_confirmed.py"  # any worker that replies to everything
    fails, _, _ = cli.walk([sys.executable, str(worker)], [("this is not json", "error")], drain=0.2)
    assert any("expected an error, got a reply" in f for f in fails), fails


def test_a_silent_worker_is_a_failure(tmp_path):
    silent = tmp_path / "silent.py"
    silent.write_text("import sys\nfor _ in sys.stdin:\n    pass\n")
    fails, _, _ = cli.walk([sys.executable, str(silent)], [("x", "reply")], drain=0.1, timeout=1.0)
    assert any("no answer" in f for f in fails), fails
