# S0/WP26-U1 brief: the status library (src/lean/GlassboxStatus), from the skeleton's emitter

Package S0/WP26 (T4, the first runnable slice), unit U1, builder role lean-engineer, 5 points, its own worktree `S0-WP26-U1`
from dev. Status: DRAFT, not dispatched until the ACE approves the package scope (ops/work-packages/S0/WP26-scope-of-work.md:
read it first, with R1, R3 and the input requirements F09, F10, F11, F14, F17, F28). The status capability belongs to S2 and
this unit builds it under their ownership, in the paths their module uses; ownership passes to the S2 PM with no rewrite.

## What to build

A Lake package under `src/lean/GlassboxStatus/` (S2's path; its own `lakefile.toml`, the toolchain pinned by the repository's `lean-toolchain`, no
dependency beyond what Lean 4.37.0's own libraries and the pinned Mathlib cache the image provides) with one entry point:
`lake exe glassbox-status <claim-file> <declaration>` that prints ONE JSON reply and exits 0 whenever it produced a reply
(the exit code never carries the status). The reply is the typed status record of LD1 (`docs/design/logical-decisions.md`)
as the skeleton proved it: `claim`, `status` (`proved`, `open`, `failed`, or `no_result` with a cause), `floor_items` (kind,
declaration, detail), Lean's own messages quoted whole, `export_check` (accepted, rejected or no_result, with the route's own
report and the declaration-present condition), `validation_status` fixed to `unconfirmed`, and the note `the status is of the
file's declaration as written` (F14: binding by type is out of scope). Port the logic of
`spikes/walking-skeleton/lean-status/Emit.lean` (about 315 lines) and its recorded rules (`lean-status/log.md`, the sections
"the reply" and "Rules the emitter applies"); COPY and re-author, never import from `spikes/` (nothing under `src/` may
reference a spike). Plain Lean over Lean's own tools: no `syntax`, `macro`, `elab` or tactic in the library (the custom-code
ledger); each file begins with the product header the repository uses (not the throwaway notice).

## Rules that are decisions already (do not relitigate)

- The status is a function of Lean's verdict on the claim alone, never of which process form ran it (F12): the library runs
  the claim as a SEPARATE process and reads Lean's exit and messages and the built artefact. A Lean error on the claim reads
  `failed` with Lean's messages quoted (the counterexample reaches the user that way); a missing, unreadable or changed
  artefact reads `no_result` with the cause (F10). F12 is held for the chief engineer's M1 batch: record this reading in the
  library's README as provisional.
- `proved` with an axiom, `native_decide`, `partial def`, `implemented_by` or `extern` carries the floor item beside the status
  (F11); the status set gets no new member.
- The export check runs as the skeleton's route and its failure or absence is `no_result`, never `proved`.
- Rust holds no meaning and maps no status (F08): the JSON is the only interface; no field depends on the exit code.
- The claim file is code (F17, register line 162): the library is meant to run only inside the container (no network,
  read-only root, dropped capabilities, built by the relay unit's container policy); say so in the README; the library itself never writes
  outside the scratch directory it is given and refuses to follow a link or special file when reading its outputs (F28).

## Test first

Before any library code exists, write the planted-claims table (the file test/expected.txt inside the package; the table of expected outcomes) and the test oracle in
Lean (so no shell or Python code reads a status), then show every test failing, then write the code. Carry over, as tests
with the skeleton's own claim files COPIED into the package's test/claims directory: the smoke claim, the falsified smoke claim (`failed`
with the counterexample quoted), the planted sorry, axiom, constructor sorry, `native_decide`, `partial def`, `implemented_by`,
`extern`, the three trust holes of register line 162 (HoleForge, HoleSkipKernel, HoleForgeReply) reading as the table says,
a claim that is not a claim, an imported declaration, a crash, a hang (time-bounded) and a missing file. Add the ACE's five
plants for every trust review of this path: (1) a symlink, fifo or special file in the container's output; (2) a global
`macro_rules` that rewrites the written statement (the library reports the statement text it actually elaborated; binding by
type is F14's later work: state in the table what the plant reads today); (3) an `abbrev` alias of a theorem (an abbrev or def
gets no status: `not a claim`; a theorem that is an alias reports the real constant's floor items); (4) an `initialize` block;
(5) an axiom claim and an axiom use. Each plant is shown failing against a weak version first. Real-number claim: one
Mathlib claim (`∀ x : ℝ, x = x` style) reads `proved` through the same path.

## Done when

`lake build` and the library's tests pass inside the container on linux/arm64 (the amd64 run is U4's and CI's); each test shown
failing first and passing after, outputs pasted; the reply for every planted claim equals the table; no file under `src/`
mentions `spikes/`; README of the library states the reading of F12, the container requirement and what is not bound (F14).
Until U6's product image exists run the tests on the existing spike image (a temporary, recorded dependency, not an import);
the Mathlib cache is read-only from the volume; you never fetch (no `lake update`, no network): a dependency you need that is
not in the image means stop and ask.

## Review

One fresh reviewer and one trust reviewer (this unit touches B1, B7, B13). The trust reviewer is sent this brief, the five
plants, F12/F14/F17 and register line 162 and must answer: can any input make the reply say `proved` for a claim Lean did not
check, or hide a floor item, or make a missing result read as a status. A check that can pass vacuously or with wrong polarity
is a blocker, not a known limit. Reviewers mutate only through `org/tools/mutate.py` (a Lean unit has no pyproject: record the
refusal text and rely on the planted inputs, as the skeleton did; product code needs the tool's Lean profile if it exists by
then: ask).

## Rules for every builder

Kill only by a pid you started; never pkill, killall or `-f` patterns. Delete only files you created, by exact path; never a
glob in a shared directory. Use the Edit and Write tools, not `sed -i`, `cat >>`, heredocs or shell splices (the shell-write
guard refuses them). No bare python, python3 or pip; Python only through `UV_PYTHON_PREFERENCE=only-managed uv run`. Docker:
only `glassbox-` prefixed objects, no prune, no `--privileged`, one heavy container at a time, every load time-bounded with a
trap that kills its children, pids recorded; one container run at a time. Scratch names are prefixed `u1-` and checked absent
before writing, only under the session's scratchpad folder. Never touch the real lock, queue, spool, `ops/logs` or
`~/.glassbox`; never run the real gate. The repository is public: no secrets, no private paths, no host or personal names,
no AI attribution; product documents name no model vendor. Commit messages start `S0/WP26-U1:`; commit only when
`records.py check; echo rc=$?` (no pipe) shows 0 findings (its `prose-missing-path` rule: do not mention a not-yet-existing
path in backticks in prose). Do not push. Never `git add -A` over untracked run output: add exact paths (two units have committed
run outputs by accident). End with a COMPLETE report: shas, for every check the sentence a pass certifies, outputs pasted, each
plant shown failing, the exact environment (image digest, toolchain, Mathlib revision, architecture, docker CPUs and memory).
