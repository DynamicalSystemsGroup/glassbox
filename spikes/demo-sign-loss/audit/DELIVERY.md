# S0/WP23-U7 delivery record (fix pass)

How the evidence was made: the new tests (`test_audit.sh`, `tests/test_inventory.py`, `plants/*.lean`, `inside/plant.sh`) were written
first. They were then run against a git-ignored copy of the pre-fix code (`audit/.exports/old/`: the old steps, the old `inventory.py`,
the old `inside/`, with the new tests dropped in). That is the RED column. The code was then fixed and the same tests run on the
fixed code. That is the GREEN column.

## Real order of work

1. Read the returned review and the reviewer's forge plant.
2. Wrote the tests and plants (pytest rows, the forge plant `plants/WriterAppend.lean`, Mathlib-level plants `PlantMCheat.lean` and
   `PlantMSorry.lean`, the lock row, the hash re-check row, the hygiene rows), before any fix.
3. Copied the old code to `.exports/old/` and ran the new tests against it: RED (below).
4. Only then changed `inventory.py` (tuple-keyed names, ambiguity refusal, freshness over every input, labels, per-tool hash_ok,
   `try_lock`), the steps (`audit.sh` rebuilt with separate stage directories and one container per reference export;
   `inside/refexport.sh` replaces `inside/trusted.sh`; `take_lock`, `replay_checked`, `current_inputs` in `audit-common.sh`), and the
   comparator step (lock).
5. Ran pytest, then the full `test_audit.sh` alone. One caveat-text row failed once (a wording mismatch in the scope note); the wording
   was fixed and the full run repeated: GREEN.

## RED (old code) and GREEN (fixed code), per row

RED: `bash audit/.exports/old/audit/test_audit.sh pytest real plants forge lock hygiene` gave "test_audit: 15 failure(s)".
GREEN: `bash audit/test_audit.sh` gave 62 PASS, 0 FAIL, "test_audit: all passed" (6m08s).

| Plant / row | RED against the old code | GREEN after |
|---|---|---|
| pytest: names by component tuple, ambiguous export refused, freshness over every input, labels, `try_lock`, per-tool `hash_ok` | `18 failed, 45 passed` | `63 passed` |
| `report.json` fields (`replay_semantics`, `acceptance_basis`, `reference_exports`, `freshness.inputs`) | `KeyError: 'replay_semantics'` then `FAIL report.json: ...` | PASS |
| hash re-check before EACH replay | `FAIL hash re-check: ... replay_checked: command not found` (two rows) | PASS (first replay runs, hash_ok 1; after the file changes the second does not run, hash_ok 0, no rc) |
| forge (the reviewer's writer in `Roundtrip.lean`, `magnitude` weakened to `sqrt(x^2) = sqrt(x^2)` by `rfl`) | `FAIL forge: the audit does not pass (exit non-zero): rc=0`; `magnitude accepted; structural equal`; `FAIL forge: the trusted export is byte-identical to the honest one` | PASS: non-zero exit, `magnitude` structural `different`, trusted export byte-identical to the honest one |
| lock: a second `run.sh audit` on the same `.exports` | `FAIL lock: ... is refused ...: rc=0` | PASS (refused, exit 6, "another run holds the lock") |
| lock: `run.sh comparator` under a held lock | `FAIL ... still exits 0 and records could not run: rc=0` (it ran) | PASS |
| hygiene: statements container mounts only its own stage, read-only | FAIL | PASS |
| hygiene: the Mathlib reference container mounts no stage | FAIL | PASS |
| hygiene: the source container has its own stage and output directory | FAIL | PASS |
| hygiene: `inside/trusted.sh` is gone | FAIL | PASS |
| hygiene: `.gitignore` ignores `.trust-*/` and `.review-*/` | FAIL | PASS |
| hygiene: this file exists with RED, GREEN and the real order of work | FAIL (file absent) | PASS |

### Rows for which a red run cannot be produced

These rows already pass on the old code, so no red run exists. They are regression guards, not fixes. Each stands only if the ACE
accepts it by name:

- "Mathlib-level extra axiom" (`PlantMCheat`): a red run cannot be produced. Old output: `PASS Mathlib-level extra axiom: ... not accepted`.
- "Mathlib-level sorry" (`PlantMSorry`): a red run cannot be produced. Old output: `PASS Mathlib-level sorry: ... not accepted`.
- "module search path order is pinned" (and "no script puts the artefact build directory ahead of anything in LEAN_PATH"): a red run
  cannot be produced. The old code already appended the build directory last.

Ambiguous-name, freshness-input and label rows are pytest rows and are inside the `18 failed` RED count above.

## Reference exports: producer and mounts

| Output | Container | Mounts | Ran artefact code |
|---|---|---|---|
| `audit.ndjson` | `export` | build scratch `:ro`, own output, `inside/` `:ro`, volume `:ro` | it exports artefact-built modules; it is the thing under audit |
| `trusted.ndjson` | `statements` | `stage-stmt/` (Statements.lean alone) `:ro`, own output, `inside/` `:ro`, volume `:ro` | no |
| `mathlib.ndjson` | `mathlibref` | own output, `inside/` `:ro`, volume `:ro`; no stage at all | no |
| `source.ndjson` | `source` | `stage-src/` (Roundtrip.lean alone) `:ro`, own output, `inside/` `:ro`, volume `:ro` | yes: a consistency check only |

## Labels

- The replay is all-or-nothing: each tool checks the whole export, so one bad declaration fails every row.
- Exit 1 reads "rejected or unreadable".
- leanchecker and leanchecker-paranoid report no declaration count; their acceptance rests on exit 0, a non-empty report, the export hash,
  and membership.
- Route (b) closes the forged-`.olean`, `skipKernelTC` and `#axioms_json` holes. The exporter and the kernels remain trusted.
- The `source` comparison shows the export matches the source, not that the source is right.

## Mutant evidence for the three rows with no red run on old code

Condition (ACE): each row must fail against a one-line mutant of the check it guards. Mutants were made in git-ignored copies
(`audit/.exports/mutants/`), never in a tracked file, and have been deleted. The load gate was not changed. Plant exports were rebuilt
once in one container (`plant.sh`, after the load fell to 40 or below); the verdict checks then ran on those stored exports with no
further container. The verdict check is the row's own: `inventory()` on the export gives the axiom list for `magnitude`, and
`axioms_allowed()` decides "not accepted" (the row also needs the statement `equal`, which the mutants do not touch).

### 1. PlantMCheat: allowlist check skipped (`inventory.py`)

```
-    return all(a in ALLOWED_AXIOMS for a in axioms)
+    return True
```
RED (mutant, stored export): `magnitude member=True axioms=['Classical.choice', 'Quot.sound', 'cheat', 'propext'] axioms_within_allowlist=True -> ACCEPTED on axioms (row FAILS)`
GREEN (real code, same export): `... axioms_within_allowlist=False -> not accepted (row PASSES)`; full run: `PASS Mathlib-level extra axiom: the statement matches the recipe (structural equal), the inventory lists cheat, not accepted`.

### 2. PlantMSorry: `sorryAx` dropped from the forbidden set (`inventory.py`; the forbidden set is "not in the allowlist")

```
-ALLOWED_AXIOMS = ("propext", "Classical.choice", "Quot.sound")
+ALLOWED_AXIOMS = ("propext", "Classical.choice", "Quot.sound", "sorryAx")
```
RED (mutant, stored export): `magnitude member=True axioms=['Classical.choice', 'Quot.sound', 'propext', 'sorryAx'] axioms_within_allowlist=True -> ACCEPTED on axioms (row FAILS)`
GREEN (real code, same export): `... axioms_within_allowlist=False -> not accepted (row PASSES)`; full run: `PASS Mathlib-level sorry: the statement matches, sorryAx is in the inventory, not accepted`.

### 3. `LEAN_PATH` order: build directory first

Part one, "no script puts the artefact build directory ahead" (a grep of `inside/*.sh`, no container):
```
-cmd="cd $VOLPROJ && LEAN_PATH=/work/build lake env ..."            (inside/export.sh, and the run line below it)
+cmd="cd $VOLPROJ && LEAN_PATH=/work/build:/x lake env ..."
```
RED (mutant copy): the row's grep finds `inside/export.sh:11:cmd="... LEAN_PATH=/work/build:/x lake env ..."` and the row FAILS.
GREEN (real code): no match; `PASS no script puts the artefact build directory ahead of anything in LEAN_PATH`.

Part two, "order is pinned" (the `printenv` probe in a container, parsed by the row's own check). The mutant changes the probe so the build
directory comes first: `sh -c 'cd /cache/project && echo /work/build:$(lake env printenv LEAN_PATH)'` in place of `LEAN_PATH=/work/build lake env printenv LEAN_PATH`.
RED (mutant probe output through the row's parse): `bad order: build dir at index 0 of 12 (row FAILS)`.
GREEN (real probe, fresh container): `ok (row PASSES)`; full run: `PASS module search path order is pinned: Mathlib and the toolchain precede the artefact build directory, which comes last`.

Fresh container runs: the plant export (one container) and the two `printenv` probes. Stored-export runs: the verdict checks for 1 and 2.
The mutants' red results are direct calls of the row's check, not a rerun of the whole `test_audit.sh` section.
