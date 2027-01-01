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
- U2 (about 129k tokens) was built. The reflector record comes from the `pp.explicit` type (the same bytes as U1's
  capture), is byte-identical across two runs, and reports four unsupported fixtures by construct. The loader builds
  from the tree, with no sympify, and its guards raise. Tests: `test_reflect.sh` all pass, pytest 21 passed.
  `uv lock --offline` worked. A known limit: instance arguments are not checked. U2 went to a fresh reviewer and the
  trust-reviewer in parallel.
- U2 reviews: PUSH-BACK 1. The fresh reviewer found the guard checks top-level heads only, so an inner pow collapse got
  through; it also flagged degenerate relations and numeral types. The trust-reviewer found:
  - five bogus-instance declarations reflected as standard operations, because instances are unchecked;
  - shadowed binders merge, so a false claim loads as true;
  - the trust string and origin labels are short, and the hash covers the printed type only;
  - a confirmed P2 forgery, via a second `elab_rules`, plus the reflector source sitting in the writable mount.

  All nine items went to the builder as one list. The PM fixed the stale test-file name in R8 of SCOPE.md. Carried to
  U3: an instance-mismatch plant; the imported side by reference, with no simp or unfold on instances; read `srepr`
  structure; never doit, simplify or subs before compiling.
- U1 rework per the ACE's ruling (about 148k tokens cumulative). `SignLoss/Refutation.lean` proves `unrestricted_false`
  with axioms propext, Classical.choice and Quot.sound. Verdicts now come from `lean --json` positions and the
  declaration ranges Lean reports. The attempt is a template, labelled `kind: attempt`. 75 checks pass. Sent to a
  third fresh review. A push-back now stops U1 and goes to the ACE.
- U1 review 3: PUSH-BACK 3, with two blocking items. The "refuted" gate never checks the statement: a planted `True`
  passed. It refuses only `sorryAx`: a planted `axiom cheat : False` passed. Non-blocking: a false rejection at the end
  column, a multi-line `import.txt` hook, and no `axiom` in the refusal list. U1 is STOPPED and went to the ACE with a
  recommendation: a type check against a statement the step owns, an axiom allowlist, then a trust-reviewer for the
  final review. U2 continues its rework, because it is independent of the gate.
- The ACE reports that PR #2 is merged to main. WP23 stays on its branch until acceptance. The PM answered the ACE's
  debrief: why the first turn asked the chief engineer, and the brief lines learned from U1's push-backs, which are to
  state what exit 0 certifies, bind by type, use an axiom allowlist, use structured output, and list the plants up
  front. From now on, builder briefs carry those lines.
- U2 rework (about 199k tokens cumulative), reported done:
  - `checkInst` compares each instance by `isDefEq` with the synthesised standard Real instance.
  - Shadowed and non-plain binders are unsupported.
  - Labels: the new trust string and an `origin` field.
  - Binding: `record_sha256`, verified by the loader.
  - Whole-tree guard in the loader.
  - `reflect/` is mounted read-only.
  - Tests: 13 records, byte-identical on two runs; `test_reflect.sh` all pass; pytest 40 passed.

  U2 went to a second fresh review and a fresh trust-reviewer in parallel.
- The ACE resumed U1 as a design correction, not a fourth failure. Its conditions:
  - a step-generated statement file, importing the claims;
  - an axiom allowlist drawn from CollectAxioms as JSON, for all four declarations;
  - the remaining P2 forgery hole labelled, and closed only by U7;
  - the final review by the trust-reviewer, with every earlier plant plus the wrong-type and extra-axiom rows standing.

  A trust-reviewer push-back goes back to the ACE. The builder was rebriefed, with "what a pass certifies" stated first.
- U2 second fresh review: PASS, no blocking items. The reviewer reran the tests: all pass, 40 pytest, identical hashes
  across runs. 14 of 15 planted collapses were caught; the 15th, a resealed tampered tree, loads by design and the
  docs say so. The multiset comparison cannot cross-accept wrong trees. Non-blocking:
  - the quantifier is not validated;
  - hypotheses are not required to be relations;
  - `load(None)` raises TypeError;
  - a trust-reviewer scratch directory is in `reflect/`.

  The commit waits on the trust-reviewer.
- U2 trust re-review: RETURN, PUSH-BACK 2, same class (instances), with two blocking items.
  - `checkInst`'s reference is `synthInstance?` in a process that imports the claim file. An ordinary `instance` line
    (priority 2000 Mul, a bogus LE, a local instance) poisons it, so `x*x = 0` reflects as standard.
  - `originOf`'s prefix match labelled `MathlibEvil` as pinned Mathlib.

  It went to the ACE under §7, with a recommendation. The fix started:
  - split runs, so the primary record is made without the claim file loaded;
  - fixed, named instance references, plus a module check on instance constants;
  - origin by exact module identity;
  - the reviewer's fixtures kept as standing rows.

  A third return stops U2.
- U1 design correction built. The tests went 20 failing first, then 104 passing:
  - a generated statements gate per module;
  - a CollectAxioms JSON allowlist;
  - the caveat field;
  - end-column attribution;
  - a single-line import hook;
  - a wider refusal list.

  All four declarations are accepted with statement_check "matched" and the standard three axioms. It went to the
  trust-reviewer for the final review, with 12 standing plants.
- The ACE approved U2's second fix plan and added a requirement: the primary record lists its loaded modules, with a
  hash and the modules outside core and Mathlib, and U3 checks that list. The builder was told. Standing rule from the
  ACE: every builder brief carries pm.md's new unit-brief lines (the sentence a pass certifies, binding by type,
  allow-lists, structured output, plants first).
- U2 rework 2 is built (about 250k+ tokens cumulative).
  - Split runs: the primary record imports only the reflector and Mathlib. Its only module outside core and Mathlib
    is `Reflect`, and it lists 4051 loaded modules.
  - Instances are checked against fixed named references, with a module-location check.
  - The five poison fixtures are refused, and MathlibEvil is labelled "unknown module (code)".
  - Tests: `test_reflect.sh` 106 pass, pytest 56.
  - Gap: the numeral branch for 2 and above is untested.

  It went to a fresh trust-reviewer for the final review. A return stops U2.
- U1 final trust review: RETURN on one blocking item. All 12 standing plants hold. But the gate imports the claim
  module, so a claim's `macro_rules` (A1) or a bogus `instance : LE ℝ` (A2) changes the statement's meaning and it
  still "matches". The caveat naming only elaborator code is therefore untrue. A3, a kernel bypass via
  `debug.skipKernelTC`, is the expected P2 case. U1 is STOPPED and went to the ACE. The recommendation is the same cut
  as U2: elaborate the statements with Mathlib only, require a byte-identical `pp.explicit` type match plus the
  existing example check and the allowlist, keep A1 and A2 as standing plants, widen the caveat, and mount
  `inside/` and `steps/` read-only.
- ACE: the stronger gate is approved, but the comparison is structural, not pretty-printed strings, because the
  claim's own unexpanders can fake the print-out. The trusted statements are elaborated with Mathlib only, and both
  sides go to a canonical form with no notation (leanexport NDJSON, or a serializer that never imports the claim).
  Acceptance needs structural equality, the example check and the allowlist. A1, A2 and a new A4 (an unexpander) are
  standing plants. This is U1's fourth return; one more moves the gate into U7. The builder was briefed with the
  new pm.md lines.
- U2 final trust review: PASS, no blocking items. Every standing plant holds. The reviewer's attacks:
  - The numeral branch for 2 and above was exercised. It accepts standard numerals and refuses five bogus OfNat,
    NatCast and Zero instances.
  - An extra import in the primary run shows up in the module list and drops the "loaded no claim file" label.
  - Evil `Mathlib.`, `Batteries.` and `Aesop.` modules are blocked by Lake's search order, and when Lake is bypassed,
    by the `.olean` location check.

  Non-blocking, carried to U6's display rules:
  - The "loaded no claim file" label should also need a pinned origin.
  - `GLASSBOX_PACKAGES_DIR` and the `Reflect` module identity are unbound operator inputs, within P2.

  U2 committed; realized 5 points (estimate 5, taken in 3 review rounds). Note: U2's claim-file run reads
  `lean/SignLoss/Claims.lean`, which is committed with U1.
