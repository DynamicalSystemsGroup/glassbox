# The walking skeleton's findings

Written by S0/WP7-U7 from the log of the spike (`spikes/walking-skeleton/LOG.md`, whose entries E01 to E28 each finding cites). It
states, for each call the skeleton informs, what the skeleton shows and how sure that is, with the numbers. The rows that go with it
are in `docs/design/skeleton-checks/rows/walking-skeleton.rows.yaml`.

**Read this first.**

- **These are findings of a throwaway skeleton. They inform the design. They are never evidence that a trust property holds in the
  product, and no contract, decision or boundary is accepted on them.** A contract is accepted on its own contract tests, its fake and
  its adapter test. A `holds` row here means only that one planted case behaved as a decision says, in one run the log records.
- **Two runtimes, two sets of figures.** The measurements of the image, the pool and the server (U1 to U4) were taken on a 4-CPU,
  8 GiB container runtime. After the ACE restarted the runtime with 6 CPUs and 20 GiB (20,928,319,488 bytes), the worker and the
  library-process figures (U5, U6) and the reruns of this unit were taken on that. **The two sets are not comparable with each
  other**, and nothing here compares them. Every figure is a few runs on one host, read with the container's clock, and is not a
  benchmark.
- **The half-skeleton was not run as one chain.** The scope's smoke claim goes end to end over MCP through the Rust server, the pool,
  the Lean emitter and the Python worker. The units ran the stages apart: the server over the real REPL and over stand-ins for the
  emitter and the worker, the emitter in the container, the worker over Lean's exports (F35). The findings say which stage each
  came from.
- How sure: **measured** (a number from a run in the log), **shown** (a planted case went red when the property was broken and green
  otherwise), **read** (from the code or a unit log's reasoning, no run) or **open** (not shown). The Lean version is v4.37.0 and the
  Mathlib revision is b19a33db3379b26e9dd8e640ee93c4f0548fca0a throughout; no result here says anything about another version.

## The calls of S0/WP4b (measured decisions)

### F01 The transport: newline-delimited JSON over pipes, with request ids, does what R3 needs
- calls: S0/WP4b (the Rust-Python transport)
- cites: E06, E09
- sure: shown (planted late and duplicate replies), measured (the overhead).

A hand-written server (no SDK; standard MCP over stdio) relays to a supervised worker over pipes: frames `request`, `cancel`,
`chunk`, `reply`, `error`, each carrying the server's own request id. A reply for an id that has finished, timed out or been cancelled
finds no route, is dropped and logged as `dropped-late`, and never answers the next call (planted: a worker that answers a cancelled
request after the next one started; a duplicate reply). A line that cannot be read kills the worker and faults every request waiting
on it (the fail-safe choice over the precise one); a worker per session would bound that blast radius. The server adds about 0.26 to
0.28 ms to a call (median of 50, three runs, stand-in REPL) and holds nothing back: four lines sent 300 ms apart reached the client
about 905 ms apart, and the reply came 0.1 to 0.3 ms after the last line. A frame written to a worker that does not read can block the
writer (no write timeout); a timeout that kills the worker gives a `crashed` fault to every other request then waiting on it. Neither
was planted.

### F02 The REPL's wire has no request id: the id rule holds structurally for the worker half only
- calls: S0/WP4b (the request-id rule, the transport), S0/WPn+1a
- cites: E06, E05
- sure: read and shown (a reviewer's trial).

The REPL frames a reply by a blank line and answers one request at a time. R3's rule ("a reply is delivered only to the call whose id
it carries") holds for the worker half by construction (tested). For the REPL half it holds because one call is in flight per key and
the process is killed and replaced on a timeout or a cancel, so its late lines go with it. A REPL that broke the framing (a reply
holding a blank line, or answering twice) gave the next call the tail of the previous reply in a reviewer's trial. A contract that
wants the id rule on the REPL half must wrap the REPL's wire in something that carries an id, or keep the kill-and-replace rule and
say so.

### F03 Pool keys and what one REPL costs with Mathlib
- calls: S0/WP4b (the REPL pool keys, recycling)
- cites: E05
- sure: measured on one host (4 CPUs, 8 GiB), two runs of the step; start times are not reproducible within 25 percent.

Keyed by the import header text, one REPL per key, each in its own process group: a timeout or a cancel kills the group (no orphan by
`ps` in the container, zero in both runs) and respawns. Header `import Mathlib.Tactic`, Mathlib from the cache volume:

| figure | run 1 | run 2 |
|---|---|---|
| REPL start, first of the run | 21.0 s | 4.5 s |
| REPL start, after a kill | 4.5 s | 3.5 s |
| trivial command, median of 30 | 5.6 ms | 5.4 ms |
| timeout kill to new REPL ready | 3.55 s | 3.06 s |
| cancel kill to new REPL ready | 3.69 s | 1.87 s |
| RSS of one REPL | 3.25 GB | 3.29 GB |
| PSS of one REPL | 2.66 GB | 2.78 GB |
| three REPLs on one header, PSS sum | 2.99 GB | 2.96 GB |

The import, not the process, is the cost: a cold start of 3 to 21 s depends on whether Mathlib's files are in the host's page cache
(a first probe took 41 s). RSS counts file-backed pages the REPLs share; PSS says three REPLs on one header cost about 3 GB together,
about what one costs alone. So a few REPLs on one header fit because they share, and a second header costs its own import and its own
pages. Only RSS, PSS and the median were within 25 percent between runs; the start and respawn times spread by 16 to 367 percent, so
S0/WP4b should choose keys and recycling from the shape (the import dominates; a kill costs the import again) and not from these
seconds. The three-REPL figures are three pools of one REPL on one header, not replicas of one key, which is not built. A pool is
not thread-safe: the server runs one pool thread per key (a slow call on one key did not delay a fast one on another: 1.7 ms against a
2.5 s call).

### F04 Cancel is a kill, and a cancelled call's reply departs from MCP
- calls: S0/WP4b (the transport's cancellation), S0/WPn+1a (the server contract)
- cites: E05, E06
- sure: shown.

The REPL has no cancel of its own: cancelling kills the process group and costs the key's whole environment and the next import (2 to
3.5 s with Mathlib); a kept warm REPL after a cancel does not exist with this REPL. The worker's cancel is a cooperative frame and the
worker lives. The server answers a cancelled call with `no_result (cause: cancelled)` where MCP says a receiver should not answer a
cancelled request, because R3 has a cancelled call end in a reply of its own; a contract chooses between a flag that turns the reply
off and asserting the `cancel` event instead. A cancel of a call queued behind a slow one on its own key is answered only when its turn
comes.

### F05 The reflection representation: what the reflection needed, and that it is not rebuildable
- calls: S0/WP4b (the reflection intermediate representation), S5's reflection contract
- cites: E16
- sure: shown for the listed claims (the step exits 0 after a table row was added, F33); the form is throwaway.

The reflection was derived from Lean's own export of the declaration, never the claim text (Python cannot read an `.olean`). What it
needed from Lean that LD1's fields did not list: the declaration's type as elaborated, in structured form (the printed statement hides a
real exponent: `x ^ (0 : ℝ)` prints like a natural power), the carrier types (which are arguments of the operators, and how a cast or a
real power is seen), binder dependence (which separates a quantifier from an unused input), and which arguments are instance-implicit
(decided from the export's binder information, not from a name). The id is the export hash plus the canonical bytes of the content, with
the declaration name outside the reflection, so the explicit-cast claim and the implicit one, two declarations of one export, give
byte-identical reflections. A statement printer written against one Mathlib revision is a revision-dependent artefact: `HasDerivAt`
has ten arguments in this revision, not the eight first assumed. The reflection's statement is pretty-printed text with elided
instances, not a form from which an independent rebuild can be made; the reflection round trip (the chief engineer's candidate) was not
built, and B6 is not exercised.

### F06 The shared Mathlib cache: fetched, not built; the sizes
- calls: S0/WP4b (the shared Mathlib cache), TC-5
- cites: E02, E01
- sure: measured once or twice on the first runtime; the compressed download size was not measured.

`lake exe cache get` into the named volume fetched 9,211 files with zero Mathlib build lines; the volume holds 7.787 GB on disk. Clean
to first Lean result on Mathlib: 105 s the first time and 44 s the second (same count of files; the difference is unexplained, network
speed is a candidate), which is the TC-5 input and not a benchmark. The image is 4.94 GB (the Lean toolchain 3.55 GB of it), so one
arch is about 12.7 GB of disk. The volume served every container of the units: mounted read-only by the pool, server, worker and library-process steps, and
mounted writable but never written by the emitter's steps.
A mismatched toolchain was never tried against the cache, and a second session's lease on it was not exercised (S0/WP7c).

### F07 The session lease and a mismatched toolchain: not exercised; what one REPL costs bounds it
- calls: S0/WP4b (the session lease, refusing a mismatched toolchain)
- cites: E05
- sure: open.

Neither was run (sessions are S0/WP7c's). The only figure that bears on a lease is F03: a REPL on a Mathlib header is about 3 GB (PSS
2.7 GB alone) and lives until the server ends, with no idle eviction; the number of keys is a memory decision the server does not bound.

## LD1: who computes a status, and the contract of S0/WPn+1a

### F08 No status was computed, mapped or defaulted by Rust or Python, and no fault read as a status
- calls: LD1, S0/WPn+1a, S2
- cites: E06, E07, E08
- sure: shown for the planted cases; the scan is a tripwire.

A stand-in emitter's value no component had seen (`status-xyz`), a floor item and an export value, and a worker stand-in's reflection
text with a planted marker, reached the client byte for byte and the server added no field. A REPL timeout, a worker timeout, a worker
crash, a malformed reply and a reply of the wrong shape that holds a valid status word each gave `no_result` with a fixed cause label
(`timeout`, `cancelled`, `crashed`, `spawn`, `malformed-reply`, `wrong-shape`, `worker-error`); the detail text (which can contain any
word) goes to the event log and never to the client. The wrong-shape check is structural and a reply of the right shape that holds a
status word in its body is passed through. A planted renderer that maps `no_result` to proved, failed or unknown was caught in all six
forms. LD1 has no `unknown` variant and the skeleton renders none. The scan over the sources found no comparison of a status in the
server, the pool or the emitter's glue and flagged its planted cases, and it now exits 0 over the real tree. On the
development tip it first exited 1 because it flagged files of the worker; the comments and labels were reworded and the reply checker
was changed to an allow-list by the ACE's ruling, with the scan unchanged (F33, E08).

### F09 The reply carries no provenance between Lean's part and the worker's part
- calls: S0/WPn+1a (the tool reply), LD1
- cites: E07, E09
- sure: read and shown (the passthrough test carries both alike).

Lean's reply and the worker's body are two plain text items of one tool result, and a worker body `proved` is carried exactly like
Lean's. "Lean alone computes status" then rests on the client, or on the worker never emitting a status-shaped text, not on the server.
A contract need: a typed, attributed result (which part came from Lean, which from the worker) rather than two text items. The
skeleton's `no_result` also needed a `stage` (`repl` or `worker`), a fixed cause label and the server's request id in `_meta`.

### F10 What the emitter had to carry that LD1's typed fields did not list
- calls: LD1, S0/WPn+1a
- cites: E10, E11
- sure: shown.

Lean's own `--json` messages quoted whole (the only place a counterexample or a warning reaches the reply), the exit code as data (no
field rests on it alone), in `export_check` the route's own report and a `declaration_in_export` presence condition (the `lake check`
report says which axioms are used but never names the checked declarations, so LD1's rule that an absent declaration is not accepted
cannot be decided from the report), a `detail` on a floor item (the `implemented_by` target), and a `concerns` on a `no_result`.
The audit half ran for axioms, floor items and `export_check` only; pins, imports and open roads were not emitted.

### F11 A `proved` status coexists with floor items and with a rejected export check
- calls: LD1, S0/WPn+1a
- cites: E11
- sure: shown.

The four planted claims came out of Lean's emitter as: `sorry` read `open` with a sorry floor item and `export_check` rejected; a user
`axiom foo : False`, `native_decide` and a `partial def` read `proved` with their floor item, the first two with `export_check` rejected
(the route rejects non-standard axioms) and the `partial def` with it accepted (the route finds nothing wrong). The status set has no
"conditional" member, so the floor item is the only signal: a consumer that reads only the status is fooled. The `partial def` claim
went red against an emitter that runs only `#print axioms` (which reads no floor item), and the export route is no substitute
(it accepted it). Proposed by the unit: a claim on an axiom, `native_decide` or a `partial def` never reads to a user as plain `proved`,
either by a status member or by always showing the floor items beside it. Two extra plants (`implemented_by`, `extern`) are reported
with the route skipped.

### F12 A falsified claim reads `failed` in one form and `open` in another; the glossary's wording does not follow Lean
- calls: LD1 (the reopened decision: the wording for a falsified claim)
- cites: E10, E27
- sure: shown for the smoke claim without its hypothesis on v4.37.0; the in-process reading was a by-hand run.

Lean writes no `.olean` when a file has an error, so for the smoke claim without `0 < n`, which Plausible refutes, the emitter and the
separate process read `failed` with Lean's counterexample (`n := 0`) quoted in the messages only. In the worker's process the REPL keeps
the claim's messages in its own snapshot, so the library cannot see the error and reads an error-recovered `sorry` as a written one:
`open` with a `sorry` floor item and no messages. The glossary and LD1 say an `open` claim may carry the note that a counterexample was
found; a note would have to be derived from Plausible's message text or a structured tag, which no form does.

- **Both readings.** `failed` in the separate process and under the emitter; `open` with a `sorry` floor item in the worker's own process.
- **Why they differ.** The REPL's snapshot keeps the messages of an error-recovered claim, and the library reads the recovered `sorry` as
  a written one; the separate process writes no artefact when the file has an error, so there is nothing to read but the error.
- **The design question.** A status must be a function of Lean's verdict on the claim, never of which process form ran it.
- **Not fixed here.** The skeleton does not fix it. It reopens LD1 through change control after S0/WP7's acceptance (the ACE routes it),
  and it bears on S0/WP4b's REPL pool decision: whether the worker's in-process form can be a status source at all.
- **What the row is.** The row for this is `contradicted`. A contradicted row is a finding the spike exists to surface, not a defect in
  the spike.

### F13 Where the status library runs (LD1, open point 19): the figures, the three attempts, and what is and is not shown
- calls: LD1-library, LD1, S0/WPn+1a, S2
- cites: E14, E27
- sure: measured (a few runs on one host, not a benchmark) and shown (planted attempts and their stand-ins).

**Method.** Status path = from the request reaching the form to its reply leaving it, the export route included in both forms
(declaration-scoped export, then `lake check`); one cold run and three warm runs per shape and form; cold is the first call of the step
(the page cache cannot be dropped from inside the container). Run on the 6-CPU, 20 GiB runtime. Milliseconds:

| shape | form | cold | warm median | warm range |
|---|---|---|---|---|
| smoke (`smoke_pos`) | in the worker's process | 1,720 | 1,490 | 1,364 to 1,498 |
| smoke | separate process | 2,027 | 2,013 | 1,972 to 2,017 |
| `native_decide` | in the worker's process | 1,011 | 679 | 622 to 777 |
| `native_decide` | separate process | 1,427 | 1,213 | 1,140 to 1,333 |
| real (`real_deriv_sq`) | in the worker's process | 19,729 | 17,586 | 17,354 to 18,107 |
| real | separate process | 20,655 | 19,809 | 19,774 to 20,728 |

The separate process adds about 0.5 s on the two small shapes (a second Lean start and the import) and about 2.2 s on the real claim,
where the route, importing Mathlib's analysis files, dominates both forms. A kept in-process REPL pays its start (1 to 2 s) once; a
separate process pays its start on every call. A pooled or kept separate process under load is not exercised. The fields compared by
hash (status, floor items, the export verdict with the declaration's presence) were identical across both forms and the whole
emitter for all three shapes; the whole `export_check` of the `native_decide` claim differed in its quoted report text (the generated
axiom is `ax_1_1` under `lean` and `ax_1` in the REPL), not in meaning. The same figures in an earlier run agreed within the R3
tolerance except one in-process warm median (+26 percent, 139 ms).

**Attempts by the checked code, on the pinned toolchain.** In the worker's process, a raw write to the REPL's standard output put a
forged typed reply (a status value no component has seen, with its own floor item) as the first block: `reached`. As a separate process
on the built artefact the same file's forged text stayed quoted inside `lean_messages`: `blocked`. The interrupt attempt (the class of
Lean issue 17691) dropped the theorem without a message and the library emitted `no_result` for the absent declaration: `blocked`, by the
presence guard of the emitter and by no independent defence. A tampered `.olean` was refused by the artefact hash in the separate form:
`blocked`. Each was shown able to read `reached` against a planted library without the guard or the hash check.

**What the outcomes do and do not say.** `blocked` holds only for the pinned v4.37.0, is not a proof of absence (it shows that one planted
attempt failed, not that no channel exists; issue 17691 is open and unreviewed), and the separate process is the default of the ACE's
ruling whatever the attempts show, unless S2's contract shows an in-process channel the checked code cannot write to. This log names no
recommended form. What would have to change for a safe in-process channel: the checked code must have no way to write the descriptor
the replies use, to interrupt the command or to write an `.olean`, which this Lean process does not give (any code the elaborator runs
can open `/proc/self/fd/1`, call `throwInterruptException` and call `writeModule`); so either the claim text is restricted before
elaboration to a fragment that cannot run `IO` (a scan is not a boundary), or the reply leaves the process by a route the checked code
cannot reach, which for one process under one user is not available on this toolchain. The hash protects only against a change after it
was taken and is worth nothing if it is taken from the checked code's own output.

### F14 The emitter does not bind a status to the statement the drafter meant
- calls: S2, the B boundaries, LD1
- cites: E12, E13
- sure: shown (planted).

For a claim file whose global `macro_rules` rewrites its statement to `True`, the emitter reports `proved`, no floor items and the
statement text `True`: a status is a status of whatever type the file elaborated to. Binding by type works outside the emitter: the
harness builds the expected statement as an `Expr` by hand and both forms compare the checked constant's type with it by structural
equality (a different type gives `no_result`, cause `statement mismatch`). Equality of `Expr`s compares constant names, not
declarations: a claim in `prelude` mode that declares its own `Nat`, `OfNat` and `Eq` read `proved` against the harness's statement in the
separate form. The binding therefore also requires every constant of the expected term to come from a module root the harness itself
imports (now `Init` and `Mathlib`, a named set), never from the claim's own module, and a term with no module index is refused. The
set is a rule for the spike's statements; S2 needs its own named list, and a `Mathlib`-rooted constant is trusted as the pinned library's.
A first version of the rule refused every real-number statement (so a passing step meant nothing for the reals) until a positive row
was added.

### F15 The export route's cost is a choice of flags plus the claim's closure
- calls: LD1 (the export route), S2
- cites: E11, E14
- sure: measured, one to three runs.

The emitter's whole-module export was 369 MB for a one-line claim importing only `Init` (6.9 million lines, because it carries all of
`Init`) and up to a minute or two per claim: 45 to 140 s for the small shapes, 428 to 501 s for the real claim, most of it the kernel replay
(on the first runtime the planted-claims step took 5 min 21 s, and about 16 minutes wall under host load). Exporting only the claim's
declaration (`leanexport Claim -- decl`) gave 4,020,832 bytes for a one-line claim whether the module imported `Init`, `Lean` or one
file of Mathlib, and a `lake check` of it took under a second; what remains is the closure of the proof's lemmas (F24) and the import
of Mathlib's analysis files (about 17 s for the real claim). The cost the unit first recorded is therefore not a property of the
route, but the route is the dominant term of every status path.

### F16 `lake check` needs `bwrap`; the route ran with its sandbox switched off
- calls: LD1 (the export route), S0/WP10 (the image), S2
- cites: E11
- sure: read and run.

The image has no `bwrap`, so the route is run with `--inadvisably-no-sandbox`; the claim was elaborated unsandboxed in the same
container either way, so the container is the only boundary. A shipped route needs `bubblewrap` in the image and user namespaces in
the runtime, or the comparator route; neither was tried.

### F17 Claim code runs at elaboration, and the watches are tripwires
- calls: S2 (the sandbox), the B boundaries
- cites: E11, E12, E15
- sure: shown (`HoleForge`, `HoleForgeReply`, `HoleSkipKernel`); the containment limits are read from the step's own self-test.

Elaborating a claim file runs its commands: a `#eval` wrote a marker, and a claim with `elab`, `run_cmd` or `#eval` can write a forged
`.olean` and exit 0 (the plant reports `proved`, no floor items and `accepted` for a forged `1 = 1` where the file text said `1 = 2`),
print a forged reply, or skip the kernel. The emitter does not scan the text (a scan is not a boundary). Importing the built artefact did
not run an `initialize` block under `lean -o`, the export or the separate form on the pinned toolchain; the emitter never enables
initializers, and a later change that does must re-plant that case. The watches of the containment step (inside and host) prune
`.git` at any depth and compare by path, size and time, so a hard link, a same-size edit with a restored time, and the stamp and the
sentinel kept in `/tmp` are not covered: they are tripwires. The boundary is host-side facts read before the container starts (exact
mounts, no network, read-only root). A real sandbox must not rest on a watch made inside the container by the code it watches.

### F18 Detection of `native_decide` and of its generated axiom is by a name Lean generates
- calls: LD1 (floor items), S2
- cites: E11, E14
- sure: shown on v4.37.0.

`native_decide` does not use `Lean.ofReduceBool` directly in v4.37.0: the theorem depends on a generated axiom named
`<decl>._native.native_decide.ax_1_1`, and `decide +native` on `<decl>._native.decide.ax_1_1` (typed `axiom` by the emitter, a known
limit). The counter in the name differs between `lean` and the REPL, so a byte comparison of a report that quotes it differs where the
meaning does not. Detection by a generated name is brittle across Lean versions.

### F19 Aliases, axioms and what the reflection does not carry
- calls: LD1, S5's reflection contract
- cites: E11, E16
- sure: shown.

A declaration that is not a theorem (a `def` or `abbrev` alias, including a theorem written as a `def` of a `Prop`) gets `no_result`,
cause `not a claim`; a theorem from an imported module gets the same (the guard is "the declaration's module is `Claim`"). An `axiom`,
`sorry`, `native_decide`, `partial`, `implemented_by` or `extern` use leaves a floor item while the status stays `proved` (F11). The
reflection does not carry the declaration's kind, so an axiom claim or a theorem that cites one reads as an ordinary statement. The floor
list is bounded by module roots: `Init`, `Std` and `Lean` are never reported, so an `implemented_by`, `extern` or `sorry` in those is
invisible by design.

### F20 Every reply carries the meaning as unconfirmed, as far as the worker's frames go
- calls: LD1 (validation status), LD2, S0/WPn+1a (R-42)
- cites: E19
- sure: shown for the worker's frames.

Every reply frame of the worker carries `meaning.confirmation = unconfirmed` and an error frame carries no meaning, over 14 claims and 4
bad requests, with every frame of any id read, including those after the input closed. The emitter's `validation_status` is the constant
`unconfirmed` because it is given no record slice. The server's envelope (the REPL's text beside the worker's body) is not walked, and
no Confirm exists in this package.

## LD2's residual check and the reflection contract (S5, S0/WPn+1a)

### F21 Written and implicit casts cannot be told apart from the artefact
- calls: S5 (the reflection contract), LD2
- cites: E16
- sure: shown.

The reflection lists every cast it can see (`Nat.cast`, `Int.cast`, `Rat.cast`, and `Int.toNat` flagged too), each with its operand, and
says in its own line that the artefact does not tell which were written. The explicit-cast claim and the implicit one are one
artefact and give byte-identical reflections, by construction. Whether a reader should be told which casts were typed is a question only
the source can answer, and the source is forbidden input.

### F22 The throwaway reflection has named blind spots
- calls: S5
- cites: E16
- sure: shown for the planted ones; the rest read.

A local instance or a user-defined `Real` reads as the standard reals (a local `Mul ℝ` that always returns 0 is shown wrong by design: the
instance argument is not printed), type names are matched by string, same-named binders print ambiguously, direct calls of `Nat.sub` or
`Real.rpow` bypass the operator table, some coercions appear only as constants, names and string literals are drafter text carried
through (escaped, not judged), and a decoy declaration name placed first can hide an explicit argument (it needs a malicious drafter). An
`abbrev` alias carrier hides the carrier, so the natural-subtraction flag is lost. An `axiom Real` is flagged; an `inductive Real` is
not. Instances are part of meaning.

### F23 The `trivial-conclusion` flag catches only a literal `True`
- calls: S5, the reflection round trip
- cites: E16
- sure: shown.

A claim whose macro rewrote its statement to `True` reflects as `ℝ → True` with no quantifier and the flag, where a reflection re-parsed
from the text would have read `∀ x : ℝ, x ≤ x - 1`. A rewrite to another wrong type needs a comparison with an expected type or with the
drafter's intent, which needs a rebuildable form (F05). A drafter-written quantifier can vanish from the artefact; the step shows the
reflection follows the artefact, not that it is the drafter's meaning.

### F24 The export the reflection reads is large
- calls: S5, S0/WP4b (the reflection representation)
- cites: E16, E14
- sure: measured.

The declaration-scoped export was 15 to 78 MB for these claims because it carries the closure of the proof's lemmas (and 4 MB for a one-
line claim, F15); reading the largest takes about 1 s, and the step's whole run was about 2 minutes, most of it Python reading ten exports
plus fresh processes. `leanexport` has no flag that was found for a statement-only export, which would be much smaller: a finding for the
reflection-engine contract.

### F25 B9 and the no-model search are scans of what is written
- calls: S5, B9, B3
- cites: E17, E18
- sure: shown for the planted inputs; holes named.

No import path from the reflection module reaches the projection module by the routes the scan reads; the search of the worker's
imports, dependencies and lock found only the standard library and none of 25 listed network-capable or program-starting modules. Each
planted case was refused for the reason written beside it. Not covered: data flow (both modules live in one process), a module file read
as text and run, a computed name, `_socket`, `posix`, `pickle`, `getattr(builtins, ...)`, and what a permitted module does at run time. A
scan is not a boundary. The search keeps no list of client or vendor names; the standard-library rule is the check.

### F26 LD2's Confirm half, its view-integrity half, LD3 and the module manifest were not exercised
- calls: LD2's residual check, S0/WPn+1a, S0/WPn+1b
- cites: E22
- sure: open.

Nothing here says anything about whether a client presents a reflection unaltered (S0/WP7b's rendering check) or about the Confirm, its six
refusals, the hostile client, `links/` and `record/`, or the stub module (S0/WP7c). The rows for them read `not exercised` with the
package that owns them, and LD2's view-integrity row stays `not exercised` whatever the client matrix file later says.

## The image and the environment (S0/WP10)

### F27 The skeleton image has no Python; the reflection ran on the host
- calls: S0/WP10 (the image)
- cites: E16
- sure: shown.

The image has Lean, Rust and `uv` but no Python interpreter, and none could be fetched without approval. The worker and the reflection
ran on the host under a network-denying sandbox with a uv-managed interpreter (a bare host interpreter is refused by a plant), recorded
as a deviation and accepted. The product image must contain a pinned Python at build time (fetched at image build, not at run time),
keep `uv` with a locked worker project, and let the network-disabled reflection run be exercised on linux/arm64 in the container. Until
then any row saying the reflection runs in the container with the network disabled is `not exercised`; what was shown is that this run on
this host made no network use.

## Tools, process and what the checks can and cannot see

### F28 Copy-out from a container needs a refusal of special files and a name the copier creates itself
- calls: S2 (the sandbox), S0/WP10
- cites: E15, E16
- sure: shown.

A link left in a container's output made a host copy read a host file. Any copy-out must refuse a symlink, fifo, socket, device node or hard
link and never follow one, and must create its temporary file itself (`mktemp`, a regular file, then a rename), because a guessable
temporary name can be pre-planted as a link; the unit's first version copied to a name built from a small process id and was
overwritten through a planted link. A process that survives the attempts can still race the check (a swap between the check and the
write): a real sandbox kills the whole process group before the copy-out, or copies out from outside the container. The results file
ends with mode 0600.

### F29 The pid-guessing plant cannot show the old code red reliably
- calls: S2 (how its tests plant), the process
- cites: E15
- sure: shown, as a limit.

The plant for a guessable temporary name depends on the script's process id, which is not under the plant's control; a self-test that
claimed to raise the pid was false and was withdrawn. The product should plant with an injected temporary name (the copy-out takes the name
from a parameter the test sets), so that the plant and the old code name the same file by construction.

### F30 `mutate.py` cannot mutate a Lean or shell unit
- calls: the process, S2
- cites: E15
- sure: shown.

`org/tools/mutate.py` refuses `lean-real` (it must be a folder inside the worktree, below its top, holding a `pyproject.toml`). Product
Lean (S2) needs a way to mutate Lean and shell, or a rule that planted inputs replace mutation there. What showed each check could fail
here was the plants, with the expectation written before the run, and a few mutants made by hand.

### F31 The bind mount of the container runtime lags a fresh write and refuses `mkfifo`
- calls: the process, S0/WP10
- cites: E11, E15
- sure: shown (several times).

The first container run after a host edit sometimes read the file as it was before (a spurious "unterminated string literal"); a rerun a
few seconds later was right. In one run the container did not see a symlink the host had just made in the mount. The runtime's bind
mount refuses `mkfifo` (`Operation not permitted`), so a fifo cannot be left in the mount on this runtime. A different runtime may
behave differently.

### F32 Checks that passed vacuously, found in review
- calls: the process
- cites: E06, E15, E19
- sure: shown.

Passes that meant nothing, each found in review and fixed with a plant: a refusal counted for any non-zero exit (the swap check passed for
a crashing emitter), a fixed wait that let a late frame pass by timing (the walk now reads after the worker exits), a plant that
depended on a process id (F29), an empty expected text that made a refusal pass for any reason, a rule that refused every real-number
statement (F14), a scan that refused a plant for another pattern's reason, and a test that passed on the old code too. The units' steps now
assert the expected text per plant and a plant-count floor, and a hole row that expects what the emitter does cannot turn red when a fix
is missing (it pins a known hole).

### F33 Three of the skeleton's own steps did not pass on the development tip; all three are fixed
- calls: S0/WP7's delivery (the process), S0/WPn+1a
- cites: E08, E16, E03, E26
- sure: shown (the runs of 2027-01-02, before and after the fix round of S0/WP7-U7).

1. `run.sh no-status-parse` exited 1 over the worker (U5) files; **fixed in two parts, the last by the ACE's ruling (c).** Each hit was classified first. Docstrings,
   labels and names were reworded in the worker's files with the scan untouched (nothing weakened, exempted or loosened): two docstrings that
   said "status", the labels of three shell steps, the network probe's `open|closed` argument (a network state, renamed `reachable|blocked`)
   and three planted reply files named after a status word (renamed). **`worker/checks/cli.py:62`, `if k == "confirmed" and v:`, is code:** the
   reply checker walks a worker's reply body and refuses it when a field named `confirmed` is true. It is not a parse of Lean's status from
   text, but the scan cannot tell a field name from a status word and rewording it would only hide a comparison from the scan, so it was
   held for a decision. The ACE chose (c), a checker that names no such word: the reply checker now allow-lists the fields a worker reply may
   carry (exactly those the worker writes, at any depth, no wildcard, an object where a plain value belongs refused), so a forbidden field is
   refused because it is unknown. The scan is unchanged (`git diff` on `server/` and `lean-status/` is empty) and the step exits 0 over the real
   tree (E08); the row `LD1-no-status-parse` reads `holds`. Plants, red first: an unknown field at the top, one inside a list of objects, an
   object where a plain value belongs, and the forbidden field set true; after the trust review also a dict where a list belongs, a list and
   a null where an object belongs, an object inside a list of plain values, and case variants of allowed keys (mutation: 7 of 7 killed).
   What it certifies: no FIELD can carry a confirmation (a field not on the list is refused whatever its name or value). Free text in an
   allowed field can still say the word; a multi-line `source_text` is refused by the control-character rule (a known limit; the walk never
   sends `source_text`); a duplicated JSON key and a reply nested past the recursion limit are recorded in the log, not coded.
2. `run.sh real-claim` exited 1 because U6's plant table grew a claim (`stmt_rewritten`) that U5's expected-reflection table had no row for.
   The row was written by hand from the rule before the reflection was read (the macro rewrites the written `(1 : Nat) = 2` to `True`: statement
   `True`, no quantifier, `Eq` absent, the flag `trivial-conclusion`, nothing junk-prone); it equalled the deterministic output, so it is a
   row and not a finding. The step exits 0 and `LD2-reflection-derivation` reads `holds` again (E16).
3. `run.sh env-check` (the full one) exited 1 on a checkout that has no untracked `results/cache-get.txt`. `run.sh all` now stages the tracked
   copy `results/u1/cache-get.txt` byte for byte (no fetch), says so, and removes it afterwards only if it made it; the step `all-staging` tests
   the three cases. Run on its own, `env-check` still needs the file.

Separately, `run.sh beam-name` appended a line to the tracked `image/log.md` on every run; it now writes nothing when `GLASSBOX_NO_LOG` is
set, which `all` sets (E20). The whole of `all` ran once on the committed tree: 24 steps, 23 exit 0, 1,634 s (E26).

### F34 The scan and the check text are tripwires for our own phrasings
- calls: the process, S2
- cites: E08, E24
- sure: read.

The no-status-parse scan reads single lines, skips comments and three kinds of text, and misses a word built at run time, a byte or raw
string, a multi-line comparison, an enum with another name and a field other than the four it knows; what stands against those is the
behavioural `passthrough` step and a reviewer. The same is true of the hygiene check and of the no-model and B9 scans (F25).

### F35 The chain was never run as one, and the half-skeleton's smoke claim was run through the emitter, not through MCP
- calls: S0/WP7's delivery, S10 (the running skeleton), S0/WPn+1a
- cites: E10, E09, E19
- sure: read from the steps.

`run.sh smoke` and `run.sh planted-claims` run the emitter directly in the container, not through the Rust server; the server's tests run
over the real REPL (header `import Lean`) and over stand-ins for the emitter and the worker (the server treats the REPL's reply as
opaque text); the worker is driven over Lean's exports by a walk. Each stage behaves; the server was not wired to the emitter's reply nor
to the worker's reflection. What the wiring needs from the contract, given F09 and the server's unit log: what the worker receives (the
REPL's whole reply, or a path to a built artefact after Lean has built it), and how the emitter is invoked (appended to the claim, or as
a separate command). S10's running skeleton (phase 2) is where the chain runs.

### F36 The two runtimes' figures are not comparable
- calls: every call that reads a figure
- cites: E05, E14
- sure: measured.

The pool, server and emitter figures were taken on 4 CPUs and 8 GiB; the library-process figures, the worker's and this unit's reruns on 6
CPUs and 20 GiB. The host also carried other agents' containers at times (a load average of 16 to 30 slowed the emitter's planted-claims
step to about 16 minutes against 5 min 21 s). A rerun outside the tolerance of R3 (25 percent warm, 50 percent cold) is a finding, not a
failure: the start and respawn times of the pool did not reproduce within 25 percent even between two consecutive runs.

### F37 A tool finding: `org/tools/mutate.py` runs only pytest, so it cannot guard a checker whose guard is a shell step
- calls: the process (how a checker is reviewed), S2
- cites: E22, E23
- sure: shown (a reviewer's run).

`check_rows.py` is guarded by `run.sh rows-planted` (51 planted inputs and controls, each shown failing before the checker passed it), not by a
pytest file. A reviewer's mutation of `check_rows.py` read 0 of 3 killed against an unrelated test and was uninformative: the tool can only say
whether a pytest file notices, and here the planted inputs are the guard. A checker reviewed by mutation needs a pytest file that runs its plants.

"Container launches are built, never parsed" is not a finding of this skeleton: no log entry here supports it. It is the finding of S0/WP25's
U9 and lives under `spikes/demo-knowledge-complex/hygiene/`.
