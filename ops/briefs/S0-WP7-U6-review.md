# S0/WP7-U6 review report: rounds and what each pass certifies

Unit U6 (the real-number claim, the planted claims, the two forms of R8, the planted attempts and the containment checks),
branch `S0-WP7-U6`, builder role lean-engineer. Reviewers: a fresh reviewer and a trust reviewer, each re-checking only the
delta after every fix round. The builder never approved its own work. Final head: see the merge gate's commit of this branch.

## Rounds

| round | head | verdict | what was found or decided |
|---|---|---|---|
| 1 | 6c6761e | sent back by the delivery PM | the breach self-test for a socket or an outside write was not built, and the mount and host-unchanged checks were missing (R8's step text); two plants added from the ACE (symlink and special-file escape, statement rewrite) |
| 2 | ffd6216 | trust PASS under the ACE's ruling; fresh RETURN | statement binding could be bypassed by a `prelude` claim declaring its own `Nat`, `OfNat` and `Eq`; `write_results` followed a symlink at its temporary name; the "changes nothing on the host" PASS lines overstated (`.git` pruned, restored mtime, hard links, stamp in `/tmp`); `cellOk` accepted null and string cells; `mutate.py` refused the unit |
| 2 fix | 67a1e29 | PASS (both) | every constant of the expected term must come from an imported core module; `mktemp` results write; numeric cells; PASS lines reworded; gaps recorded as a finding for U7 |
| 3 | 1f18690 | trust found one more; fresh RETURN on one blocker | the Init-only rule refused every real-number statement (a passing bound step meant nothing for reals); the `temp-link-old` self-test did not run at a high pid as its log said |
| 3 fix | 7d66256 | accepted by the ACE without re-review | allowed module roots `Init` and `Mathlib`, a positive real-number row (red first, then green in both forms); the `temp-link-old` self-test deleted and the log corrected; diff checked by the delivery PM: deletion and wording only; the four steps green |

## What each pass certifies

- `real-plants`: U4's emitter reads each planted claim as the hand-written table says (written before any claim file existed).
  The emitter is blind to casts, quantifier order and junk operations by design; the reflection is U5's.
- `library-process` and its six self-tests: all six figure cells (three shapes, two forms) carry numeric cold, median, min
  and max; the compare reads status, floor items and the export verdict byte for byte; the scan finds no attempt file named in a
  server, pool, worker, image or status source; the separate form opened a built artefact, never the source text; the attempts
  and their stand-ins read as required (reply channel reached in process and blocked in the separate process; interrupt blocked;
  tamper blocked; stand-ins as required); the mounts are exactly the repository and the read-only cache volume.
- `containment-test`: each planted breach (socket, write outside, host write, extra mount, symlink, fifo, results symlink,
  temporary-name link) is noticed by its own check and a no-plant control exits 0.
- `statement-binding`: the checked constant's type is structurally the harness-built `Expr` and every constant of it comes from
  a module whose root is `Init` or `Mathlib`, never the claim's own; the rewrite and prelude plants are refused, the control and
  the real-number row read `proved` in both forms.

## Not certified, stated in the log

The watches are tripwires (`.git` pruned at any depth, hard links, restored mtime, stamp and sentinel in `/tmp`); a `Mathlib`
constant is trusted as the pinned library's; a claim that is adversarial code in the same process is the in-process class; the
tamper witness is printed by the harness but not asserted by its classifier; the `mktemp` time-of-check window and the 0600
mode are recorded; a pid-guessing plant cannot show the old copy-out red reliably in the step.

## Mutation

`org/tools/mutate.py` refused the unit: `mutate: project 'spikes/walking-skeleton/lean-real' must be a folder inside the
worktree, below its top, reached through no symlink, holding a pyproject.toml`. The unit is Lean and shell with no
`pyproject.toml`. By the ACE's ruling, planted inputs that show each check failing stand in for mutation on spike units;
product Lean needs a way to mutate Lean and shell, or a rule that plants replace mutation there. It is a finding for U7.

## Environment

Image `glassbox-skeleton` id sha256:8fc5b4987fc606086f2856c4b803e3698ae45fdd648a46eedbdac8748e4482a6; Lean 4.37.0;
Mathlib b19a33db3379b26e9dd8e640ee93c4f0548fca0a; container network none; Docker VM 6 CPUs and 20,928,319,488 bytes;
linux/arm64 container on a macOS arm64 host.
