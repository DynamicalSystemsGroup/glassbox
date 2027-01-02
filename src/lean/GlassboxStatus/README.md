# GlassboxStatus

The Lean status library of S2 (S0/WP26-U1). It prints one reply in the `lean-status` v0 contract's canonical form (compact
JSON, keys sorted, one trailing LF) and computes each claim's status, floor items and `export_check`, and the file-level
`disposition` (worst claim wins: `no_result`, `failed`, `open`, `proved_with_floor_items`, `all_proved`). Nothing else in glassbox
computes any of them.

**What `proved` says, and what it does not.** `proved` says: the library's own replay (`leanchecker`, a fresh process) accepted the
declaration that the judge read out of the submitted artefact, or rejected it for a reason the reply's floor items name. The
statement shown is the type of that declaration. The caption says so (`statement as elaborated by the judge from the submitted
artefact`). It does **not** say that the statement is the one written in the claim text: the judge checks only the declaration's
name, its line and leading token against the text, and that a `sorry` in the text is in the artefact (F14, open; row
`hole_forge_mimic` is its disclosed form). The contract's `binding: "as_written"` is kept as the contract has it.

## Interface: two stages, two containers

```
glassbox-status elaborate <claim-file> <decls|*>     STAGE 1: claim read-only, one writable mount (GLASSBOX_STATUS_SCRATCH=/out)
glassbox-status judge <decls|*> <claim-file>         STAGE 2: prints ONE reply on stdout, exit 0 whenever it produced one
glassbox-status <claim-file> <decls|*>               both stages in one process (the test oracle's mode; the relay does not use it)
```

`<decls>` is one declaration, several separated by commas (one claim each), or `*`. With `*` the judge takes the list from the claim
TEXT, which is data (the theorems it declares with `theorem` or `lemma`, past `private`, `protected`, `noncomputable` and a one-line
`@[...]`), never from the artefact or from stage 1: a theorem the text declares and the artefact lacks reads `no_result`
`declaration_absent`, and a theorem the artefact has and the text does not declare reads `no_result`
`artefact_missing_or_mismatched`, so the artefact cannot shorten the list. A reading of a command's first tokens cannot be complete
(a theorem whose attribute is on its own line, or made by a macro, is not seen by it); the second rule is what catches the
difference, and it reads `no_result`, never `proved`. Environment: `GLASSBOX_STATUS_SCRATCH` (where it may write; default `TMPDIR`, then `/tmp`),
`GLASSBOX_STATUS_HANDOFF` (stage 2: default `/in/handoff`), `GLASSBOX_STATUS_ELAB_TIMEOUT`, `_EXPORT_TIMEOUT`, `_CHECK_TIMEOUT`
(seconds), and `LEAN_PATH` for the libraries the claim imports. There is no `lake` and no `git` at run time: the compiled
executable runs the toolchain's `lean`, `leanexport` and `leanchecker` by absolute path. The package is built with `lake build`.

**Stage 1** (the claim file is code, F17: only inside the container S2's policy builds). Lean elaborates the claim in a child
process with a timeout, its output captured and never forwarded. After that child has exited, and only then, the library deletes
whatever the claim left in `<scratch>/handoff/` and writes there: `Claim.olean` (the artefact, moved from a random path),
`export-<n>.ndjson` (one `leanexport` per declaration), and `elab.json` (`version`, `fault`, Lean's `exit_code`, its output `lines`,
`decls`, `exports`). Its stdout and exit code mean nothing.

**Stage 2** (a fresh container the claim never ran in; `/in` = stage 1's output mounted read-only; the claim file mounted
read-only as DATA; a tmpfs the only writable place). Everything in `/in` is hostile: the handoff must be a real directory, each
file a regular file with one link and a bounded size, `elab.json` must parse and have every field, export names must be
`export-<digits>.ndjson`; otherwise every claim reads `no_result` (`artefact_missing_or_mismatched` for a missing, oversize or
linked file, `malformed_output` for bad JSON). The judge copies the artefact into its own tmpfs, imports it (no extension loading,
no initializer: none of the claim's code runs), exports each declaration itself and requires stage 1's export to be byte-equal,
replays its own export with `leanchecker`, applies the axiom rule to the export's own records, and reads the floor items and the
elaborated statement from the artefact it exported. It then checks the artefact against the claim text read as data: the
declaration's name must sit where the text declares it, and a `sorry` in the text must be in the artefact. Any mismatch is
`no_result`. The relay needs the handoff only to pass it from stage 1 to stage 2; the library's reply is the one line on stdout, so
the relay's required-artefact list for the final reply is empty. Stop the stage-1 container before mounting its output (a process the
claim left behind could still write into it).

## Where a status comes from

- `failed` only from a Lean error message in that claim's text (a falsified claim quotes Lean's counterexample); a timeout (124),
  an exit of 128 or more, or a non-zero exit with no error message is `no_result` `timeout` or `crash`; exit 0 with no artefact,
  or a refused artefact, is `artefact_missing_or_mismatched` (F10). A declaration absent from the artefact is `declaration_absent`
  (this catches Lean issue 17691); one that is not the claim file's own theorem (a definition, an abbrev alias, an axiom, an
  imported declaration) is `not_a_claim`.
- `open` when the walk over the declaration's dependencies finds `sorry`; floor items come from Lean's environment API
  (reconciled with `collectAxioms`, which can only add).
- `export_check`: `accepted` needs the declaration in the replayed export, the replay to accept, and no axiom record beyond
  `propext`, `Classical.choice`, `Quot.sound`; otherwise `rejected`; `no_result` with a cause when the route crashed or timed out.
- **`proved` rests on that replay** (T1, F10). It needs `export_check: accepted`, or `rejected` with a floor item that explains it
  (`axiom`, `native_decide`, `decide_native`, `lean_of_reduce_bool`, `macro_introduced_axiom`, `debug_skip_kernel_tc`). A replay with
  no result (timeout, crash) reads the claim `no_result` with that cause (`concerns: ["export_check"]`), never `proved`. A rejection
  that nothing explains is a kernel check that did not run (an option set at run time, in a name the text never spells): the claim
  reads `no_result` `artefact_missing_or_mismatched`, and the reply carries a `debug_skip_kernel_tc` floor item whose `detail` says it
  is inferred from the replay. The oracle asserts this on every reply of every row.
- Every `proved` carries `binding: "as_written"`, the caption `statement as elaborated by the judge from the submitted artefact`
  and the elaborated statement. **The statement is the type of the declaration in the artefact the judge exported and replayed**,
  read by the judge itself, never from a text stage 1 wrote. If a hostile stage 1 hands over a kernel-valid artefact whose
  declaration is `True`, the reply says `proved` with the statement `True` (row `hole_forge_mimic`): proved is right for what the
  kernel checked, and the reader sees it. **Binding to the user's INTENDED statement is F14 and is deferred**; this library only
  discloses the statement that was checked.
- The statement is a **rendering** by Lean's own pretty printer with `pp.explicit true`: implicit arguments and instances are shown
  (`@HAdd.hAdd Nat Nat Nat (@instHAdd Nat instAddNat) ...`), so a bogus `Add Nat` instance prints a different text from Lean's own
  (rows `honest_inst` and `bogus_inst`; the oracle also requires the pair to differ). It is printed without notation because loading
  the notation extensions needs `enableInitializersExecution`, which would run the claim's own `initialize` blocks. The executable
  is linked with `supportInterpreter`, which the printer needs.

## F12 (provisional)

Until the chief engineer's M1 batch rules on F12, the status source is the separate process only (F13). A falsified claim reads
`failed` here. This is provisional: the status is a function of Lean's verdict on the claim and of nothing about the process
form; a change of ruling changes this library and the contract together.

## Generated-name pin (T14) and the kind `lean_of_reduce_bool`

`native_decide` and `decide +native` are recognised by the names Lean generates for their axioms
(`<decl>._native.native_decide.ax_1_1`, `<decl>._native.decide.ax_1_1`), pinned to **Lean 4.37.0**: on any other Lean the entry point
exits 3 with a message on standard error and prints no reply. The pin is `pinnedLean` in `Walk.lean`; the unit test `Guards.lean`
shows it refuse another version. **Finding (4.37.0):** `Lean.ofReduceBool`, `Lean.reduceBool` and `Lean.trustCompiler` do not exist
in the environment, `#print axioms` of a real `native_decide` and of a real `decide +native` lists only their generated axioms,
and the export's axiom records carry only those. So the contract's kind `lean_of_reduce_bool` has no constant of its own on this
pin: `native_decide` and `decide_native` cover every case. The library still reports the kind for an axiom named `Lean.ofReduceBool`
(it cannot occur on 4.37); it has no plant, and U0 should rename or remove it in the contract.

## Known holes (stated, not closed)

- **A forged artefact that keeps the claim text's layout** (row `hole_forge_mimic`): the claim elaborates in stage 1 and controls
  stage 1's output. It can write a module whose declaration sits at the text's own line and column with another statement. The
  judge cannot tell by position, the kernel replays what is there, and the reply shows that statement. Forgeries that do not keep
  the layout (row `forge_adaptive`), or that the claim text contradicts (`sorry` in the text), read `no_result`. This is F14.
- **Floor kinds not on the closed list** and declarations of `Init`, `Std` and `Lean` (F19) are not reported.
- **`debug_skip_kernel_tc`** is reported wherever the option's name appears in the claim text (a comment counts: a text scan cannot
  tell), and, when the name is built at run time, by the replay: a declaration the kernel never checked is rejected by the replay,
  nothing else explains it, and the claim reads `no_result` with the inferred floor item (rows `bogus_skip`, `skip_str`). A claim
  whose text does spell the option and whose replay rejects it reads `proved` with the floor item and `rejected`, as the contract's
  fixture has it. Such a file's declaration has no place in the text, so the position check is not asked of it. The option itself
  is not recorded in the artefact, so there is no other witness.
- **`unsafe`** is reachable from a safe theorem only through an `implemented_by` target; the walk reports both items.
- **`macro_introduced_axiom`** is decided by where the axiom's declaration range points: the call site's first word must be a
  keyword of the axiom command (`axiom`, `private`, `protected`, `unsafe`, `noncomputable`, an attribute or a doc comment). A macro
  whose keyword only starts with those letters (row `macro_ax_name`, `axiomatic`) is a macro. It remains a heuristic. A theorem a
  macro generates has no place in the text and reads `no_result` (mismatch), never `proved`.
- **Which message belongs to which claim** is decided by reading the claim's command in the text; messages outside every requested
  claim go to all of them. With `*` and a file that has an error and no artefact, the claims are the `theorem` and `lemma` names
  the text declares.
- **Inside one container, the claim cannot be excluded** (trust review of the one-process design). The claim runs as the library's
  own user in the library's own container: it can list the parent of its working directory and find the library's scratch
  directory, and a daemon the claim detaches can hold an open file handle on the artefact and rewrite it after Lean has exited and
  after the library's rename (it won 8 of 8 runs). Capturing the claim's streams cannot exclude any of that. The unit checks show
  only that a link, a FIFO or a file with two links is refused once it is seen. **The two-stage split is the mitigation**, with its
  fence: the stage-1 container is stopped, and shown gone, before its output is mounted in stage 2. Nothing here stops a claim in
  stage 1 from forging stage 1's own output; only stage 2 does the checking. A real-container test of a stage 1 that leaves a
  daemon behind belongs to U4.
- **Follow-up, deferred: the judge reads attacker bytes in the process that prints the reply.** `importModules` maps the artefact.
  A torn olean (3000 bytes of a valid one) made the judge segfault (exit 139, no reply); the relay reads a non-zero exit as `crash`,
  so it fails closed, but "every path out is a reply" is not true for such input, and a crafted olean (not only a torn one) is
  memory-unsafe input. The fix is to read and walk the artefact in a child process with a typed, bounded result, the parent printing
  the reply or a fixed `no_result`; it is not done here. A 300000-deep `elab.json` already reads `no_result` `malformed_output`.
- **Memory.** In the one-process mode a claim that imports all of Mathlib (`import Mathlib`) was killed (exit 137) in an 8 GiB
  container: the library's own process holds the imported artefact while `leanexport` (which imports it again) runs as a child, and in
  that mode the judge's import comes on top. Each stage alone holds two imports at most; S2's limits decide what a container gets.
  A kill reads `no_result` `crash` through the relay. The test plants for the replay's timeouts import a large part of Mathlib instead (`MathlibFull`).
- **The text reading of `*` is not complete** (see Interface): it is cross-checked against the artefact both ways and any
  difference reads `no_result`.
- **Unfixed, minor: forged message lines.** A claim can print a line shaped like a Lean message on its standard output; it reaches
  `messages` as a message of the claim file. No status is read from it except `failed` (a denial, never a `proved`).

## State at the pause

**Done.** Round 3 answers the trust review of 928fbab and 5b154c9. P1 and P2: `proved` needs an accepted replay (or a rejected one
that a floor item explains); a missing replay result or an unexplained rejection reads `no_result`. P3: `*` takes its list from the
claim text and compares it with the artefact both ways. P4: statements are printed with `pp.explicit`. P5, wording only: the
caption is `statement as elaborated by the judge from the submitted artefact`. The `macro_introduced_axiom` keyword test is fixed.
The oracle asserts the proved-beside-replay invariant on every reply. The table has 48 rows and 0 mismatch in both modes
(`test/run.sh real`, `test/two-stage.sh`); the unit guards (23) and the oracle self-tests (12) pass.

**Open.** (1) The caption is a constant in the contract's schema, in `lean-status.md` and in every fixture: U0 changes them in step
with this library; until then the official fixtures carry the old caption and `test/proposed/` (18 files, regenerated from the real
run) holds the replies this library gives. The `binding` enum does not change. (2) F14: binding to the intended statement is
deferred (P5 is a wording change only; `hole_forge_mimic` stays). (3) Deferred, not done: the judge reads the artefact in a child
process (a torn olean segfaulted the judge, exit 139, no reply; it fails closed through the relay, but `importModules` parses
attacker bytes in the process that prints the reply). (4) The contract kind `lean_of_reduce_bool` has no constant on Lean 4.37.0:
U0 renames or removes it. (5) A real-container test of a stage 1 that leaves a daemon, and the stage-1 stop-before-mount fence,
belong to U4 and U2. (6) Unexplained rejections carry an inferred `debug_skip_kernel_tc` floor item on a `no_result` claim;
whether the contract allows floor items on `no_result` is for U0 to confirm (the schema does).

**Next.** In order: (a) the delivery PM takes this branch to the trust reviewer; (b) U0 changes the caption in the contract, schema
and fixtures, re-copies `test/proposed/`, and settles `lean_of_reduce_bool`; (c) the ACE rules on P5's binding; (d) the judge's
child-process hardening with a torn-olean row; (e) U4's real-container plants.
