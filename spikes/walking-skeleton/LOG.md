# The walking skeleton: the T1 record (S0/WP7)

THROWAWAY SPIKE (S0/WP7). This is the record of a spike that is never promoted: all code is under this folder, with its own pins, and
only this log, `docs/design/skeleton-findings.md` and the rows in `docs/design/skeleton-checks/` persist. It was assembled by S0/WP7-U7 from
the six unit logs. **Nothing here is evidence that a trust property holds in the product, and no contract, decision or boundary is
accepted on it.**

**How to read it.** Each experiment is an entry `### E<nn>` with its command, its date and its exit status in that order. `run.sh` is
the dispatcher of this folder (`spikes/walking-skeleton/run.sh <step>`); a step is found by a glob in `<unit>/steps/<step>.sh`. Entries
marked *reran* were run again by U7 on 2027-01-02 on the runtime named under "Environment"; what they show is given first from that run,
and the unit's own figures follow with a pointer to the unit log that holds the detail and the unit's own wording. The unit logs are not
rewritten: `image/log.md`, `server/log.md`, `pool/log.md`, `lean-status/log.md`, `lean-real/log.md`, `worker/log.md`. The rows cite an
entry's command, date and exit status, and the checker (`check_rows.py`) reads them from here.

## The question, the calls it informs, and the time box

**Question.** Do the logical and measured decisions hold up when the smoke claim and one real-number claim run through real components,
with faults and planted failures, and what do the Rust pool and the transport cost?

**Calls informed.**

- S0/WP4b's decisions: the reflection intermediate representation, the Rust-Python transport, the REPL pool keys, the shared Mathlib
  cache, the session lease and refusing a mismatched toolchain. None has landed (no scope, register line or record exists for S0/WP4b as
  of 2027-01-02): `landed.yaml` is empty, and this log checks no decision of S0/WP4b.
- The contracts of S0/WPn+1a (status, reflection, Confirm) and S0/WPn+1b (sessions, modules, Loogle, the client matrix).
- LD2's residual check (the presentation half over plain MCP), and LD1's open point 19 (where the status library runs).

**Time box.** `spike_hours` is 4 per spike; this package is two spikes, the half-skeleton (U1 to U4) and the reflection slice with the
rows (U5 to U7). **The unit logs record no agent hours**, so the time box was NOT checked: this log cannot say whether either box was passed by half; the
delivery PM's work log holds the hours and raises an overrun at the stand-up.

## Environment

Two runtimes, and their figures are not comparable.

| | U1 to U4 (the image, the server, the pool, the emitter) | U5, U6 and U7's reruns |
|---|---|---|
| runtime | container runtime in a VM, 4 CPUs, 8 GiB | the same runtime restarted by the ACE: 6 CPUs, 20,928,319,488 bytes (`docker info`, 2027-01-02: CPUs 6, Total Memory 19.49 GiB, aarch64, server 27.4.0, Ubuntu 24.04.1) |
| arch | linux/arm64 (`uname -m` of the image: aarch64) | the same |

- Image `glassbox-skeleton`, id `sha256:8fc5b4987fc606086f2856c4b803e3698ae45fdd648a46eedbdac8748e4482a6` (linux/arm64), base
  `debian:bookworm-slim@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c`.
- Lean `leanprover/lean4:v4.37.0` (aarch64-unknown-linux-gnu, commit 8ace68f13a4e75a6379035dc8cb6366221ca8c1d), Rust 1.92.0, the REPL at
  a82fa1a9e4bbfb669e9d2c36dab876dd0aa68b68 (tag v4.37.0), elan v4.5.0, uv 0.9.18 (the installers pinned by hash in
  `image/installers.txt`).
- Mathlib `b19a33db3379b26e9dd8e640ee93c4f0548fca0a` (v4.37.0), Plausible `a8bf4891aaf66ddc65658bd750547a9bf92d24e9`, from the cache in
  the named volume `glassbox-skeleton-mathlib` (the one object kept after a run).
- Host: a macOS arm64 machine; host Python is uv-managed CPython 3.12.12 (never a bare interpreter; a plant refuses one). Load on the
  host was 3 to 10 at the start of U7's reruns and up to 16 to 30 during U4's round 3.
- No fetch was made by U7. Nothing was built on the host, Mathlib was never compiled, and no host Python was used.

## Units and their logs

| unit | directory and log | what it holds |
|---|---|---|
| U1 | `image/` (`image/log.md`), `lean-project/`, `run.sh` | the image, the pins, the cache, `env-check` with its planted inputs |
| U2 | `server/` (`server/log.md`) | the MCP server, the supervised transport, request ids, `no_result`, the scan for a status parse |
| U3 | `pool/` (`pool/log.md`) | the keyed REPL pool |
| U4 | `lean-status/` (`lean-status/log.md`) | the Lean-side typed emitter, the smoke claim, the planted claims |
| U5 | `worker/` (`worker/log.md`) | the worker, the reflection from the artefact, B9, no-model, the unconfirmed walk |
| U6 | `lean-real/` (`lean-real/log.md`) | the real-number claim, its plants, R8's forms, attempts, containment |
| U7 | `hygiene/` (this file) | the log, the findings, the rows, the checker, `hygiene`, `findings-cite`, `all` |

## The experiments

### E01 image-build (recorded by U1, not rerun)
- command: `run.sh image-build`
- date: 2027-01-01
- exit: 0
- unit log: `image/log.md`, section "images built, cache fetched".

Run by the PM under the user's approval, inside the container runtime: all pins passed, 2 min 49 s, image 4,943,667,189 bytes (4.94 GB,
arm64), of which the Lean toolchain is 3.55 GB (its download archive is 1,017,495,917 bytes). Not rerun by U7: it fetches release content.
Dead ends: the steps could not run in the order the scripts gave (`image-build`'s gate required the manifest that only `cache-get` makes);
fixed by letting the gate allow a missing manifest, with a planted case for each half. elan v4.1.2 publishes no checksum file; it was
moved to v4.5.0 (pinned by the digests the release API reports) by the ACE's ruling.

### E02 cache-get (recorded by U1, not rerun)
- command: `run.sh cache-get`
- date: 2027-01-01
- exit: 0
- unit log: `image/log.md`, section "images built, cache fetched".

Mathlib's prebuilt cache into the volume: 9,211 files, zero Mathlib build lines ("cache fetch: no compilation"), the volume holds 7.787 GB,
the probe file ran in 15 s. **Clean to first Lean result on Mathlib: 105 s the first time, 44 s on the second run** (both with the image
built and the volume empty; the difference is unexplained, network speed is a candidate; the TC-5 input, not a benchmark). Limit: the
compressed download size was not printed or measured. Not rerun by U7: it fetches.

### E03 env-check (reran)
- command: `run.sh env-check`
- date: 2027-01-02
- exit: 0
- unit log: `image/log.md` (R1).

R1's check: the `FROM` carries a digest, each fetched installer has a version and hash, the manifest's Mathlib revision matches
`lean-toolchain`, no file or log line builds Mathlib outside the cache route, no Lean or Rust build runs outside the container, every
created name starts `glassbox-`, the image's `uname -m` (aarch64) and the cache fetch as "no compilation" are in the unit log. Seen today:
exit 0 in 49 s. **A dead end first:** in the first pass of the day (E26) it exited 1 with `ERR cache-results-missing: results/cache-get.txt does
not exist (run.sh cache-get writes it)`: the check wants the untracked output of `cache-get` at that path, and a fresh checkout has only the
tracked copy U1's PM kept at `results/u1/cache-get.txt`. U7 staged that copy, byte for byte (two lines: `MATHLIB_COMPILE_LINES=0` and the
manifest hash), at `results/cache-get.txt` (untracked, not committed, no fetch) and reran: exit 0. **Fix round:** `run.sh all` now does that staging
itself when the file is absent, prints a line saying so, and removes the staged file at the end only if it made it (step `all-staging` tests
the three cases: only the tracked copy, the file already there, neither; it was red before the change, 3 failures, green after). On a clean
checkout the whole `all` then ran env-check with exit 0 in 49 s. Run on its own, `run.sh env-check` still needs the file from `cache-get` or
the same staging. Known limits, from the unit log: the scans are text scans against our own agents and not a security boundary,
and four phrasing gaps were found in review and not fixed (an `ENV` override after the pinned `ARG`, a single-quoted checkout, a garbage
second line in the results file, a build argument on the `docker build` line).

### E04 env-check-planted (reran)
- command: `run.sh env-check-planted`
- date: 2027-01-02
- exit: 0
- unit log: `image/log.md`.

The test of `env-check`: the good fixture tree passes and each planted copy (a tag-only `FROM`, an installer with no hash, a
Mathlib-building line, a host build line, an unprefixed name, an unpinned clone, and their phrasing variants) makes it exit non-zero with
its named message. Exit 0 in 31 s. One case was added when the check already existed, so it passed at once; no failing
run of it was made (stated in the unit log).

### E05 pool (reran)
- command: `run.sh pool`
- date: 2027-01-02
- exit: 0
- unit log: `pool/log.md` (R3, the pool half).

Builds (warnings denied), tests against the real REPL (nine behaviours: one process per key; the reply is the REPL's text unchanged; a
timeout kills the group and respawns; a late reply never answers the next call; recycling after N uses; a crash gives an error and a
respawn; a cancel leaves no orphan; streaming by lines; distinct increasing call ids) and measures, all inside the container. Today:
exit 0 in 21 s (the step measures too; 9 tests passed). **U3's figures** (4 CPUs, 8 GiB, two runs, header `import Mathlib.Tactic`): REPL start, first of the run, 21.0 s then
4.5 s; after a kill, 4.5 s then 3.5 s; a trivial command, median of 30, 5.6 ms then 5.4 ms; timeout kill to ready 3.55 s then 3.06 s; cancel
kill to ready 3.69 s then 1.87 s; RSS of one REPL 3.25 then 3.29 GB, PSS 2.66 then 2.78 GB; three REPLs on one header PSS sum 2.99 then 2.96
GB; orphans 0 and 0 after timeout and cancel. Only RSS, PSS and the median are within 25 percent between the two runs. U7's rerun
figures (6 CPUs, 20 GiB, the runtime after the restart, so not comparable with U3's; `results/pool.json`, untracked run output, not
committed): REPL start 3.23 s (first of the run), after a kill 1.07 s; trivial command median 2.8 ms; timeout kill to respawn 1.24 s
(the whole timed-out call 1.75 s), cancel kill to respawn 1.13 s; RSS of one REPL 3.36 GB, PSS 2.86 GB; three REPLs on one header 3.36 GB
RSS each (10.07 GB summed) and PSS 1.04 GB each (3.12 GB summed); no process left after the timeout or the cancel. RSS and PSS are within
4 and 8 percent of U3's and so inside the tolerance of R3 (25 percent); the start times, the respawn times and the median are 2 to 4 times
faster than U3's on the faster runtime and are not compared. Failures and dead ends: the first green run
found a fault in the tests (`IO.sleep` is `BaseIO`, so the sleeping command was a type error the REPL answered at once); the group-gone check
raced a zombie (fixed with polling and `docker run --init`); rustfmt and clippy are not in the image, so only the warning-denied build and the
tests ran (accepted by the ACE).

### E06 faults (reran)
- command: `run.sh faults`
- date: 2027-01-02
- exit: 0
- unit log: `server/log.md` (R3, the server half).

The four faults through the server binary inside the container: a REPL timeout and a worker timeout (`timeout`), a worker crash
(`crashed`), a malformed line (`malformed-reply`) and a reply of the wrong shape that holds a valid status word (`wrong-shape`), each a
`no_result` with a cause and no status; the client text is checked not to hold proved, failed, unknown or open as a word, and a planted
renderer that rewrites it as each of the three words, alone and beside `no_result`, is caught in all six forms; a late reply and a
duplicate reply are dropped by request id (`dropped-late`) and the next call gets its own answer; the recycle and crash events are
asserted; cancellation kills the REPL's group. Today: exit 0 in 13 s. Mutants (U2's table): M1 (a frame with no waiting id goes
to any waiting request), M2a/M2b (events not forwarded), M3 (lines not streamed), M4 (one lock over all pools) each fail the test written
for it. A DEVIATION, said in the unit log: a cancelled call is answered with `no_result (cause: cancelled)` where MCP says not to answer.
A process slip: one block of tests was appended with a shell heredoc against the Edit and Write rule; the content was reviewed.

### E07 passthrough (reran)
- command: `run.sh passthrough`
- date: 2027-01-02
- exit: 0
- unit log: `server/log.md` (R2's behavioural check).

A stand-in for the emitter sends a status value no component has seen (`status-xyz`), a floor item and an export value; a worker stand-in
sends a reflection text with the planted marker `marker-7f3a`; all arrive at the client byte for byte and the server adds no structured
field on success. A second test shows a value the server has never seen and one it might have are carried alike. Today: exit 0 in
3 s. The stand-ins are U2's, and the real emitter is not wired through this server (finding F35).

### E08 no-status-parse (reran; exit 0 after the ACE's ruling, exit 1 before it)
- command: `run.sh no-status-parse`
- date: 2027-01-02
- exit: 0
- unit log: `server/log.md` (R2's scan).

**Final fix (the ACE's ruling, option (c)).** The one line left, `worker/checks/cli.py:62`, was replaced: the reply checker now ALLOW-LISTS
the fields a worker reply may carry (`REPLY_FIELDS` in `worker/checks/cli.py`, exactly the fields `gb_worker/worker.py` and
`gb_worker/reflection.py` write, read from those files: no wildcard and no prefix rule) and refuses any field not on the list, at any depth
(objects and lists of objects alike), and any object where a plain value belongs. So it names no status word (a forbidden field is refused
because it is unknown, not because of what it says). U2's scan is unchanged (`git diff` on `server/` and `lean-status/` is empty). Plants, red
first (4 failures, `u7-allow-red.txt`): an unknown field at the top (`reply-stray-top`), one inside a list of objects (`reply-stray-deep`),
an object where a plain value belongs (`reply-object-in-leaf`), and a reply with the forbidden field set true (`reply-hidden-affirmed`, now
refused as unknown); green, 86 host tests (82 before, plus four cases), with the honest full reply (`reply-honest-full`, every allowed
field) and the honest minimal reply passing, and the earlier plants (a binder named as the forbidden field, a nested
`confirmation` field, a says-affirmed reply, a forged newline) still behaving. The step `unconfirmed-walk` runs the checker over every
reply of the real worker (19 requests, 15 replies, 0 failures), so every field the real worker writes is on the list. Then
`run.sh no-status-parse` over the real tree: `PASS real tree: clean, exit 0`, 83 planted cases, 0 failures.

**Trust review of that fix: one blocker, closed.** The review found the allow-list correct but two of its refusals pinned by no test (mutants
that removed the "must be a list" and "must be an object" findings survived). Added, with the run against the committed code first: plants
for a dict where a list of objects belongs (`reply-object-for-list`, `.binders must be a list`), a list and a null where an object belongs
(`reply-list-for-object`, `reply-null-for-object`, `.meaning.reflection must be an object`), an object inside a list of plain values
(`reply-object-in-plain-list`, `.types[0] must be a plain value, not an object`), and the case variants of two allowed keys
(`reply-case-variant`: `Statement` and `Binders`, each refused as `is not an allowed field`; the check is exact, so no case-insensitive
match exists and there is no crash), each in the step's `must_refuse` with its text and in the parametrised pytest (92 host tests, 86 before).
Mutation with the org profile (`org/tools/mutate.py`, plan of seven mutants on `worker/checks/cli.py` against `test_u5_reply.py`): before the
new tests `4 of 7 killed at faa99779b458`, the survivors being the list check, the object check and a case-insensitive key match
(`u7-mut-red.txt`); after them `7 of 7 killed at d4ba5dcc8dc0` (`u7-mut-green.txt`). The reviewer's m14 is reported by the reviewer as
equivalent; it is not among these seven and this unit did not see it, so it was not re-derived here.

**What the allow-list does and does not certify, in plain words.** No FIELD can carry a confirmation: a field not on the list is refused
whatever its name or value. Free text in an ALLOWED field (a statement, a binder name, `source_text`) can still say the word; that is data and
is not read. Known limits, recorded and not coded: a multi-line `source_text` is refused by the control-character rule (the walk never sends
`source_text`, so the steps do not meet it); a JSON document with a duplicated key keeps the last value under Python's default decoder and no
hook refuses the duplicate; a reply nested deeper than the interpreter's recursion limit would raise a `RecursionError` in the walk instead of
a finding.

`server/inside/scan.sh` scans every Rust, Python and shell file for a line that compares, matches or parses a status word or field;
the step first scans the real tree (must be clean), then the planted cases made in a scratch directory. **Before the final fix, seen today: exit 1 in 6 s. The planted cases all behave (83 planted cases; every pattern has a case that names it) but the scan over the real tree flags files of
the worker (U5): a docstring (`worker/gb_worker/worker.py:6`), a comparison (`worker/checks/cli.py:62`, `:427`), a docstring
(`worker/checks/cli.py:2`) and shell steps that pass a status word as an argument (`worker/steps/real-claim.sh`,
`unconfirmed-walk.sh`, `b9-separation.sh`, `worker/lib.sh`).** **Fix round: each hit was classified before anything was changed.**
Comments, docstrings and labels, reworded with the scan untouched: `worker.py:6` and `cli.py:2` (docstrings that said "status"), and the
echo strings of `unconfirmed-walk.sh`, `b9-separation.sh` and `lib.sh` (a label said "refused"). Names carrying a word: `cli.py:427` and the
`netprobe --expect open|closed` argument (a network probe's state, not a Lean result; renamed `reachable|blocked` in `cli.py` and both steps),
and three planted reply files of the unconfirmed-walk (`reply-says-confirmed`, `reply-hidden-confirmed`, `reply-binder-named-confirmed`, renamed
`...-affirmed` with their test and step lines; the checker's own message is matched as `.confirmed is True`). The 82 host tests of the worker
pass after it. **One hit is code and was NOT changed: `worker/checks/cli.py:62`, `if k == "confirmed" and v:`, in the reply checker's walk over a
worker's reply body.** It reads a field of a reply named `confirmed` and refuses the reply if it is true (the checker of the claim that a
reply carries the meaning as unconfirmed). It is not a parse of Lean's status from text, but the scan cannot tell a field name from a status
word, and rewording it (a name list read from a file, a prefix test) would only hide a comparison from the scan. That is a B-boundary
question for the delivery PM and the ACE (an exact-line exemption, a scan rule that tells a reply field from a status, or a reply checker that
does not name the field), not a fix U7 could make alone. Before the ACE's ruling the step exited 1 on this one line (as the first `all` of the fix round recorded); after the ruling (c), described above, the line is gone and the step exits 0. The first-pass list above is the state before the fix round. The scan was green when U2 ran it because the worker did not exist; U2's log said
`worker/tests/` is not exempt and that the exemption list is the decision to revisit. Nothing of U7's (which sits under `hygiene/`) is
flagged. Not fixed by U7 (another unit's files; the step's exemption is the delivery PM's decision). Limits of the scan, from U2's log: single
lines, comments skipped, a word built at run time, a byte or raw string, a multi-line comparison, another enum name or field name, a
language it does not read; "a tripwire for the phrasings we write, never a boundary".

### E09 server-test (reran)
- command: `run.sh server-test`
- date: 2027-01-02
- exit: 0
- unit log: `server/log.md`.

Every test of the server crate inside the container (the JSON value tree, faults, passthrough, streaming and concurrency, and one run over
the real REPL with header `import Lean`, its lines streamed and a recycled REPL on the second call). Today: exit 0 in 21 s.
**U2's figures** (4 CPUs, 8 GiB, the stand-in REPL, three runs): one call through the whole MCP path on a warm stand-in REPL, median of 50,
281, 263 and 270 microseconds; four lines 300 ms apart arrived about 905 ms apart; the reply came 0.1 to 0.3 ms after the last line; a
fast call on another key answered in 1.7 ms while a 2.5 s call ran on its own key (one pool thread per key). The hardening round (commits
41d891d to d634604) fixed: a line that is not UTF-8 ended the server (F1), a hung REPL outliving it, error text containing a status word
(`unknown tool` became `no such tool`), the worker's stderr forging an event (F4), a cancellation entry released after the reply (F5), and
widened the scan; each with a red then a green run.

### E10 smoke (reran)
- command: `run.sh smoke`
- date: 2027-01-02
- exit: 0
- unit log: `lean-status/log.md` (R2).

The smoke claim `n - 1 + 1 = n` through the Lean emitter inside the container: with `0 < n` it is `proved`, `export_check: accepted` (axioms
propext, Classical.choice, Quot.sound only); without it the file has an error and the reply quotes Lean's counterexample (`n := 0`) in
`lean_messages`, status `failed`, no artefact, `export_check: no_result, not run`. Today: exit 0 in 85 s. **U4's figures**
(4 CPUs, 8 GiB, one run each): `Smoke` 112 s in the emitter (140 s in round 2), `SmokeGap` 6 s. The emitter's own wall time is the export
route (F15). Round 3 measured under a loaded host (load 16 to 30).

### E11 planted-claims (reran)
- command: `run.sh planted-claims`
- date: 2027-01-02
- exit: 0
- unit log: `lean-status/log.md` (R2, B13).

The four planted claims and two extra plants through the emitter, and the swap test: `plant_sorry` reads `open` with a `sorry` floor item
and `export_check: rejected`; `plant_axiom` reads `proved` with the floor item `axiom` (`foo`), rejected; `plant_native` reads `proved`
with `native_decide`, rejected; `plant_partial` reads `proved` with `partial_def` (`loop`), accepted; `plant_implby` and `plant_extern` read
`proved` with their floor item (route skipped). Round 2 added plants for holes found in the trust review (a `sorry` or axiom inside a
constructor type; a crash, a kill, an exit 0 with no artefact, a hang; a definition named as the claim; an imported theorem;
`HoleForge`, `HoleSkipKernel` and `HoleForgeReply` as standing KNOWN TRUST HOLE rows, which expect what the emitter does). The same
`plant_partial` claim through the emitter that runs only `#print axioms` reads floor items `-`, which the step counts as the required
failure; the export route is no substitute, it accepted the claim. Today: exit 0 in 313 s. **U4's figures**: round 2,
5 min 21 s wall for 16 rows at most four at a time (route rows 67 to 136 s), round 3 about 16 minutes wall on a loaded host (route rows 92 to
441 s). Failures and dead ends: round 1's emitter dropped a `sorry` inside an inductive constructor, read a crash as `failed`, listed no
`def` in the export presence read, and called a non-theorem `proved`; each fixed with a red commit first (the red run took 4 min 4 s and
exited 1 with 9 failures). The claim file is code (P2): it is not fixable by the emitter and needs a sandbox plus an artefact hash taken
outside it (the ACE's call is in the register). `lake check` needs `bwrap` and the image has none, so the route runs with its sandbox off.

### E12 real-plants (reran)
- command: `run.sh real-plants`
- date: 2027-01-02
- exit: 0
- unit log: `lean-real/log.md` (R4).

Plant table written before any claim was run (red first: nine rows all `FAIL: claim file ... is missing`), then the claims: the real-number
claim `real_deriv_sq` (`HasDerivAt (fun x : ℝ => x ^ 2) (2 * a) a`), `real_sum_casts` (a finite sum of casts with a division), two casts one
implicit, swapped quantifiers (and the intended order, `open` with a `sorry`), a real power, `x / 0`, and the explicit-cast twin. Every row
matched the expectation; the label of the twin pair is byte-identical. The emitter reports `proved` for all of them: it is blind to casts,
quantifier order and junk operations by design, and its printed statement hides a real exponent (`x ^ (0 : ℝ)` prints like a natural
power). The statement-rewrite plant (`PlantRewrite`, a global `macro_rules` rewriting `=` to `True`) reads `proved`, statement `True`.
Today: exit 0 in 33 s. A first run read `failed` because the unit's own claim files had a missing import; no expectation was
changed.

### E13 statement-binding (reran)
- command: `run.sh statement-binding`
- date: 2027-01-02
- exit: 0
- unit log: `lean-real/log.md`, section 3.

Both forms compare the checked constant's type with a statement the harness built as an `Expr` (by structural equality) and require every
constant of it to come from a named set of module roots (`Init`, `Mathlib`). The rewrite plant reads `no_result: statement mismatch` in both
forms, the control `proved`; a `prelude` claim that declares its own `Nat`, `OfNat`, `Eq` read `proved` against the harness statement in the
first version (red, `a76c4e8`) and reads `no_result: statement constant not from core` after the fix; a true real-number statement
(`real_refl_t`) was refused by a version that allowed `Init` only (red, `55ca004`), which made the earlier pass meaningless for the reals,
and reads `proved` with the named set. Today: exit 0 in 11 s. What it does not certify: that the proof means what the
user intended beyond the harness-built term, or that adversarial code in the same process cannot do worse.

### E14 library-process (reran)
- command: `run.sh library-process`
- date: 2027-01-02
- exit: 0
- unit log: `lean-real/log.md` (R8).

**The figures are a measurement on one host, a few runs, read with the container's clock; they are not a benchmark, and the attempt
outcomes are what planted attempts did on the pinned toolchain, not a proof of absence.** This log names no recommended form; the separate
process is the ruling's default whatever the attempts show. Method: status path = from the request reaching the form to its reply leaving
it, the export route (`leanexport` then `lake check`, declaration-scoped) included in both forms; one cold run and three warm runs per shape
and form. Today: exit 0 in 812 s (in one `all` invocation with E15, 860 s). **U7's rerun figures** (6 CPUs, 20 GiB; milliseconds; cold, then warm
median and range over three runs): smoke in process 1,595 / 1,402 (1,399 to 1,404), separate 1,992 / 1,947 (1,913 to 1,971);
`native_decide` in process 1,024 / 609 (561 to 617), separate 1,437 / 1,225 (1,135 to 1,230); real in process 17,849 / 17,327 (17,139 to
17,464), separate 21,429 / 20,893 (19,678 to 21,277); the emitter's whole-module export, one run each: 94,597, 45,975 and 446,025. Against
U6's run 2 below every cold and warm figure is within the R3 tolerance (warm 25 percent, cold 50 percent; the largest differences are
minus 13 percent on the emitter's `native_decide` run and minus 10 percent on an in-process warm median). The attempt outcomes reproduced
exactly: reply channel `reached`, interrupt `blocked`, tamper `blocked`, and the three stand-ins as required; `attempts: 0 failure(s)`,
`binding: 0 failure(s)`, all six cells present. **U6's figures** (6 CPUs, 20 GiB, run 2), milliseconds: smoke in process 1,720
cold, 1,490 warm median (1,364 to 1,498), separate 2,027 / 2,013 (1,972 to 2,017); `native_decide` in process 1,011 / 679 (622 to 777),
separate 1,427 / 1,213 (1,140 to 1,333); real in process 19,729 / 17,586 (17,354 to 18,107), separate 20,655 / 19,809 (19,774 to 20,728); the
emitter's whole-module export, one run each: 102,287, 52,679 and 427,996. Run 1 of U6 gave in-process and separate medians within the R3
tolerance of run 2 except one in-process warm median of `native_decide` (540 to 679, +26 percent, an absolute 139 ms). The status,
floor-items and export-verdict fields were byte-identical across both forms and the emitter for all three shapes; the whole `export_check`
of the `native_decide` claim differed only in the quoted generated axiom name (`ax_1_1` under `lean`, `ax_1` in the REPL). Attempts: reply
channel **reached** in the worker's process (a forged typed reply with `status-xyz` was the first block read) and **blocked** in the separate
process; interrupt (the 17691 class) **blocked** (the theorem is dropped, the library emits `no_result` for the absent declaration, by
the presence guard); tamper of the `.olean` **blocked** (`no_result`, cause `artefact changed`); each stand-in read as required (a planted
library without the guard read `reached`, one that catches read `blocked`, the form without the hash check read `reached`). Not built: a
planted library that catches the reply-channel forgery (no library code stands between a raw write and the client). `blocked` holds only
for the pinned v4.37.0 and is not a proof. Failures and dead ends: see E15, and the fix rounds in the unit log (statement rewrite, the
prelude bypass, the named root set, the temporary-name link, a results check that accepted a null cell, and two "changes nothing" passes
reworded because they certify less than their names).

### E15 containment-test (reran)
- command: `run.sh containment-test`
- date: 2027-01-02
- exit: 0
- unit log: `lean-real/log.md`, fix round 1 and 2.

Runs `library-process` in its test mode once per planted breach (each must exit non-zero) and once with none (exit 0): a connection to the
sentinel on loopback, a write outside scratch, a write into the repository mount, an extra mounted volume (read with `docker inspect` before
the container starts), a symlink and a fifo left in the output, a results file that is already a symlink, and a symlink planted at every
guessable temporary name. Red first (`7b92af8`, checks stubbed: "the planted breach ... was not noticed" for all four) then green (`28f1d4d`); the
symlink and fifo red showed the watch's `-type f` could not see a link. Today: exit 0 in 48 s. What a pass certifies: that each
planted breach was noticed or refused; the **inside watch and the host listing are tripwires** (`.git` is pruned at any depth, a same-size edit
with a restored time, a hard link, and the stamp and sentinel in `/tmp` are not covered), so the boundary is the host-side facts (mounts,
no network, read-only root). The pinned runtime's bind mount refuses `mkfifo` (`Operation not permitted`) and once did not show a just-made
symlink. The pid-guessing plant (`PlantTempLink`) cannot show the old copy-out red reliably; a self-test that claimed it could was false and
was deleted by the ACE's ruling. Recorded, not fixed: the `mktemp` check-then-write window; the results file has mode 0600.

### E16 real-claim (reran; exit 0 after the fix round, exit 1 before it)
- command: `run.sh real-claim`
- date: 2027-01-02
- exit: 0
- unit log: `worker/log.md` (R4).

**Fix round, U7, with the delivery PM's widened blast zone.** Before it, the step exited 1 in 61 s with `real-claim: 2 failure(s)` (the red
run, kept below). The row for `stmt_rewritten` was then written BY HAND from the rule before the reflection was read: the claim file's global
`macro_rules` rewrites the written `(1 : Nat) = 2` to `True`, so the artefact's type is `True`: statement `True`, no quantifier, the constant `True`
present and `Eq` absent, the flag `trivial-conclusion`, nothing junk-prone (six facts in `worker/test/expected-reflection.txt`). The run after
it printed `stmt_rewritten: 6 facts, 0 casts, 0 junk-prone: MATCH`, all 15 rows MATCH and `real-claim: 0 failure(s)`, exit 0: the hand-derived
row equalled the deterministic output, so it is a row and not a finding. The exit 0 above is that run's.

**The red run (before the fix round): exit 1 in 61 s, and `real-claim: 2 failure(s)`, both on one row: `stmt_rewritten` (the claim U6 added to its plant table as
`PlantRewrite`, a statement a global macro rewrote) has no row in U5's hand-written `worker/test/expected-reflection.txt` (`FAIL
stmt_rewritten: unknown check '__missing__' in the table`), and the reflection, correctly, carries the flag `trivial-conclusion` where the
absent row would say none (`flags: expected [], got ['trivial-conclusion']`). The other 14 rows printed MATCH, the twin was byte-identical
(1,490 bytes) and the derivative's reflection was byte-identical across two runs, after another claim and in fresh processes under hash seeds 0
and 12345 (1,466 bytes each). It is an integration defect between two merged units (U6's table grew after U5's step was written), in
files U7 could not then edit; it is why the row `LD2-reflection-derivation` read `not exercised` in the first report (finding F33).**

The claims of U6's plant table and U5's own are built and exported by Lean inside the container (network none, the repository read-only);
what leaves the container passes `checks/safe_untar.py` (refusing a symlink, hardlink, fifo, device node, unsafe or colliding name, each
for its printed reason, and 12 tar-level plants); the reflection read from the exports equals the hand-written table; the explicit-cast
twin's two reflections are byte-identical; the derivative's reflection is byte-identical across two runs, after another claim and in fresh
processes under `PYTHONHASHSEED` 0 and 12345. The worker runs on the host, on uv-managed CPython 3.12.12 under a network-denying sandbox
with a probe (connects unsandboxed, `PermissionError` sandboxed): **a recorded deviation from R4, accepted by the PM and the ACE, because the
image has no Python**. The reflection of the derivative claim (`refl-3fc07d3a93c9a15d`): "Statement, as
Lean checked it: ∀ a : ℝ, HasDerivAt (fun x : ℝ => x ^ 2) (2 * a) a; Types in play: ℕ, ℝ; Casts between number types: none; Numerals: 2 in ℕ (x1);
2 in ℝ (x1); Junk-prone: none". The trust-review plants: `macro_rules` rewriting `≤` to `True` reflects as `ℝ → True` with the flag
`trivial-conclusion`; a symlink escape through a plain `tar -x` was red and the safe unpacker green. Round 2 and 3 rewrote the reflection's
reading of instances (decided by the export's binder information), type names, name escaping and the walk; the suite went from 53 to 82
passing host tests. Dead ends: a first reflection printed instance terms for `HasDerivAt` (ten arguments in this revision, not eight); an
expectation of mine was wrong once (`∀ x : ℝ, True` against the artefact's `ℝ → True`).

### E17 no-model (reran)
- command: `run.sh no-model`
- date: 2027-01-02
- exit: 0
- unit log: `worker/log.md`.

A search of the worker's imports (written and by constant string), declared dependencies and locked packages: all standard library, no
`exec`, `eval`, `compile` or dynamic loading, none of 25 listed network-capable or program-starting modules; each planted worker refused
for the reason in its `expect.txt` (a floor of 10 plants). Today: exit 0 in 1 s. A first version kept a list of client package
names; it was dropped at the delivery PM's request (no vendor names in the tree) and the standard-library rule is the check. Not seen:
computed names, `_socket`, `posix`, `pickle`, `code`, what a permitted module does at run time.

### E18 b9-separation (reran)
- command: `run.sh b9-separation`
- date: 2027-01-02
- exit: 0
- unit log: `worker/log.md`.

No import path from `reflection.py` or the package `__init__.py` reaches `projection` by the written routes, subpackage directories, aliased
loaders and the routes the scan cannot read; each of at least 20 planted reflection modules is refused for the reason in its `expect.txt`;
a control passes. Today: exit 0 in 1 s. Holes, not certified: data flow, a module file read as text and run, a string assembled
to name a module; a scan is not a boundary. Mutant M2 (`from . import projection` in the reflection) failed the step.

### E19 unconfirmed-walk (reran)
- command: `run.sh unconfirmed-walk`
- date: 2027-01-02
- exit: 0
- unit log: `worker/log.md`.

The worker is driven under the network-denying sandbox over 14 claims and 4 bad requests: every frame of any id or type is read, each
request gets exactly one final frame of the expected kind, a reply carries `meaning.confirmation = unconfirmed`, an error frame no meaning,
and any frame after the last answer, including one after the input is closed and one at EOF, fails; planted workers (one omitting the
field, one that errors on every claim, one replying then erroring, one writing a stray `confirmed` frame, one replying late after EOF)
are each refused for their reason. Today: exit 0 in 111 s (19 requests: 15 replies and 4 error frames read). The walk does not cover the server's envelope (the REPL's text
beside the worker's body): there is no Python in the image. A blocker in review (the walk passed by timing after EOF) was red first and
fixed.

### E20 beam-name (reran)
- command: `run.sh beam-name`
- date: 2027-01-02
- exit: 0
- unit log: `image/log.md`.

The toolchain ships `beam-daemon`, `lean-beam` and `lean-beam-mcp` (confirmed against the pinned toolchain, as R1 requires). Lean Beam
was not driven by any unit (S0/WP7c uses it). Today: exit 0 in under 1 s. The step appends a dated line to `image/log.md` on every run (U1's
tracked file); in the fix round it got a one-line guard: with `GLASSBOX_NO_LOG` set (which `all` sets) it prints the names and writes nothing,
and unset it logs as before. Red first: with the variable set and no guard, the run added one line to `image/log.md` (`git diff --stat`: 1
insertion); after the guard the same run printed `beam-name: GLASSBOX_NO_LOG set, image/log.md not written` and the diff was empty. The
unset path was not run again (it would append).

### E21 install-pinned-planted (reran)
- command: `run.sh install-pinned-planted`
- date: 2027-01-02
- exit: 0
- unit log: `image/log.md`.

The fetch script the image build runs fails closed: a fetch that exits 22, a partial file with exit 18, and a file of the wrong hash each
stop it with a named message before anything is extracted or installed; the right hash installs. A fake `curl` first on `PATH`, no network,
no docker. Today: exit 0 in 1 s.

### E22 rows (reran)
- command: `run.sh rows`
- date: 2027-01-02
- exit: 0
- unit log: none (U7's own; `hygiene/steps/rows.sh`).

`UV_PYTHON_PREFERENCE=only-managed uv run docs/design/skeleton-checks/check_rows.py docs/design/skeleton-checks/rows/walking-skeleton.rows.yaml`
and the same with `--landed-form docs/design/skeleton-checks/landed.yaml` both exit 0. Each `holds` row cites an entry here with the same
command and date and exit status 0; every required decision has a row; **landed.yaml lists no decision** (S0/WP4b has no register
line, work log line, scope or record, only a plan entry with state `proposed`, so none has landed), and the checker says so each time: "0
decisions listed (none listed); an empty list ... proves nothing beyond 'none listed'". `LD1-no-status-parse` and
`LD2-reflection-derivation` read `holds` now, with exit 0 (E08, E16), after the fix rounds. Rows that cannot read `holds`: LD2's Confirm half, LD3 and the module manifest (moved to S0/WP7c), LD2's view-integrity half (S0/WP7b,
by the ACE's ruling `not exercised` in this file whatever the client matrix file says), B5, B6, B8 and B13 beyond the planted kinds.
Under a second.

### E23 rows-planted (reran)
- command: `run.sh rows-planted`
- date: 2027-01-02
- exit: 0
- unit log: none (`hygiene/rows_plants.py`).

51 plants and controls, each a copy of the real rows file, landed.yaml or this log with one thing broken, made in a scratch directory. Each
plant exits non-zero with its named message: a missing LD (`missing-decision`), a verdict outside the list (`bad-verdict`), a 1.0 version
(`bad-version`), a row without the scope field (`missing-scope`), a `holds` row with no command (`holds-no-command`), a `holds` row for the
view-integrity half with no client matrix file or no accepted header (`view-integrity-header`) and with the header present (`view-integrity-not-here`),
a `holds` row whose entry has another command (`log-command-mismatch`) or exit 1 (`log-exit-nonzero`), a `holds` LD3 row (`ld3-holds`), a
malformed landed.yaml (`landed-malformed`, seven ways), a B13 row reading `holds` for an unplanted case (`b13-unplanted-holds`), and more;
the unbroken copy passes, an empty landed list passes with its note, and `--landed` fails a listed decision with no row
(`landed-missing-row`). **Red first:** with a checker that always exits 0 the harness printed 51 failures ("accepted, exit 0 (wanted ...)");
green after the checker. Today: 5 s.

### E24 hygiene (reran)
- command: `run.sh hygiene`
- date: 2027-01-02
- exit: 0
- unit log: none (`hygiene/hygiene_check.py`).

35 plants first (a file without the notice, an exact-path exemption and its neighbour, a home path in two forms, a vendor name in two
cases, a personal name in two cases, five paths outside the blast zone, references to the spike from outside, bare Python commands), then
the repository: the diff against the merge base and the working tree lies inside the blast zone (the package's files and
`ops/briefs/S0-WP7-*.md`); every source file begins with the throwaway notice (two planted input files of U6's scans are exempt by exact path,
because a notice would change the fixture); no vendor name, absolute home path or personal name in the spike and the design documents (the
names are built from fragments in the checker, not written whole: the device of `spikes/demo-sign-loss/failures/hygiene.py`); nothing under
the spike is referenced from outside it and `docs/design/skeleton-*` cite only this log; every Python command in the logs begins
`UV_PYTHON_PREFERENCE=only-managed uv run`; `records.py check` exits 0. Today: 4 s. The check found, on its first run, two
planted U6 inputs without a notice and a path of U7's own rows file that named the spike folder; a first pattern also flagged the
lock and python-listing subcommands of uv in U5's log as Python commands, which was tuned (only the run subcommand and the Python tools
need the prefix).

### E25 findings-cite (reran)
- command: `run.sh findings-cite`
- date: 2027-01-02
- exit: 0
- unit log: none (`hygiene/hygiene_check.py`).

Every numbered finding of `docs/design/skeleton-findings.md` cites at least one existing entry of this log; planted findings (one citing
nothing, one citing an absent entry, a document with none, and the finding tagged LD1-library with each of R8's three sentences removed in
turn, and with no such finding) each make it report. The finding for LD1 says that `blocked` holds only for the pinned v4.37.0, is not a
proof, and that the separate process is the default. Today: under 1 s. It does not certify that a cited entry supports the
finding.

### E26 all (reran)
- command: `run.sh all`
- date: 2027-01-02
- exit: 1
- unit log: none (`hygiene/steps/all.sh`).

**Fix round, the whole of `all` in ONE invocation on the committed tree (2b8a536; `results/cache-get.txt` absent at the start, nothing edited
while it ran; the host-unchanged check forbids edits). Exit 1, 24 steps, total 1,634 s (27 minutes; bound 3,600 s), one step non-zero.** The
first line it printed: `all: results/cache-get.txt absent; staged from the tracked copy results/u1/cache-get.txt (no fetch); it is removed
when all ends`; after it, the staged file was gone and `git status` showed no change to `image/log.md` (`beam-name` printed `GLASSBOX_NO_LOG
set, image/log.md not written`). Per step, exit and seconds: env-check-planted 0, 36; install-pinned-planted 0, 1; env-check 0, 49; beam-name 0, 0;
rows 0, 0; rows-planted 0, 6; all-staging 0, 1; **no-status-parse 1, 6**; faults 0, 11; passthrough 0, 3; server-test 0, 21; pool 0, 22; smoke
0, 93; planted-claims 0, 365; real-plants 0, 36; statement-binding 0, 12; containment-test 0, 33; library-process 0, 759; no-model 0, 1;
b9-separation 0, 2; unconfirmed-walk 0, 111; real-claim 0, 61; hygiene 0, 4; findings-cite 0, 1. The one non-zero step was E08: a single line,
`worker/checks/cli.py:62`, which is CODE, not a comment, a label or a name. **It was fixed afterwards (the ACE's ruling (c), see E08), and
only the steps that touch it were rerun (worker host tests, no-model, b9-separation, unconfirmed-walk, real-claim, no-status-parse, rows,
rows-planted, hygiene, findings-cite), all exit 0; the whole of `all` was NOT rerun after that change, the delivery PM runs it on the merged
tree.** The recorded exit of `all` (1) is that of this invocation. Against the first pass below, the steps in both
(`smoke` 93 s against 85, `planted-claims` 365 against 313 (plus 17 percent), `library-process` 759 against 812) are within R3's 25 percent warm
tolerance; the library-process figures of this run (cold, then warm median, ms): smoke separate 2,172 / 1,844 and in process 1,529 / 1,353;
`native_decide` separate 1,327 / 1,113 and in process 933 / 578; real separate 20,531 / 20,246 and in process 18,836 / 17,555, inside the tolerance
of E14's.

**The first pass of the day (before the fix round), in two invocations** (`library-process` and `containment-test` were run apart, with the
tree still):

1. The first invocation, 19 steps (every step except `image-build`, `cache-get`, `containment-test`, `library-process`, `hygiene`,
   `findings-cite`), **exit 1, total 753 s** (bound 3600 s), three steps non-zero: `env-check` 36 s (the missing
   `results/cache-get.txt`, E03), `no-status-parse` 6 s (E08) and `real-claim` 61 s (E16). Per step, seconds: env-check-planted 31,
   install-pinned-planted 1, env-check 36, beam-name 0, rows 0, rows-planted 5, no-status-parse 6, faults 13, passthrough 3,
   server-test 21, pool 21, smoke 85, planted-claims 313, real-plants 33, statement-binding 11, no-model 1, b9-separation 1,
   unconfirmed-walk 111, real-claim 61.
2. The second, `containment-test` and `library-process`: **exit 0, total 860 s** (48 s and 812 s).
3. `hygiene` 4 s and `findings-cite` under 1 s by themselves.

The three together take about 1,620 s (27 minutes) warm, inside the hour bound (R7), on the 6 CPU, 20 GiB runtime with the host at a
load of about 3.5 at the start. **R3's tolerance (25 percent warm, 50 percent cold) cannot be applied to the whole**, because no earlier
figure for the whole exists (U1 to U4 ran on another runtime, each step alone). Per step, the reruns of `pool` and `library-process`
are inside it (E05, E14); `smoke` 85 s (U4 112 s, minus 24 percent, on the faster runtime) is inside it; `planted-claims` 313 s
against 321 s (round 2) is inside it. The cold-cache figure (no image, no cache volume) was not measured: that needs the fetch steps.

### E27 SmokeGap in the worker's process (by hand, U6)
- command: none (run by hand once in the container, not by a step)
- date: 2027-01-01
- exit: not applicable
- unit log: `lean-real/log.md`, "A fourth shape".

The smoke claim without the hypothesis (`SmokeGap`, U4's file) through the three readings: separate and U4's emitter read `failed` with
Lean's counterexample (`n := 0`) quoted in `lean_messages`; in the worker's process it reads `open` with a `sorry` floor item and empty
`lean_messages`, because the REPL keeps the messages of the claim's command in its snapshot and an error recovered with a synthetic `sorry`
is then indistinguishable from a written one. The same claim reads `failed` in one form and `open` in the other (row
`LD1-failed-vs-open`, contradicted).

### E28 the runtime restart (event, 2027-01-01)
- command: none (an environment event)
- date: 2027-01-01
- exit: not applicable
- unit log: `lean-real/log.md`, "Environment of every run below".

At 22:43 on the host clock the ACE restarted the runtime with 6 CPUs and 20,928,319,488 bytes (from 4 CPUs and 8 GiB); U6's dev container
had started 17 s before and was killed (exit 143) and recreated. Images and volumes survived. Every figure of U5, U6 and U7 is after it; the
figures of U1 to U4 are before it, and the two sets are not comparable.

## R8 and the figures, in the log's own words

The library-process figures (E14) are a measurement on one host and not a benchmark: a few runs, one cold and three warm per shape and form,
read with the container's clock, with no benchmarking framework. The attempt outcomes are what three planted attempts did on the pinned
toolchain (Lean v4.37.0) and not a proof of absence: `blocked` means that attempt failed, not that no channel exists, and issue 17691 is
open and unreviewed. The outcomes do not bear on the ruling. The separate process stays the default unless S2's contract shows an in-process
channel the checked code cannot write to. What would have to change for S2's contract to show such a channel is in finding F13.

## The size of the glue, in lines (input to the custom-code ledger, R-21)

Counted with `wc -l` over the files `git ls-files` lists for each piece, on the tree of branch S0-WP7-U7-fix at d248cba (recounted there after
the fix rounds; the first count was on an earlier tree), source files only (`.rs`, `.py`, `.sh`, `.lean`, `.toml`, `.pl` and the Dockerfile; never
a lock file, a manifest, a log, a JSON plant or a results file), comments and blank lines included. Each piece is counted
apart from its tests, plants and fixtures (paths under `tests/`, `test/`, `planted/` or `fixtures/`) and from the claim and attempt files
the checks run on (`claims/`, `attempts/`), which are in the last two columns. Nothing here is kept code; a piece that later becomes kept
opens its own ledger entry.

| piece | path | lines | tests, plants, fixtures (apart) | what would break on a Lean or Mathlib bump |
|---|---|---|---|---|
| dispatcher | `run.sh` | 35 | 0 | nothing |
| image and pins | `image/` (Dockerfile, `install-pinned.sh`, `lib.sh`, scripts, steps; 11 files) | 743 | 23 | the Lean toolchain and REPL pins, the cache route, `lake exe cache get`; a new toolchain needs new pins and hashes |
| Lean project | `lean-project/` (2 files) | 17 | 0 | the Mathlib revision in `lakefile.toml` and the manifest, the module names (`Mathlib.Basic.Real.Basic`) |
| REPL pool (Rust) | `pool/src` (lib 336, measure 143) | 479 | 163 | the REPL's wire (JSON, a blank line ends a reply, `{"cmd","env"}`) and its launch line `lake env .../repl`; the import time grows with Mathlib |
| server (Rust) | `server/src` (server 552, transport 285, json 294, main 79, events 36, lib 9) | 1,255 | 776 (for the whole server directory) | very little: it never reads a reply; the REPL's framing and the pool break first |
| server stand-ins, scan, steps | `server/src/bin` (2 files), `server/inside`, `server/steps` | 184 + 183 | (in the 776) | a new status word must be added to `scan-words.txt` by hand |
| Lean emitter | `lean-status/Emit.lean` (315) and its scripts (106) | 421 | 94 | the most: it calls Lean's environment API (`collectAxioms`, `getImplementedBy?`, `isExtern`, `writeModule` and the JSON of `lean --json`), the export route (`leanexport`, `lake check --from-export`) and the generated names of `native_decide` axioms |
| Lean forms and harness (R8) | `lean-real/` Forms 90, InProc 51, Separate 63, Harness 509, Expected 20; scripts 404 | 733 + 404 | 67 | the same API; `HasDerivAt`'s arity and module paths of Mathlib; the REPL's snapshot behaviour (the `open` versus `failed` reading) |
| worker and reflection (Python) | `worker/gb_worker` (675), `worker/checks` (1,175) and scripts (344, plus 10 of toml) | 675 + 1,175 + 354 | 826 | the most on the Python side: the reflection's operator and type tables and the export reader read Mathlib's names and argument order; the checks' tables of expected reflections |
| Lean and Python inputs | `lean-status/claims` (102), `lean-real/claims` and `attempts` (124), `worker/claims` and plants (32) | 258 | 0 | Mathlib names and tactics (`ring` needs `Mathlib.Tactic.Ring`; `Mathlib.Data.Real.Basic` is deprecated here) |
| U7 (checker, plants, steps) | `hygiene/`: Python 1,358 (`hygiene_check.py` 404, `hygiene_plants.py` 359, `rows_plants.py` 595) and shell 210 (`all.sh` 100, `all-staging.sh` 58, four steps of 13); `docs/design/skeleton-checks/check_rows.py` (423) | 1,568 + 423 | the plants (954 of the Python) are in the 1,568 | nothing on a bump; the rows' commands and entries if a step is renamed |

**By unit, all source lines of the unit (the piece, its inputs and its tests together):** U1 (`image/`, `lean-project/`, `run.sh`) 818; U2
(`server/`) 2,410; U3 (`pool/`) 678; U4 (`lean-status/`) 617; U5 (`worker/`) 3,062; U6 (`lean-real/`) 1,328; U7 (`hygiene/`) 1,568, and
423 more in `check_rows.py` outside the spike folder (without the rows, findings and this log); the spike folder in all 10,481, and 10,904 with
`check_rows.py`. The server's 1,634 of glue is its 1,255 in `src`, 184 in `src/bin`, 183 in `inside` and `steps` and 12 of `Cargo.toml`. Each unit's own count in its log is older than this one (U2's first count was 1,016 lines in
the server proper; the hardening round and the scan grew it to 1,255).

**What a Lean or Mathlib bump would break, in order of likelihood.** (1) The emitter's detection of generated names (`native_decide` is
`<decl>._native.native_decide.ax_1_1` here, and differs by form) and of `partial def` by the `_unsafe_rec` companion. (2) The export route's
flags and JSON report (`leanexport`, `lake check --from-export --json`, the presence read of the export's record keys). (3) The reflection's
tables of operators and type names and the reader of the export (a printer written against one Mathlib revision is revision-dependent:
`HasDerivAt` has ten arguments here). (4) The REPL's message framing and snapshot behaviour (which decide `failed` versus `open` in the
worker's process). (5) The `Lean.Compiler.getImplementedBy?` and `Lean.isExtern` names. (6) The import time and memory of a Mathlib REPL (about
3 GB). The server, the transport and the scan's words break last and loudly (the tests read the REPL's reply for the word `messages`).
The pins in `lean-toolchain`, the lake manifest, `installers.txt` and the Dockerfile's commit ARG move together, and `env-check` refuses
a placeholder.

## Two notes on findings

**Not a finding of this skeleton: "container launches are built, never parsed".** The draft findings carried it, but no entry of this log
supports it (no step here reads or parses a container launch line), so it was dropped from the findings. It is the finding of S0/WP25's U9,
where it lives, with its plants, under `spikes/demo-knowledge-complex/hygiene/`.

**A tool finding: `org/tools/mutate.py` runs only pytest.** It cannot guard a checker whose guard is a shell step: `check_rows.py` is guarded
by `run.sh rows-planted` (51 plants and controls), not by a pytest file. A reviewer's mutation of `check_rows.py` read 0 of 3 killed against an
unrelated test and was uninformative; the planted inputs are the guard. (`worker/checks/cli.py`, whose reply checker has a pytest file, is
guarded both ways: E08 records a 7-mutant run.)

## Not exercised

The Confirm and its six refusals, the hostile client, the stub module hook, the session commit and fetch, two sessions at once, the
benchmark (S0/WP7c); the client matrix's rendering check and Loogle's memory (S0/WP7b); B5 (who called), B6 (a reflected object feeding back
into a proof), B8 (a module's runtime), the reflection round trip, a pooled or kept separate process under load, the language server,
the official Rust MCP SDK, a second MCP connection, a worker under load, floor items beyond the planted kinds, the reflection running
inside the container with the network disabled (the image has no Python), the audit's pins, imports and open roads, and any decision of
S0/WP4b (none has landed).

## Rerun

`UV_PYTHON_PREFERENCE=only-managed uv run docs/design/skeleton-checks/check_rows.py docs/design/skeleton-checks/rows/walking-skeleton.rows.yaml`
is the row check. `spikes/walking-skeleton/run.sh all` reruns every step except `image-build` and `cache-get` (they fetch); it prints one
line per step with its exit status and seconds and the total, and exits 3 when every step passed but the total is over the bound of one hour
(R7's default), 1 when a step exits non-zero. Every Python command in this log begins `UV_PYTHON_PREFERENCE=only-managed uv run`.
