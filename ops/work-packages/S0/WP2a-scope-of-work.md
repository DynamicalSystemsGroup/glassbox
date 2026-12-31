---
id: S0/WP2a
title: the records tool's core, part a (check and append)
type: T8
subsystem: S0
status: draft
approval: the ACE (S0's own work package, org/gates.yaml work-package-approval, own_work); in the register
acceptance: the ACE, in ops/records/S0/WP2a.yaml and the register; a hard condition of gate:phase-0-accepted (OD-24)
goals:
  - id: S0/WP2a-G1
    text: >-
      `records.py check` finds, by itself and with a named message, every defect in the organisation's records that the
      rules in org/PROTOCOL.md §1 and the data files already state, and passes on the repository as merged
  - id: S0/WP2a-G2
    text: >-
      `records.py append` writes a JSON-lines record only for a listed writer and only if it validates, so the
      register, worklog and alarms are never kept by hand again (phase 1 never starts with them done by hand, OD-24)
  - id: S0/WP2a-G3
    text: >-
      the tool reads the organisation's data (writers, merges, gates, states, closers, thresholds) instead of restating
      it, so a rule changed in the data changes the tool's verdict with no code change
  - id: S0/WP2a-G4
    text: >-
      the tool is itself trusted: a test suite and a planted-defect corpus in which every rule has a defect it catches,
      run from a clean clone through uv on both architectures
non_goals:
  - "the SQLite `query` command, `set`, `board`, `trace`, `burnup`, `forecast`, `team`, `post`, `watercooler`, `learnings`, `human` (S0/WP8, S0/WP9; org/PROTOCOL.md §1)"
  - "`merge-lock` and `sample` (S0/WP2b)"
  - "CI, the pins at the repository root and the link check (S0/WP15); this package makes `check` runnable in CI, it does not write the workflow"
  - "moving the command list into the tool's own help, and generating ops/README.md (S0/WP17)"
  - "the check that a merge commit does not land in the scope of an open alarm, and the check that a committed log line is never edited (R-31 and R-29 name both; no work package in the plan owns them: see open decision 2)"
  - "cross-references that need files that do not exist yet: contract resolution (`contract:<id>@<v>`), and the baseline (S0/WP4a, WP4b, a later WP); the rules for them are built here and run when the files appear"
  - "any change to a schema or a data file under org/ (shared files, kept by S0 and requested below); any change to the product"
  - "a second YAML reader, a second JSON Schema engine, a git wrapper beyond reading history and diffs, or any model call"
deliverables:
  - {id: S0/WP2a-D1, path: org/tools/records.py, serves: [S0/WP2a-G1, S0/WP2a-G2]}
  - {id: S0/WP2a-D2, path: org/tools/recordslib/, serves: [S0/WP2a-G1, S0/WP2a-G2, S0/WP2a-G3]}
  - {id: S0/WP2a-D3, path: org/tools/pyproject.toml, serves: [S0/WP2a-G4]}
  - {id: S0/WP2a-D4, path: org/tools/uv.lock, serves: [S0/WP2a-G4]}
  - {id: S0/WP2a-D5, path: "org/tools/tests/{core,toolchain,worklog,register,catalogue,documents,append}/", serves: [S0/WP2a-G1, S0/WP2a-G2, S0/WP2a-G3]}
  - {id: S0/WP2a-D7, path: org/tools/prose-allow.yaml, serves: [S0/WP2a-G1]}
  - {id: S0/WP2a-D6, path: org/tools/tests/corpus/, serves: [S0/WP2a-G4]}
requirements:
  - id: S0/WP2a-R1
    text: >-
      `check` validates every record the catalogue (org/records.yaml) lists, found by its path pattern, against the
      schema the catalogue names (front matter of the markdown records; each line of the JSON-lines logs), resolving
      the schemas' `$ref` to org/schemas/_defs.schema.yaml. It exits 0 on the repository as merged, 1 with one named
      finding per defect, and 2 when it cannot run
    traces_to: [R-29, MG9]
    verified_by: >-
      `uv run org/tools/records.py check` from the repository root and from another directory exits 0 on the merged
      tree; each schema-violation case in the corpus exits 1 with message `schema` naming file, line and path
    validated_by: >-
      the one command CI will run on every push is the command a PM runs before a merge, with the same result
  - id: S0/WP2a-R2
    text: >-
      Records written before the mission merge are exempt from their schemas and count as S0; the exemption is
      identified by the cutoff of open decision 1, applies to the logs' lines (by `ts`, read leniently: the legacy
      lines carry no seconds and no `Z`) and to decisions.yaml's and the driver log's times, and exempts nothing else
    traces_to: [R-29, MG9]
    verified_by: >-
      corpus pair: a legacy-form worklog line before the cutoff passes; the same line after it is refused with
      `schema`; a line with an unreadable `ts` is refused with `ts-unreadable`; the real ops/logs/worklog.jsonl (31
      legacy lines) passes
    validated_by: "org/PROTOCOL.md §1 and §10 say the cutoff exists and the tool applies it; the tool does exactly that and no more"
  - id: S0/WP2a-R3
    text: >-
      The tool reads, and never restates, the data: writers and `merge: union` from org/records.yaml; gate holders,
      who exercises each gate and the PM self-approval rule (types, conditions) from org/gates.yaml; states, events and
      legal moves from org/lifecycle.yaml; alarm triggers, closers and thresholds from org/signals.yaml; limits from
      ops/limits.yaml. Only the meaning of a writer token (own-PM, any-PM, S0-gate, and so on) is in code
    traces_to: [R-29, R-31, MG9]
    verified_by: >-
      data-driven tests: in a copied tree, remove a writer from a record, change a closer, a threshold key, a legal move
      or a self-approval type, and the verdict changes accordingly; a test greps the library source and fails if a
      state name, event name or alarm trigger from the data appears as a literal list
    validated_by: "a rule changed by a logged ACE call in the data takes effect in the tool the same day, so the tool never disagrees with the rules"
  - id: S0/WP2a-R4
    text: >-
      `check` verifies the catalogue's own coherence: every `merge: union` path is marked `merge=union` in
      .gitattributes and every marked path is `merge: union` in the catalogue; every schema the catalogue, the
      scopes and the data name exists in org/schemas; the enums that must match do (lifecycle states and events against
      `_defs.schema.yaml` and worklog.schema.yaml; each signals.yaml alarm id against alarm.schema.yaml's trigger enum;
      each threshold key against a key in ops/limits.yaml)
    traces_to: [R-29, R-31, MG9]
    verified_by: "one corpus case each: an unmarked union path, a stray mark, a missing schema file, a state missing from the enum, a trigger missing from the enum, a threshold naming no limit; all caught, and the merged tree clean"
    validated_by: "the merge rule that lets concurrent appends never conflict (org/PROTOCOL.md §12) cannot silently lapse"
  - id: S0/WP2a-R5
    text: >-
      Lettered package, unit, goal and delivery-record ids validate and malformed ones are refused: S0/WP1a,
      S0/WP1a-U1, S0/WP1a-G1 and ops/records/S0/WP1a.yaml are valid; S0/WP1A, S0/WP-1a, S0/WP1a-U, S0/WP1a-X1, S11/WP1a
      and ops/records/S0/WP1A.yaml are refused. (The schema patterns are fixed by S0/WP1a's first unit; this package
      depends on that and proves it.)
    traces_to: [R-29, MG9]
    verified_by: "an id corpus (valid and malformed) run through the worklog, register, plan, board, delivery and scope schemas and the path rule, each valid case accepted and each malformed one refused"
    validated_by: "the work packages the plan already names (WP1a, WP1b, WP2a, WP2b, WP4a) can be recorded without a schema change at each one"
  - id: S0/WP2a-R6
    text: >-
      `check` replays the worklog, in file order, against org/lifecycle.yaml: each work package and unit move is legal;
      a unit is planned before it starts and closed (done or dropped) before its package is delivered; `approved`
      carries `est` as points in scope; `planned` carries an estimate on the point scale; `corrects` names an existing
      `ts`; events not in lifecycle.yaml are refused. Lines whose `note` starts `manual:` (the bootstrap's hand-run
      steps, logged as event `done`, `unit` "", a package such as S0/WP1a) are tolerated: they are schema-checked after
      the cutoff but left out of the replay. Lines before the cutoff are left out too
    traces_to: [R-29, MG9]
    verified_by: >-
      planted cases: skipped state, a move out of a terminal state, a unit started unplanned, delivered with an open
      unit, `approved` without est, `planned` with est 4, a `corrects` with no target, each refused with its named
      message; and a test that a manual-noted `done` line with an empty unit passes the replay while the same line
      without the `manual:` prefix is refused
    validated_by: "burnup and forecast (R-29) can be drawn from a log that is true to the lifecycle; the manual bootstrap steps are logged without breaking the replay"
  - id: S0/WP2a-R7
    text: >-
      Each register entry's `by` is checked against the gate its decision belongs to (org/gates.yaml: holder and who
      exercises it; the ACE's own work for S0's packages); each `by: PM` entry is checked against `self_approval` (the
      type is in `types`, plus `phase_additions` in their phase, and the entry's PM is the package's own); a `by: PM`
      entry with no audit entry in the register (decision audit-exception or an auditor's confirmation) is reported
      once it is older than the audit cadence
    traces_to: [R-31, R-29, MG9]
    verified_by: "corpus: an office-approved T4 passes; a PM approving T3, a PM approving another subsystem's package, `by: auditor` on an approval, `call` by office, each refused with a named message; the same entries on the merged (empty) register pass"
    validated_by: "no approval rests on a PM's word outside the tiers the gates file allows, and every calls-without-escalation entry is on the register for his audit (R-31)"
  - id: S0/WP2a-R8
    text: >-
      Alarm records are checked against org/signals.yaml: the trigger is a listed alarm; a closing record comes from a
      listed closer of that alarm's trigger (a trust-breach or spend alarm only by ACE; an alarm written by S0's gate PM
      carries `raised_by: S0`); the closing record names an existing open alarm and no alarm is closed twice
    traces_to: [R-31, MG9]
    verified_by: "corpus: a spend alarm closed by S0, a close of a missing id, a double close, an unknown trigger; each refused; a valid raise-and-close pair passes"
    validated_by: "an alarm cannot be closed by someone the rules do not allow, so the signal that skips the queue is not silenced"
  - id: S0/WP2a-R9
    text: >-
      The ACE's inbox holds every alarm and every PM escalation within the gate target: each open alarm in
      ops/logs/alarms.jsonl, and each channel post from a PM to the ACE on topic `blocker`, has an item in
      ops/inbox/ACE.yaml (kind `alarm` or `escalation`, citing its id or time in `refs`) created within
      `gates.latency_target_hours` of the record (ops/limits.yaml); an alarm's item is in the `now` or `office` pile as
      signals.yaml's triage says. The clock is injectable (`--now`) so the test is deterministic
    traces_to: [R-31, MG9]
    verified_by: "corpus: an alarm with no item after 2 hours, an escalation with no item, an alarm triaged to the wrong pile; refused with `inbox-missing` or `inbox-late`; an alarm with its item in time passes"
    validated_by: "the watchdog's inbox-incomplete check (org/signals.yaml) has a second, offline check in CI, so silence cannot pass for health"
  - id: S0/WP2a-R10
    text: >-
      No evaluation run predates its card: for each directory in evaluation/runs/, the card file it names in
      evaluation/cards/ exists and its first commit is earlier than the run's first commit; each card has a row in
      evaluation/triggers.yaml. Where git history is not present the rule reports `history-unavailable` (a warning;
      a finding under `--strict-history`, which CI passes)
    traces_to: [R-30, MG8]
    verified_by: "corpus repository built with git in a temporary directory: a run committed before its card is refused with `run-before-card`; a card with no triggers row with `card-no-trigger`; card first, run second passes"
    validated_by: "a test card is pre-registered before its data is gathered (R-30), by the commit that proves it, not by a date someone typed"
  - id: S0/WP2a-R11
    text: >-
      Rule changes to org/*.yaml and org/schemas/*.yaml are checked against schema and diff: for each such file changed
      between `--base` (default: the cutoff commit) and HEAD, the new file validates against its schema, every record
      that validated against the old schema still validates unless the register holds a `call` or `scope-revised` entry
      whose evidence names the file, and a change with no register entry naming the file is reported `rule-change-unlogged`
    traces_to: [R-29, MG9]
    verified_by: "corpus repository built with git: a schema change that orphans existing records, an org/limits-style change with no register entry, a valid logged change; named messages and exit codes as listed; on the merged tree (no change since the cutoff) the rule passes"
    validated_by: "his rule that rule changes are logged ACE calls (org/gates.yaml rules-and-library) is enforced by the tool, not by memory"
  - id: S0/WP2a-R12
    text: >-
      The cross-references that can be resolved today are checked: every `traces_to` in a scope's `requirements` and
      every `serves` resolves to a mission id (R-n, MGn, D-n in org/missions/1/mission.yaml; `<S>-Rn` and
      `<S>/WPn-Rn` to a scope that exists); every `depends_on` in plan.yaml and board.yaml resolves to a package, unit
      or `gate:<name>` in org/gates.yaml `named_gates`; every blast zone in a work package scope lies inside the `files` of its
      subsystem's scope.md where that file exists; each capability in docs/design/capability-map.yaml has exactly one
      owner. A rule whose input file does not exist yet (a subsystem's scope.md, the capability map) reports nothing and says it did not run
    traces_to: [R-29, R-26, MG9]
    verified_by: "corpus: a trace to R-99, a dependency on a dropped or missing package, a blast zone outside the subsystem's files, a capability with two owners, each refused with a named message; the merged tree passes with the skipped rules listed in `check -v`"
    validated_by: "the trace (D-12) has no orphan at the point records are written, so `records.py trace` (S0/WP8) assembles a whole"
  - id: S0/WP2a-R13
    text: >-
      `check` flags every file name in the prose documents that does not exist: a backticked token that starts with a
      top-level directory of the repository and contains no wildcard or placeholder, in the documents listed in the
      catalogue's `kind: md` records, README.md, AGENTS.md, CLAUDE.md, org/*.md, ops/README.md and docs/*.md, except tokens
      the data already names as planned (a catalogue record path, a scope or plan deliverable, a shared-file path) and
      those in a short allow-list file in org/tools with a reason and a phase for each, which `check` fails on once the
      file exists
    traces_to: [R-29, MG9]
    verified_by: "corpus: a document naming a missing file is refused with `prose-missing-path`; an allow-listed path that now exists with `prose-allow-stale`; the merged tree passes (11 distinct forward references today, listed in the allow-list or named by the data)"
    validated_by: "the documents an agent reads do not point to files that are not there"
  - id: S0/WP2a-R14
    text: >-
      `append <record-path> '<json>' --as <writer>` writes one line to a JSON-lines record only if the writer is listed
      for that record in org/records.yaml (with the token resolved: own-PM only for its own subsystem's path or
      entries, a PM's `by: PM` register entries only about its own subsystem) and the line validates against the
      record's schema; it refuses a non-writer (exit 3), a schema violation (exit 1) with the failing path, an unknown
      record or a record whose `via` is not append or post (exit 2), and writes nothing on refusal; `ts` is written
      by the tool, from the UTC clock to seconds, when absent; and it never edits an earlier line
    traces_to: [R-29, R-31, MG9]
    verified_by: "tests on a copied tree: a valid worklog line by a PM is appended and the file's earlier bytes are unchanged; a non-writer, a schema violation and a closing alarm by a non-closer are refused with the stated exit and the file unchanged; `check` passes on the result"
    validated_by: "the worklog is complete and append-only (R-29) because the only way to write it is a tool that cannot rewrite it"
  - id: S0/WP2a-R15
    text: >-
      A planted-defect corpus, under org/tools/tests/corpus/, holds for every rule id the tool can raise at least one
      defect it must catch, each in a manifest with: the rule id, the exact message, the exit code and the
      fixture; plus one clean tree that passes. A test fails if a rule exists with no case, or a case's rule does not
      exist, or a case passes
    traces_to: [R-29, MG7, MG9]
    verified_by: >-
      `uv run --project org/tools pytest org/tools/tests/corpus` is green; with any one rule disabled the corpus test
      for it fails (a mutation check run once per rule by the reviewer, output pasted)
    validated_by: "a checker no planted defect has tried is not trusted; the corpus is the evidence that each rule can fail"
  - id: S0/WP2a-R16
    text: >-
      The tool and its tests run through uv only, from a clean clone, on linux/arm64 and linux/amd64: the runtime
      depends on pyyaml and jsonschema (with its own dependencies) and on no other package, both tools wrapped and
      neither reimplemented; the lock is committed; the suite runs in one documented command a CI job can call
    traces_to: [R-13, R-14, R-21, MG4, MG7]
    verified_by: >-
      `uv lock --check` in org/tools; a toolchain test that the locked runtime set equals {pyyaml, jsonschema and their
      dependencies} and that every locked distribution has wheels for both linux/arm64 and linux/amd64 (or is pure
      Python); `uv run --project org/tools pytest` and `uv run --project org/tools ruff check` green on the machine
      and in a clean clone; the same suite on the other architecture is S0/WP15's CI, and this package records the
      command it will call
    validated_by: "the tool that guards the records builds and rebuilds the same way anywhere the project does (R-13, R-14), and the custom code is the least that does the job"
  - id: S0/WP2a-R17
    text: >-
      Every finding has the form `<rule-id> <path>[:<line>]: <message>` on standard output, in the order of the files;
      `check` exits 0 (clean), 1 (findings), 2 (the tool could not run: unreadable data, bad arguments); `append` as
      R14; `-h` lists the commands this package implements and `check`'s options (`--root`, `--now`, `--base`,
      `--strict-history`, `-v`); a command not yet built (query, board and the rest) exits 2 naming the work package that builds it
    traces_to: [R-29, MG9]
    verified_by: "tests of each exit code on a clean tree, a defective tree and an unreadable one; a test that every rule id in the corpus appears in a finding's text exactly as in the manifest"
    validated_by: "a PM or CI reading a failure knows the file, the rule and the fix without opening the tool's source"
blast_zone:   # exactly the paths the units name; org/tools/scheduled/** (S0/WP1a) and S0/WP2b's records_lock.py, records_sample.py and tests/wp2b/** are excluded
  - "org/tools/records.py"
  - "org/tools/recordslib/**"
  - "org/tools/pyproject.toml"
  - "org/tools/uv.lock"
  - "org/tools/prose-allow.yaml"
  - "org/tools/tests/core/**"
  - "org/tools/tests/toolchain/**"
  - "org/tools/tests/worklog/**"
  - "org/tools/tests/register/**"
  - "org/tools/tests/catalogue/**"
  - "org/tools/tests/documents/**"
  - "org/tools/tests/append/**"
  - "org/tools/tests/corpus/**"
factoring:
  boundaries: []
  capabilities_touched:
    - {capability: records tool core (check, append), owner: S0}
    - {capability: JSON Schema validation and YAML reading (wrapped, not built), owner: S0}
  contracts_consumed: []
  contracts_provided: []   # the command line, finding format and exit codes (R14, R17) are a deliverable, not a contract: no contract gate has been passed
  shared_file_requests:
    - >-
      Placement of the uv project (a default for the ACE to approve): a self-contained project at org/tools/ (its own
      pyproject.toml, uv.lock and dependency group for pytest and ruff) plus PEP 723 inline metadata in records.py
      so that `uv run org/tools/records.py check` works from any directory. The repository root's pyproject.toml and
      uv.lock, which are the ACE's, are not created or edited. If the ACE prefers a root workspace, the two files move
      there by a separate S0 unit and nothing else here changes. Both files sit inside this blast zone; org/tools/records.py
      is itself a shared file (org/records.yaml shared_files), so the ACE approves each unit that edits it
    - >-
      org/records.yaml and org/schemas/records.schema.yaml: one key, `exempt_before` (a UTC time to the second, with
      the mission-merge commit's id beside it), so the cutoff of open decision 1 is data the tool reads. Needed
      before U2 starts. Carried by an S0 shared-file unit outside this blast zone
    - >-
      org/gates.yaml and org/schemas/gates.schema.yaml: on each gate that records in the register, a `decisions` list
      naming the register decisions it covers (work-package-approval: approved; work-package-acceptance: accepted,
      returned; contract: contract-decided; team-addition; subsystem-scope-revision: scope-revised; rules-and-library:
      call), so R7 reads the mapping from data. Needed before U4 starts. Until it lands R7 runs only its schema and
      self-approval parts
    - >-
      .gitattributes is read, not changed; docs/design/capability-map.yaml and each subsystem scope.md are read when they
      exist (S0/WP4a and phase 1); no change to them is requested
team:
  - {role: build-engineer, units: 1, points: 2}
  - {role: python-developer, units: 6, points: 17}
  - {role: test-engineer, units: 1, points: 2}
  - {role: reviewer}
depends_on:
  - S0/WP1a
  - "the shared-file changes of factoring (records.yaml before U2, gates.yaml before U4), approved by the ACE"
---

# S0/WP2a — the records tool's core, part a (check and append)

## Purpose

The organisation's rules say who writes what, who decides what, which moves a work package may make and who may close
an alarm, and they say it in data (`org/records.yaml`, `org/gates.yaml`, `org/lifecycle.yaml`, `org/signals.yaml`, the
schemas). Until a tool reads that data, every one of those rules is kept by hand: records are validated by a pinned
`uv run … jsonschema` command, the register and worklog are written by hand with `note: manual`, and the audits
rest on memory. This package builds the tool's core, `org/tools/records.py` with its `check` and `append`, so that
the rules are enforced by a command a PM runs before each merge and CI runs on every push to `dev`. Phase 0 cannot be
accepted without it (`gate:phase-0-accepted`, OD-24): phase 1 must never start with the register or the audit
sampling done by hand. It wraps the standard libraries (PyYAML, jsonschema) and reads the data; the only custom
code is the rules themselves.

It serves D-1 (the records tool) and D-2 (reproducible, pinned) and the goals MG9 (records and worklog, a team that
can be supervised), MG4 and MG7 (reproducible; custom code small).

## Units (indicative; the PM plans them, each at most 8 points and sized for `unit_target_hours`)

The blast zone is the exact list in the front matter, not `org/tools/**`: it excludes `org/tools/scheduled/**` (S0/WP1a) and `org/tools/records_lock.py`, `org/tools/records_sample.py` and `org/tools/tests/wp2b/**` (S0/WP2b). The command line, finding format and exit codes (R14, R17) are a deliverable of this package, not an interface contract: none has passed the contract gate.

At `gates.hours_per_point_guess` (0.5 hours per point, a guess), 3 points is about 1.5 agent hours, so no unit is
above 3 points and each fits the two-hour target. Each unit is built test first (the new test shown failing, then
passing), owns the rule files and tests of one area, and ships its own corpus fixtures, so blast zones are disjoint and
no unit edits another's file. Rules are found by discovery in `recordslib/rules/` (each rule module declares its rule
ids), so no shared registry file is contested.

| Unit | Role | Pts | Blast zone | Delivers | Depends on |
|---|---|---|---|---|---|
| U1 | build-engineer | 2 | org/tools/pyproject.toml, org/tools/uv.lock, org/tools/tests/toolchain/** | the uv project: runtime pyyaml and jsonschema, a dev group (pytest, ruff), lock, the single documented test command, the lock and dependency-set tests (R16) | S0/WP1a |
| U2 | python-developer | 3 | org/tools/records.py, org/tools/recordslib/*.py (core: cli, loader, cutoff, schemas, findings, rule discovery), org/tools/tests/core/** | `check` driver, exit codes, `-h`, the catalogue-driven loader, schema registry with `$ref`, per-record validation, the cutoff (R1, R2, R3 in part, R17); clean on the merged tree | U1, records.yaml `exempt_before` |
| U3 | python-developer | 3 | org/tools/recordslib/rules/worklog.py, org/tools/tests/worklog/** (with its corpus fixtures) | worklog replay against lifecycle.yaml, the manual tolerance, est and corrects rules (R6) | U2 |
| U4 | python-developer | 3 | org/tools/recordslib/rules/register.py, alarms.py, inbox.py, org/tools/tests/register/** | gates and self-approval, alarm closers, the inbox's completeness (R7, R8, R9) | U2, gates.yaml `decisions` |
| U5 | python-developer | 3 | org/tools/recordslib/rules/catalogue.py, xref.py, org/tools/tests/catalogue/** | union and schema-exists and enum coherence; the cross-references that can run (R4, R12) | U2 |
| U6 | python-developer | 3 | org/tools/recordslib/rules/prose.py, evalcards.py, rulechange.py, org/tools/prose-allow.yaml, org/tools/tests/documents/** | file names in prose, runs before cards, rule changes against schema and diff (R10, R11, R13); the three read documents and git history | U2 |
| U7 | python-developer | 2 | org/tools/recordslib/append.py, org/tools/tests/append/** | `append`, writer tokens resolved, refusals and exit codes (R14) | U2 |
| U8 | test-engineer | 2 | org/tools/tests/corpus/runner/**, org/tools/tests/corpus/ids/**, org/tools/tests/corpus/clean/** | the corpus manifest runner, the lettered-id cases (R5), the clean tree, the coverage test (every rule has a case; every case catches; mutation by rule), and the run command for CI (R15) | U3 to U7 |

Critical path: U1, U2, then U3 and U4 first (the worklog replay and the register, gates and alarms checks are what
phase 0's gate needs), then U5, U6 and U7 as agent slots free (`agents_per_subsystem` is 4), then U8; each unit is
reviewed by a fresh reviewer before the next that needs it starts. Four steps in series, about eight agent hours
at the guess, plus reviews. U1 and the shared-file units of factoring start at once.

## Definition of good

`uv run org/tools/records.py check` from a clean clone tells a PM, in one pass and in plain named messages, every way
the records disagree with the rules the data states; `append` makes the three logs impossible to write wrongly or by
the wrong hand; a rule changed in the data is obeyed by the tool the same day; every rule has a planted defect that
proves it can fail; and the tool is small, wraps its two libraries and is pinned. A reviewer can read any rule module
in a few minutes.

## Definition of good enough

S0/WP2a-R1 to R17 met on the repository as merged; all eight units reviewed and merged; the corpus complete (every
rule id with a case; the manifest test green and the per-rule mutation check shown by the reviewer); `check` passes
on the merged tree and from another working directory; `append` refuses a non-writer and a schema violation; the
suite runs in the one documented command, ready for S0/WP15; the two open decisions below are decided or deferred
to a named work package; tier 0 (`uv run ruff check`, `uv run ruff format --check`, `uv lock --check`, `uv run pytest`,
run with `--project org/tools`) green.

## Definition of done

Good enough is met, no open item remains, and the gate holder has accepted it by the record above.

## Agent's defaults

- **Placement.** Self-contained uv project at org/tools/ plus inline metadata in records.py (see factoring); no root file touched.
- **Where rules live.** One module per area under `org/tools/recordslib/rules/`, discovered, never registered in a shared file.
- **Findings.** `<rule-id> <path>[:<line>]: <message>`; rule ids are the names used in the requirements above, kebab-case.
- **Writer identity for `append`.** `--as <token>` (for example S3, ACE, S0-gate, S0-delivery, watchdog, or an agent name for any-agent records). It is a guard against honest mistakes by a writer, not authentication: the commit's author and the PM's hourly batch are the check of who really wrote.
- **Cutoff compared by `ts`.** Lines without seconds or a `Z` are read as UTC to the minute for the comparison only; they are never rewritten.
- **Git.** History is read with `git` only (`log`, `show`, `diff`); a missing history is `history-unavailable`, a finding under `--strict-history`; CI passes the flag with a full-depth checkout (S0/WP15 requests it).
- **R9's escalation.** A PM escalation is a channel post to the ACE on topic `blocker`; the schema has no `escalation` topic. If the ACE wants a different marker it is a schema change requested then.
- **R7's audit window.** An unaudited `by: PM` approval older than the register-audit cadence (ops/limits.yaml `cadence.register_audit`, 6 hours) is reported; younger ones are not.
- **R12's S0 blast zones.** S0's subsystem scope is its mission entry, which lists no `files`; the blast-zone rule therefore does not run for S0 packages until S0's file list exists (a request to S0's PMs, with the first S0 scope.md or an entry in mission.yaml). It runs for S1 to S10 once each scope.md exists.
- **Prose check.** Only backticked tokens that begin with `org/`, `ops/`, `docs/`, `.claude/`, `.github/`, `src/`, `tests/`, `evaluation/`, `build/` or `spikes/`; fenced code blocks, consultations (`ops/consultations/`, verbatim records) and `spikes/` documents are skipped.
- **Corpus layout.** `org/tools/tests/corpus/<area>/cases.yaml` per area (written by that area's unit), each case a small tree under it plus a manifest row; the corpus is never scanned by `check` itself (the default scan roots are the records, not org/tools/tests).
- **Dependencies.** pyyaml and jsonschema only, both named in the brief; the dev group (pytest, ruff) is not a runtime dependency. Any further package is proposed to the ACE, with its reason.

## Open decisions

1. **How is "written before the mission merge" identified?** Records before the merge are exempt (org/PROTOCOL.md §1, §10), and the tool must tell them from later ones. Options: (a) by timestamp, a UTC time in `org/records.yaml` taken from the mission-merge commit (d973863, committed 2026-12-31T01:32:03Z), compared with each line's `ts`; (b) by commit, the tool asking git which commit added each line (needs full history and a blame per line, and fails in a shallow CI clone); (c) by both, a timestamp in the data and a check against git where history exists. **Recommended: (a), with the commit's id recorded beside the time and (c)'s git cross-check reported as a warning, because a log line carries a time and not a commit, and the legacy lines (latest `2026-12-30T23:53Z`) all precede it with hours to spare.** The one-key change to org/records.yaml is in factoring.
2. **Who owns the two checks the mission's requirements name that no work package in the plan carries?** R-31 says `records.py check` tests open alarms against merges (a merge commit in the scope of an open alarm), and R-29 says the log is append-only (a committed log line never edited). Both need git history and neither is in the purpose of this package, S0/WP2b (merge-lock, sample) or the list for WP8 and WP9. **Recommended: S0/WP8 (the board's union view already shows open alarms, and its history reader serves both), added to its plan by the delivery PM; until then the manual audit stands and the gap is listed at phase 0's gate.**
