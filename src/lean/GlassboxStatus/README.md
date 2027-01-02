# GlassboxStatus

The Lean status library of S2 (S0/WP26-U1). `glassbox-status <claim-file> <declaration>` prints one reply in the
`lean-status` v0 contract's canonical form (compact JSON, keys sorted, one trailing LF) and exits 0 whenever it produced a
reply. Several declarations may be given in one argument, separated by commas: one claim each, in that order. The library
computes each claim's status, floor items and `export_check`, and the file-level `disposition` (worst claim wins: `no_result`,
`failed`, `open`, `proved_with_floor_items`, `all_proved`). Nothing else in glassbox computes any of them.

## The claim file is code: run it only in the container

A Lean file runs code when Lean elaborates it (F17). This library elaborates the claim with `lean` in a child process and
must therefore run only inside the container that S2's container policy builds (no network, read-only claim and cache, one
writable scratch directory, no home, non-root, limits). Outside that container a claim file can do to the host whatever the
user can. The library writes only inside the scratch directory it is given (`GLASSBOX_STATUS_SCRATCH`, else `TMPDIR`, else
`/tmp`), removes what it made without following a link, and prints nothing but the reply on standard output.

Configuration is by environment, never by argument: `GLASSBOX_STATUS_SCRATCH`, `GLASSBOX_STATUS_ELAB_TIMEOUT`,
`_EXPORT_TIMEOUT`, `_CHECK_TIMEOUT` (seconds; 600, 900, 900). `LEAN_PATH` must list the libraries the claim imports. There is no
`lake` and no `git` at run time: the tools (`lean`, `leanexport`, `leanchecker`) are run by absolute path from the toolchain.
The package itself is built with `lake build` (it has no dependency), and the compiled `glassbox-status` is what runs.

## Where a status comes from

1. `lean --json -o <artefact> Claim.lean` runs in a child process with a timeout, its standard output and error captured by the
   library and never forwarded. The library reads its messages (quoted as Lean printed them; a line that is not a Lean message
   of the claim file is quoted as text and is never read as a field), its exit code (124 is `timeout`, 128 or more or a non-zero
   exit with no error message is `crash`), and whether it printed an error message (a `failed` claim: the error is in that
   claim's text).
2. The artefact path is random and inside the scratch directory. After Lean exits the library renames whatever is there to a
   second random path (a rename opens nothing), refuses anything that is not one regular file with one link (a link, a FIFO, a
   file with two links), and only then imports it (`importModules`, no extension loading, no initializer: none of the claim's code
   runs in the library). A missing or refused artefact is `no_result` (`artefact_missing_or_mismatched`, F10).
3. The declaration must be in the artefact (`declaration_absent` otherwise: this is the guard that catches Lean issue 17691, a
   theorem that was interrupted and never added while Lean exited 0), must be the claim file's own (module `Claim`), and must be
   a theorem (`not_a_claim` otherwise: a definition, an abbrev alias, an axiom, an imported declaration).
4. The floor items come from a walk over the constants the declaration depends on (Lean's environment API), reconciled with
   `collectAxioms`, which can only add. `sorry` gives `open`; every other kind leaves `proved` and is listed.
5. `export_check` comes from `leanexport` and `leanchecker --from-export` in processes that never ran the claim, plus the
   export's own records: `accepted` needs the declaration present and no axiom record beyond `propext`, `Classical.choice` and
   `Quot.sound`; `rejected` otherwise; `no_result` with a cause when the route crashed or timed out.

Every `proved` carries `binding: "as_written"`, the elaborated statement beside it, and the caption `the status is of the file's
declaration as written` (F14). The statement is the type as Lean elaborated it, printed without the notation extensions (they
are not loaded, see below), so it reads `Eq (instHAdd.hAdd 2 2) 4` and not `2 + 2 = 4`.

## F12 (provisional)

Until the chief engineer's M1 batch rules on F12, the status source is the separate process only (F13). A falsified claim reads
`failed` here. This is recorded as provisional: the library's status is a function of Lean's verdict on the claim and of nothing
about the process form, and a change of ruling changes this library and the contract together.

## Generated-name pin

`native_decide` and `decide +native` are recognised by the names Lean generates for their axioms
(`<decl>._native.native_decide.<n>`, `<decl>._native.decide.<n>`), pinned to **Lean 4.37.0**. On any other Lean the entry point
exits 3 with a message on standard error and prints no reply (it fails loudly). The pin is `pinnedLean` in `Walk.lean`. Lean 4.37.0
has no `Lean.ofReduceBool` any more; the kind `lean_of_reduce_bool` is reported for an axiom of that name wherever it occurs (the
plant declares one).

## Known holes (stated, not closed)

- **The claim shares the container with the library.** A claim that reads its own command line can find the artefact path and
  forge the artefact before it exits (row `hole_forge_adaptive`: it reads `proved`). Inside one container nothing prevents it. The
  closure is structural: the claim elaborates in one container and the library reads the artefact in another (S2's container
  policy). A claim that replaces the artefact after Lean exits can only win a race with the rename described above.
- **Floor kinds not on the closed list** (contract, R4) are not reported, and neither are declarations of `Init`, `Std` and `Lean`
  (F19): a floor item that lives there reads clean.
- **`debug_skip_kernel_tc`** is found by reading the option's name in the claim text (it is an option of the elaboration, not
  recorded in the artefact); a file that hides the name from a text read still shows `export_check: rejected` for the forged
  declaration, and nothing else.
- **`unsafe`** is reachable from a safe theorem only through an `implemented_by` target (Lean refuses an unsafe theorem and a safe
  declaration that mentions an unsafe constant); the walk reports both items.
- **`macro_introduced_axiom`** is decided by where the axiom's declaration range points (on an `axiom` keyword, or not).
- **Which message belongs to which claim** is decided by reading the claim's command in the text (the first line of the command
  that names it to the line before the next command); messages outside every requested claim go to all of them. Claims that Lean
  rejected in a file with an error elsewhere read `no_result`, not `proved`.
- **Statement text** is printed without notation because loading the notation extensions needs `enableInitializersExecution`,
  which would run the claim's own `initialize` blocks inside the library.
