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
  - "CI, the pins beyond the workspace stub (the Python version pin, the Lean and image pins) and the link check (S0/WP15); this package makes `check` runnable in CI and fixes the two commands WP15 cites, it does not write the workflow"
  - "moving the command list into the tool's own help, and generating ops/README.md (S0/WP17)"
  - "the check that a merge commit does not land in the scope of an open alarm (R-31), and the check that a committed log line is never edited (R-29): both go to S0/WP8 by the ACE's call, which adds them to its plan"
  - "cross-references that need files that do not exist yet: contract resolution (`contract:<id>@<v>`), and the baseline (S0/WP4a, WP4b, a later WP); the rules for them are built here and run when the files appear"
  - "any change to a schema or a data file under org/ (shared files, kept by S0 and requested below); any change to the product"
  - "a second YAML reader, a second JSON Schema engine, a git wrapper beyond reading history and diffs, or any model call"
deliverables:
  - {id: S0/WP2a-D1, path: org/tools/records.py, serves: [S0/WP2a-G1, S0/WP2a-G2]}
  - {id: S0/WP2a-D2, path: org/tools/recordslib/, serves: [S0/WP2a-G1, S0/WP2a-G2, S0/WP2a-G3]}
  - {id: S0/WP2a-D3, path: org/tools/pyproject.toml, serves: [S0/WP2a-G4]}   # the workspace member glassbox-records: the tool's runtime dependencies
  - {id: S0/WP2a-D4, path: uv.lock, serves: [S0/WP2a-G4]}   # the root lock, rewritten by uv for the member's dependencies
  - {id: S0/WP2a-D8, path: pyproject.toml, serves: [S0/WP2a-G4]}   # the root workspace stub only: the member, pytest and ruff; no pins
  - {id: S0/WP2a-D5, path: "org/tools/tests/{core,toolchain,worklog,register,catalogue,documents,history,append,corpus}/", serves: [S0/WP2a-G1, S0/WP2a-G2, S0/WP2a-G3]}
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
      `uv run org/tools/records.py check` from the repository root, and `uv run --project <clone> <clone>/org/tools/records.py check` from
      another directory, in a clean clone, exit 0 on the merged tree (R16); each schema-violation case in the corpus exits 1 with message `schema` naming file, line and path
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
      `ts`; events not in lifecycle.yaml are refused. Lines whose `note` starts `manual:` that are cadence steps (the bootstrap's hand-run
      steps, logged as event `done`, `unit` "", a package such as S0/WP1a) are tolerated: they are schema-checked after
      the cutoff but left out of the replay; the other package-level lifecycle events are replayed as R19 says. Lines before the cutoff are left out too
    traces_to: [R-29, MG9]
    verified_by: >-
      planted cases: skipped state, a move out of a terminal state, a unit started unplanned, delivered with an open
      unit, `approved` without est, `planned` with est 4, a `corrects` with no target, each refused with its named
      message; and a test that a manual-noted `done` line with an empty unit (a cadence step) passes the replay while the same line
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
      evaluation/triggers.yaml. Where git history is not present (a shallow clone) the rule reports `history-unavailable` (a warning;
      a finding under `--strict-history`, which CI passes; see R18)
    traces_to: [R-30, MG8]
    verified_by: "corpus repository built with git in a temporary directory: a run committed before its card is refused with `run-before-card`; a card with no triggers row with `card-no-trigger`; card first, run second passes"
    validated_by: "a test card is pre-registered before its data is gathered (R-30), by the commit that proves it, not by a date someone typed"
  - id: S0/WP2a-R18
    text: >-
      A shallow clone is detected, not guessed: in a clone made with `--depth 1`, the rules that need history (R10 runs
      before cards, R11 rule changes since the cutoff) report `history-unavailable` instead of passing or crashing,
      exiting 0 with the message printed as a warning, and exiting 1 under `--strict-history`; in a full clone the same
      rules run and the warning is absent
    traces_to: [R-29, R-30, MG8, MG9]
    verified_by: "a test that builds a corpus repository with git, clones it with `git clone --depth 1 file://…`, and runs `check`: exit 0 with `history-unavailable` for each history rule; with `--strict-history` exit 1; the same repository cloned in full runs the rules with no such message"
    validated_by: "CI's default checkout is shallow, so a history rule that silently passed there would hide a card committed after its run; S0/WP15 must request full depth and `--strict-history`, and this test keeps it honest"
  - id: S0/WP2a-R19
    text: >-
      During the bootstrap window (from the cutoff until S0/WP2a's own `accepted` worklog line), the replay takes each
      package's lifecycle events (`unit` empty: proposed, scoped, approved, staffed and the rest), whether or not noted
      `manual:`, and accepts them out of file and `ts` order, matching the package's moves in the lifecycle's state
      order (the order `next` in org/lifecycle.yaml gives); a move that is illegal in that order (accepted with no
      approved, for example) is refused. Hand-entered lines written before the `manual:` prefix was used are covered,
      because union-merge order makes file order unreliable. Manual cadence steps (event `done`, empty unit) are
      skipped, and only those. Events of units, and all other events, are replayed in file order as R6 says. After the
      window ends, every line, `manual:` or not, is replayed in file order like any other
    traces_to: [R-29, MG9]
    verified_by: >-
      a corpus case built from the real lines of ops/logs/worklog.jsonl as they stand when U3 starts (copied: the
      `approved` lines for S0/WP1b, S0/WP2b, S0/WP1a and S0/WP15 dated 2026-12-31T01:52Z onwards, with and without the
      `manual:` prefix, and the later-timestamped `proposed` and `scoped` lines for the same packages), which passes
      inside the window; a package's `accepted` with no `approved` in the window, which is refused with
      `worklog-illegal-move`; the same out-of-order lines placed after S0/WP2a's `accepted` line, which are
      refused; an out-of-order unit event inside the window, which is refused; a manual `done` with an empty unit among
      them, which is skipped
    validated_by: "the bootstrap's hand-logged moves, written late, out of order and sometimes without the prefix because the tool did not exist, no longer fail the check, while a real illegal move in them still does, and the window closes when the tool is accepted"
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
      `uv run pytest org/tools/tests/corpus` is green; with any one rule disabled the corpus test
      for it fails (a mutation check run once per rule by the reviewer, output pasted)
    validated_by: "a checker no planted defect has tried is not trusted; the corpus is the evidence that each rule can fail"
  - id: S0/WP2a-R16
    text: >-
      The tool and its tests run through uv only, from a clean clone, on linux/arm64 and linux/amd64, with two
      invocations from the root uv workspace, run from the repository root: `uv run org/tools/records.py check` and
      `uv run pytest org/tools/tests` (from any other directory, the same with `--project <repository root>` and the
      path made absolute). The tool is the workspace member `glassbox-records` at org/tools, its runtime dependencies
      are in the member's pyproject.toml (none in the script), the root project depends on the member and holds the
      dev group (pytest, ruff), and the one lock is the root uv.lock. S0/WP15 cites these two strings word for word.
      The runtime depends on pyyaml and jsonschema (with their own dependencies) and on no other package, both wrapped
      and neither reimplemented
    traces_to: [R-13, R-14, R-21, MG4, MG7]
    verified_by: >-
      in a clean clone (`git clone` to a temporary directory, nothing installed): `uv run org/tools/records.py check`
      and `uv run pytest org/tools/tests` exit 0 from the root, and the `--project` forms exit 0 from another directory;
      `uv lock --check` at the root passes; a toolchain test that the locked runtime set of the member equals
      {pyyaml, jsonschema and their dependencies} and that every locked distribution has wheels for both linux/arm64 and
      linux/amd64 (or is pure Python); `uv run ruff check` green; the run on the other architecture is deferred to
      S0/WP15's CI, which runs the same two commands unchanged (`org/tools/tests` also holds S0/WP2b's suite, which runs with them)
    validated_by: "the tool that guards the records builds and rebuilds the same way anywhere the project does (R-13, R-14), one pair of commands serves a PM and CI alike, and the custom code is the least that does the job"
  - id: S0/WP2a-R17
    text: >-
      Every finding has the form `<rule-id> <path>[:<line>]: <message>` on standard output, in the order of the files;
      `check` exits 0 (clean), 1 (findings), 2 (the tool could not run: unreadable data, bad arguments); `append` as
      R14; `-h` lists the commands this package implements and `check`'s options (`--root`, `--now`, `--base`,
      `--strict-history`, `-v`); a command not yet built (query, board and the rest) exits 2 naming the work package that builds it
    traces_to: [R-29, MG9]
    verified_by: "tests of each exit code on a clean tree, a defective tree and an unreadable one; a test that every rule id in the corpus appears in a finding's text exactly as in the manifest"
    validated_by: "a PM or CI reading a failure knows the file, the rule and the fix without opening the tool's source"
blast_zone:   # exactly the paths the units name. Excluded: org/tools/scheduled/** (S0/WP1a) and S0/WP2b's records_lock.py, records_sample.py and tests/wp2b/**. org/tools/records.py is shared with S0/WP2b, whose U5 edits only its subcommand registration lines and starts only after this package is accepted
  - "org/tools/records.py"
  - "org/tools/recordslib/**"
  - "org/tools/pyproject.toml"
  - "org/records.yaml"            # U2: the `exempt_before` key only; the approved shared-file change, part of U2's review
  - "org/schemas/records.schema.yaml"   # U2: the same key
  - "org/gates.yaml"              # U4: the `decisions` lists only; the approved shared-file change, part of U4's review
  - "org/schemas/gates.schema.yaml"     # U4: the same lists
  - "pyproject.toml"      # the root workspace stub only (U1); a shared file, requested below
  - "uv.lock"             # the root lock, rewritten by uv for the member's dependencies only (U1); a shared file, requested below
  - "org/tools/prose-allow.yaml"
  - "org/tools/tests/core/**"
  - "org/tools/tests/toolchain/**"
  - "org/tools/tests/worklog/**"
  - "org/tools/tests/register/**"
  - "org/tools/tests/catalogue/**"
  - "org/tools/tests/documents/**"
  - "org/tools/tests/history/**"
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
      The root uv workspace (the ACE's WP15 decision): the repository root's pyproject.toml and uv.lock are S0-kept
      shared files that S0/WP15 also touches. Default: this package's U1 creates the root stub (a pyproject.toml with
      `[tool.uv.workspace] members = ["org/tools"]`, a project `glassbox` that depends on the member `glassbox-records`
      through `[tool.uv.sources]`, a dev group of pytest and ruff, and no pins) and the first root uv.lock, and adds
      the member org/tools/pyproject.toml (dependencies pyyaml and jsonschema); the lock's rewrite is the tool's own
      (shared_files mechanical exception). S0/WP15 adds the pins (the Python version, the rest) afterwards.
      Sequencing: S0/WP15 depends on S0/WP2a and so is not in flight while U1 runs; were WP15 started first, the two
      would share a file and this package would yield it. The ACE approves U1 as an edit of shared files, and U2's
      edit of org/tools/records.py (a shared file) likewise
    - >-
      org/records.yaml and org/schemas/records.schema.yaml: one key, `exempt_before` (a UTC time to the second, with
      the mission-merge commit's id beside it), so the cutoff the ACE confirmed is data the tool reads. Made by U2,
      in its blast zone, as the approved shared-file change and part of U2's review
    - >-
      org/gates.yaml and org/schemas/gates.schema.yaml: on each gate that records in the register, a `decisions` list
      naming the register decisions it covers (work-package-approval: approved; work-package-acceptance: accepted,
      returned; contract: contract-decided; team-addition; subsystem-scope-revision: scope-revised; rules-and-library:
      call), so R7 reads the mapping from data. Made by U4, in its blast zone, as the approved
      shared-file change and part of U4's review
    - >-
      .gitattributes is read, not changed; docs/design/capability-map.yaml and each subsystem scope.md are read when they
      exist (S0/WP4a and phase 1); no change to them is requested
team:
  - {role: build-engineer, units: 1, points: 2}
  - {role: python-developer, units: 7, points: 17}
  - {role: test-engineer, units: 1, points: 2}
  - {role: reviewer}
depends_on:
  - S0/WP1a
  - "the shared-file changes of factoring, each made by the unit that needs it (the root workspace stub in U1; `exempt_before` in U2; `decisions` in U4) and approved by the ACE"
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

The blast zone is the exact list in the front matter, not `org/tools/**`: it excludes `org/tools/scheduled/**` (S0/WP1a) and `org/tools/records_lock.py`, `org/tools/records_sample.py` and `org/tools/tests/wp2b/**` (S0/WP2b). `org/tools/records.py` is shared with S0/WP2b, whose U5 edits only its subcommand registration lines and starts only after this package is accepted. The command line, finding format and exit codes (R14, R17) are a deliverable of this package, not an interface contract: none has passed the contract gate.

At `gates.hours_per_point_guess` (0.5 hours per point, a guess), 3 points is about 1.5 agent hours, so no unit is
above 3 points and each fits the two-hour target. Each unit is built test first (the new test shown failing, then
passing), owns the rule files and tests of one area, and ships its own corpus fixtures, so blast zones are disjoint and
no unit edits another's file: records.py is U2's alone in this package, because rule and command modules are discovered, not registered there. Rules are found by discovery in
`recordslib/rules/` (each rule module declares its rule ids), so no shared registry file is contested. The prose and
history rules, one unit of 3 points in the first draft, are now two (U6 and U7), so each fits the target and the total stays 21.

| Unit | Role | Pts | Blast zone | Delivers | Depends on |
|---|---|---|---|---|---|
| U1 | build-engineer | 2 | pyproject.toml (the workspace stub), uv.lock, org/tools/pyproject.toml, org/tools/tests/toolchain/** | the root uv workspace with member `glassbox-records`, the first lock, the two documented commands of R16, the clean-clone, lock and dependency-set tests | S0/WP1a |
| U2 | python-developer | 3 | org/records.yaml and org/schemas/records.schema.yaml (`exempt_before` only), org/tools/records.py, org/tools/recordslib/*.py (core: cli, loader, cutoff, schemas, findings, rule discovery), org/tools/tests/core/** | `check` driver, exit codes, `-h`, the catalogue-driven loader, schema registry with `$ref`, per-record validation, the cutoff (R1, R2, R3 in part, R17); clean on the merged tree | U1 |
| U3 | python-developer | 2 | org/tools/recordslib/rules/worklog.py, org/tools/tests/worklog/** (with its corpus fixtures) | worklog replay against lifecycle.yaml, the cadence-step skip, the bootstrap-window rule (package events in state order until WP2a's `accepted` line), est and corrects rules (R6, R19) | U2 |
| U4 | python-developer | 3 | org/gates.yaml and org/schemas/gates.schema.yaml (`decisions` lists only), org/tools/recordslib/rules/register.py, alarms.py, inbox.py, org/tools/tests/register/** | gates and self-approval, alarm closers, the inbox's completeness (R7, R8, R9) | U2 |
| U5 | python-developer | 2 | org/tools/recordslib/rules/catalogue.py, xref.py, org/tools/tests/catalogue/** | union and schema-exists and enum coherence; the cross-references that can run (R4, R12) | U2 |
| U6 | python-developer | 2 | org/tools/recordslib/rules/prose.py, org/tools/prose-allow.yaml, org/tools/tests/documents/** | file names in the prose documents, with the allow-list (R13) | U2 |
| U7 | python-developer | 3 | org/tools/recordslib/rules/evalcards.py, rulechange.py, history.py, org/tools/tests/history/** | runs before cards, rule changes against schema and diff, shallow-clone detection (R10, R11, R18); builds git repositories in temporary directories | U2 |
| U8 | python-developer | 2 | org/tools/recordslib/append.py, org/tools/tests/append/** | `append`, writer tokens resolved, refusals and exit codes (R14) | U2 |
| U9 | test-engineer | 2 | org/tools/tests/corpus/** (the runner, the lettered-id cases, the clean tree) | the corpus manifest runner, the lettered-id cases (R5), the clean tree, the coverage test (every rule has a case; every case catches; mutation by rule), and the run command for CI (R15) | U3 to U8 |
| U10 | python-developer | 1 | org/tools/recordslib/validate.py (the supersede rules only), org/tools/tests/core/** (the new planted-defect tests) | closes the three integrity gaps the U2 reviews found, each with its own planted-defect test: (c) a correction dated before `exempt_before` must not supersede a line at or after it, (a) a `corrects` that matches no earlier line is a finding, (b) a correction's ts is not earlier than its target's; (a) and (b) only if U3's rules do not already cover them, which U10 checks first. The core's builder owns it. **A condition of WP2a's acceptance, which the gate PM checks then (ACE, 2026-12-31).** | U2, U3 |

Points: 2 + 3 + 2 + 3 + 2 + 2 + 3 + 2 + 2 = 21, plus U10 (1, added at the ACE's direction after U2's review, 2026-12-31) = 22. The plan's estimate stays 21, the top of the scale; the extra point is a logged variance. U3 (it now also carries R19) and U5 are tight at 2; a PM that
finds either above 2 at planning raises it, the total is then over the cap and the package is split along U6 and U7,
which nothing depends on but U9.

Critical path: U1 (about 1 agent hour), U2 (1.5), then the six units that follow U2, four at a time
(`agents_per_subsystem` is 4): U4 and U7 first (1.5 hours each; the register, gates and alarms checks and the history
rules are what phase 0's gate and R-31 need), then U3 and U5 (1 hour each), with U6 and U8 (1 hour each) taking the
slots the first of those frees, so the wave ends about 2 hours after it starts; then U9 (1). That is about 5.5 agent
hours of build in four steps in series; a fresh reviewer for each unit before the next that needs it adds a hand-off at the gate target (1 hour) per
step, so about 9 to 10 hours end to end. U1 and the shared-file units of factoring start at once.

## Team (T8 template, with additions)

- **build-engineer** (the template's role), 1 unit, 2 points (U1): the root workspace stub, the member's pins and the lock tests.
- **python-developer**, 7 units, 17 points (U2 to U8). *Addition, with its reason:* the T8 template has no Python author; the checker is Python code on a stated dependency set (pyyaml, jsonschema), 17 of the 21 points, and the role file says Python only through uv with tier 0 as in org/PROTOCOL.md §7. The library holds the role.
- **test-engineer**, 1 unit, 2 points (U9). *Addition, with its reason:* the planted-defect corpus runner and its coverage test are test work, and the authors of the checks should not write the only proof that each check can fail. The library holds the role.
- **reviewer**, every unit; specialist: code-reviewer (T8). No trust-reviewer: no boundary B1 to B13 is touched.

## Definition of good

`uv run org/tools/records.py check` from a clean clone tells a PM, in one pass and in plain named messages, every way
the records disagree with the rules the data states; `append` makes the three logs impossible to write wrongly or by
the wrong hand; a rule changed in the data is obeyed by the tool the same day; every rule has a planted defect that
proves it can fail; and the tool is small, wraps its two libraries and is pinned. A reviewer can read any rule module
in a few minutes.

## Definition of good enough

S0/WP2a-R1 to R19 met on the repository as merged; all nine units reviewed and merged; the corpus complete (every
rule id with a case; the manifest test green and the per-rule mutation check shown by the reviewer); `check` passes
on the merged tree and from another working directory; `append` refuses a non-writer and a schema violation; the
two commands of R16 run from a clean clone and are the ones S0/WP15 cites; tier 0 (`uv run ruff check`,
`uv run ruff format --check`, `uv lock --check`, `uv run pytest org/tools/tests`) green in a clean clone.

## Definition of done

Good enough is met, no open item remains, and the gate holder has accepted it by the record above.

## Agent's defaults

- **Placement.** The tool is the member `glassbox-records` of the root uv workspace; its dependencies are in the member's pyproject.toml, there is no inline script metadata, the one lock is the root uv.lock. Exact commands, run from the repository root: `uv run org/tools/records.py check` and `uv run pytest org/tools/tests`. U1 creates the workspace stub, WP15 adds the pins (see factoring).
- **Cutoff (confirmed by the ACE).** The timestamp of commit d973863, 2026-12-31T01:32:03Z, stored in org/records.yaml as `exempt_before` with the commit's id beside it; compared with each line's `ts`.
- **Bootstrap window (R19).** Ends at S0/WP2a's `accepted` worklog line (the ACE's call). Inside it, package-level lifecycle events are replayed per package in state order, with or without the `manual:` prefix (the gate PM prefixes it from now on); unit events are not. After it, everything replays in file order.
- **Where rules live.** One module per area under `org/tools/recordslib/rules/`, discovered, never registered in a shared file.
- **Findings.** `<rule-id> <path>[:<line>]: <message>`; rule ids are the names used in the requirements above, kebab-case.
- **Writer identity for `append`.** `--as <token>` (for example S3, ACE, S0-gate, S0-delivery, watchdog, or an agent name for any-agent records). It is a guard against honest mistakes by a writer, not authentication: the commit's author and the PM's hourly batch are the check of who really wrote.
- **Cutoff compared by `ts`.** Lines without seconds or a `Z` are read as UTC to the minute for the comparison only; they are never rewritten.
- **Git.** History is read with `git` only (`log`, `show`, `diff`); a missing history (a shallow clone) is `history-unavailable`, a warning, and a finding under `--strict-history`; CI passes the flag with a full-depth checkout (S0/WP15 requests it; R18 tests it).
- **R9's escalation.** A PM escalation is a channel post to the ACE on topic `blocker`; the schema has no `escalation` topic. If the ACE wants a different marker it is a schema change requested then.
- **R7's audit window.** An unaudited `by: PM` approval older than the register-audit cadence (ops/limits.yaml `cadence.register_audit`, 6 hours) is reported; younger ones are not.
- **R12's S0 blast zones.** S0's subsystem scope is its mission entry, which lists no `files`; the blast-zone rule therefore does not run for S0 packages until S0's file list exists (a request to S0's PMs, with the first S0 scope.md or an entry in mission.yaml). It runs for S1 to S10 once each scope.md exists.
- **Prose check.** Only backticked tokens that begin with `org/`, `ops/`, `docs/`, `.claude/`, `.github/`, `src/`, `tests/`, `evaluation/`, `build/` or `spikes/`; fenced code blocks, consultations (`ops/consultations/`, verbatim records) and `spikes/` documents are skipped.
- **Corpus layout.** `org/tools/tests/corpus/<area>/cases.yaml` per area (written by that area's unit), each case a small tree under it plus a manifest row; the corpus is never scanned by `check` itself (the default scan roots are the records, not org/tools/tests).
- **Dependencies.** pyyaml and jsonschema only, both named in the brief; the dev group (pytest, ruff) is not a runtime dependency. Any further package is proposed to the ACE, with its reason.

## Open decisions

None. The ACE has decided both items the first draft raised: the cutoff is the timestamp of commit d973863 (Agent's
defaults), and the checks of open alarms against merges and of a log line never being edited go to S0/WP8
(non-goals).
