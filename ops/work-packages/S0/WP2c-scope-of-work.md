---
id: S0/WP2c
title: the records tool's core, part c (supersede gaps)
type: T8
subsystem: S0
status: draft
approval: the ACE (S0's own work package, org/gates.yaml work-package-approval, own_work); in the register
acceptance: the ACE, in ops/records/S0/WP2c.yaml and the register; a condition of gate:phase-0-accepted (org/gates.yaml)
goals:
  - id: S0/WP2c-G1
    text: >-
      a correcting line in a JSON-lines log can no longer hide a defect: the four gaps found in `_superseded` by the S0/WP2a-U2 reviews and the U4 build are closed, each by a planted-defect test written first
non_goals:
  - "any rule beyond the four gaps below, any schema change, any change to the command line or exit codes of records.py"
  - "the worklog replay rules (S0/WP2a-U3, org/tools/recordslib/rules/worklog.py): this package reads them, never edits them"
  - "anything in org/records.yaml, which is read, not changed"
deliverables:
  - {id: S0/WP2c-D1, path: org/tools/recordslib/validate.py, serves: [S0/WP2c-G1]}   # the supersede rules only
  - {id: S0/WP2c-D2, path: org/tools/tests/core/, serves: [S0/WP2c-G1]}
  - {id: S0/WP2c-D3, path: "org/schemas/work-package-scope.schema.yaml and org/tools/tests/corpus/", serves: [S0/WP2c-G1]}
  - {id: S0/WP2c-D5, path: "org/tools/tests/core/ (the R9 grep test) and org/tools/tests/toolchain/ (the R10 closure test)", serves: [S0/WP2c-G1]}
  - {id: S0/WP2c-D4, path: "org/tools/recordslib/rules/clock.py, org/tools/recordslib/append.py, org/tools/tests/clock/, org/tools/tests/append/", serves: [S0/WP2c-G1]}
requirements:
  - id: S0/WP2c-R1
    text: >-
      A correcting line dated before `exempt_before` (org/records.yaml) never supersedes a line at or after it: a
      correction must itself be at or after the cutoff to supersede a post-cutoff line, so a defect after the cutoff
      cannot be hidden by a correction that escapes the cutoff's exemption
    traces_to: [R-29, MG9]
    verified_by: >-
      planted-defect test in org/tools/tests/core/: a post-cutoff bad line and a correcting line dated before the
      cutoff naming it; fails before the change (no finding), passes after (the bad line's finding appears)
    validated_by: "the exemption for the bootstrap era cannot be used to silence a current record (org/PROTOCOL.md §1)"
  - id: S0/WP2c-R2
    text: >-
      A `corrects` naming a `ts` that matches no earlier line of the same package, unit and event is a finding naming
      the line and the missing target; it supersedes nothing
    traces_to: [R-29, MG9]
    verified_by: >-
      planted-defect test: a correcting line whose `corrects` matches nothing; fails before, passes after. U1 first
      checks whether S0/WP2a-U3's worklog rules already report it and states which; if they do, the test shows the
      finding and no code is added
    validated_by: "a mistyped `corrects` is noticed, not silently ignored"
  - id: S0/WP2c-R3
    text: >-
      "Later" means later in file position, and a correction whose `ts` is earlier than its target's is a finding (it
      does not supersede)
    traces_to: [R-29, MG9]
    verified_by: >-
      planted-defect test: a correction placed after its target in the file but dated before it; fails before, passes
      after. Same first check against S0/WP2a-U3 as R2
    validated_by: "a correction can only follow what it corrects, in time as in the file"
  - id: S0/WP2c-R4
    text: >-
      A correcting line supersedes only the exact line it names, never an unrelated line that shares its package,
      unit, event and `ts`: the match is tied to the named line (a register `audit-exception` with `package: null`
      must not supersede an earlier null-package line of another decision with the same `ts`)
    traces_to: [R-29, MG9]
    verified_by: >-
      planted-defect test: two null-package register lines with the same `ts` and different decisions, one
      correction naming the second; the first keeps its schema findings. Fails before, passes after. Found by the
      S0/WP2a-U4 builder; added at the ACE's direction, 2026-12-31
    validated_by: "a correction can hide only the line it was written for"
  - id: S0/WP2c-R5
    text: "The real tree stays clean and the toolchain green"
    traces_to: [R-29, MG9]
    verified_by: >-
      `uv run org/tools/records.py check` exits 0; `uv run pytest org/tools/tests -q` green; `uv run ruff check` and
      `uv run ruff format --check` clean
    validated_by: "the four fixes found no defect already hidden in the repository's records"
  - id: S0/WP2c-R6
    text: >-
      No test in org/tools/tests depends on the live records under a moved clock. The test that does
      (org/tools/tests/core/test_cli.py::test_now_is_parsed_and_bad_now_exits_two, which runs `check` on the real
      repository with `--now 2027-01-01T00:00:00Z` and expects no findings) runs on a fixture tree and keeps its
      assertions (`--now` parsed; a bad `--now` exits 2). Every other test is checked for the same fault and any found is
      moved to a fixture too; only explicit live-tree checks at the real clock stay on the real tree
    traces_to: [R-29, MG9]
    verified_by: >-
      on a scratch copy of the repository with one valid open alarm line appended to ops/logs/alarms.jsonl,
      `uv run pytest org/tools/tests -q` passes at the real clock; the unchanged test fails there first (shown); the
      unit's report lists every test checked and every test changed. Found when a legitimate open alarm turned dev
      red (alarm A-S0-1); added at the ACE's direction, 2026-12-31
    validated_by: "a legitimate record in the live tree can no longer fail a test of the tool"
  - id: S0/WP2c-R7
    text: >-
      The scope schema (org/schemas/work-package-scope.schema.yaml) puts a pattern on `goals[].id` and
      `deliverables[].id`: `^S([0-9]|10)/WP[0-9]+[a-z]?-G[0-9]+$` and `^S([0-9]|10)/WP[0-9]+[a-z]?-D[0-9]+$`, so a malformed
      goal or deliverable id (for example `S0/WP1a-X1`, `S0/WP1A-G1`, `S0/WP1a-Z9` as a deliverable) is a `schema`
      finding as the other ids already are (S0/WP2a-R5). The schema change is a logged ACE call under IN-ACE-9, listed in
      the chief engineer's next report. Every existing scope still passes
    traces_to: [R-29, MG9]
    verified_by: >-
      two planted-defect cases in org/tools/tests/corpus/ (a malformed goal id and a malformed deliverable id, each
      exit 1 with message `schema` naming file, line and path), failing before the schema change and passing after;
      `uv run org/tools/records.py check` exits 0 on the real tree (every real scope's ids match)
    validated_by: "a malformed id in a scope can no longer slip past the tool that guards the records (the gap S0/WP2a's corpus found)"
  - id: S0/WP2c-R8
    text: >-
      A line whose `ts` is later than the clock is refused: by `append` (a caller-supplied `ts` more than 2 minutes
      ahead of the UTC clock, or of `--now`, exits 1 at `/ts`, nothing written) and by `check` (a new rule,
      `ts-in-future`, for every JSON-lines record line at or after the cutoff whose `ts` is more than 2 minutes ahead
      of the clock, or of `--now`; the 2-minute skew is stated in the message). The rule runs on the real tree at the real
      clock, so the corrections of the estimated timestamps of 2026-12-31 (S0's delivery PM) must have been appended before it merges
    traces_to: [R-29, MG9]
    verified_by: >-
      planted cases in org/tools/tests/corpus/ (a worklog line 3 minutes ahead is `ts-in-future`; one 1 minute ahead
      passes; `append` with such a `ts` exits 1 and writes nothing) failing before the change and passing after;
      `uv run org/tools/records.py check` exits 0 on the real tree
    validated_by: "a worklog written by estimate, as the delivery PM's was on 2026-12-31, cannot be committed again unnoticed. Added at the ACE's direction"
  - id: S0/WP2c-R9
    text: >-
      A test in org/tools/tests/core/ greps the library source (org/tools/recordslib/**) and fails if two or more names
      of states, events or alarm triggers taken from the data (org/lifecycle.yaml, org/signals.yaml) appear as literals
      in one list, so a rule that duplicates what the data states cannot be added unnoticed (S0/WP2a-R3, second half of
      its verified_by). Moved here from S0/WP2a by the ACE
    traces_to: [R-29, MG9]
    verified_by: >-
      the test passes on the library as merged and fails on a planted literal list (shown on a scratch copy), the names
      read from the data files, not written in the test
    validated_by: "a rule is changed by changing the data, as WP2a's definition of good states"
  - id: S0/WP2c-R10
    text: >-
      A test in org/tools/tests/toolchain/ checks that the locked runtime set of the member glassbox-records equals
      {pyyaml, jsonschema and their dependencies} and that every locked distribution has wheels for linux/arm64 and
      linux/amd64 or is pure Python (S0/WP2a-R16, the toolchain test its verified_by names; the by-hand result was 7
      distributions, pyyaml and rpds-py with both wheels, the rest pure Python). Moved here from S0/WP2a by the ACE
    traces_to: [R-13, R-14, MG4]
    verified_by: >-
      the test passes on the locked tree and fails on a scratch copy of uv.lock with a distribution added and on one with a
      platform wheel removed; it reads uv.lock only, no network
    validated_by: "the tool builds and rebuilds the same way anywhere the project does (R-13, R-14)"
  - id: S0/WP2c-R11
    text: >-
      Every finding site of every rule has a corpus case that catches a mutation of that site alone. Today 21 sites across
      12 rule ids have none (first counted 22 across 14, a miscount the ACE corrected: register entry e544cda) (found by the source-level mutation of S0/WP2a's R15, listed in ops/records/S0/WP2a.yaml, known
      limit (c)): worklog.py 218, 226, 236 and 255 (worklog-illegal-move); evalcards.py 122 (run-no-card), 145
      (run-before-card) and 100 (card-no-trigger); validate.py 132 (schema-missing) and 51 (yaml-unreadable); catalogue.py
      121, 135, 218 and 251 (catalogue-data-unreadable), 198 (catalogue-schema-missing) and 275 (catalogue-enum-state);
      prose.py 158, 166 and 176 (prose-allow-invalid); rulechange.py 193 and 209 (rule-change-invalid); register.py 165
      (register-by-gate). Corpus cases only, in org/tools/tests/corpus/**; no change to any rule or to recordslib
    traces_to: [R-29, MG9]
    verified_by: >-
      one planted case per site in the corpus, each shown failing against a scratch copy in which that site alone is
      mutated and passing on the tree as merged; the unit's fresh reviewer mutates each of the 21 sites alone and shows
      each caught (output pasted)
    validated_by: "every later gate reads these records, and a finding site that can break silently is an integrity gap (the ACE, 2026-12-31). WP2a's known limit (c) is moved here"
  - id: S0/WP2c-R12
    text: >-
      `append` refuses a line that `check` would flag: it runs the same rules `check` runs over the file with the new line
      added, in memory, and refuses (exit 1, `check`'s own message) when the line adds a finding. Only a finding the new
      line adds blocks an append; findings already in the file do not. Found on 2026-12-31: `append` accepted a worklog
      `started` line with a dangling `corrects` that was also an illegal move, and `check` then gave two errors (the
      finding is logged as a pushback on S0/WP2c). No rule is rewritten; the change reuses `check`'s engine. Starts after
      U4 (both edit append.py)
    traces_to: [R-29, MG9]
    verified_by: >-
      three tests first, shown failing before the change: an append with a dangling `corrects` is refused and writes
      nothing; an append that is an illegal move is refused and writes nothing; a valid append is still accepted. A fourth
      shows that a file with an existing finding does not block a valid append. `check` on the real tree stays at 0
      findings and the full suite passes
    validated_by: "the tool is the only way to write the log (R14 of S0/WP2a), so it must not write what the log's own checks reject (the ACE, 2026-12-31)"
blast_zone: ["org/tools/recordslib/validate.py", "org/tools/tests/core/**", "org/schemas/work-package-scope.schema.yaml", "org/tools/tests/corpus/**", "org/tools/recordslib/append.py", "org/tools/recordslib/check.py", "org/tools/recordslib/rules/clock.py", "org/tools/tests/append/**", "org/tools/tests/clock/**", "org/tools/tests/toolchain/**"]   # R6: only core tests expected; any other test file it finds is a scope revision
factoring:
  boundaries: []
  capabilities_touched: [{capability: records tool, owner: S0}]
  contracts_consumed: []
  contracts_provided: []
  shared_file_requests: []
team:
  - {role: python-developer, units: 6, points: 10}
  - {role: test-engineer, units: 1, points: 2}
  - {role: reviewer}   # a fresh reviewer, not the one of S0/WP2a-U2
depends_on: [S0/WP2a]
---

# S0/WP2c — the records tool's core, part c (supersede gaps)

## Purpose

`_superseded` in `org/tools/recordslib/validate.py` (S0/WP2a-U2) lets a correcting line stand in for the line it
corrects, so a log is never edited. The U2 reviews and the U4 build found four ways that can hide a defect. This package closes them,
each with a planted-defect test written first. Gate holder: the ACE (S0's work). PM: S0's delivery PM. It is a
condition of `gate:phase-0-accepted`, which is why it follows S0/WP2a (the records core is accepted first; U2's code is
already on dev) and does not wait for the other work.

Seven units. **U1** (python-developer, 2 points): the four tests first, each shown failing on a planted defect, then the
fix to `validate.py`, then the four passing. **U2** (python-developer, 1 point, R6): the live-records test moved to a fixture and the audit of the other tests, built first as it needs no U1 code and is already running. **U3** (python-developer, 1 point, R7): the two id patterns in the scope schema and their two planted cases in the corpus, tests first. **U4** (python-developer, 1 point, R8): `ts-in-future` in a new rule module and the same refusal in `append`, tests first, with the corpus cases; it starts after U3 and after the corrections are on dev. **U7** (python-developer, 3 points, R12): the four tests first, then `append` runs `check`'s rules over the file plus the new line and refuses on an added finding; it starts after U4 merges. **U6** (test-engineer, 2 points, R11): the 22 corpus cases, one per uncovered finding site, no code. **U5** (python-developer, 2 points, R9 and R10): the library-source grep test for literal state, event and trigger lists, and the toolchain test of the locked runtime closure and its wheels. The glossary's words are not touched; this is organisation tooling.

## Definition of good

A correcting line supersedes only what it validly corrects: after the cutoff for a post-cutoff line, naming a real
earlier line, and not dated before it. Anything else is a finding. The change is small and stays inside the supersede rules.

## Definition of good enough

S0/WP2c-R1 to R12 met; each of the four planted-defect tests fails on the planted defect before the fix and passes after (the
acceptance evidence, shown by the unit's review); the real tree clean; each unit reviewed and merged.

## Definition of done

Good enough is met, no open item remains, and the gate holder has accepted it by the record above.

## Agent's defaults

- **Overlap with S0/WP2a-U3.** R2 and R3 are built only if the worklog rules (`org/tools/recordslib/rules/worklog.py`, in progress) do not already report them; U1 checks first and says which in its worklog line. A gap already covered keeps its test, as a regression guard.
- **Cutoff comparison.** As in S0/WP2a: by `ts`, lines without seconds or a `Z` read as UTC to the minute.
- **Python** only through uv; no new dependency.

## Open decisions

None.
