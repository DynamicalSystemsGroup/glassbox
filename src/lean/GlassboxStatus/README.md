# GlassboxStatus

The Lean status library of S2 (S0/WP26-U1). It prints one reply in the `lean-status` v0 contract's canonical form (compact
JSON, keys sorted, one trailing LF) and computes each claim's status, floor items and `export_check`, and the file-level
`disposition` (worst claim wins: `no_result`, `failed`, `open`, `proved_with_floor_items`, `all_proved`). Nothing else in glassbox
computes any of them.

## Interface: two stages, two containers

```
glassbox-status elaborate <claim-file> <decls|*>     STAGE 1: claim read-only, one writable mount (GLASSBOX_STATUS_SCRATCH=/out)
glassbox-status judge <decls|*> <claim-file>         STAGE 2: prints ONE reply on stdout, exit 0 whenever it produced one
glassbox-status <claim-file> <decls|*>               both stages in one process (the test oracle's mode; the relay does not use it)
```

`<decls>` is one declaration, several separated by commas (one claim each), or `*` (every top-level theorem of the claim file, in
the order of the text). Environment: `GLASSBOX_STATUS_SCRATCH` (where it may write; default `TMPDIR`, then `/tmp`),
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
- `open` when the walk over the declaration's dependencies finds `sorry`; otherwise `proved`; floor items come from Lean's
  environment API (reconciled with `collectAxioms`, which can only add).
- `export_check`: `accepted` needs the declaration in the replayed export, the replay to accept, and no axiom record beyond
  `propext`, `Classical.choice`, `Quot.sound`; otherwise `rejected`; `no_result` with a cause when the route crashed or timed out.
- Every `proved` carries `binding: "as_written"`, the caption `the status is of the file's declaration as written` (F14) and the
  elaborated statement. **The statement is the type of the declaration in the artefact the judge exported and replayed**, read by
  the judge itself, never from a text stage 1 wrote. If a hostile stage 1 hands over a kernel-valid artefact whose declaration is
  `True`, the reply says `proved` with the statement `True` (row `hole_forge_mimic`): proved is right for what the kernel checked,
  and the reader sees it. **Binding to the user's INTENDED statement is F14 and is deferred**; this library only discloses the
  statement that was checked. It is printed without notation (`Eq (instHAdd.hAdd 2 2) 4`) because loading the notation extensions
  needs `enableInitializersExecution`, which would run the claim's own `initialize` blocks.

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
- **`debug_skip_kernel_tc`** is found by reading the option's name in the claim text; a file that hides the name from a text read
  shows `export_check: rejected` for the forged declaration and nothing else. Such a file's declaration has no place in the text, so
  the position check is not asked of it.
- **`unsafe`** is reachable from a safe theorem only through an `implemented_by` target; the walk reports both items.
- **`macro_introduced_axiom`** is decided by where the axiom's declaration range points. A theorem a macro generates has no place
  in the text and reads `no_result` (mismatch), never `proved`.
- **Which message belongs to which claim** is decided by reading the claim's command in the text; messages outside every requested
  claim go to all of them. With `*` and a file that has an error and no artefact, the claims are the `theorem` and `lemma` names
  the text declares.
- **Races inside one container** (stage 1): a claim can win a race with the library for the artefact path; the unit checks show that
  a link, a FIFO or a file with two links is refused once it is seen, and the artefact is renamed to a second random path before
  anything opens it. Nothing here stops a claim in stage 1 from forging stage 1's own output; only stage 2 does the checking.
