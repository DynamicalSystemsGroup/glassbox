# S0/WP7-U7 review report: rounds and what each pass certifies

Unit U7 (the T1 log, the findings, the rows with their schema and checker, and the hygiene, findings-cite and all steps),
branch `S0-WP7-U7`, builder role researcher. Reviewers: a fresh reviewer (the whole unit) and a trust reviewer (the one delta
that touches the trust path). The builder never approved its own work.

## Rounds

| round | head | verdict | what was found or decided |
|---|---|---|---|
| 1 | 4087e67 | builder's report, not clean | three of the skeleton's own steps exited non-zero on a clean checkout: `no-status-parse` (real-tree hits in U5's worker), `real-claim` (no table row for U6's `stmt_rewritten` plant), `env-check` (needs an untracked results file); `beam-name` appended to U1's log on every run. Cause: the gate does not run a spike's own steps and nobody had run `run.sh all` on the merged tree when U5 and U6 landed |
| 2 | d055a68 | fix round | the blast zone was widened by the delivery PM to exactly the files involved; comments and labels reworded with the scan untouched; the `stmt_rewritten` row written by hand from the rule before the output was read; `all` stages the cache results file from the tracked copy, byte for byte, with no fetch; `beam-name` has an environment guard. One hit was code (`worker/checks/cli.py:62`, a reply field named `confirmed` refused when true), stopped on and sent to the ACE |
| 3 | 9f0ad40 | trust RETURN, one blocker | by the ACE's ruling the reply checker allow-lists a reply's fields and names no forbidden word (B9 by construction), the scan untouched. The trust reviewer found the allow-list exactly the fields the honest reply carries (51 paths), and two of its refusals pinned by no test (mutants survived) |
| 3 fix | d4ba5dc, d248cba | closed | five plants and tests for the unpinned refusals, a case-variant key refused; the builder's seven mutants 7 of 7 killed; no code change; wording: no field can carry a confirmation, free text still can, a multi-line `source_text` is refused by the control-character rule |
| 4 | fresh review of faa9977 | RETURN on documentation only | stale sentences in F08 and entry E22, the glue table not matching `wc -l`, one note on a dropped draft finding; every step and plant passed, no vacuity found |
| 4 fix | c36d662 | closed | the documents corrected, the glue table recounted from `wc -l` on the tip, two notes on findings, the `mutate.py` limit recorded as F37 |

## What each pass certifies

- `rows`: the rows file matches the schema, every required decision has a row, each `holds` row cites a log entry with the
  same command, date and exit 0; the moved rows read `not exercised (moved to S0/WP7c)`; view-integrity reads `not exercised
  (S0/WP7b)`; `landed.yaml` is well formed. It does not certify that any decision has landed: the list is empty because S0/WP4b
  has not started, and an empty list proves nothing beyond "none listed".
- `rows-planted`: 51 planted inputs and controls each fail with their named message (and the controls pass); a plant must
  both exit non-zero and print its own named text.
- `hygiene`: 35 planted inputs behave; then the blast zone, the throwaway notice, the name, path and vendor search over the
  spike and the design documents, the Python command prefix and `records.py check`. It does not search `ops/briefs/` (a finding
  of the fresh reviewer; the briefs were scrubbed separately).
- `findings-cite`: every finding cites an existing log entry and the LD1 finding carries the three sentences R8 requires. It
  does not certify that a cited entry supports its finding; the reviewer sampled 18 findings against the unit logs.
- `no-status-parse`: 83 planted cases behave and the real tree is clean; the reply checker's allow-list replaced a field-name
  comparison.
- `all`: the integrated run on the merged tree: 22 steps (827 s) and then `containment-test` and `library-process` (809 s), all
  rc 0, about 27 minutes against the one-hour bound; the time box itself was not checked because the unit logs record no hours.

## Three `holds` rows reproduced by the reviewer

`run.sh passthrough` (LD1-passthrough), `run.sh faults` (LD1-faults) and `run.sh b9-separation` (LD2-reflection-separation):
each rc 0 with the same command, date and exit as its log entry, each a planted case.

## The contradicted row

LD1-failed-vs-open (E27): the same falsified claim reads `failed` in the separate process and under the emitter and `open` in
the worker's own process. A status must be a function of Lean's verdict on the claim, never of which process form ran it. It is
not fixed in the skeleton; it reopens LD1 through change control after the package's acceptance and bears on S0/WP4b's pool
decision. A contradicted row is a finding the spike exists to surface, not a defect.

## Mutation

`org/tools/mutate.py` runs only pytest, so it cannot guard `check_rows.py` (guarded by the shell step `rows-planted`): 0 of 3
killed against an unrelated test, uninformative; the planted inputs are the guard (finding F37). For the reply checker the org
profile killed 10 of 14 of the trust reviewer's mutants before the fix round and the builder's 7 of 7 after it; the trust
reviewer's own set was not rerun after the fix.

## Environment

Image `glassbox-skeleton` id sha256:8fc5b4987fc606086f2856c4b803e3698ae45fdd648a46eedbdac8748e4482a6; Lean 4.37.0; Mathlib
b19a33db3379b26e9dd8e640ee93c4f0548fca0a; container network none; Docker VM 6 CPUs and 20,928,319,488 bytes;
linux/arm64 container on a macOS arm64 host.
