---
id: S0/WP1a
title: dev, the front doors, the subsystem folders, the scheduled tasks and the watchdog
type: T8
subsystem: S0
status: draft
approval: the ACE (S0's own work package), in the register by hand until S0/WP2a lands (org/PROTOCOL.md §1, §4)
acceptance: the ACE, in ops/records/S0/WP1a.yaml and the register (org/PROTOCOL.md §8)
goals:
  - {id: S0/WP1a-G1, text: "the schemas accept lettered work package ids (S0/WP1a, S0/WP1a-U1, S0/WP1a-G1, ops/records/S0/WP1a.yaml), so that the records of phase 0's own work packages validate"}
  - {id: S0/WP1a-G2, text: "`dev` exists as the trunk, created from `main`, with the worklog's first line written by hand"}
  - {id: S0/WP1a-G3, text: "the front doors written before the merge are reviewed and true to the organisation as merged"}
  - {id: S0/WP1a-G4, text: "every subsystem S1 to S10 has its folder in ops/work-packages/ with an empty plan and an empty board, ready for its PM"}
  - {id: S0/WP1a-G5, text: "the cadences run unattended: the model-driven ones as Claude Code scheduled tasks, the mechanical ones (the watchdog first) as host-level jobs; the register audit task dispatching register auditors and ending the delivery PM's bootstrap dispatch"}
  - {id: S0/WP1a-G6, text: "the watchdog runs with no model at its cadence, and its kill test shows that a stopped gate PM puts an entry in the chief engineer's inbox"}
non_goals:
  - "the records tool: records.py check, append and the rest are S0/WP2a and S0/WP2b; every tool step here is done by hand and logged with note manual"
  - "the probes (sessions reaching each other, token counts, extra usage): S0/WP1b"
  - "CI and the pins: S0/WP15"
  - "writing any subsystem's scope.md or plan entries: each PM does that in phase 1 (the folders here hold empty plans and boards only)"
  - "any change to the mission, the protocol or the thresholds in ops/limits.yaml and org/signals.yaml: the watchdog reads them as they stand"
  - "running Python outside uv; pushing to main (only the chief engineer merges to main); publishing anything; branch protection (a repository setting, his act)"
  - "a model in the watchdog's path: the watchdog is a mechanical check (OD-26, OD-27)"
  - "replacing the gate PM's by-hand cadences before each scheduled task is accepted: the gate PM keeps running a cadence by hand until its task is shown to run"
deliverables:
  - {id: S0/WP1a-D1, path: "org/schemas/_defs.schema.yaml, org/schemas/delivery.schema.yaml, org/schemas/register.schema.yaml (patterns only)", serves: [S0/WP1a-G1]}
  - {id: S0/WP1a-D2, path: "git ref origin/dev (not a file); ops/logs/worklog.jsonl (first line)", serves: [S0/WP1a-G2]}
  - {id: S0/WP1a-D3, path: "AGENTS.md, CLAUDE.md, org/README.md, ops/README.md (corrections found by the review, and the review's note in the delivery record)", serves: [S0/WP1a-G3]}
  - {id: S0/WP1a-D4, path: "ops/work-packages/S1/ to ops/work-packages/S10/ (each plan.yaml and board.yaml)", serves: [S0/WP1a-G4]}
  - {id: S0/WP1a-D5, path: "org/tools/scheduled/ (committed definitions: Claude Code scheduled tasks for standup, sync, reporting window, register audit, watercooler, watch and chief engineer report; host-level jobs for the mechanical ones: watchdog, clean rebuild, running skeleton)", serves: [S0/WP1a-G5]}
  - {id: S0/WP1a-D6, path: "org/tools/scheduled/watchdog.py with its tests, and ops/inbox/chief-engineer.yaml (watchdog_last_run and the kill test's entry)", serves: [S0/WP1a-G6]}
  - {id: S0/WP1a-D7, path: "ops/records/S0/WP1a.yaml (the delivery record, with the kill test's transcript)", serves: [S0/WP1a-G6]}
requirements:
  - id: S0/WP1a-R1
    text: "The patterns for unit, scope_id, the delivery record's deliverable and requirement ids, and the register's record path accept a lowercase letter after the work package number (WP[0-9]+[a-z]?), and the unlettered forms still pass"
    traces_to: [R-29, MG9]
    verified_by: >-
      with uv run --with pyyaml --with jsonschema python -I: validate S0/WP1a-U1 against _defs unit, S0/WP1a-G1 against
      scope_id, ops/records/S0/WP1a.yaml against the register's record, and S0/WP1a-D1 against the delivery record's
      id pattern: all pass; S3/WP2-U1, S3/WP2-G1 and ops/records/S3/WP2.yaml still pass; S0/WP1A-U1 and S0/WP1-U1a still fail
    validated_by: "a worklog line, a register entry and a delivery record for S0/WP1a validate against their schemas"
  - id: S0/WP1a-R2
    text: "`dev` exists on origin, created from `main`, and is never pushed to main's detriment: main is untouched by this work package"
    traces_to: [R-13, MG4]
    verified_by: >-
      at creation, git rev-parse origin/dev equals git rev-parse origin/main, the sha recorded in the first worklog line;
      afterwards git rev-list --count origin/dev..origin/main is 0 (org/PROTOCOL.md §12) and git rev-parse origin/main is
      unchanged from the mission merge
    validated_by: "a unit lands on dev by the merge procedure of org/PROTOCOL.md §12 (S0/WP1a's own units do)"
  - id: S0/WP1a-R3
    text: "The first worklog line is written by hand, valid against worklog.schema.yaml, with note manual; every other by-hand tool step in this package gets a line the same way (event done, unit empty, note beginning manual:)"
    traces_to: [R-29, MG9]
    verified_by: "uv run --with pyyaml --with jsonschema python -I validates each line of ops/logs/worklog.jsonl dated after the mission merge against org/schemas/worklog.schema.yaml; the first such line has note manual"
    validated_by: "a burnup can start from the worklog's first line"
  - id: S0/WP1a-R4
    text: "The four front doors are reviewed: every file, path, section number and id each names exists and says what the merged repository holds, they name no model vendor in product documents (README.md) and name Claude Code only in org documents, and AGENTS.md says where each role starts"
    traces_to: [R-29, MG9]
    verified_by: >-
      for each of AGENTS.md, CLAUDE.md, org/README.md, ops/README.md: every backticked or linked path resolves
      (a one-line uv run python -I script listing the unresolved ones prints none); grep -il for model vendor names over
      README.md and docs/ finds none; the review's findings and fixes are in ops/records/S0/WP1a.yaml
    validated_by: "a new agent started from AGENTS.md reaches its role file, org/PROTOCOL.md §6 and its brief without a question (one fresh session shown doing so, transcript in the delivery record)"
  - id: S0/WP1a-R5
    text: "Each of S1 to S10 has ops/work-packages/<S>/plan.yaml with no work packages and board.yaml empty"
    traces_to: [R-29, MG9]
    verified_by: >-
      ls ops/work-packages shows S0 to S10; each plan.yaml validates against org/schemas/plan.schema.yaml with
      work_packages: [] and subsystem equal to its folder name, and each board.yaml validates against board.schema.yaml as []
    validated_by: "a PM can append its first work package to its plan.yaml without creating a file"
  - id: S0/WP1a-R6
    text: "Each cadence in ops/limits.yaml (standup, sync, reporting_window, register_audit, clean_rebuild, running_skeleton, watercooler, chief_engineer_report, watch, watchdog; not debrief, which is event-driven) has a scheduled job, its definition committed under org/tools/scheduled/ and its interval read from ops/limits.yaml rather than restated. The model-driven cadences (standup, sync, reporting_window, register_audit, watercooler, watch, chief_engineer_report) are Claude Code scheduled tasks; the watchdog and the other mechanical jobs (clean_rebuild, running_skeleton) are host-level jobs that run a command with no model *(default)*"
    traces_to: [R-29, R-31, MG9]
    verified_by: >-
      the committed definitions list one job per cadence key (a uv run python -I script compares the keys of
      cadence in ops/limits.yaml, with debrief excluded by name, against the job names and prints any missing); each task's last-run stamp is later than its
      creation after one interval has passed; the register-audit task has dispatched at least one register auditor for
      an entry that exists in phase 0 (R7's), recorded in the worklog
    validated_by: "the gate PM stops running the cadences by hand, and the cadence record in the worklog continues without a gap longer than one interval"
  - id: S0/WP1a-R7
    text: "The register-audit task dispatches the register auditors for the entries the sample rule selects, including audits of S0's own approvals, and the delivery PM's bootstrap dispatch ends once it has run (the carve-out of org/PROTOCOL.md §1)"
    traces_to: [R-31, MG9]
    verified_by: >-
      after the task's first run: the register entry of the ACE's approval of S0/WP1a itself (the one S0 entry certain to exist in phase 0) is
      audited by a fresh register auditor dispatched by the delivery PM under the bootstrap carve-out, and the task's
      first run audits an entry that exists then (that audit's record names the entry and the auditor the task
      dispatched); the delivery PM's last dispatch is dated before the task's first, and ops/state.md records that
      the bootstrap dispatch has ended
    validated_by: "gate:phase-0-accepted's condition on the scheduled audit task is met (org/gates.yaml)"
  - id: S0/WP1a-R8
    text: "The watchdog runs at its cadence with no model: its task definition invokes no model, and it runs to completion with no model credentials available"
    traces_to: [R-31, MG9]
    verified_by: >-
      grep -inE "claude|model|anthropic|llm" over the watchdog's definition and script finds only comments; the script run
      with the environment cleared (env -i, with uv on the PATH) exits 0 and stamps watchdog_last_run in
      ops/inbox/chief-engineer.yaml
    validated_by: "the watchdog stamp keeps advancing every hour while no session is running (shown over two intervals)"
  - id: S0/WP1a-R9
    text: "Each check of org/signals.yaml's watchdog (inbox-stale, alarm-stale, gate-pm-silent, inbox-incomplete, audit-missed, chief-engineer-waiting) raises one open entry in ops/inbox/chief-engineer.yaml, updated in place with its age and a count, from the thresholds in ops/limits.yaml"
    traces_to: [R-31, MG9]
    verified_by: >-
      tests in org/tools/scheduled/tests/, each shown failing before the script and passing after: one fixture per check
      that fires it, one that does not (no entry: no false alarm), a second run that updates the entry in place without
      adding another, and gate-pm-silent not firing when no agent has committed or written the worklog within
      gates.moving_hours
    validated_by: "the kill test (S0/WP1a-R10) shows the same on the live records"
  - id: S0/WP1a-R10
    text: "The kill test passes: with work moving, stopping S0's gate PM leads to a gate-pm-silent entry in ops/inbox/chief-engineer.yaml, and he is notified when it is first raised"
    traces_to: [R-31, MG9]
    verified_by: >-
      procedure in the Definition of done below, run twice: once with limits shortened in a scratch copy (a rehearsal, in
      minutes) and once with ops/limits.yaml as it stands; the second run's entry appears no later than
      gates.gate_pm_silent_hours plus one watchdog interval (3 hours) after the gate PM's last record, with state open,
      source watchdog and a check id of gate-pm-silent; the control run (gate PM running) adds no such entry; the
      notification time is recorded
    validated_by: "the ACE accepts gate:phase-0-accepted's kill-test condition on the transcript (org/gates.yaml)"
  - id: S0/WP1a-R11
    text: "Public repository hygiene holds in everything written here: no secrets, no private paths, no personal names beyond published authorship, no AI attribution lines in commits or documents, product documents name no model vendor, and every Python invocation goes through uv"
    traces_to: [R-29, MG9]
    verified_by: >-
      grep over the diff of every unit (git diff dev...<unit branch>) for /Users/, home-directory paths, Co-Authored-By
      and model vendor names in README.md and docs/ finds none; grep for bare python or python3 invocations in
      org/tools/scheduled/ finds none outside uv run
    validated_by: "the reviewer's report on each unit states the grep was run and shows its output"
blast_zone:
  - "org/schemas/_defs.schema.yaml"
  - "org/schemas/delivery.schema.yaml"
  - "org/schemas/register.schema.yaml"
  - "AGENTS.md"
  - "CLAUDE.md"
  - "org/README.md"
  - "ops/README.md"
  - "ops/work-packages/S[1-9]/**"
  - "ops/work-packages/S10/**"
  - "org/tools/scheduled/**"
  - "ops/logs/worklog.jsonl"
  - "ops/inbox/chief-engineer.yaml"
  - "ops/records/S0/WP1a.yaml"
factoring:
  boundaries: []
  capabilities_touched:
    - {capability: branches-and-trunk, owner: S0}
    - {capability: scheduled-cadences-and-watchdog, owner: S0}
    - {capability: front-doors, owner: S0}
    - {capability: records-tree, owner: S0}
  contracts_consumed: []
  contracts_provided: []
  shared_file_requests:
    - "org/schemas/_defs.schema.yaml lines 11 and 14, org/schemas/delivery.schema.yaml line 25 and org/schemas/register.schema.yaml line 16: allow a lowercase letter after the work package number (S0/WP1a-U1; the ACE approves)"
    - "org/records.yaml: a line naming org/tools/scheduled/** as S0's, only if the ACE prefers the path listed in the catalogue (default: it is not a shared file, since only S0 writes it)"
    - "none to .claude/agents/**, org/*.yaml rules, lockfiles, pins or .github/: those are S0/WP15 and S0/WP3"
team:
  - {role: build-engineer, units: 4, points: 5}
  - {role: reviewer}
depends_on: ["gate:mission-merge"]
---

# S0/WP1a: dev, the front doors, the subsystem folders, the scheduled tasks and the watchdog

## Purpose

Phase 0's first work package. Before anything else is built, the repository needs its trunk (`dev`), its schemas able to
describe phase 0's own lettered work packages, true front doors, a folder per subsystem for the PMs who start in phase
1, and the standing machinery that makes the organisation observable without anyone watching: scheduled tasks for the
cadences and a model-free watchdog whose silence cannot be mistaken for health. It is on the critical path: S0/WP2a
(the records tool) waits on it (`ops/work-packages/S0/plan.yaml`, estimate 5, critical). It serves D-1 (front doors and
the records tree) and D-2 (`dev`) for MG9 and MG4, and the phase 0 gate's conditions on the scheduled tasks, the
watchdog's kill test and the register audit task (`org/gates.yaml`, `phase-0-accepted`).

Every step that no tool yet does is done by hand by the build engineer and logged (`org/PROTOCOL.md` §1): event
`done`, unit empty, note beginning `manual:`; the first line of the worklog carries `note: manual`.

## Ordered units (indicative, *(default)*)

Each unit is at most 8 points and sized for `unit_target_hours` (2). Units after U1 depend on U1.

1. **S0/WP1a-U1 (1 point): the lettered-id schema fix, and `dev`.** Create `dev` from `main` (`git push origin
   main:refs/heads/dev`, by hand, the sha recorded in the first worklog line) so the unit has a trunk to land on, then change
   the four patterns (`_defs` unit and scope_id, `delivery` id pattern, `register` record) to `WP[0-9]+[a-z]?`. Tests first:
   a scratch check run showing the lettered ids failing against the old patterns and passing against the new, and the
   unlettered forms passing before and after. WP2a's check must replay the manual worklog lines tolerantly and cover lettered ids in its
   planted-defect corpus (the WP2a writer is told separately). The worklog's first line (R3).
2. **S0/WP1a-U2 (1 point): the folders and the front doors.** `ops/work-packages/S1` to `S10` with empty `plan.yaml` and
   `board.yaml`; the review of the four front doors against R4, fixing what it finds. *Depends on U1.*
3. **S0/WP1a-U3 (2 points): the scheduled tasks.** One definition per cadence under `org/tools/scheduled/`, the
   register-audit task dispatching the register auditors, the watchdog script and its tests (R6 to R9). *Depends on U1.*
4. **S0/WP1a-U4 (1 point): the kill test and the delivery record.** The rehearsal, the control run, the real run, the
   transcript, `ops/records/S0/WP1a.yaml`, the end of the bootstrap dispatch of audits in `ops/state.md` (the ACE's
   file; the build engineer reports it, the ACE writes it). *Depends on U2 and U3.*

Units merge into `dev` as `org/PROTOCOL.md` §12 says, each reviewed.

## The kill test (procedure)

Thresholds come from `ops/limits.yaml`: `gates.gate_pm_silent_hours` (2), `gates.moving_hours` (2),
`gates.watchdog_notify_hours` ([0, 4, 24]) and `cadence.watchdog` (hourly).

1. **Precondition.** The watchdog task is running and has stamped `watchdog_last_run`; there is no open
   `gate-pm-silent` entry in `ops/inbox/chief-engineer.yaml`.
2. **Keep work moving.** Some agent other than the gate PM (the delivery PM) commits or writes the worklog at least once
   every `moving_hours`, so that the check's condition "work is moving" holds independently of the gate PM.
3. **Stop the gate PM.** The ACE ends S0's gate PM session (the control run keeps it running). Its last record
   (its latest commit touching ops/inbox/ACE.yaml, which only the gate PM writes) is the clock's start, T0, noted by hand.
4. **Expected.** No later than T0 plus 2 hours (`gate_pm_silent_hours`) plus one watchdog interval (1 hour), so within 3
   hours, `ops/inbox/chief-engineer.yaml` holds one item with source `watchdog`, kind `escalation`, text naming
   `gate-pm-silent`, state `open`, and `watchdog_last_run` newer than T0 plus 2 hours. The ACE is told too. The
   notification to him through the app is sent at once (step 0 of `watchdog_notify_hours`) and not again before age 4
   hours.
5. **Observe.** From a second session: `uv run --with pyyaml python -I -c` reading the inbox and printing the item, its
   timestamp and `watchdog_last_run`; the notification's time is noted by hand.
6. **Control and cleanup.** With the gate PM running, the same hours produce no `gate-pm-silent` item. After the test,
   the gate PM is restarted and the ACE closes the entry (`state: done` with `closed_at` and `outcome` naming the test).
7. **Rehearsal.** Steps 2 to 5 first with a scratch copy of the limits (silent 5 minutes, moving 10 minutes, cadence run
   by hand once a minute), the watchdog taking the limits file's path as an argument, to prove the script before the
   three-hour run.

## Definition of good

The schemas, the folders, the doors and the tasks are such that phase 0's later work packages start from them without a
workaround; each cadence's interval is read from `ops/limits.yaml` so a retune needs no edit here; the watchdog has no
dependency beyond uv, the standard library and a YAML reader, and a test per check; the kill test is repeatable by anyone
from the procedure above; the front doors send each reader to the right file in one step.

## Definition of good enough

R1 to R11 met; each unit reviewed; `git rev-list --count origin/dev..origin/main` is 0; `uv run` validation of every
record written here passes; the kill test's real run passed and is recorded; the delivery PM's bootstrap dispatch of
audits ended after the audit task's first dispatch.

## Definition of done

Good enough is met, no open item remains, and the ACE has accepted it by the record above.

## Agent's defaults

- *(default)* Committed task definitions live in `org/tools/scheduled/` (one file per task, plus `watchdog.py` and its
  `tests/`); a task's definition holds its name, its interval key in `ops/limits.yaml`, the prompt or command, the
  brief it runs. It is under `org/`, as a tool, and so changes only by the ACE's logged call; it is not on
  the shared-files list because only S0 writes it.
- *(default)* The watchdog is a standalone script run as `uv run --with pyyaml python -I org/tools/scheduled/watchdog.py`,
  so that it does not wait for S0/WP2a; once `records.py` lands, S0/WP2a's `check` validates its entries and the
  script may be re-pointed at the tool's shared reader in a later unit.
- *(default)* The watchdog takes its limits file and its records root as arguments, defaulting to the repository's, so that the
  rehearsal and the tests run against fixtures.
- *(default)* `dev` is created by pushing `main`'s tip to `refs/heads/dev` as the first act of U1, since every unit
  lands there; the equality check applies at creation and the §12 count afterwards. A non-file deliverable: a git ref.
- *(default)* An empty plan is `subsystem: <S>`, `name: <the subsystem's name from mission.yaml>`, `work_packages: []`.
- *(default)* A manual cadence or tool step is a worklog line with event `done`, unit empty, package `S0/WP1a`, type
  `T8`, actor `S0`, note `manual: <what>` (worklog.schema.yaml has no event for it).
- *(default)* The kill test's real run is on the real gate PM at a time the ACE agrees, because the gate condition
  names it; a stand-in is not enough.

## Open decisions

1. **How a job with no model is realised, given Claude Code scheduled tasks.** *Could not be determined from the repository.*
   Claude Code scheduled tasks start an agent session from a prompt; `org/signals.yaml` and OD-26 require a task that
   uses no model. *Recommended default:* the watchdog's task is a host-level scheduled job (the repository's one
   command, `uv run ... watchdog.py`, run by the machine's own scheduler at the watchdog cadence, definition
   committed in `org/tools/scheduled/`), registered alongside the Claude Code tasks; the model-driven cadences
   (stand-up, sync, audit dispatch and the rest) are Claude Code scheduled tasks. If Claude Code can run a
   command-only task with no model call, use it instead. The ACE decides, since the choice is hard to undo (a T2
   if it is contested).
2. **How the kill test is observed, and the notification "through the app".** The check reads the files; the
   notification to him needs a channel. *Recommended default:* the watchdog sends a desktop notification
   with the host's own notifier and the build engineer records its time by hand; if no channel exists on the host,
   the inbox entry and the watchdog stamp are the evidence and the notification is recorded as not live in
   `ops/state.md`, as DIR-35 does for spend.
3. **What counts as the gate PM's last record.** The watchdog needs a signal that the gate PM wrote something. 
   *Recommended default:* the latest commit touching `ops/inbox/ACE.yaml`, the one file only the gate PM writes (the
   worklog's actor S0 is written by both PMs, and `S0-gate` is not a register value, so neither tells them apart);
   S0/WP2a may refine the detect rule as `org/signals.yaml` allows. A gate PM that is alive but has had nothing to
   triage writes nothing there, so the gate PM's by-hand cadence includes an inbox stamp commit at least once per
   `gate_pm_silent_hours`; the ACE confirms this default.
4. **Whether stopping the real gate PM for three hours is acceptable now.** *Recommended default:* yes, once, at a
   time the ACE picks, with the delivery PM covering the ACE's inbox by hand meanwhile; the rehearsal runs first.
