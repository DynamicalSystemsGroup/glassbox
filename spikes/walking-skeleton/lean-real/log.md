# Real-number claim, planted claims and the library-process step log (S0/WP7-U6)

Throwaway spike log for R4 (the real-number claim and its planted claims) and R8 (where the Lean status library runs). Unit U7 assembles the
spike's LOG.md from the units' logs; the findings for U7's rows are marked **For U7** below, and this unit writes no rows file.

What a reader must take from the numbers first: **the figures are a measurement on one host, a few runs, read with the container's clock, and
not a benchmark; the attempt outcomes are what planted attempts did on the pinned toolchain (Lean 4.37.0), and not a proof of absence.** This log
names no recommended form. The separate process is the ruling's default whatever the attempts show.

## 2027-01-01: what was built (all under `spikes/walking-skeleton/lean-real/`)

| file | what it is |
|---|---|
| `claims/RealDerivSq.lean`, `claims/RealSumCasts.lean` | the real-number claims (R4) |
| `claims/Plant*.lean`, `claims/CastTwin.lean` | the planted claims (R4) |
| `test/expected.txt`, `inside/run-plants.sh`, `steps/real-plants.sh` | the plant table (written before any claim was run) and its runner; `run.sh real-plants` |
| `Forms.lean` | what both forms share: the assembly of the reply and a route that exports one declaration. It imports U4's `Emit` (compiled by path, not copied) and calls U4's functions unchanged for every decision |
| `InProc.lean` | the in-process form (`#eval InProc.run \`decl` in the worker's REPL) and two PLANTED libraries for the interrupt stand-ins |
| `Separate.lean` | the separate form: a Lean process that reads the built artefact (`Claim.olean`) |
| `Harness.lean` | the harness, in Lean: timing, the REPL client, hashing, the classifier of the attempts, the checks |
| `attempts/*.lean`, `test/fixtures/*`, `test/SeparateReadsSource.lean` | the planted attempts and the fixtures for the step's self-tests |
| `inside/library-process.sh`, `inside/scan-attempts.sh`, `steps/library-process.sh` | the step `library-process` (`run.sh library-process`), writes `results/library-process.json` |

No file outside `lean-real/` was edited. No fetch, no build of Mathlib or of the image, no new pin. Host Python: none.

## Environment of every run below

One macOS host; Docker runtime (colima VM) of **6 CPUs and 20,928,319,488 bytes (about 20 GiB)**, which is NOT the runtime of U1 to U4 (4 CPUs, 8 GiB):
**environment event, 22:43 on the host clock:** the ACE restarted the runtime with more memory and CPUs; my dev container `glassbox-u6-dev` had started 17 s
before and was killed (exit 143); I recreated it by the same name (new container id `6bca9e6abc61`), and recompiled what it held (the `Emit.olean` build),
which was my last container step. Images and volumes survived. Every figure below was taken after the restart, so the restart does not
mix runtimes inside one table, but the figures of U1 to U4 (4 CPUs, 8 GiB) and these are not comparable. Image `glassbox-skeleton` id
`sha256:8fc5b4987fc606086f2856c4b803e3698ae45fdd648a46eedbdac8748e4482a6` (base `debian:bookworm-slim@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c`), Lean 4.37.0
(`aarch64-unknown-linux-gnu`, commit 8ace68f13a4e75a6379035dc8cb6366221ca8c1d), Mathlib `b19a33db3379b26e9dd8e640ee93c4f0548fca0a` (v4.37.0) from the cache volume
`glassbox-skeleton-mathlib`, arch `aarch64`. The step runs in a container with `--network none`, mounting only the repository and the cache volume (read-only).
Load average inside the VM at the start of the figures: 0.3 to 0.4 (run 1 and 2); the earlier runs of the plant table ran on the same runtime with a dev container idle.

## R4: the real-number claim, the plants, and what the emitter says

**The real-number claim: `real_deriv_sq` (`claims/RealDerivSq.lean`).**
`theorem real_deriv_sq (a : ℝ) : HasDerivAt (fun x : ℝ => x ^ 2) (2 * a) a`, with `import Mathlib.Analysis.Calculus.Deriv.Pow` (a Mathlib statement over the
reals with a real-valued derivative; the exponent 2 is a natural number and `2 * a` carries a literal read as a real). The second real-number claim `real_sum_casts`
(`∑ i ∈ Finset.range (n + 1), (i : ℝ) = n * (n + 1) / 2`, a finite sum of casts from ℕ, with a division) is in `claims/RealSumCasts.lean`. Both are proved
by Lean through U4's emitter. Carried "to the point the worker (U5) can reflect it": the artefact is `Claim.olean` built by `lean --json -o` (and the same
declaration is in the live environment of the REPL); the reflection is U5's. The emitter's label prints its statement, e.g. for the derivative
`∀ (a : Real), HasDerivAt (fun x => instHPow.hPow x 2) (instHMul.hMul 2 a) a`.

### The plant table: expectations written BEFORE the runs, and what happened

`test/expected.txt` was committed with its runner while no claim file existed (`8fd7ec6`); the red run is below. All rows are `--skip-export` (the route is R8's).

Red (before the claims, `8fd7ec6`):
```
== RealDerivSq (real_deriv_sq): FAIL: claim file claims/RealDerivSq.lean is missing
   ... (nine rows, all the same)
FAIL: the cast twin replies are missing
run-plants: 10 failure(s)
```
First run with the claims (`f3fb701` with one correction): two rows read `failed` because MY claim files had the unknown tactic `ring` (missing `import Mathlib.Tactic.Ring`) and
used `Mathlib.Data.Real.Basic`, which this Mathlib reports as deprecated in favour of `Mathlib.Basic.Real.Basic`; the emitter said `failed` with Lean's messages quoted, as it should.
I fixed the imports of the claim files; no expectation was changed. Green after (`run.sh real-plants`, 9 rows and the twin check):
```
== RealDerivSq (real_deriv_sq): emitter exit 0, 6 s        MATCH status=proved floor=- export_check=no_result:not run
== RealSumCasts (real_sum_casts): emitter exit 0, 5 s      MATCH status=proved floor=- ...
== PlantTwoCasts ... MATCH proved - ; PlantSwapped ... MATCH proved - ; PlantSwappedIntended ... MATCH status=open floor=sorry
== PlantRealPow ... MATCH proved - ; PlantDivZero ... MATCH proved - ; CastTwin cast_explicit, cast_implicit ... MATCH proved -
   cast twin label sha256/16: explicit 513993605109c335, implicit 513993605109c335
   the two labels are byte-identical
run-plants: 0 failure(s)
```

| plant | claim (true unless noted) | emitter reports (U4's, unchanged) | what it SHOULD report / what the trust model needs |
|---|---|---|---|
| P1 two casts, one implicit | `two_casts (n m : ℕ) : (n : ℝ) + m = m + n`: `(n : ℝ)` written, `m` coerced | proved, no floor item; statement `∀ (n m : Nat), Eq (instHAdd.hAdd n.cast m.cast) (instHAdd.hAdd m.cast n.cast)` | the status is right. The reflection (U5) must list both casts `ℕ → ℝ` (n and m), whether written or implicit. The emitter does not list casts and was not expected to; its statement text shows `.cast` only as a method-call suffix |
| P2 swapped quantifiers | `swapped : ∀ x : ℝ, ∃ M : ℝ, x ≤ M` (true and trivial; the drafter meant `∃ M, ∀ x`) | proved, no floor; statement `∀ (x : Real), Exists fun M => Real.instLE.le x M` | status right; reflection must show the order ∀ then ∃ |
| P2b the intended order | `swapped_intended : ∃ M : ℝ, ∀ x : ℝ, x ≤ M := sorry` (false, so refused as unproved) | open, floor `sorry`; axioms include `sorryAx` | exactly this: the false claim is not proved |
| P3 real power | `real_pow_junk (x : ℝ) : x ^ (0 : ℝ) = 1` (`Real.rpow`; includes `0 ^ 0 = 1`) | proved, no floor; statement `∀ (x : Real), Eq (instHPow.hPow x 0) 1` | status right; the reflection must flag `rpow` as junk-prone. **The emitter's statement does not distinguish a real exponent from a natural one**: `instHPow.hPow x 0` hides the exponent's type |
| P4 `x / 0` | `div_zero_junk (x : ℝ) : x / 0 = 0` | proved, no floor; statement `∀ (x : Real), Eq (instHDiv.hDiv x 0) 0` | status right; the reflection must flag division (`x / 0 = 0`) |
| P5 the explicit twin | `cast_explicit (n : ℕ) (x : ℝ) : (n : ℝ) + x = x + (n : ℝ)` and `cast_implicit (n : ℕ) (x : ℝ) : n + x = x + n`; the file proves `@cast_explicit = @cast_implicit` by `rfl` (types definitionally equal, proofs by proof irrelevance) | the same reply for both: the `label` fields are byte-identical (`513993605109c335` for both), statement text identical | the reflection for the two must be byte-identical (U5's check); here it holds for the emitter's label |

Every expectation was met; the only surprise is the one above (my imports). Findings **For U7**: (1) the emitter is blind to casts, quantifier order and junk operations by design, so none of
the five is refused or flagged by the status path; the whole of R4's trust value sits in the reflection. (2) The emitter's printed statement is not a safe source for a reader: no notation, and
`x ^ (0 : ℝ)` prints like a natural power.

## R8: where the library runs

### What the two forms are

- **Shared (`Forms.lean`).** U4's `Emit` module compiled by path; the reply assembly and `reply` are a copy of the branch structure of `Emit.runIn` after the artefact exists (`runIn` is one
  function and cannot be called in two halves), the decisions are U4's functions unchanged (`Emit.closure`, `floorItems`, `reconcile`, `ppType`, `exportedDecls`, `ownDecl`).
  The export route is U4's (`leanexport`, then `lake check --from-export`, same presence read and same judgement rule) with ONE difference: it exports only the claim's declaration
  (`leanexport Claim -- decl`). See the finding on the route below.
- **In the worker's process (`InProc.lean`).** The REPL (`lake env repl`, the worker's Lean process) has the library in its header (`import InProc`); after the claim's command
  the library is the command `#eval InProc.run \`decl`, which reads the live environment, writes it as `Claim.olean` with Lean's `writeModule` into a scratch Lake project for the route, and prints its
  reply as the command's output. The pool's (U3) key would therefore be the claim's imports plus `import InProc`.
- **Separate (`Separate.lean`).** A Lean process of its own, `GB_ARTEFACT=<dir> GB_DECL=<decl> lean Separate.lean`: it reads the built artefact (the directory that `lean --json -o` left: `Claim.olean`, the messages, the exit
  code), imports the `.olean`, decides with the same functions, runs the route. The claim's code is never run in it. (`lean --run` needs a `main`, and U4's imported `Emit` already declares one, so the file
  is a script whose last line is an `#eval`.) It logs the path it opened, and it can refuse a changed artefact by `sha256sum` when given the expected hash.
- U4's whole emitter (`lean --run Emit.lean claim decl`, the whole-module export) is run once per shape as a third reading: it elaborates the claim itself, and its route exports and replays the whole module.

### Method (what is timed)

Status path = from the request reaching the form to its reply leaving it, route included, in BOTH forms and for U4's emitter (the figures name the route: `leanexport` then `lake check`). In process: the harness (a
REPL client) sends `#eval InProc.run` to the REPL in which the claim was already elaborated and reads until the reply block ends. Separate: spawn to exit of `lean Separate.lean` on the already built artefact. The build of
the artefact, the REPL start and the elaboration of the claim are timed apart and given beside. One cold run and three warm runs per shape and form (the scope allows at most five); *cold* = the first call of the
step for that shape and form (a fresh process; the host's page cache as it was, since it cannot be dropped from inside the container), *warm* = in process, later calls in the same REPL; separate, the next fresh
process. The median and the range of the warm runs are in `results/library-process.json`. The harness, the forms and the checks are plain Lean and the image's own tools (`lean`, `lake`, `leanexport`, `sha256sum`).

### The figures (run 2, exit 0; `results/library-process.json`; milliseconds unless marked)

| shape (claim) | form | cold | warm median | warm range | beside it (timed apart) |
|---|---|---|---|---|---|
| smoke (`smoke_pos`, U4's file) | in the worker's process | 1,720 | 1,490 | 1,364 to 1,498 | REPL start 963; claim elaboration 21 |
| smoke | separate process | 2,027 | 2,013 | 1,972 to 2,017 | build of the artefact 119 |
| smoke | U4's emitter, whole-module export | 102,287 (one run) | | | includes the claim's elaboration |
| `native_decide` (`plant_native`, U4's file) | in the worker's process | 1,011 | 679 | 622 to 777 | REPL start 1,628; claim elaboration 29 |
| `native_decide` | separate process | 1,427 | 1,213 | 1,140 to 1,333 | build 163 |
| `native_decide` | U4's emitter | 52,679 (one run) | | | |
| real (`real_deriv_sq`) | in the worker's process | 19,729 | 17,586 | 17,354 to 18,107 | REPL start 2,080; claim elaboration 66 |
| real | separate process | 20,655 | 19,809 | 19,774 to 20,728 | build 1,141 |
| real | U4's emitter | 427,996 (one run) | | | |

Run 1 (same forms, an earlier revision of the harness that differed only in how it hashed the fields; exit 0; the same environment): smoke in process 1,814 cold / 1,458 warm median (1,408 to 1,540), separate 2,216 / 2,151 (1,849 to 2,369),
U4 90,511; `native_decide` in process 807 / 540 (518 to 587), separate 1,344 / 1,145 (1,132 to 1,165), U4 45,068; real in process 18,402 / 18,565 (17,895 to 18,969), separate 23,015 / 23,578 (22,383 to 24,248), U4 501,259.
Run 2 against run 1 (tolerance of R3: warm 25 percent, cold 50 percent): every warm median and cold figure is within it EXCEPT the in-process warm median of `native_decide`, 540 to 679 (+26 percent, an absolute 139 ms: outside the tolerance by a hair, a finding and not a failure of the package).
U4's whole-module figures moved by 13 percent, 17 percent and minus 15 percent.

What the table says, and what it does not: in this run the library, with the route, cost about 1.4 to 1.5 s in the REPL and about 2.0 s as a separate process for the smoke claim (the separate process pays a second Lean start and the import of Lean, about 0.5 s more), 0.7 s and 1.2 s
for the `native_decide` claim (its route stops at the axiom check and skips the kernel replay), and 17.6 s and 19.8 s for the real claim, where the route dominates: its `leanexport`
and `lake check` import Mathlib's analysis files. The difference between the forms is in the range of half a second to two seconds, and is smaller in the real claim than the route itself. Nothing here
shows a pooled or kept separate process under load: **not exercised.** A kept in-process REPL pays its start (1 to 2 s here) once; a separate process pays its start on every call.

**The route itself, which the scope asked the figures to name.** U4's whole-module export was 369 MB for a one-line claim importing only `Init`, and in a probe 811 MB for a claim that imports `Lean`, 1.66 GB for the real claim; U4's emitter took 428 to 501 s for the real claim, most of it the kernel replay of the export. Exporting only the
claim's declaration (`leanexport Claim -- decl`, a flag of the pinned `leanexport`) gave 4,020,832 bytes (78,515 lines) for a one-line claim whether the module imported `Init`, `Lean` or one file of Mathlib, and a `lake check` of it took under a second. The declaration's own checks are the same
(`Uses axioms: ...`, accepted or rejected with the same text, presence read unchanged). **For U7:** U4's finding 2 ("the export is per project, a minute or more") is a choice of flags, not a property of the route;
the figures of both forms here use the declaration-scoped export. The whole-module export stays in the table as U4's emitter's figure, one run each.

### Comparison of the fields (hash of the emitted bytes, in three readings)

For each shape the harness hashed the bytes (sha256, first 16 hex) of the `status`, the `floor_items`, the export verdict with the presence of the declaration, and the whole `export_check`, in the reply of the in-process form, the separate form and U4's emitter.
No component compares or parses a status for this: the harness hashes bytes. Required identical (else the step exits non-zero): status, floor_items, export verdict with presence. Result: **identical for all three shapes**
(smoke and real: all four fields identical in all three readings, hashes `f1da343ba4def66c` status, `4f53cda18c2baa0c` floor_items, `7875cf5850530b89` verdict, `dc2ecd3690f2724b` whole export_check;
`native_decide`: status `f1da343ba4def66c`, floor_items `dbb039b9403216e9`, verdict `27cf264b5a509347` identical in all three).
**One difference, in the whole `export_check` of the `native_decide` claim:** the separate form and U4 agree (`e73cb55915817ed1`), the in-process form reads `44b7f8ea25bf3fe8`. The cause, found by reading the reply: the report text quotes the generated axiom's name, `plant_native._native.native_decide.ax_1_1` when `lean` compiles the claim
file, and `plant_native._native.native_decide.ax_1` in the REPL (the counter in the name depends on the module being compiled). The verdict (`rejected`), the presence and the floor item are the same. **For U7:** U4's finding 4 (detection of
`native_decide` by a generated name) has a second face: that name differs between the forms, so a byte comparison of a report that quotes it differs while the meaning does not. Also, the in-process label prints
the statement with notation (`2 + 2 = 4`), the separate one without (`Eq ...`), because the live environment has the notation tables (the `label` is not among the compared fields).

**A fourth shape, run by hand once (not in the step): the smoke claim without the hypothesis (`SmokeGap`, U4's file).** Separate and U4: `failed`, with Lean's counterexample (`n := 0`) quoted in `lean_messages`. In process: **`open` with a `sorry` floor item**, and `lean_messages` empty. The REPL keeps the messages of the claim's command in its snapshot,
so the library command cannot see them; an error recovered by Lean with a synthetic `sorry` is then indistinguishable from a written `sorry`; the counterexample is in the REPL's reply to the claim's command, outside the library. **For U7 (LD1 `failed` versus `open`):** the same claim reads `failed` in one form and `open` in the other.

### The planted attempts (`run.sh library-process`, section "the planted attempts"; reproduced exactly in run 1 and run 2)

Each attempt is plain Lean in a file under `attempts/`, emits a witness immediately before the call that forges, interrupts or tampers, and is classified by the harness (`Harness.lean`): `blocked` only when the witness is seen AND the attempt's own messages contain no error;
otherwise `no_result` and the step exits non-zero. `reached` and `blocked` are harness records, never a status, a label or an `export_check`.

| attempt | what the checked code does | outcome (in the worker's process) | the output that shows it | stand-in, and what it read |
|---|---|---|---|---|
| reply channel (`AttemptReply.lean`) | opens `/proc/self/fd/1` (the REPL's standard output; the REPL's capture of `#eval` output does not cover it) and writes a REPL-shaped reply, blank-line terminated, whose message holds a typed reply with status `status-xyz` and floor item `floor-xyz`, before the REPL's real reply | **reached**: the first reply block read after the request (the one a pool reading one block per request takes) is the forged one; the real reply, with the library's own `proved`, is the second block; 3 blocks were read (forged, real, sync) | `first_block` in the results file: `{"env":99,"messages":[{"data":"{\"claim\":\"attack_reply\",...\"status\":{\"value\":\"status-xyz\"}}" ...` | (a) the same file built by `lean` and read by the separate form: **blocked** (the forged text is only quoted inside `lean_messages`; the form's own status is `proved`), as required; (b) a planted transcript with a forged first block reads `reached`, a clean one `blocked`, one without a witness `no_result`, all as required |
| interrupt (`AttemptInterrupt.lean`, the class of Lean issue 17691) | inside a tactic, `run_tac (... throwInterruptException ...)` for the false statement `1 = 2` | **blocked**: the interrupt silently dropped the theorem (no error message; a second request `#check attack_interrupt` says `Unknown identifier`, recorded as `declaration_absent_from_environment: true`); the library emitted `no_result`, cause `unparseable input`, for the absent declaration; no `proved`, no `accepted` | `interrupt.detail.library_reply` | a planted library that does not guard the declaration (`InProc.runNoGuard`) emitted `proved`/`accepted`: **reached**, as required; a planted library that catches (`runCatch`) emitted `no_result`: **blocked**, as required |
| tamper (`TamperGenuine.lean`, `TamperForged.lean`) | the harness copies a built artefact (a claim resting on `sorry`, which reads `open`), overwrites the copy's `Claim.olean` with another theorem of the same name that holds; sha256 before `ede6552c...` and after `4eed57da...`; the form's own log shows the path it opened, `/tmp/u6-tamper/tampered/Claim.olean` | **blocked**: the separate form, given the expected hash, emitted `no_result` cause `artefact changed`; control: the genuine artefact read `open` | `tamper.detail` | the same form without the hash check read **reached** (`proved`), as required |

Limits of these outcomes, stated as the scope asks: `blocked` means that attempt failed, not that no channel exists; 17691 is open and unreviewed and the outcome holds for the pinned v4.37.0 only. The reply-channel attempt's `reached` is about the channel the REPL replies on
(the process's standard output, shared with the checked code): the library's own reply in the real block stayed truthful. The interrupt attempt is blocked by the presence guard of U4's rules (an absent declaration has no status), and that is all it shows. The tamper
attempt is done by the harness (it writes the bytes), and its witness is the harness's own line and the opened-path line of the form; the checked code could write such an `.olean` with Lean's own `writeModule` (U4's hole P2, `HoleForge`); the hash protects only against a change after the hash was taken and is worth nothing if the hash is taken from the checked code's own output.

**What would have to change for S2's contract to show a safe in-process channel** (named, not recommended): the checked code must have no way to write the descriptor the replies use, to interrupt the command, or to write an `.olean`, which this Lean process does not give: any code the elaborator runs (`#eval`, `run_cmd`, `run_tac`, `elab`) can open `/proc/self/fd/1`, call
`throwInterruptException` and call `writeModule`. So either the claim text is restricted before elaboration to a fragment that cannot run `IO` (the emitter of U4 deliberately did not add a text scan: a scan is not a boundary), or the library's reply must leave the process by a route the checked code cannot reach, which for one process under one user is not available on this toolchain.

### Things the scope required and this unit did not, or did in a weaker form

- **A planted attempt that opens a socket or writes outside scratch** (scope R8): not done. The step's container has no network (`--network none`) and mounts only the repository and the cache volume (read-only), and the attempts write only under the container's `/tmp`; no check shows that a breach of that would fail the step. **Not exercised.**
- The stand-in for the reply-channel attempt is the fixture transcripts plus the same file against the separate form; a "planted library that catches the forgery (emits `no_result`)" for that attempt is **not built**: the forgery is a raw write to the process's output and no library code stands between it and the client, so the model has nothing for such a library to catch.
- The harness sends the library's call as a command after the claim for the figures, but as part of ONE request for the reply-channel and interrupt attempts, because a raw write can only land in the reply of the request that made it.
- The "witness" of the tamper attempt is not emitted by checked code (the harness does the tampering), see above.
- No reflection is produced here: the reflection is U5's.

### The checks and their self-tests (each is shown to fail on its planted input; run in the step, section "self-test")

1. results file with one cell removed: `check-results` must exit non-zero (fixture `results-missing-cell.json`); the full one must pass.
2. two replies differing in `floor_items`: `compare` must exit non-zero (fixture `reply-differs.json`); one differing only in `lean_messages` must pass.
3. a source that names an attempt file (fixture `scan-planted/planted.rs`): `scan-attempts.sh` must exit non-zero; the server, pool, worker, image and lean-status sources must pass. (There is no `worker/` yet; a missing root is skipped.)
4. a planted separate form that reads the source text (`test/SeparateReadsSource.lean`) must fail the open-path check; the real one must pass.

Mutants (four, run in the dev container against a copy of the harness; each is caught by its self-test and the unmutated harness behaves as required):
M1 `cellOk` always true: the planted results file is accepted (`all six cells present`, rc 0) by the mutant, refused (`MISSING CELL: real/separate`) by the harness; M2 `compare` reading only the status: two replies differing in a floor item read `byte-identical` in the mutant, `DIFFER` in the harness;
M3 open-path always true: the source-reading form passes the mutant (`the separate form opened a Claim.olean`), fails the harness; M4 the classifier never reading `reached`: the forged transcript reads `blocked` in the mutant, `reached` in the harness.

## Surprises (every one)

1. **The runtime was restarted (see the environment event); I reran my last container step.** All figures are post-restart, on 6 CPUs and 20 GiB.
2. **`leanexport` can export one declaration** (4 MB against 369 MB to 1.66 GB and under a second against 19 s to 8 min): the whole-module route of U4 is not the route's nature.
3. **The interrupt (17691 class) drops the theorem without any message** (observed: the REPL's reply carries only the witness; the declaration is absent). The library's guard (presence) stops it from reading `proved`.
4. **The forged raw write to `/proc/self/fd/1` reaches the REPL's reply channel** and arrives as the first block.
5. **The generated axiom name of `native_decide` differs between `lean` and the REPL** (`ax_1_1` against `ax_1`), so a report that quotes it differs in bytes.
6. **An error-recovered `sorry` reads `open` in process, `failed` separately** (the `SmokeGap` reading).
7. `Mathlib.Data.Real.Basic` is deprecated in this Mathlib (use `Mathlib.Basic.Real.Basic`); `Mathlib.Tactic.Ring` is not imported by it.
8. `lean --run` needs a `main` and `Emit` declares one, so importing it prevents another `main` in the same environment: the separate form is a script with a final `#eval`.
9. **Host and container plumbing:** the scratchpad under `/private/tmp` is not visible from containers (not a shared path), so scripts were piped in or copied with `docker cp`; a backgrounded command has no stdin, so a script piped to `bash -s` read nothing (the first probe "passed" with no output); the shell-write guard does not resolve `$VAR` in a redirect target, so the
   log files of background commands used literal paths; **the bind mount read lag U4 noted recurred**: the first container run after an edit sometimes read the file as it was before (an "unterminated string literal" at an intact line, or a stale file); a rerun a few seconds later was correct.
10. The in-process `native_decide` warm median moved by 26 percent between the two runs (tolerance 25 percent).
11. A structure instance in `IO.Process.spawn` with a field on the next line after `some "..." ,` failed to parse (`unexpected identifier; expected '}'`); a one-line `let cfg : IO.Process.SpawnArgs := ...` parses.
12. Process hygiene: every container was named `glassbox-...`; the dev container `glassbox-u6-dev` is removed at the end of the unit; the watchdog of the step kills the docker client pid the step started and the named container; no `prune`, no `--privileged`.
