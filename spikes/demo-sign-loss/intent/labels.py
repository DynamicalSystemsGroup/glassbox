"""THROWAWAY SPIKE (S0/WP23-U5): the labels the demo shows, in one module (U6 imports it).

Wording the reviewers fixed is either a constant here (and the code checks the record carries the same words) or is read
from the record that carries it (`read_label`), never paraphrased: `report.json`'s `caveat`, `replay_semantics` and each
declaration's `p2_note`, `results.json`'s `caveat` and claim status, the round trip's `caveat`, the rows' `evidence_note`.
"""

from __future__ import annotations

# ---- states -----------------------------------------------------------------------------------------------------
ESTABLISHED = "established"
NOT_ESTABLISHED = "not established"  # evidence missing, unreadable, stale or failing: the cause is always given
NO_RESULT = "no result"  # a checker crashed, timed out or did not run: the cause is always given
PENDING = "pending"  # user intent: no confirmation in the store
NOT_CONFIRMED = "not confirmed"  # user intent: a confirmation exists but not for the current claim
CONFIRMED = "confirmed"

# ---- the five statuses, in the order the user interface shows them --------------------------------------------------
STATUS_KEYS = ("formal", "audit", "roundtrip", "simulation", "intent")
STATUS_TITLES = {
    "formal": "formal statement and proof checked",
    "audit": "export audit",
    "roundtrip": "reflection round trip checked",
    "simulation": "simulation agreement",
    "intent": "user intent confirmed",
}

# ---- fixed wording ------------------------------------------------------------------------------------------------
# The unrestricted cancellation is never "proved". results.json's `claims[].status` carries these words; the code requires
# the record to say exactly this and refuses anything else.
REFUTED = "refuted (negation checked)"
CHECKED = "checked by Lean"
# What the confirmation check is (and is not).
IDENTITY_CHECK = "this checks the asserted identity against the configured role; it does not authenticate a person"
# Shown by `confirm.py` with IDENTITY_CHECK, and carried in status.json whenever intent reads "confirmed".
CONFIRM_ACTION = (
    "A confirmation is a file typed by whoever ran `confirm.py` at a terminal. It is not authenticated: the identity is "
    "asserted, a script can be made to look like a terminal, and anyone who can write the store can add a record. Read "
    "the words, time and linked evidence before relying on it."
)
INTENT_PENDING = "pending: no confirmation exists in the store"

# The declarations whose row must carry a `refuted (negation checked)` claim entry in results.json: without one the row
# reads "not established", so the unrestricted claim can never lose its label.
REFUTATION_DECLARATIONS = ("unrestricted_false",)

# The reviewers' labels, verbatim (U6 imports these and never retypes them).
ROUTE_B = (
    "Independently replayed by leanchecker, leanchecker-paranoid and lean4lean from one export whose hash the exporting "
    "container recorded and the host re-checked before each replay. Each named declaration is a member of the export, and "
    "its axioms, read from the export, are within {propext, Classical.choice, Quot.sound}. The replay is all-or-nothing: "
    "one bad declaration fails every row."
)
U1_CLAIMS = (
    "Type structurally equal to the recipe statement, exported in a container that mounts only `Statements.lean`. Closes "
    "the forged olean and `skipKernelTC` holes and the statement-gate and axiom-allowlist holes route (a) left open."
)
# Shown on the U3 rows and wherever the round trip is shown.
U3_THEOREMS = (
    "Replayed and axiom-checked. The statement is compared only with a recompile of the same file, so this shows no "
    "tampering after the source, not that the statement is right. Closes the compiled-module and `#axioms_json` holes."
)
MATHLIB_ROW = "Type equal to an independent export of the pinned Mathlib."
STILL_TRUSTED = (
    "Still trusted: the exporter, the replay kernels, the pinned volume, and statement meaning by constant name. Not "
    "covered: `initialize`-style code in a planted module (U3's P2 demo), the reflector, the compiler, SymPy, the plots "
    "and the user's intent."
)
ROUTE_C = (
    "Evidence only (`formal_checked: false`), never read by the audit. `lake comparator` could not run (no `bwrap`). The "
    "con-leche trial accepted; it is a separate trial, not route (c) and not a product claim."
)
# The rows record's own `evidence_note`, as the one constant; the simulation status refuses a record that words it otherwise.
SIMULATION = (
    "Sample agreement is evidence about this grid of points, never a proof. It does not establish a claim and does not "
    "stand in for Lean's own results; it shows what the reflected expression does at these exact points."
)
# Which label a row's scope in audit/report.json earns.
SCOPE_LABELS = {
    "U1 claim": ("u1_claims", U1_CLAIMS),
    "U3 theorem": ("u3_theorems", U3_THEOREMS),
    "imported Mathlib theorem": ("mathlib_row", MATHLIB_ROW),
}

ROUTE_NAMES = {"a": "route (a): lake env lean on our file", "b": "route (b): independent kernel replay of an export"}

# ---- reading a label from the record that carries it ---------------------------------------------------------------


def read_label(source: str, field: str, value) -> dict:
    """A label as it is shown: the words exactly as the record has them, with where they came from."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{source}: field {field!r} carries no label text")
    return {"source": source, "field": field, "text": value}
