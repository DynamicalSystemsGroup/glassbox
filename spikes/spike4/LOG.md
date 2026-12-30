# Spike 4 log: driving Lean from Rust (throwaway)

Question: what do we give up if the Rust orchestrator drives Lean directly instead of
through the Python drivers (LeanInteract, leanclient, lean-lsp-mcp, PyPantograph,
Kimina)? Method: two research passes over the tools' source and issue trackers, plus
a Rust driver for the REPL and a Lean Beam probe, both inside the spike image with
spike 2's Mathlib volume (`mlvol`, Lean v4.37.0).

## Rust driver for the REPL (`driver/src/main.rs`, ~110 lines, std + serde_json)

Header `import Mathlib.Tactic.Ring` + `Mathlib.Data.Real.Basic` (runs 1–3, warm or cold cache):
| Step | Result |
|---|---|
| import header | 13.0 s cold, 4.5–7.5 s warm |
| theorem over ℝ by `ring` on env 0 | 0.2 s |
| false claim | 0.01 s, error returned as data |
| `sorry` → proof state, then `omega` | 0.01 s, `proofStatus: Completed` |
| a second tactic on the **same** proof state | works (branching is free) |
| InfoTree + `allTactics` on a 2-step proof | 2.3 KB, 2 tactics |
| pickle env, unpickle in a fresh process | 3–4 s instead of re-importing |
| `#eval` of a non-terminating function | **no return**: driver timeout at 5 s, kill, respawn + re-import 2–3 s |
| elaboration with `maxHeartbeats 300` | Lean stops it itself (deterministic timeout message) |
| malformed JSON on stdin | REPL **wedges** (no reply, does not exit): must be killed |
| three REPLs on one header | RSS ~680 MB each but **PSS ~160 MB** each: `.olean` pages are shared |

Also: Lean refused `2^200000` by `exponentiation.threshold` without running away.

## Lean Beam probe

`lean-beam`, `lean-beam-mcp`, `beam-daemon` and the LSP plugin
(`lib/lean-beam/libbeam_Beam_LSP.so`) ship in the pinned v4.37.0 toolchain. With
`lean-beam serve` running: `sync` elaborated a Mathlib file; `run-at … omega` returned
`success: true, goals: []` without editing the file; `run-at … simp` returned
`success: false` with the goal as structured JSON (hypotheses and target separately);
`goals before` worked. Beta; handles pre-stable.

## Research findings (sources in the two agents' notes, scratchpad drivers-a/, drivers-b/)

- Every Lean driver protocol (REPL, Pantograph, LSP and its RPC, Beam's LSP requests
  and MCP, Loogle's CLI) is implemented in Lean and is language-agnostic. The Python
  tools are clients; none needs a Python-only library.
- What they add is client policy, ~4–6k lines in total for a Rust equivalent: REPL
  pool keyed by import header, memory recycling (envs are never freed, repl#77),
  timeouts with process-group kill, replay after crashes, LSP freshness barrier
  (`waitForDiagnostics`), UTF-16 columns, crashed-worker revival, RPC keepalive,
  `#print axioms` classification, search integrations.
- The Python tools do not support v4.37 either: LeanInteract's REPL fork reaches
  v4.36.0-rc2, Pantograph v4.35.0. Upstream REPL has a v4.37.0 tag.
- Rust prior art is thin: no mature Rust Lean driver. `async-lsp` (client + server)
  and `rmcp` (official MCP SDK, client + server) are mature. Rust git libraries lack
  bundles and serving: shell out to `git`.
- Lessons that bind any driver: memory grows in long-lived REPLs; REPL and Pantograph
  tactic modes have accepted wrong proofs (a whole-file check plus `#print axioms` is
  mandatory); failed imports can be cached as a broken header; timed-out processes
  must be killed as a group; an empty reply can mean OOM.
