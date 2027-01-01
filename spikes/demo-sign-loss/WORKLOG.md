# S0/WP23 worklog: where did the sign go?

Append-only. The PM writes it. Register lines are the ACE's, not kept here.

## 2027-01-01

- PM session started by the ACE. The branch was reset to `origin/dev` at 44880f6, a clean worktree with nothing lost.
- Read the recipe `glassbox-tall-demo-recipe-sign-loss.md` (10329 bytes) and the prototype bundle
  `glassbox-sign-loss-test-case.zip` in full. The zip holds 22 files, unzipped into an empty scratch directory outside the
  repository. It is prototype evidence only, and no result is inherited from it.
- Bundle hashes (SHA-256): zip member `sqrt-audited-export.ndjson.gz` is
  b145c5504b0601ff7f98d3837e79ce86c554ac4cc5802ef5a88e94329b8b1474 (7.4 MB, not committed). Its manifest names the
  uncompressed `demo.ndjson` at 3fe1e7c5189b0756889c245e7aed4e6fa4fb51c99d762f4117f34b4c512c3566.
- Environment check: the image `glassbox-skeleton` is sha256:8fc5b4987fc6… on arm64, with the volume
  `glassbox-skeleton-mathlib`. The walking skeleton's lake-manifest pins Mathlib at b19a33db3379b26e9dd8e640ee93c4f0548fca0a
  on Lean v4.37.0, which matches the recipe. The image contains `leanchecker` and `lean4lean`. `bwrap` is absent,
  and no `lean4export` binary turned up at the first look.
- Scope drafting was dispatched to a scope-writer. Nothing is built before the ACE approves.
- The scope-writer delivered `SCOPE.md`: 8 goals, 21 requirements, units U0 to U9 at 29 points, and 5 open decisions
  (about 99k tokens). The PM checked it against `org/SCOPES.md` §4. It has purpose, goals and non-goals, deliverables
  at paths, a runnable `verified_by` and a `validated_by` per requirement, a blast zone, a team with its reason and the
  factoring. All 23 trace ids exist in `org/missions/1/mission.yaml`. Over caps: 29 points against 21, and 24 hours
  against the 8-hour spike box, is open decision 2. The draft was committed on the branch.
- Correction: the PM's first report went to the chief engineer instead of the ACE, and he pointed that out. The PM
  settled open decisions 1, 3, 4 and 5 itself: five statuses (the recipe is the specification), the id DEMO-1 until the
  register assigns one, export-tool need raised only if U0 finds none, intent pending. Only the cap waiver (decision 2)
  went to the ACE, with the scope.
- The ACE approved (on ff346e1 and c1f7a8a). Its rulings are in SCOPE.md and the id is S0/WP23. It waived the caps and
  set the order: the trust spine (U0 to U3 and U7) first, then a stop and report if that trust work fails.
- Machine: 32 orphaned `yes` processes (not ours, left alone) drove the load to about 130. U1 waited on a background
  watcher until the load was below 20.
- U0 (researcher, 2 pts, about 74k tokens) was built. `leanexport` 3.1.0 is present, so route (b) needs no download.
  `bwrap` is absent, so `lake comparator` and `lake check` cannot start. `con-leche --compare` exists as a direct
  comparator. U0 was sent to a fresh reviewer.
- U1 (lean-engineer, 2 pts) started in parallel, on disjoint files (`lean/`).
- U0 review: PASS from a fresh reviewer with no push-back. The reviewer reran `test_env.sh` (8/8) and `run.sh env`
  (exit 0), checked that each plant fails for its stated reason, and spot-checked tools in its own container. U0 was
  committed and realized 2 pts. PM call for U7: route (c) is recorded as `lake comparator` could not run (no bwrap,
  and no `--inadvisably-no-sandbox`). `con-leche --compare` runs as a separately labelled direct-tool trial, evidence
  only, never in place of route (c).
- U1 (about 73k tokens) was built and `test_lean.sh` passed 30 checks. Route (a) accepted all three claims in 3 s.
  The unrestricted claim was rejected with Lean's type mismatch error. The captured type is
  `∀ (x : ℝ), √(x ^ 2) = |x|`, with axioms propext, Classical.choice and Quot.sound. One P2-flagged read-only
  `#eval` captures the constants. U1 was sent to a fresh reviewer.
- U2 (lean-engineer covering the Python half, 5 pts) was started in parallel. The reflector sits at
  `reflect/lean/Reflect.lean`, not under `lean/`, so U2 and U1 have disjoint files (the PM's layout call).
- U1 review: PUSH-BACK 1 of 2. Blocking: `lean-negative` accepted an import error as the rejection of the claim, so the
  error must sit in the claim's span. Also: coded `error(...)` lines were misread as a crash (it failed safe), and the
  pin capture had a hard-coded exit code and no route. Sent back to the builder.
- U1 fixes (41 checks passing, about 93k tokens cumulative). Re-review by a new fresh reviewer: PUSH-BACK 2 of 2, same
  class. The span ended only at the next `theorem`, so `sorry` plus a failing trailing `example` gave a false
  "rejected". It went to the ACE under protocol §7, with the recommended structural fix: a fixed template for the
  negative check, and per-declaration verdicts from Lean's own `--json` positions and declaration ranges, not text
  spans. That fix started as a PM-directed defect fix. A third push-back stops U1.
- ACE ruling on U1: do (b). (a) answered the wrong question: a failed proof never shows the claim false. R3 now rests on
  a checked proof of the negation, `unrestricted_false` (route a, replayed in U7), with status "refuted (negation
  checked)". The template attempt stays as a labelled secondary display. R3 in SCOPE.md was amended within the
  approval, and the builder redirected.
