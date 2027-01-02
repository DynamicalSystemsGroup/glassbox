"""THROWAWAY SPIKE (S0/WP23-U8): two gaps the failure runner found in other units' code. Reported to the PM, not fixed here.

Each test states what recipe section 9 expects and is marked `xfail(strict=True)`: it fails today (that is the finding), and the
day the unit closes the gap it turns into an unexpected pass, which fails the run and says the mark must go. Neither is among the
nine rows of the runner: row 2 injects the hypothesis form (which is caught), row 4 injects the Lean source (which is caught).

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


@pytest.mark.xfail(strict=True, reason="finding F1 (reflect/loader.py, U2; views/open_record.py, U6): the domain-preservation test reads the "
                   "record's hypotheses only. A loader that makes the symbol `Symbol('x', real=True, nonnegative=True)` at ingestion passes "
                   "every existing test and the opening still says `all real numbers` with no assumption added.")
def test_a_nonnegative_assumption_on_the_symbol_at_ingestion_is_refused_by_the_opening(monkeypatch):
    monkeypatch.setattr(loader, "Symbol", partial(loader.Symbol, nonnegative=True))
    assert loader.load_file(RECORD).variables[0].is_nonnegative is True  # the defect is in: the symbol carries the assumption
    opening = open_record.build_open(RECORD, PIN)
    assert opening.get("state") == "not established" and "initial domain was altered" in str(opening.get("cause"))


@pytest.mark.xfail(strict=True, reason="finding F2 (intent/choices.py `_cancellation` and intent/status.py `declaration_formal`, U5): the formal "
                   "status of the corrected claim is looked up by the declaration NAME in the record. A corrected-claim record with its "
                   "hypothesis dropped (resealed, so it loads) that still names `cancellation` reads `established` / `checked by Lean` "
                   "beside 16 `violation` rows; the status is not tied to the statement the record states.")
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
