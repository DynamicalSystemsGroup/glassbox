# S0/WP26-U1 brief: the status library (src/lean/GlassboxStatus), from the skeleton's emitter

Package S0/WP26 (approved at baaa66c), unit U1, builder role lean-engineer, 8 points, own worktree `S0-WP26-U1` from dev after
U0's commit has landed there (the fake and the schema are your interface; if U0 is not on dev yet, branch from the branch
`S0-WP26-U0`). Read first: the scope (`git show S0-WP26-scope:ops/work-packages/S0/WP26-scope-of-work.md`, R1, R3, R4, R5 and the
input requirements F09, F10, F11, F12, F14, F17, F19, F28), the contract `docs/design/contracts/lean-status.md` with its schema
and fake, LD1 (`docs/design/logical-decisions.md`), the skeleton's emitter `spikes/walking-skeleton/lean-status/Emit.lean`
and its `log.md`, WP25's kernel-replay route in `spikes/demo-knowledge-complex/audit/` (route (b): leanchecker replaying the
export in a fresh process). The status capability belongs to S2: you build it in S2's path under their ownership.

## What to build

A Lake package under `src/lean/GlassboxStatus/` (its own `lakefile.toml`, the toolchain pinned by the repository's
`lean-toolchain`, nothing beyond Lean 4.37.0's own libraries and the pinned Mathlib cache the image provides) with one entry
point `lake exe glassbox-status <claim-file> <declaration>` that prints ONE reply in the contract's canonical form (compact JSON,
keys sorted, one trailing LF) and exits 0 whenever it produced a reply. For every plant of the fake the reply equals the fake's
fixture byte for byte; where you believe a fixture is wrong, fix it by agreement with me (report it), never silently.

Port and re-author, never import, the emitter's logic (copy the claim files you need into your test directory; nothing under
`src/` mentions `spikes/`). Plain Lean over Lean's own tools: no `syntax`, `macro`, `elab` or tactic in the library.

## Decisions already made (do not relitigate)

- The library computes the file-level `disposition` itself (worst status wins: no_result, failed, open, proved_with_floor_items,
  all_proved). Rust never aggregates. (A3, T10)
- The verdict comes from leanchecker replaying the export in a FRESH process the claim code never ran in (WP25 route (b); reuse
  what it proved), never from a stream the claim process holds. Status is a function of Lean's verdict on the claim alone, never
  of the process form (F12, held for the chief engineer's M1 batch: record this as provisional in the README). A missing or
  tampered artefact is `no_result` (F10). Generated-name detection fails loudly when the Lean version changes; record the
  pin. (R3, T1, T2, T14)
- Every `proved` carries `binding: "as_written"` and the elaborated statement beside it, and the F14 caption. (R5, T4)
- Floor items: the closed list of the contract, each with a plant; no floor item reads plain `proved`; the unlisted kinds and
  F19's Init/Std/Lean blind spot are stated in the README as a known hole. (R4, T11)
- The claim file is code (F17): the library runs only inside the container built by U2's policy; the README says so. It writes
  only inside the scratch directory it is given, and refuses to follow a link or special file when reading outputs (F28).

## Test first

Write the planted-claims table (R4: one row per plant with expected status, floor items and message text; the file test/expected.txt
inside the package, and the oracle in Lean so no shell or Python code reads a status) before any library code, show every row
failing, then write the code. Plants: the skeleton's (smoke, falsified smoke with the counterexample quoted, sorry, axiom,
constructor sorry, native_decide, partial def, implemented_by, extern, the three trust holes of register line 162, not a claim,
an imported declaration, crash, hang time-bounded, missing file), the ACE's five (a symlink/fifo/special file in the output;
a global `macro_rules` rewriting the statement; an `abbrev` alias of a theorem; an `initialize` block; an axiom claim or use),
T1's forged .olean via `elab`/`run_cmd` (reads `no_result` or rejected, never `proved`), T2's forged typed reply on stdout and
fd 1 and the interrupt case (Lean issue 17691, `no_result` from the declaration-presence guard), T4's `macro_rules`-to-`True`
and `prelude` redefinition (`proved` with the elaborated statement shown), one plant per floor kind, and one real Mathlib claim.
Each plant is shown failing against a weak version first. Until U6's image exists run on the existing spike image (a temporary,
recorded dependency); you never fetch (no `lake update`, no network); a dependency not in the image means stop and ask.

## Done when

`lake build` and the tests pass in the container on linux/arm64 (CI and U4 do amd64); every reply equals its fixture; outputs
pasted; README states F12's reading, the container requirement, the binding caption, the known hole.

## Review

One fresh reviewer and one trust reviewer (B1, B7, B13). The trust reviewer must answer: can any input make the reply say
`proved` for a claim Lean did not check, hide a floor item, or make a missing result read as a status; it also covers B13 beyond
the table (row B13-beyond-planted). A check that can pass vacuously or with wrong polarity is a blocker. Reviewers mutate only
through `org/tools/mutate.py` (pytest only; a Lean unit relies on planted inputs: record the tool's exact refusal).

## Rules for every builder

Kill only by a pid you started; never pkill, killall or `-f` patterns. Delete only files you created, by exact path; never a
glob in a shared directory. Use Edit and Write, never shell redirects, heredocs, `cat >>`, `sed -i` or `mv` into repository files
(refused by the guard). Python only through `UV_PYTHON_PREFERENCE=only-managed uv run`. Docker: only `glassbox-` prefixed
objects, no prune, no `--privileged`, one heavy container at a time, every load time-bounded with a trap that kills its
children, pids recorded. Scratch names prefixed `u1-`, checked absent before writing, only under the session's scratchpad
folder. Never touch the real lock, queue, spool, `ops/logs` or `~/.glassbox`; never run the real gate. Any fetch, including a
package, needs asking first. The repository is public: no secrets, no private or absolute paths, no host or personal names, no
AI attribution; product documents name no model vendor. Commit messages start `S0/WP26-U1:`; commit only when
`records.py check; echo rc=$?` (no pipe) shows 0 findings; add exact paths, never `git add -A`; do not push. End with a COMPLETE
report as the plain text of your final reply via SendMessage to the delivery PM: shas, for every check the sentence a pass
certifies, outputs pasted, each plant shown failing, the exact environment (image digest, toolchain, Mathlib revision,
architecture, docker CPUs and memory), questions, and the points actually spent.
