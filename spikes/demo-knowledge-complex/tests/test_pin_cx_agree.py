"""The one hand-written definition file KC/Cx.lean is pinned twice (S0/WP25-U10, item D): by the Lean step's gate
(`PIN_CX` in lean/steps/statements.sh) and by the bridge's print (`PINS["KC/Cx.lean"]` in bridge/leanprint.py). Both values
are read here, and must be equal and equal the file's actual SHA-256. Pure test: reads files, no docker.
"""

import hashlib
import re
from pathlib import Path

from bridge import leanprint

SPIKE = Path(__file__).resolve().parents[1]
CX = SPIKE / "lean" / "KC" / "Cx.lean"


def _statements_pin():
    text = (SPIKE / "lean" / "steps" / "statements.sh").read_text()
    found = re.findall(r"^PIN_CX=([0-9a-f]{64})$", text, re.M)
    assert len(found) == 1, found
    return found[0]


def test_the_lean_step_pin_the_bridge_pin_and_the_files_hash_are_one_value():
    actual = hashlib.sha256(CX.read_bytes()).hexdigest()
    lean_side, bridge_side = _statements_pin(), leanprint.PINS["KC/Cx.lean"]
    assert lean_side == bridge_side, (lean_side, bridge_side)
    assert lean_side == actual, (lean_side, actual)
