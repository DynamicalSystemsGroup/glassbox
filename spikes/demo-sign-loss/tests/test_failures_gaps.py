"""THROWAWAY SPIKE (S0/WP23-U8): two gaps the failure runner found in other units' code, now closed.

F1 (a nonnegative symbol at ingestion) was fixed by U11 and F2 (the corrected claim keyed by declaration name) by U10. Each test
states what recipe section 9 expects. Both were first marked `xfail(strict=True)` while the gap was open; the marks were removed
when the units landed, so these are plain passing tests that would fail if either gap reopened. Neither is among the nine rows of
the runner: row 2 injects the literal and hypothesis forms (both refused), row 4 injects the Lean source (which is caught).

Run: UV_PYTHON_PREFERENCE=only-managed uv run --offline --project spikes/demo-sign-loss pytest spikes/demo-sign-loss/tests/test_failures_gaps.py
"""

import json
import pathlib
import sys
from functools import partial

import pytest

SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (SPIKE, SPIKE / "reflect"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import loader  # noqa: E402
from failures import rows  # noqa: E402
from intent import choices, labels, status  # noqa: E402
from views import open_record  # noqa: E402

RECORD = SPIKE / "reflect" / "out" / "reflection.json"
PIN = SPIKE / "lean" / "captures" / "source-pin.txt"


def test_a_nonnegative_assumption_on_the_symbol_at_ingestion_is_refused_by_the_opening(monkeypatch):
    monkeypatch.setattr(loader, "Symbol", partial(loader.Symbol, nonnegative=True))
    assert loader.Symbol("x", real=True).is_nonnegative is True  # the defect is in: the symbol made at ingestion carries the assumption
    opening = open_record.build_open(RECORD, PIN)
    assert opening.get("state") == "not established" and "initial domain was altered" in str(opening.get("cause"))


def test_a_corrected_claim_record_without_its_hypothesis_gets_no_established_formal_status(tmp_path):
    rows.copy_evidence(tmp_path)  # every record the statuses read, so the audit is fresh and only the record below differs
    assert status.Paths.under(tmp_path) and choices.choose(status.Paths.under(tmp_path), "cancellation")["formal"]["state"] == labels.ESTABLISHED
    path = tmp_path / "reflect/out/cancellation.json"
    record = json.loads(path.read_text())
    record["hypotheses"] = []
    path.write_text(json.dumps(loader.seal(record)))
    got = choices.choose(status.Paths.under(tmp_path), "cancellation")
    assert got["claim"]["hypotheses"] == []  # the defect is in: the corrected claim is the unrestricted one
    assert got["formal"]["state"] != labels.ESTABLISHED
