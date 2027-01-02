# S0/WP26-U0 brief: the `lean-status` v0 contract, its schema, fake and tests

Package S0/WP26 (approved at baaa66c), unit U0, builder role systems-architect, 5 points, its own worktree `S0-WP26-U0` from
dev. Read first, from the branch `S0-WP26-scope` (`git show S0-WP26-scope:<path>`; the scope lands on dev in a later organisation
run): `ops/work-packages/S0/WP26-scope-of-work.md` (R1, R2, R4, R5, R7, R8, R9 and the input requirements), and from dev:
`docs/design/logical-decisions.md` (LD1), `docs/design/capability-map.yaml`, `docs/design/contract-matrix.yaml`, and from the
skeleton: `spikes/walking-skeleton/lean-status/Emit.lean` and `log.md` (the emitter's reply, what it carried that LD1 did not
list), `docs/design/skeleton-findings.md` (F09, F10, F11, F12, F14, F17, F19, F28) once the restore run has landed it on dev
(it may not be there when you start: then read it from the branch `S0-WP7-restore`).

## What to build (all product files; nothing under `spikes/`, `org/`, `ops/`)

1. `docs/design/contracts/lean-status.schema.json` (or the repository's contract-schema convention if one exists: look first),
   the v0 reply and request, as a slice of the lean-status contract, not a second status contract:
   - a `version` on every reply;
   - per claim: `status` (LD1's four members; `no_result` carries a `cause` from a CLOSED list), `floor_items` (each with an LD1
     kind from a closed list and the declaration), Lean's messages verbatim, `export_check` with F09 provenance, the caption
     `the status is of the file's declaration as written` (F14), `binding: "as_written"` and the elaborated statement beside every
     `proved` (T4);
   - a file-level `disposition` the LIBRARY computes (floor items included; it is not "all proved" when any floor item exists; a
     distinct value for that case) so Rust maps only that field to an exit code and aggregates nothing (A3, T10);
   - a reply-level `no_result` with a fixed cause for faults the relay detects (spawn failure, timeout, cancel, malformed output,
     unknown status word, missing or mismatched artefact, declaration absent, unbounded loop or allocation): the closed cause list
     (A4, T9); the floor-kind closed list (sorry, axiom, native_decide, decide +native, partial, implemented_by, extern, unsafe,
     opaque, debug.skipKernelTC, Lean.ofReduceBool, macro-introduced axiom) (T11);
   - the request shape: claim file path, declaration, limits; no field that lets a path start with `-` (T7).
2. `docs/design/contracts/lean-status.md`: one page: what each field means, who produces it (the S2 library; the S2 relay for
   reply-level faults), who consumes it (S1's binary and renderer, as a consumer through S2's relay; S7, S8 as listed), the
   version rule, F12's provisional reading (separate process only, held for the chief engineer's M1 batch).
3. A FAKE: `docs/design/contracts/lean-status-fake/` with one fixture reply per plant of the planted-claims table (R4) and one
   per closed `no_result` cause, each a valid v0 reply, plus a tiny table mapping plant to fixture. The fixtures are what the
   library's real output must equal byte for byte for the same plant (U1 proves it) and what Rust passes through (U2, U3).
4. Tests on both sides, under the tests directory (pick the place the existing contract tests use; follow the repository's test layout; pytest through uv only): (a) every
   fixture validates against the schema; (b) a deliberately invalid reply for each rule above (unknown status word, a `proved`
   without `binding`, floor items present with an all-proved disposition, an unknown cause, a version missing, a path starting
   with `-`) fails validation, each shown failing against a weak schema first; (c) a byte-identity test fixture: the Rust side's
   test (U3) will import the same fixtures; state the file path and the rule in the contract document, do not write Rust here.
5. `docs/design/capability-map.yaml`: the ownership notes only: S1 owns the `glassbox` binary and its renderer; S1 is not a
   listed `lean-status` consumer (it reaches status through S2's relay); keep the file valid under its schema and
   `tests/design` (run them).

## Rules

Test first: show the schema tests failing (no schema, then a weak schema) before the real one and passing after, both outputs
pasted. Do not edit LD1 or any decision record; do not invent fields beyond the scope's R2 and this brief: a field you think is
missing goes in your report as a question, not into the schema. Keep the schema small: a reader of `lean-status.md` sees the
whole contract in one page. Boundaries touched: B1, B11. One fresh reviewer (an architecture-minded reader, not the trust
reviewer) will check the contract against the scope; the ACE's architecture reviewer has seen the scope, not your schema.

Every builder: kill only by a pid you started, never pkill, killall or `-f` patterns; delete only files you created by exact
path, never a glob in a shared directory; use the Edit and Write tools, never shell redirects, heredocs, `cat >>`, `sed -i` or
`mv` into repository files (the shell-write guard refuses them); Python only through `UV_PYTHON_PREFERENCE=only-managed uv
run`, never bare python, python3 or pip; `pytest -n 2`; any fetch (including a PyPI package such as a JSON-schema validator not
already in the repository's lock) needs asking first: use what `pyproject.toml` already provides, and if `jsonschema` is not
there, stop and ask; no Docker needed for this unit; scratch names prefixed `u0-`, checked absent before writing, only under the
session's scratchpad folder; never touch the real lock, queue, spool, `ops/logs` or `~/.glassbox`; never run the real gate. The
repository is public: no secrets, no private or absolute paths, no host or personal names, no AI attribution; product documents
name no model vendor. Commit messages start `S0/WP26-U0:`; commit only when `records.py check; echo rc=$?` (no pipe) shows 0
findings; add exact paths, never `git add -A` (two units have committed run outputs by accident); do not push. End with a
COMPLETE report as the plain text of your final reply sent to the delivery PM with SendMessage: shas, for every check the
sentence a pass certifies, outputs pasted, the questions, and the points you actually spent (for the ACE's gate after U0).
