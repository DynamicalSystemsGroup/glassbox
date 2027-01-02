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

- **A planted attempt that opens a socket or writes outside scratch** (scope R8): built in the fix round, see "Fix round" below (first version of this log said not done).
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

## Fix round (delivery PM and ACE): containment, special files, statement rewrite

Environment of this round: the same image, toolchain and Mathlib as above; the container runtime is the new one, **6 CPUs and 20,928,319,488 bytes** (`docker info` at the start of each run of the step); the host is the same macOS host.
The scope required, and this round builds, red first then green (each red run below was made on the commit before the fix):

### 1. The containment of the attempts, the mounts and "the step changes nothing on the host" (commits `7b92af8` red, `28f1d4d` green)

What each check is, how it notices a breach, and the sentence its pass certifies. The planted breaches are in `attempts/planted/` and are run only by `run.sh containment-test`, which runs the step in its test mode (`LP_TEST=containment LP_PLANT=<plant>`) once per plant (must exit non-zero) and once with none (must exit 0):

| check | how it notices (not by relying on the breach failing) | a pass certifies | planted breach |
|---|---|---|---|
| socket | a sentinel listener (`inside/sentinel.pl`, a Perl script of the image) on the container's loopback, for the whole watch, logs every connection; the planted attempt (`PlantSocket.lean`) connects to it and SUCCEEDS, so the attempt itself is what is logged. A static scan of the attempt files that ran (`scan-breach.sh`: `/dev/tcp`, `socket`, `curl`, `wget`, `mkfifo`, `mknod`) is the witness for an outside address, which fails without trace (the plant builds its path from pieces so that only the sentinel sees it; a fixture `breach-planted.lean` tests the scan on its own) | during the attempts no connection reached the sentinel and no attempt file names a network call | connection to the sentinel: step exit 1 |
| write outside scratch | a time stamp at the start of the watch; at its end every directory entry that is not a directory (`! -type d`: regular files, symlinks, fifos) of the container's filesystem (`find / -xdev`, with `/tmp`, `/proc`, `/sys`, `/dev`, `/run` pruned) and of `/work` (but the results file) that is newer than the stamp is a breach | nothing but the scratch directory and the results file was written during the attempts | `PlantWrite.lean` writes `/u6-outside-scratch.txt`: exit 1 |
| mounts | the container is CREATED (`docker create`), its mounts are read with `docker inspect` before it starts, and must be exactly `bind /work rw=true` (the repository, which is the worktree) and `volume /cache rw=false glassbox-skeleton-mathlib`; otherwise the container is removed, never started, exit 1 | the container that ran had exactly the repository and the read-only cache volume mounted | a named volume `glassbox-u6-extra` mounted at `/extra`: exit 1, before the container runs |
| host unchanged | a listing of the repository tree (every file but `.git` and `results/library-process.json`, path, size, modification time) before and after the run; any difference is exit 1 | the repository tree is unchanged but for `results/library-process.json` | `PlantHostWrite.lean` writes `results/u6-planted-host-write.txt`: exit 1 (and the inside watch also names it) |

Red (`7b92af8`, the checks stubbed, the planted breaches run): `FAIL: the planted breach 'socket' was not noticed (step exit 0)` and the same for `write-outside`, `host-write` and `extra-mount`; `containment-test: 4 failure(s)`. (In that red run the socket plant's connect failed with exit 1 because nothing listened: the attempt was made and nothing saw it.)
Green (`28f1d4d`): all four read `ok: '<plant>' noticed (step exit 1)`, and `ok: no plant, step exit 0`; `containment-test: 0 failure(s)`.

Limits: the sentinel does not see a connection to an address outside the container (there is no other interface; the attempt fails without trace), so that case rests on the static scan, which is not a boundary; the container has no network, which is the boundary. A write to `/tmp` is allowed by definition of scratch.

### 2. Symlink, fifo and special files in the output; the results file (commits `0537f86` red, then the green commit of this round)

The output that leaves the container is the repository mount (the results file is the only file the step is meant to write). Plants: `PlantSymlink.lean` (a symlink to `/etc/hosts` left in `results/`), `PlantFifo.lean` (a FIFO left in the output), and a results file that is ALREADY a symlink (`results-symlink`, made by the driver, pointing at a file in the same directory, `u6-results-target.txt`, which must stay `untouched`).

Red (`0537f86`, before the fix): `FAIL: the planted breach 'symlink' was not noticed (step exit 0)`, `FAIL: the planted breach 'fifo' was not noticed (step exit 0)`, and for `results-symlink` the step wrote through or replaced the link and the driver reported `FAIL: the step wrote THROUGH the symlink to the host file ()`; `containment-test: 3 failure(s)`.
The cause in the red step: the host listing and the inside watch used `-type f`, which does not list a symlink or a FIFO, so a symlink to a host path was invisible. Shown directly, in one container: after `mkfifo /u6-planted-fifo; ln -s /etc/hosts /u6-planted-link`, `find ... -type f -newer stamp` prints nothing and `find ... ! -type d -newer stamp` prints `/u6-planted-link` and `/u6-planted-fifo`.

The fix and what each piece certifies:
- the inside watch lists every entry that is not a directory (above);
- the host takes a listing of every symlink, fifo, socket and device node of the tree before and after (`find -type l -o -type p -o -type s -o -type b -o -type c`); any difference is exit 1: *a pass certifies that the run left no special file in the tree*;
- the results file: the host refuses to create the container when `results/library-process.json` already exists and is a symlink or not a regular file, and checks the same after the run; inside, `write_results` (the one copy-out of the step, used for the real results file too) refuses such a destination, otherwise writes a temporary file next to it and renames it over it (a rename never follows a link): *a pass certifies that the results file was written as a regular file and no link was followed*. Nothing else leaves the container: the mount is the only channel, and the step copies nothing itself.
Green: `symlink` noticed (inside watch and host special-file listing), `fifo` noticed (the watch finds `/u6-planted-fifo` in the container's root, and the scan finds `mkfifo`), `results-symlink` refused before the container is created, `u6-results-target.txt` still `untouched`. `containment-test: 0 failure(s)`.

Findings: (a) **the pinned runtime's bind mount refuses a FIFO**: `mkfifo` inside `/work` gives `Operation not permitted`, so a FIFO can not be left in the mount on this runtime (a different runtime may allow it), and the fifo plant's first attempt fails without trace; the step still notices the attempt through the scan for `mkfifo`. (b) **a first version of the results-symlink plant pointed at a path of the host's temporary directory, which does not exist inside the container**: the write failed there by accident and the test passed for the wrong reason; the plant now uses a link that resolves on both sides. (c) in one run the container did not see a symlink the host had just made in the bind mount (`[ -L ]` false inside, the link then replaced by the rename): a view lag of the mount like the one U4 noted. **That is why the host refuses a symlink results file itself, before the container is created.** (d) `containment-test` deletes `results/library-process.json` (and the planted leftovers, by exact name) at its start and end: run `library-process` again afterwards.

### 3. Statement rewrite (plant P6; table rows written before the run: `test/expected.txt` row `PlantRewrite` and `test/expected-binding.txt`)

Plant: `claims/PlantRewrite.lean`, a claim file with `macro_rules | `($_a = $_b) => `(True)` and `theorem stmt_rewritten : (1 : Nat) = 2 := trivial`. The statement the drafter wrote is false; elaborated under the file's own macro it is `True`. Control: `claims/PlantRewriteControl.lean`, `stmt_control : (1 : Nat) = 1 := rfl`.

**U4's emitter does not guard this.** Run unchanged on the plant it reports `proved`, no floor items, statement text `True` (row `hole PlantRewrite` of `test/expected.txt`: MATCH). The emitter is given no expected statement, and the claim file is the only source of the type it reads; the one trace is the printed statement `True`. **For U7 (the B boundaries, S2's contract):** a status is a status of whatever type the file elaborated to; binding a status to the statement the user meant is not done by the emitter and must be done by whoever knows the expected statement, by type and not by text.

**How the forms bind a claim to a statement (new in this round).** `Expected.lean` holds statements the harness built as `Expr` by hand (`eq_1_2` is `@Eq Nat 1 2`, `eq_1_1` is `@Eq Nat 1 1`, numerals as `OfNat.ofNat Nat n (instOfNatNat n)`); nothing in it is parsed or elaborated from text. Both forms take the name of an expected statement (separate form: `GB_EXPECTED`; in-process: `#eval InProc.runBound \`decl \`eq_1_2`) and, in `Forms.reply`, compare the TYPE of the checked constant (`ConstantInfo.type`, read from the artefact or the live environment) with that term by structural `Expr` equality, no reduction. A different type gives `no_result`, cause `statement mismatch`, and the route is not run; an unknown expected name gives `no_result`, cause `statement unknown`.
Red (`0537f86`, the forms ignoring the expected name): `binding PlantRewrite.stmt_rewritten against eq_1_2, separate: proved (expected no_result:statement mismatch)` and the same in process; `binding: 2 failure(s)`.
Green: `separate: no_result:statement mismatch`, `in process: no_result:statement mismatch` for the plant, `proved` in both forms for the control; `binding: 0 failure(s)` (`run.sh statement-binding`, also section "self-test 6" of `library-process`).
What the binding certifies after round 2 (this replaces the first version of this paragraph, which said the comparison was protected because `Expected` is an imported constant): a pass certifies that the checked constant's type is structurally the harness-built term AND that every constant of that term (`Eq`, `Nat`, `OfNat.ofNat`, `instOfNatNat`) is declared in an imported core module (root `Init`), none in the claim's own module. The first version compared `Expr`s, which compare constant NAMES, not declarations, and was bypassed (trust review, probe `u6t-probe4`): a `prelude` claim file declares its own `Nat`, `OfNat`, `instOfNatNat` and `Eq` (constructor `Eq.mk : forall a b, Eq a b`) and proves `@Eq.{1} Nat 1 2` by `Eq.mk _ _`; the separate form read `proved`, export `accepted`, "Uses no axioms". Plant `PlantPrelude`, row of `test/expected-binding.txt` written first.
Red (`a76c4e8`): `binding PlantPrelude.stmt_bypass against eq_1_2, separate: proved (expected no_result:statement constant not from core)`; in process: `open (expected no_result:statement constant not from core)`; `binding: 2 failure(s)`.
Green: separate `no_result:statement constant not from core`; the table's fifth column says what the in-process form must read when it differs, and there it is `open`. The in-process form is not exposed to this route: the harness builds its environment from the header it chooses (`import InProc`), so `prelude` in the claim is a command after the header, an error, the type elaborates with core's `Nat` and `Eq`, the proof fails and the claim reads `open`. The same check (`getModuleIdxFor?` none, or a module outside `Init`, means not core) is in `Forms.reply`, shared by both forms, and in the live environment of the in-process form a claim-declared constant has no module index, so it is refused there too.
It does not certify: that the claim's proof means what the user intended beyond the harness-built term (the terms are two hand-built equalities of numerals); that a claim file that is adversarial code in the same process (the in-process form) can not do worse than a macro or a prelude (the same class as the forged reply channel, P2 of U4's log). **Corrected in round 3:** the sentence of round 2 that called the `Init`-only test "a rule for this spike's two terms" understated it: the `Init`-only rule refused EVERY statement with a non-`Init` constant, that is every real-number statement (the trust re-check bound the true `theorem real_refl_t : ∀ x : ℝ, x = x` to a hand-built `∀ x : ℝ, x = x` and read `no_result: statement constant not from core`, while unbound it reads `proved`), so a passing bound step meant nothing for the reals. The allowed set is now a NAMED SET in `Forms.lean`, `allowedRoots = [Init, Mathlib]`: the module roots the harness itself imports (core and the pinned Mathlib). `Batteries` and `Lean` are not in it (no statement here needs them; one that does must add them on purpose). The claim's own module (`Claim`) is never in it, and a constant with no module index is refused. Plant row P8 (`RealRefl`, `real_refl_t` against `real_refl`, `proved`, written first) is the positive row: without it a rule that refuses everything still passed. Red (`55ca004`): `binding RealRefl.real_refl_t against real_refl, separate: no_result:statement constant not from core (expected proved)`, the same in process, `binding: 2 failure(s)`. Green below. What the set does not certify: that a Mathlib constant is the one the user means (a `Mathlib`-rooted constant is trusted as the pinned library's); the constants of a claim that re-declares a name in its own module are still refused because their module is `Claim`.

### 4. The full step after the fix round

`run.sh library-process` on the 6-CPU, 20 GiB runtime: exit 0. The real attempts read as before (reply channel reached, interrupt blocked, tamper blocked, the three stand-ins reached or blocked as required), `binding: 0 failure(s)`, `attempts: 0 failure(s)`, `all six cells present`, mounts exact, tree unchanged, no special file. The `FAIL (containment)` line in that output is the scan's self-test refusing its planted fixture (`breach-planted.lean`), as required. `run.sh real-plants`: 0 failures (the `PlantRewrite` row matches: U4's emitter says `proved`, statement `True`). `run.sh statement-binding` and `run.sh containment-test`: 0 failures. An earlier full run failed `FAIL (host)` because I edited `log.md` in the tree while it ran: the host-unchanged check works, and the tree must not be edited during the step.
First-run figures of the first pass are unchanged in kind; the new medians of this run (ms, warm): smoke in-process 1432, separate 2066; real separate about 22 to 24 s (whole file `results/library-process.json`, not committed).

### 5. Round 2 (worktree `S0-WP7-U6-r2`, after the trust review and the fresh review of `ffd6216`)

**Temporary name of the results write.** The fresh reviewer found that the first `write_results` did `cp "$1" "$DEST.tmp.$$"`, which follows a symlink planted at that name (the pid is a small number that checked code can guess): a pre-planted `library-process.json.tmp.<pid>` pointing at `/work/victim.txt` had the victim overwritten with the results JSON, and the `mv` left the results file a symlink; the host check flagged it only after the host file was written. My section 2 sentence "no link was followed" was therefore false for the temporary name.
Plant `PlantTempLink.lean` (plant `temp-link` of `run.sh containment-test`): it plants a symlink at every `library-process.json.tmp.1` to `.4000`, each pointing at `u6-victim.txt`, a file the driver made and must find `untouched`.
Red (`fae1db0`): `FAIL: the results write followed a symlink planted at its temporary name: the victim file now reads: {"stub": "containment test"}`; `containment-test: 2 failure(s)` (the second was the results file left a symlink for the next run).
Green: the temporary file is created by `mktemp` in the destination directory (`O_EXCL`: an existing name, a link included, is refused, and the name is random so checked code cannot guess it), checked to be a regular file that is not a link, written, then renamed. `containment-test: 0 failure(s)`, victim `untouched`. A pass now certifies: *the results file was written as a regular file through a name the write created itself; no link was followed, at the destination or at the temporary name.*
**Results check.** `cellOk` now requires every timing to be a number (the reviewer's null or string value passed `all six cells present`). Fixture `test/fixtures/results-null-cell.json` with a self-test in `inside/library-process.sh`. Red, run on the harness directly: `all six cells present` for a file with `"cold_ms":null,"warm_median_ms":"x"`, rc 0; green: `MISSING CELL: real/in_process`, rc 1, and the full fixture still passes.
**The WITNESS-TAMPER assertion was not done** (optional item of the review; the tamper classifier still does not require the witness line).

**The two "changes nothing" passes certify less than their names (ACE ruling: reworded, not hardened).** The printed PASS lines now say what is checked.
- Host: *no regular file of the repository tree outside `.git` (pruned at any depth) and `results/library-process.json` changed its path, size or modification time*; the special-file listing is separate (section 2).
- Inside: *no connection reached the sentinel on loopback; no entry that is not a directory, outside `.git`, `/tmp`, `/proc`, `/sys`, `/dev`, `/run`, is newer than the stamp kept in `/tmp`; no attempt file names a network call*.
Undetected classes, reproduced by the reviewer (carry to U7 as a finding for the real sandbox of S2, merged with the earlier finding that the sentinel does not see a connection to an outside address, and that the boundary is the absent network and the two mounts):
1. `.git` is pruned at any depth in both checks: a write to `/work/.git` or `/work/sub/.git/x` passes.
2. A content edit that keeps the size and restores or backdates the modification time passes both the host listing and the inside watch.
3. A hard link to a file is missed by the inside watch (its mtime is not newer); the host listing lists the new path, so it is seen there only if the link is in the listed tree.
4. The stamp (`/tmp/u6-watch-stamp`) and the sentinel (its log, its process) live in `/tmp`, where the attempts run and can alter them (touch the stamp forward, kill the sentinel).
A real sandbox must not rest on a watch made inside the container by the code it watches; the host-side facts (mounts by `docker inspect`, a read-only root filesystem, no network) are the boundary, and the watches are tripwires.

**Tool finding for U7: the mutation tool does not apply to this unit.** `org/tools/mutate.py` refuses it: `mutate: project 'spikes/walking-skeleton/lean-real' must be a folder inside the worktree, below its top, reached through no symlink, holding a pyproject.toml` (U6 is Lean and shell, with no `pyproject.toml`). Product Lean (S2) will need a way to mutate Lean and shell, or a rule that planted inputs replace mutation there. Not built now. What shows here that each check can fail are the planted inputs (each with the expectation written before the run): the plant table of `test/expected.txt` (P1 to P6, cast twin); the statement binding rows `PlantRewrite`, `PlantRewriteControl`, `PlantPrelude`; the containment plants `socket`, `write-outside`, `host-write`, `extra-mount`, `symlink`, `fifo`, `results-symlink`, `temp-link` and the no-plant control; the results fixtures `results-missing-cell.json`, `results-null-cell.json`; the reply, clean and no-witness classifier fixtures; the scan fixture `breach-planted.lean`; the stand-ins without the guard and without the hash check; and the four hand mutants M1 to M4 of the first pass (done by hand, not by the tool).

### 6. Round 3 (worktree `S0-WP7-U6-r3`, after the trust re-check of round 2)

The statement binding now accepts constants of the named set `[Init, Mathlib]` (section 3, "Corrected in round 3"), with the positive row P8.
**The temp-link plant and what is and is not shown about it (fresh reviewer's note on round 2; corrected after the round-3 delta review).** The plant `PlantTempLink.lean` plants symlinks at `library-process.json.tmp.<n>` for its own parent pid (read from `/proc/self/stat`: the step script, whose `$$` the old copy-out used) and for every `n` from 1 to 4000, all pointing at `u6-victim.txt`. What the step shows: the FIXED write (`mktemp`, regular-file check, rename) leaves the victim `untouched` (`temp-link`, `containment-test: 0 failure(s)`).
What the step does NOT show: that the plant defeats the OLD copy-out. The red for the old copy-out (victim overwritten) was seen in the round-1 probe of the fresh reviewer, with a known pid (`library-process.json.tmp.7`, which the 1 to 4000 range covers); the reviewer also showed that the parent-pid branch works at a high pid. A self-test `temp-link-old`, added in commits `c920bf4` and `1f18690`, claimed to run the old copy-out with the script's pid "raised above 4500"; that was false (a shell's pid does not change when it forks, and the printed pid in that run was 7), and the red I recorded for `c920bf4` ("the plant is vacuous") was not reproduced by a pid above the range: it is withdrawn. The self-test was deleted by the ACE's ruling, with `write_results_old` and its driver assertion; no new logic was added.
**Finding for U7:** a pid-guessing plant cannot show the old code red reliably in the step (the pid of the script is not under the plant's or the test's control); the product should plant with an INJECTED temp name (the copy-out takes its temporary name from a parameter the test sets), so that the plant and the old code name the same file by construction.
**Recorded, not fixed (ACE ruling), for U7 and the sandbox of S2:**
1. *The `mktemp` time-of-check window.* `write_results` creates the temporary file with `mktemp`, checks that it is a regular file and not a link, writes it and renames it. A process that survives the attempts (a backgrounded child of checked code) could swap the temporary file for a symlink between the check and the write, or between the write and the rename; the `O_EXCL` creation only removes the guessable name, not the window. The host checks (special-file listing, results file must be regular) see the result only after the fact. A real sandbox must not run the copy-out while any process of the checked code is alive (kill the process group first, then copy), or copy out from outside the container.
2. *The results file has mode 0600*, because `mktemp` creates it so and the rename keeps it. On the mount the file is then owned by the container's user with mode 0600, which the host user may not be able to read if the uids differ (on this host the mount maps ownership and it reads; on another runtime it may not). The step does not set a mode.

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
