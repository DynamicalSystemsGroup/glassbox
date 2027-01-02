# S0/WP23 LOG: where did the sign go?

Everything in this log is desk and builder evidence, never counted toward R-30 or the user tests.

T1 spike, `spikes/demo-sign-loss/`. Reworked by U9 (R21) from the unit-by-unit log; what was still true is kept (the U0
environment section, below). Every path is under `spikes/demo-sign-loss/`. Every hash is the SHA-256 of the file as committed at
`27c9406` (the PM re-checks them after U10 and U11 land; the command is at the end). Nothing here was rerun: the commands, exit
codes and hashes are read from the committed outputs and the DELIVERY and WORKLOG notes.

**The question** (R21, quoted). Can glassbox's loop (Ask, Ingest, Analysis, Reflection, Experiment, Interpretation, Confirm) carry a
user from the -3 surprise to a confirmed or refused meaning for Mathlib's `Real.sqrt_sq_eq_abs`, `∀ x : ℝ, Real.sqrt (x ^ 2) = |x|`,
with every displayed success backed by its own evidence?

**The call it informs** (quoted from `SCOPE.md`). What the product's reflection, reconstruction check and status separation must do.
This is input to the product trust-model work opened by the ACE's call P2 (register line 162: a claim file is code, so the guarantee
cannot rest on the claim's own process). The package decides nothing for the product: it shows what a faithful loop needs, in one
fixture, and where it breaks.

## 1. The answer

**Partly.**

- **Yes, for the refused meaning.** The loop carries a user from -3 (the square is 9, the nonnegative square root is 3, the result
  expected by cancellation is -3) to a *refused* meaning: the unrestricted cancellation `∀ x : ℝ, Real.sqrt (x ^ 2) = x` reads
  "refuted (negation checked)" (`unrestricted_false`, route (a), replayed by route (b)). Lean rejected the attempted proof too, but
  that failed attempt is not the refutation (`lean/captures/negative.json`, exit 1). The theorem `Real.sqrt_sq_eq_abs` itself is
  "established" on routes (a) and (b), with the corrected claim `cancellation` (hypothesis `0 ≤ x`) beside it and the 16 excluded
  sample points kept as counterexamples to the original expectation.
- **No, for the confirmed meaning.** The last status, "user intent confirmed", reads "pending: no confirmation exists in the store".
  No person confirmed anything; no agent ran `confirm.py`; the transcript is an example and never evidence. The Confirm step exists
  as code and was tested on temporary stores only.

Conditions under which the yes holds:

1. **Two findings were open at `27c9406`**, so two displayed successes were not yet backed by their own evidence: F1 (the opening
   says "all real numbers" with no assumption added, yet a loader that puts `nonnegative=True` on the symbol at ingestion passes) and
   F2 (the corrected claim's formal status is keyed by declaration name, so a record with its hypothesis dropped still reads
   "established"). PLACEHOLDER (PM): update F1 and F2 in section 5 when U11 and U10 land; the yes is unconditional on these two only
   after that.
2. **It is one fixture, an honest one.** The Lean files were written by the package, not by an adversary. Where a claim file is code
   the guarantee is route (b), which covers the named declarations in one export, not the library, the reflector, the compiler,
   SymPy, the plots or intent.
3. **The round trip shows the generated instance only** (U3 limit, below). It does not show the compiler is right.
4. **Route (c) never ran.** `lake comparator` could not run (no `bwrap`); nothing displayed rests on it.
5. **Sample agreement is evidence, never proof.** 33 of 33 points agree with the theorem; that establishes nothing by itself.

**U3 limit (shown wherever the round trip appears).** The round trip is for the generated instance only: `Roundtrip.lean` for
this one record. The statement is compared only with a recompile of the same file, so it shows no tampering after the source, not
that the statement is right. The compiled module can still have been forged by code in the first Lean process (P2), closed only by
route (b)'s replay. It does not show the compiler's correctness in general, SymPy, the plots, or that the reflection is a proof.

## 2. The loop, step by step

Status words are the product's own (`intent/labels.py`): established, not established, no result, pending, confirmed. "Established"
here means the record read "established" at `27c9406`; the limit column says what that does not cover. Hashes are full SHA-256 of
the files at `27c9406`.

| Step | What happened | Evidence file | SHA-256 | Status and limit |
|---|---|---|---|---|
| Ask | The opening shows the user's expectation ("Squaring it and taking the square root should give the measurement back"), domain "all real numbers", `assumptions_added: []`, and at -3: square 9, root 3, expected by cancellation -3. Values come from the reflection, not the narration. | `views/out/open.json` | `0417f2933b6c41ce5a325a22cf483bd0d6526b7f596061869dcf821314682027` | shown; F1 open (a symbol-level assumption is not seen by the domain test) |
| Ask (page) | The linked three-worlds page | `views/index.html` | `eeab2ee520c9f0ab3f4a079da318ebc829eb2de8d5f6ca32c4f0b5a94debed27` | rendered; CSP pinned by a test; run in a real browser by the PM (script ran, selection linked) |
| Ingest | The elaborated declaration becomes a record: `Eq(sqrt(x**2), Abs(x))`, quantifier forall, hypotheses `[]`, record hash `376dd82a979294c617a1c1961c49005efa362d860794b820052843773668ed82` | `reflect/out/reflection.json` | `76bcc1b285a69da579a752ed70296154eefdabc263d5f177801dc2d7fc85b335` | established as a computed view; the reflector is in-process elaborator code (P2), so not a checked result |
| Ingest (corrected claim) | `cancellation`, hypothesis `0 ≤ x`, its own reflection id and version | `reflect/out/cancellation.json` | `b1195c58a776a72a52e72ae3bba7078e73f0287ad347817196b91d80dacb13c8` | established as a computed view; F2 open (status keyed by name) |
| Ingest (loader) | The guarded loader; refuses a relation collapsed to `True` | `reflect/loader.py` | `83fe8348924aa869dad1301552157697801f3d35e9f82188fcb3c8f5acc0e9b9` | F1 open: no refusal of a symbol assumption |
| Analysis (route (a)) | Four declarations accepted by `lake env lean` in a container, each with statement check "matched" and structural check "equal", axioms within {propext, Classical.choice, Quot.sound} | `lean/captures/results.json` | `07d66e14172031e39bdbae0c2ca1a434450123603fee185b97a37bf52d6c2d2e` | established on route (a); a claim file is code (P2) |
| Analysis (statement) | Structural comparison of each claim with the recipe statement, from a container that mounts only `Statements.lean` | `lean/captures/structural.json`, `lean/trusted/Statements.lean` | `fb70d423928c47f58516a4e7adc0bce66150568f0bca3b1a825548ebe20313a0`, `6dfbad94b648cdba451597b759a5ed27db201ed7f6a2e83da5db237b2de264fe` | established; statement meaning by constant name is still trusted |
| Analysis (claims) | `magnitude`, `negative_counterexample`, `cancellation` | `lean/SignLoss/Claims.lean` | `73c70594a6fbd87c450ab08fd4ce609c041eecc80a3d94a59418080f42dfc9c6` | input |
| Analysis (refutation) | `unrestricted_false`, the negation of the unrestricted cancellation | `lean/SignLoss/Refutation.lean` | `8e40a5f7a9b7a528ba856f29d475b5c97c7f913c6d9b55828a773b55ad5f97d8` | input; reads "refuted (negation checked)" |
| Analysis (failed attempt) | Lean rejects a direct proof of the unrestricted statement. Not a refutation. | `lean/captures/negative.json`, `lean/captures/negative-error.txt` | `360b3054f250a7acb4b08b1dde1f6afa293203df34037a61af661c278ad8be4e`, `daabaa216c0eb18137310fa54e4f49616d179b8a9e644814fafcfcf096d6eb50` | rejected, exit 1, as expected; meaning: the attempt failed |
| Analysis (route (b)) | Export of 11 names (10,928 declarations) replayed by leanchecker, leanchecker-paranoid and lean4lean; all three accepted; 11 declaration rows accepted, each a member, axioms within the allowlist, structural type equal | `audit/report.json` | `fcf14372438a08310ccdb795b512d7d08c6de72f9e994b06d55a9ee90ba855e0` | established; replay is all-or-nothing; exporter and kernels trusted |
| Reflection | The round trip: `Roundtrip.lean` generated from the record, checked by route (a) in two processes; five theorems accepted, `overall: pass`. **U3 limit: generated instance only.** | `reconstruct/out/roundtrip.json` | `e56d818e4588488808e4504df5a2e7eeb08ab24a004e53f86cbfa7029e53a85c` | established for the generated instance only; the statement is compared only with a recompile of the same file |
| Reflection (generated) | The generated Lean (U3 limit: generated instance only) | `reconstruct/out/Roundtrip.lean`, `reconstruct/out/Axioms.lean` | `362a34a5433323e785bdafb7c4e6ef1782a89dcce8eedfa387afdebab6b64e11`, `6666290fdc936d740dbaddc9b2cbc9e572d48320377ae1684bfaebc91e53262a` | as above |
| Experiment | 33 exact points x = k/2, k = -16..16: 33 of 33 agree with the theorem; 17 of 33 with the initial expectation; 16 negative inputs fail cancellation | `explore/out/rows.json` | `9ea86ca5cdbc293d4921808dfc285fcd6ef8a4ff4a19dd49c9826ac3cccab956` | established as agreement on this grid; evidence, never a proof |
| Experiment (plots) | Curve and gap histogram (caption: "this grid of 33 points, not a probability law over the real numbers") | `explore/out/curve.svg`, `explore/out/gap-histogram.svg` | `b8592613db6c2d66ed9a59ebbc8f40a4d185d4ce3034cf9c7ca117a3e01b5a6c`, `037a01d200ad0a64bdd0d6bb2fcfb3e1f2ff3d5be8947ab94cf15105abca49ab` | as above |
| Interpretation | The five statuses side by side, each from its own files; the corrected claim with its 16 excluded points | `intent/out/status.json` | `31c2f5cefc3e236db0b55cb9e91e7ef2fcf03ea93ffabdf0d9c9fec004b0c3a0` | four established, one pending; F2 open |
| Confirm | No confirmation in the store (the store holds only its README); the transcript is an example | `intent/store/README.md`, `transcript/EXAMPLE-intent-loop-transcript.md` | `f27b8ff869951c2cefae4b87d6707c6e0279eb7153ed2086d57549a6d6c3c963`, `33bc8a4b3596726adaab86637af8f77372925780f108e768b3c7fbdbca2fd920` | pending: no confirmation exists in the store |

The five statuses at `27c9406` (`intent/out/status.json`, titles from `intent/labels.py`):

| Title | State |
|---|---|
| formal statement and proof checked | established |
| export audit | established |
| reflection round trip checked | established (generated instance only) |
| simulation agreement | established (33 of 33 on this grid; evidence, never a proof) |
| user intent confirmed | pending: no confirmation exists in the store |

## 3. What was run (commands, exit codes, hashes)

Taken from the committed outputs and the DELIVERY and WORKLOG notes; not rerun. Targets are `bash spikes/demo-sign-loss/run.sh
<target>`. Where an exit code is not recorded in a committed output it is marked "not recorded in the outputs" and the WORKLOG is
the source. Every container was `--rm`, named `glassbox-wp23-*`, `--network none`, with the Mathlib volume mounted `:ro`. Pinned
source: Mathlib `b19a33db3379b26e9dd8e640ee93c4f0548fca0a`, Lean 4.37.0 (`8ace68f13a4e75a6379035dc8cb6366221ca8c1d`), aarch64,
image id `sha256:8fc5b4987fc606086f2856c4b803e3698ae45fdd648a46eedbdac8748e4482a6`.

| Target | Command and result | Exit | Output and hash |
|---|---|---|---|
| env | `run.sh env`: image, aarch64, Lean, Mathlib rev read two ways, volume `ro`, write probe refused, only `lo` | 0 (U0 section below) | `audit/env.json` `9f71ec7dc4accda9d9bf1c5d2993e940b88b55759e9cf6353ad129e42a6888bb` |
| env tests | `env/test_env.sh`: red first (8 FAIL, rc 1), then 8 PASS | 0 | U0 section |
| lean | `lake env lean --json --root=/work/lean -o ... SignLoss/Claims.lean` and `.../Refutation.lean`; four declarations accepted, 1 to 2 seconds each | 0 each | `lean/captures/results.json` (above) |
| lean exports | `leanexport` for `trusted` (47,128,878 bytes), `Claims` (47,781,931) and `Refutation` (47,778,979), 5 seconds each | 0 each | sha256 `6ee29e0483b1ec4c8880fe6af6a13a4aa5ca28cec6ba5bfba3afeacb3803dd4c`, `add8fe8144622bb56dc94e19f1d8ed1b9fda0f4bbfba3c218ed61a3c5203bd86`, `415928f308404929c3565c27ca8bebddbba0c649bb07bd514e5ebf62ac808387` (exports are git-ignored; cited by hash) |
| lean-negative | `lake env lean --json /work/lean/.lake/gen/Unrestricted.lean`; rejected, as intended | 1 | `lean/captures/negative.json` (above) |
| reflect | record from the elaborated declaration, loader guard | not recorded in the outputs | `reflect/out/reflection.json` (above) |
| roundtrip | process 1 compiles `Roundtrip.lean` (`stage: full`); process 2 runs `Axioms.lean` and prints axioms; five theorems accepted, axioms within the allowlist, `overall: pass` | 0 and 0 (`exit_code`, `axioms_exit_code`) | `reconstruct/out/roundtrip.json` (above); generated file sha256 `362a34a5...` (as above). U3 limit: generated instance only |
| audit export | `leanexport Audit -- magnitude negative_counterexample cancellation unrestricted_false reconstructed roundtrip abs_semantics broken_mapping_refuted broken_mapping_not_general imported_resolves Real.sqrt_sq_eq_abs`, 7 s, 47,795,777 bytes, host re-hash verified | 0 | `audit.ndjson` `af3140fb5a9ae9dcea6da3966915ebbad243acb3be3e40bfb25a8d12cb0d4061` |
| audit reference exports | `trusted` `6ee29e04...` (7 s), `mathlib` `3ac02b744549706aeaf6c4863054999ec9445e78dde139969fd3228be85520ef` (5 s), `source` `da38c126bcc928086bdf0e1e6e07e2c4428e097775e0de7d6880f58f796d0e4d` (5 s); only `source` ran artefact code | 0 each | `audit/report.json` |
| audit replay | `leanchecker --from-export` (4 s), `leanchecker-paranoid --from-export` (5 s), `lean4lean --import` (7 s; 10,928 declarations reported); hash re-checked before each | 0 each | `audit/report.json`; report sha256 `b4a5a211...` (both leanchecker), `a50e0899...` (lean4lean) |
| comparator | `lake comparator --config comparator.json --challenge-from-export challenge.ndjson --solution-from-export audit.ndjson --json`: could not run, no `bwrap`. `con-leche --compare challenge.ndjson audit.ndjson`: accepted 10,844 declarations, 3 s | 2 (lake), 0 (con-leche) | `audit/comparator.json` `2ef29dd0dca39eded685dee12b8f1e1b79a5cb175cb9bf9edea03df41b9c5875` |
| explore | 33 exact rows, integer recomputation equal before anything is written | not recorded in the outputs | `explore/out/rows.json` (above) |
| intent | five statuses; reads the store, never writes it | not recorded in the outputs | `intent/out/status.json` (above) |
| views | the linked page; five statuses and the opening | not recorded in the outputs | `views/index.html`, `views/out/open.json` (above) |
| failures | nine injected defects caught, the tenth planted case `not triggered`; `--ignore N` exits 1 | 0 (WORKLOG, U8 build) | `failures/out/results.json` `c8132cc86384ac13d18352a3a996b1473160c05e8c5c4a04f7e1675b323f2f24` (`all_nine_caught: true`) |
| hygiene | diff scope, no `src/`, no leftover container, `glassbox-` names, no secret, host path or name; 9 of 9 | 0 (WORKLOG, U8 build) | none committed |
| all | all targets in order, without stopping at the first failure | 0 (WORKLOG, U8 build, before the fixes) | see placeholder in section 6 |
| tests | spike environment, `uv run --project spikes/demo-sign-loss`; 520 passed, 2 xfailed (F1 and F2, strict) | WORKLOG, U8 build | `tests/test_failures_gaps.py` `d37cd7c3abe9d92732de9ac2001c699563ee09b76b8105c5da9f7f8294317c5b` |

The nine injected defects, from `failures/out/results.json`: (1) `Abs(x)` replaced by `x`; (2) a nonnegative assumption assigned at
ingestion, in its hypothesis form only (see F1); (3) SymPy eagerly simplifying the relation; (4) `x ≥ 0` dropped from the corrected
claim's Lean source; (5) an unsupported Python construct; (6) a sampled statement citing another theorem version; (7) an export
that omits a named declaration; (8) a checker that crashes or times out; (9) the claim changed after confirmation (an EXAMPLE
confirmation in a temporary store). All caught; the tenth, with no defect, reads `not triggered`. Each is one defect in one place
on a copy. Rows 1 and 4 run Lean by route (a), to which the P2 hole applies. Row 1 evidence: `failures/out/row1-injected-Roundtrip.lean`
`9ed9b2d55708b1b50129d01f9c7aa38fda214dde11b06ea7fb226b300ee75c22` (generated from a compiler copy with the defect; never a
delivered claim; it shows the guard rejected `abs_semantics` and `roundtrip` and kept the refutations of `|x| = x`), row 4:
`failures/out/row4-injected-results.json` `e62df8babd0204bf541cd20d9178ff3b4466ef763092b9824cd612cfb5d68ff4`.

Test-first evidence per unit (red then green, pasted) lives in each unit's DELIVERY note: `audit/DELIVERY.md`
`2a07fdded282775c0906229c92acb774155beea03a988e6b3c81deb270e97afe`, `explore/DELIVERY.md`
`0a187a7be29eeec0db03875e0698036ee57d6fd05a7dd8464e4d4f55ed09eeb7`, `intent/DELIVERY.md`
`b6a827fd92c14ff47c454aa023de3858c72dd281632113bd250bcfa3a27248fa`, `views/DELIVERY.md`
`c15ca638c9faf4eb89b43b3c3bd2350656a18a9fe38c5917bfb4a3593b37d5fc`, `reconstruct/DELIVERY.md`
`d60319268d130dc2e74f263516d7737ae582faf583c104e2174db789ec5cc88c`, and the package note `DELIVERY.md`
`c628d4e2ceb14f041ad96c339e9d3035226bb73136ce093287961e8b9fa954cc`. U1 (`lean/`) and U2 (`reflect/`) have no DELIVERY note at this
commit; their history is in `WORKLOG.md`.

## 4. Failed and could-not-run outcomes

Each is a result. None is counted as a pass.

1. **Route (c), `lake comparator`: could not run.** Exit 2, 0 seconds: "`lake comparator` needs `bwrap` to sandbox the code it
   checks, and it was not found." Not in the image (`command -v bwrap` empty). The only way past is `--inadvisably-no-sandbox`;
   this package uses no sandbox-disabling option (the prototype did not either). Label as the product shows it:
   "Evidence only (`formal_checked: false`), never read by the audit. `lake comparator` could not run (no `bwrap`). The con-leche
   trial accepted; it is a separate trial, not route (c) and not a product claim." `lake check` (and `--paranoid`) also need
   `bwrap`; the package called the standalone replay tools directly.
2. **The con-leche trial accepted, but is not route (c).** `con-leche --compare` accepted (exit 0) with the challenge holding
   `magnitude` with the recipe statement as `sorry`. Whether it may stand for route (c) is a question for the ACE and the
   trust-reviewer; it is never read by any status.
3. **Lean's rejection of the unrestricted proof attempt (exit 1).** An expected failure. It shows the attempt failed, not that the
   claim is false; the refutation is `unrestricted_false`, whose status is "refuted (negation checked)" (route (a)). The
   unrestricted cancellation is never called proved.
4. **U3's P2 limit (the round trip).** Generated instance only. The generated file is code checked by the process that runs it;
   `#axioms_json` is elaborator code; a planted module with `initialize` code can forge the axiom inventory (the labelled P2
   demonstration row in `reconstruct/`, which ends `planted (not a verdict)`, exit 6, never a pass); the recorded Lean and Mathlib
   versions echo a pin (a forger can write the pinned text) rather than proving which toolchain ran. Only route (b)'s replay closes
   the forged-module holes, and only for the named declarations in its export. The U3 comparison in the audit reads an export
   recompiled from the artefact's own `Roundtrip.lean`: the export matches the source, not that the source is right.
5. **Checker probes that were not safe.** `leanchecker --help` hung the container past two minutes (killed by name). `lean4lean`
   with no argument replays the toolchain's own `.olean` files and reports "incompatible header": it is run only with `--import`.
6. **A replay tool that exits 0 proves nothing by itself.** `leanchecker` and `leanchecker-paranoid` report no declaration count;
   their acceptance rests on exit 0, a non-empty report, the export hash re-checked before the replay, and membership of each
   declaration in the export. `lean4lean` reports 10,928.
7. **Failure rows that were not seen red.** Three audit rows already passed on the old code (Mathlib-level extra axiom, Mathlib-level
   `sorry`, search-path order) and were given one-line mutants instead (`audit/DELIVERY.md`). U3's bash harness was written after the
   driver, so it was never seen failing before the driver; each plant in it was seen red against its own defect. U3's `kill` row
   (a container that sleeps, timed out) was not seen red. `run.sh failures` rows 2, 3, 5 to 9 run host Python on copies.
8. **Reviewer and process limits.** The trust reviewers had no Write or Edit tool for their first mutants, so the U5 and U6
   mutants in those notes are labelled "PM-run, not reviewer evidence". The PM opened the delivered page (`views/index.html`,
   `eeab2ee5…`) in a real browser under its content security policy. The page's own script ran, with no console message. A click on
   k=-6 selected it in all three worlds, and the assumption toggle marked 16 samples in each. The pages with planted payloads were
   not opened in a browser. For those, the no-script claim rests on the policy text (hashes, no `unsafe-inline`) and the absence of
   planted markup in the page. The confirm tool has never been run by an agent: no confirmation exists.
9. **The prototype's numbers are claims, not results here.** The prototype's export was 47,792,263 bytes with six declarations; this
   package's audit export is 47,795,777 bytes with eleven named declarations. They were regenerated and compared by structure, not
   by byte.
10. **F1 and F2 (open at `27c9406`).** See section 5.

## 5. Findings for the product

Each finding is one claim, tied to a file and hash, with what the product must do. All are desk and builder evidence, never counted
toward R-30 or the user tests.

### F1. A nonnegative symbol at ingestion is not refused

- **Claim.** The domain-preservation test reads the record's hypotheses only. A loader that gives the symbol `Symbol('x', real=True,
  nonnegative=True)` at ingestion passes every existing test and the opening still says "all real numbers" with no assumption
  added. Recipe section 9 row 2 is therefore caught in its hypothesis form only. Pinned as a strict expected failure in
  `tests/test_failures_gaps.py` (`d37cd7c3abe9d92732de9ac2001c699563ee09b76b8105c5da9f7f8294317c5b`); the loader is
  `reflect/loader.py` (`83fe8348924aa869dad1301552157697801f3d35e9f82188fcb3c8f5acc0e9b9`) and the opening is `views/open_record.py`
  (`2fa03b00ee4fe53df8feae89e3b194672824297518f08d5c3f4390524f8d7447`).
- **The product must.** Refuse any symbol-level assumption at ingestion (the loader makes symbols with no assumptions beyond the
  record's domain), and prove the opening's "initial domain" from the reflection's own variables and hypotheses, never from a library
  default.
- **Status: fix pending: U11.** PLACEHOLDER (PM): replace with the U11 commit, its hash, and the strict xfail turning into a pass.

### F2. The corrected claim's formal status is keyed by declaration name

- **Claim.** `intent/choices.py` (`a9a5f79092301d7fb5545e0a8bce9af09bd9003da8cf2a7bb55bfd2e1a7c8a42`) and `intent/status.py`
  (`775226fe2eaf37c68f95c75515316703500d41ac42f0049dd627e7ea16759b0a`) look the formal status up by the declaration name in the
  record, not by the statement the record states. A resealed corrected-claim record with its hypothesis dropped that still names
  `cancellation` reads "established" / "checked by Lean" beside 16 `violation` rows. Pinned as a strict expected failure in
  `tests/test_failures_gaps.py` (hash above).
- **The product must.** Bind the claim to its declaration by a Lean check of the statement (the round-trip mechanism: the record's
  compiled relation against the declaration's type), so a status is about the statement displayed, never about a name.
- **Status: fix pending: U10.** PLACEHOLDER (PM): replace with the U10 commit, its hash, and the strict xfail turning into a pass.

### F3. Status honesty: one verdict per status, and a small independent guard

- **Claim.** Two copies of one verdict drifted. The first fix for the U6 review put route (b)'s preconditions in two places (the audit
  status and the formal rows); the formal rows checked fewer. Twelve planted `report.json` cases still read "established" on formal
  (a duplicate, unknown or tripled replay tool; a row with `member: false` or `axioms_within_allowlist: false` that was still
  `accepted`; `route` not "b"; `export_declarations: 0`; the audit export's hash not verified; `exports` missing;
  `formal_status.route_b_replay` rejected; a non-dict declaration; a structural type "different"). Evidence: `intent/DELIVERY.md`
  (`b6a827fd92c14ff47c454aa023de3858c72dd281632113bd250bcfa3a27248fa`), code `intent/status.py` (hash under F2), guard
  `views/build.py` (`07c460d313de34e3885e01139774d49b707dbe3e23b6b22dd2831e08816795db`).
- **The product must.** Have exactly one implementation of each status's verdict (here `status.route_b_verdict`), with a status never
  reading rows that a different status owns: formal is established only if the audit is, and the failing precondition is the cause.
  Guard it with an invariant test over every single-field mutation of the delivered evidence (formal is never established unless the
  audit is; the verdict is established only on the unmutated report). Keep the interface's cross-guard small and independent of the
  status code: formal (and every route (b) row) is green only if the audit badge is green, and the audit badge is green only if the
  report itself, read by the page, names exactly `leanchecker`, `leanchecker-paranoid` and `lean4lean`, once each, all accepted.
  Its limit: the guard does not read the audit's top-level `result`, exit codes or binary hashes; that lives in one place only.
  Status honesty was one class of return (U5 reopened twice, U6 once); a second return goes to the ACE.

### F4. The isolation rule: no artefact container writes or mounts anything trusted

- **Claim.** The same trust gap appeared three times (U1's export writer, U3's symlink, U7's reference container): a container that
  ran artefact code could write something a trusted step later read. Each fix was a separate container. Evidence:
  `audit/DELIVERY.md` (hash above; reference exports table: the `statements` container mounts `Statements.lean` alone, the `mathlibref`
  container mounts no stage at all, only `source` ran artefact code and only as a consistency check), `reconstruct/DELIVERY.md`
  (hash above; each container gets its own fresh scratch as `/work/out`, the real `out/` is never mounted, host reads go through
  `O_NOFOLLOW` and only named regular files).
- **The product must.** Build the trusted side where the claim cannot reach: elaborate the trusted statement in a Mathlib-only process
  and compare structurally; give each container its own scratch; never mount a trusted output into a container that ran artefact code;
  read only named regular files from scratch, with no symlink, and publish from the host; and run a planted overwrite against every
  trusted output in each review. State the rule in the brief, not rediscover it per unit.

### F5. Escape by default, and a content security policy with the script hash

- **Claim.** Every plain string is escaped by `el()`; markup passes only as `Raw`, which the page's own helpers return. The policy is
  `default-src 'none'; script-src 'sha256-<page script>'; style-src 'sha256-<page style>'; form-action 'none'; base-uri 'none'`, with
  no `unsafe-inline`; three payloads (markup, a fake green badge, an attribute-breaking handler) planted in every field the review
  named, in record fields and store fields, show as text. Evidence: `views/build.py` (hash under F3), `views/index.html`
  (`eeab2ee520c9f0ab3f4a079da318ebc829eb2de8d5f6ca32c4f0b5a94debed27`), `views/DELIVERY.md`
  (`c15ca638c9faf4eb89b43b3c3bd2350656a18a9fe38c5917bfb4a3593b37d5fc`).
- **The product must.** Escape by default (a type for trusted markup, never a flag to escape), compute the script and style hashes at
  build time, forbid `unsafe-inline`, pin the exact directives by a test, and treat every record and store field as untrusted text.
  The delivered page ran under the policy in a real browser (PM check: script ran, no console message). The no-script claim for
  planted payloads rests on the policy text and the page markup; no payload page was opened in a browser.

### F6. Statement meaning by constant name is a trust boundary

- **Claim.** Route (b) shows that the exported declarations replay and that each type is structurally equal to a reference export; it
  does not show that a constant name means what the user thinks. The product's own label: "Still trusted: the exporter, the replay
  kernels, the pinned volume, and statement meaning by constant name. Not covered: `initialize`-style code in a planted module (U3's
  P2 demo), the reflector, the compiler, SymPy, the plots and the user's intent." (`intent/labels.py`
  `c1b6ad804f88e70305f8cb4ef68bb5c30914cae78134fd6d2f20deeba29a2470`, `STILL_TRUSTED`; carried by `audit/report.json`, hash above.)
  The Mathlib row reads "Type equal to an independent export of the pinned Mathlib." Also: U1's label "Type structurally equal to the
  recipe statement, exported in a container that mounts only `Statements.lean`. Closes the forged olean and `skipKernelTC` holes and
  the statement-gate and axiom-allowlist holes route (a) left open."
- **The product must.** Show the label wherever a statement is said to be checked, resolve names against the pinned environment, and
  never present structural equality of a statement with a reference as agreement with the user's meaning: that is the Confirm step.

### F7. Sample agreement is evidence, never proof

- **Claim.** 33 of 33 sample points agree with the theorem and 17 of 33 with the initial expectation; the two are separate
  comparisons. The label: "Sample agreement is evidence about this grid of points, never a proof. It does not establish a claim
  and does not stand in for Lean's own results; it shows what the reflected expression does at these exact points."
  (`intent/labels.py`, `SIMULATION`; `explore/out/rows.json` `9ea86ca5cdbc293d4921808dfc285fcd6ef8a4ff4a19dd49c9826ac3cccab956`.)
  The 16 negative points are not violations of the corrected claim: they stay as counterexamples to the original expectation.
- **The product must.** Keep simulation its own status, use exact rationals with an independent integer recomputation, cite
  provenance on every row and figure, never let simulation raise or stand in for a formal status, and never turn a histogram of a
  grid into a probability statement.

### F8. What reflection must do

- **Claim.** The reflection is a computed view from a trusted environment, not a checked result: `reflect/out/reflection.json`
  (`76bcc1b285a69da579a752ed70296154eefdabc263d5f177801dc2d7fc85b335`) carries the declaration, quantifier, hypotheses, the
  relation as a tree, the type text and its hash, the source pin, the module list hash (4,051 modules, one outside core and Mathlib:
  the reflector), and a record hash; its own `trust` field says "computed view; reflector is in-process elaborator code (P2)".
  The trust review returned it once because the reference instances and the origin were read from a process that had the claim file loaded
  (an `instance` line poisoned the reference; `originOf`'s prefix match labelled `MathlibEvil` as pinned Mathlib).
- **The product must.** Reflect in a process that has not loaded the claim file, against fixed named instances with a module check
  on instance constants, with origin by exact module identity; state the domain and hypotheses explicitly; refuse what it does not
  support by naming the construct (no guessed output); refuse a relation that collapsed to `True`; seal the record with a hash that
  is an integrity check, not a signature; and label the result a computed view.

### F9. What the reconstruction check must do

- **Claim.** The round trip compiles the reflected relation to Lean with a restricted compiler (no record string enters the Lean
  file; the variable name, integers and node classes are validated first), checks it in two processes, and accepts a theorem only
  when process 1 is clean for it and process 2's axioms are within the allowlist. Rejections come only from the first compile; a
  crash, timeout or early exit is "no result (cause)", never accepted and never rejected. `reconstruct/out/roundtrip.json`
  (`e56d818e4588488808e4504df5a2e7eeb08ab24a004e53f86cbfa7029e53a85c`), `reconstruct/DELIVERY.md` (hash above).
  **U3 limit: generated instance only.**
  Label (`intent/labels.py`, `U3_THEOREMS`): "Replayed and axiom-checked. The statement is compared only with a recompile of the same
  file, so this shows no tampering after the source, not that the statement is right. Closes the compiled-module and `#axioms_json`
  holes."
- **The product must.** Check the reconstruction by reference to the imported constant (`type_of%`), never by retyping it; test the
  operator rule with a broken mapping that must be rejected (`Abs(x) -> x`, refuted at -3); not let a planted file read as a pass;
  say "generated instance only" wherever it is shown; and not claim the compiler correct, or the reflection a proof. The equality
  it establishes is between two statements in Lean; whether the statement is right is the user's.

### F10. What status separation must do

- **Claim.** Five statuses, each from its own files, none standing in for another: formal (routes (a) and (b), named per row), audit
  (route (b)), round trip (generated instance only), simulation, intent. Failed, missing, stale or unreadable evidence reads "not
  established" with its cause; a crash, timeout or nonsense reads "no result" with its cause; a label is never part of a state
  text. Freshness is recomputed on the host (`Claims.lean`, `Refutation.lean`, `Roundtrip.lean`, `statements.sh`, the generated
  `Audit.lean`, `Statements.lean` and the image must all be listed and equal); exit codes must be the integer 0 (`0.0`, `False`, `"0"`
  read "not established"). `intent/out/status.json` (hash above), `intent/status.py` (hash above).
- **The product must.** Keep the states and their causes in the same words everywhere, carry every label verbatim from one module
  (`intent/labels.py`) and pin each by an exact-string test, keep route (c) display-only and outside every status, show the
  unrestricted cancellation only as "refuted (negation checked)" (never "proved"), and give the Confirm step no shortcut: the
  confirmation is typed at a terminal, derives its claim from the records, refuses a different one, and the label says it is not
  authenticated: "this checks the asserted identity against the configured role; it does not authenticate a person". Anyone who can
  write the store can forge a record that passes the field checks; the record hash is an integrity check, not a signature.

### F11. Exit 0 proves nothing; membership and hashes do

- **Claim.** `leanchecker` exits 0 on garbage, so a replay verdict needs membership of each declaration in the hashed export and a
  matching count where the tool gives one. Each tool is identified by its binary SHA-256 (`audit/report.json`), the export hash is
  recorded by the exporting container and re-checked by the host before each replay, and a lock stops two audits sharing `.exports`.
- **The product must.** Never read a checker's exit code alone; record tool identity, input hash, membership and axioms; keep the
  replay all-or-nothing in its wording ("one bad declaration fails every row"); and record "could not run" and "no result" as their
  own outcomes.

## 6. The final `run.sh all` output

PLACEHOLDER (PM): paste the output of `bash spikes/demo-sign-loss/run.sh all` after U10 and U11 land: the command, each target's
exit code, the tail of each, and the overall exit code, with the date and the commit. U9 did not run it.

## 7. Hash check

Every hash in this file is the SHA-256 of the file as committed at `27c9406`:

```
git show 27c9406:spikes/demo-sign-loss/<path> | shasum -a 256
```

Files whose hash is quoted in short form (`362a34a5...`, `6ee29e04...`, `b4a5a211...`, `a50e0899...`) are prefixes of the full hashes
given in full elsewhere in this file or in `audit/report.json`. The export files (`*.ndjson`) are git-ignored and are cited by the
hashes the audit recorded, not re-hashed here.

---

# U0: environment (kept from the unit log; still true)

Date 2027-01-01. Host: macOS, docker. Every container was `--rm`, named `glassbox-wp23-*`, `--network none`, with
`glassbox-skeleton-mathlib` mounted `:ro`. Only version queries, `ls` and `--help`; no elaboration, no Mathlib import.
No download; the prototype bundle was read, not run.

## Commands and results

```
$ bash spikes/demo-sign-loss/env/test_env.sh          # written first; run before env.sh existed: 8 FAIL (no target 'env'), rc=1
$ bash spikes/demo-sign-loss/env/test_env.sh          # after env.sh
PASS clean run (rc=0)
PASS wrong digest (rc=1, message digest-mismatch)
PASS writable mount (rc=1, message mount-writable)
PASS network on (rc=1, message network-on)
PASS wrong arch (rc=1, message arch-mismatch)
PASS wrong lean (rc=1, message lean-version-mismatch)
PASS wrong mathlib rev (rc=1, message mathlib-rev-mismatch)
PASS file too large (rc=1, message file-too-large)
test_env: all passed                                  # rc=0

$ bash spikes/demo-sign-loss/run.sh env               # rc=0
image digest: sha256:8fc5b4987fc606086f2856c4b803e3698ae45fdd648a46eedbdac8748e4482a6
uname -m: aarch64
lean --version: Lean (version 4.37.0, aarch64-unknown-linux-gnu, commit 8ace68f13a4e75a6379035dc8cb6366221ca8c1d, Release)
mathlib rev (lake-manifest.json in the volume): b19a33db3379b26e9dd8e640ee93c4f0548fca0a
mathlib rev (git HEAD of the checkout in the volume): b19a33db3379b26e9dd8e640ee93c4f0548fca0a
volume mount: /dev/root /cache ext4 ro,relatime,discard,errors=remount-ro,commit=30 0 0
write probe on the volume: refused
network interfaces in the container: lo,
env: all checks passed
```

How each fact was read. The "image digest" is the image ID (the sha256 of the image config) from
`docker image inspect glassbox-skeleton --format '{{.Id}}'`; the image is a local build, so it has no registry digest. The Mathlib
rev is read two ways inside the container, from `/cache/project/lake-manifest.json` (the `mathlib` entry) and from `git rev-parse HEAD`
in `/cache/project/.lake/packages/mathlib`; both equal the pin. The mount is read-only by its `/proc/mounts` options and by a write
probe that was refused (the probe runs only when the mount already says `ro`, so a writable volume is never written to). The network
is off because the only interface is `lo`. The planted failures use `EXPECT_*` overrides and `ENV_PLANT_MOUNT=rw`,
`ENV_PLANT_NETWORK=on`. The size check lists `git ls-files -co --exclude-standard spikes/demo-sign-loss`. Tests write their json to
a scratch file; `audit/env.json` is from the clean run only.

## Tool presence (no download; `audit/env.json` has the paths and commands)

Toolchain bin: `/opt/elan/toolchains/leanprover--lean4---v4.37.0/bin/` (the elan shims in `/opt/elan/bin` are `lean lake leanchecker ...`).

| Tool | Present | Evidence |
|---|---|---|
| Lean export tool | yes: `leanexport` in the toolchain bin | `leanexport --help` printed the meta line `{"exporter":{"name":"lean4export","version":"3.1.0"},"format":{"version":"3.1.0"},"lean":{"version":"4.37.0",...}}`. No separate `lean4export` on PATH. `lean --help` has no export mode |
| `leanchecker` | yes | `leanchecker --from-export /nonexistent.ndjson` fails on the file, so the flag is accepted. A paranoid sibling `leanchecker-paranoid` is also present, same flag |
| `lean4lean` | yes | `lean4lean --import /nonexistent.ndjson` fails on the file. Run with no argument it tried to replay the toolchain's own `.olean` files and reported "incompatible header": do not run it without `--import` |
| `nanoda_bin`, `con-leche`, `con-ron` | yes | `nanoda_bin --help` first line `nanoda_bin 0.4.31`; `con-leche`/`con-ron` `--help`: "Check Lean declarations from a lean4export file or from .olean modules", with `--compare CHALLENGE SOLUTION`. Lake's `--paranoid` names all five external checkers |
| `lake check` | yes | `lake check --help`: options `--from-export`, `--paranoid`, `--inadvisably-no-sandbox`, `--json`; needs `bwrap`. Lake 5.0.0-src+8ace68f |
| `lake comparator` | yes | `lake comparator --help`: `--config`, `--challenge-from-export`, `--solution-from-export`, `--paranoid`, `--json` |
| `bwrap` | **no** | `command -v bwrap` empty in the image; the prototype's `lake check --paranoid` also stopped with "needs `bwrap`" (bundle `sqrt-export-audit.stderr`, exit 2) |

The prototype bundle (read, not run): `sqrt-export-manifest.json` names `demo.ndjson`, 47,792,263 bytes, sha256
`3fe1e7c5189b0756889c245e7aed4e6fa4fb51c99d762f4117f34b4c512c3566`, six declarations, axioms `propext`, `Classical.choice`,
`Quot.sound`. Its report says it was checked by the default kernel and `leanchecker-paranoid` (both `--from-export`) and `lean4lean
--import` (10,924 declarations), and that `lake check --paranoid` did not start for want of `bwrap`. Those numbers are claims, not
results here; U7 regenerated the export (section 3) and recorded its own.

## Trust routes (from the scope's Trust section, against this image)

- **(a)** `lake env lean` on our own file in the image. Possible. Shows only that our file elaborated and the kernel accepted it
  in that process; it cannot show anything against a file that is itself code.
- **(b)** independent replay of an export: `leanchecker --from-export` (default and paranoid) and `lean4lean --import`, by calling
  the standalone tools directly. It shows the exported declarations and their dependencies type-check under separate kernels, and
  which axioms they use; not the whole library, the reflector, the compiler, SymPy, plots or intent; a modified artefact is
  re-exported. `con-leche`, `con-ron` and `nanoda_bin` are present and could be added as evidence; the scope lists three.
- **(c)** `lake comparator`, the Mathlib theorem as trusted statement. Could not run: it needs `bwrap` (section 4, item 1).

Known P2 holes, each labelled where it applies: (1) a claim file is code: `elab` and `run_cmd` can write a forged output and exit 0,
so route (a) on its own is evidence about honest files only; (2) the reflector is itself elaborator code run in-process, so the
reflection is a computed view from a trusted environment, not a checked result; (3) a text scan is never the guarantee; (4) imported
Lean runs at import (R-20): trusted here by the pin, the network being off and a read-only volume, checked from inside (`run.sh env`).
The unrestricted cancellation claim is never labelled proved. A checker that crashes or times out is "no result" with its cause,
never proved, false or refused.

## Findings from U0

- An export tool IS present (`leanexport`), so route (b) is not "could not run" for want of a tool.
- Route (c) through Lake cannot start without `bwrap`; a no-sandbox run is the only way and is not used here.
- `leanchecker --help` and `lean4lean` with no argument are not safe light probes; the environment probe uses a nonexistent file.
