## S0/WP25-U2b: the gate checks provenance, not only names

The hole (found by the skeleton's trust reviewer against a `prelude` claim file) existed on 78aba68. The gate compared
`ci.type == ty`, and `Expr` equality compares constant names only, so a `KC/Claims.lean` that declared its own `Eq`, `Int`,
`OfNat`, `instOfNat`, `KC.euler`, `KC.Data.Clean.cx` (and `KC.WellFormed`) under the harness's names was accepted. Two plants
were accepted on 78aba68: a `prelude` file proving `KC.euler cx = 1` with its own `Eq.mk : forall a b, Eq a b` (clean_euler
"accepted", axiom list empty), and a file that imports nothing of ours with `KC.WellFormed := True` (clean_wellFormed
"accepted").

Fix (all in `lean/steps/`; the gate still imports only `Lean`):
- Provenance: for every constant of the harness's Expr and of each declared type, `env.getModuleIdxFor?` must resolve to
  `Init*`, `Mathlib*`, `KC.Cx`, `KC.Basic` or `KC.Data.*`, never `KC.Claims`. The gate prints `PROV <claim> ok|bad <const>@<module>`.
- Header: the claim module's own import list (module data `imports`) must equal, as a set, `Init KC.Basic KC.Data.Clean
  KC.Data.OpenTriangle KC.Data.Degenerate` (`prelude` lists no `Init`: refused). No loaded module under `KC.` may be unexpected,
  and a `KC.Data.*` module may import only `Init` and `KC.Cx`. The gate prints `HEADER ok|bad`. (The Mathlib closure, including
  Batteries and Lean modules, is not listed: it comes from the read-only volume.)
- Hash pins: `PIN_CX` (the value `bridge/leanprint.py` pins, a116c28f...) and `PIN_BASIC` (3d7761d7...) are checked by the
  host before the container starts and again after it exits; a mismatch or a symlink refuses every claim, and no container runs.
  `KC_PIN_BASIC` overrides the Basic pin for the test only (it edits Basic.lean on purpose); the host is trusted.
- Why not a cleaner check: comparing `ci.type` with an Expr whose constants are resolved by module would need the harness to
  know each constant's home module by hand; the module check above gives the same guarantee from Lean's own environment.

Tests (`test_lean.sh`), each failing on 78aba68 and passing now: the `prelude` plant, the own-`KC.WellFormed` plant, an extra
import, each pin equals its file's hash, `PIN_CX` equals the bridge's value, changed `KC/Cx.lean` and `KC/Basic.lean` are refused
with no container. The plants also check that the gate's own `PROV` line names `Eq@KC.Claims` and `KC.WellFormed@KC.Claims`.
No real route for the `KC.Data.Degenerate.cx'` shadow: a new name changes no compared constant, and re-declaring a real name under
the real imports is a duplicate-declaration error at compile time.

`CERTIFIES` and `CAVEAT` say what is now checked. P2 (a claim file forging the container's output, or a forged .olean) stays open
for route (b). The data modules are not hash-pinned (the emitter writes them).

Capture hashes: only `captures/gate-output.jsonl` changed (07274dc2... to f01639d7..., new HEADER and PROV lines);
`declarations.txt`, `axioms.txt` (7a2c2be1..., 6e001329...) and the empty `build-output.jsonl` are byte-identical.
`captures/results.json` changed for a real reason (unit label, CERTIFIES, CAVEAT, new gate-output hash).
