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
  - {id: S0/WP1a-G6, text: "the watchdog runs unattended as a launchd user agent with no model, in a stated environment, and its kill test (accepted on a fixture, then once live) shows that a stopped gate PM puts an entry in the chief engineer's inbox"}
non_goals:
  - "the records tool: records.py check, append and the rest are S0/WP2a and S0/WP2b; every tool step here is done by hand and logged with note manual"
  - "the probes (sessions reaching each other, token counts, extra usage): S0/WP1b"
  - "CI and the pins: S0/WP15"
  - "writing any subsystem's scope.md or plan entries: each PM does that in phase 1 (the folders here hold empty plans and boards only)"
  - "any change to the mission, the protocol, the thresholds in ops/limits.yaml or the checks and thresholds in org/signals.yaml: the watchdog reads them as they stand; the only rule changes here are the heartbeat's and the gate PM stamp's wording and field, approved by the ACE (IN-ACE-9: phase-0 rule changes may land mid-phase inside an approved S0 scope, pass schema and diff checks, and are listed in the chief engineer's next report)"
  - "running Python outside uv; pushing to main (only the chief engineer merges to main); publishing anything; branch protection (a repository setting, his act)"
  - "a model in the watchdog's path: the watchdog is a mechanical check (OD-26, OD-27)"
  - "replacing the gate PM's by-hand cadences before each scheduled task is accepted: the gate PM keeps running a cadence by hand until its task is shown to run"
deliverables:
  - {id: S0/WP1a-D1, path: "org/schemas/_defs.schema.yaml, org/schemas/delivery.schema.yaml, org/schemas/register.schema.yaml (patterns only)", serves: [S0/WP1a-G1]}
  - {id: S0/WP1a-D2, path: "git ref origin/dev (not a file); ops/logs/worklog.jsonl (first line)", serves: [S0/WP1a-G2]}
  - {id: S0/WP1a-D3, path: "AGENTS.md, CLAUDE.md, org/README.md, ops/README.md (corrections found by the review, and the review's note in the delivery record)", serves: [S0/WP1a-G3]}
  - {id: S0/WP1a-D4, path: "ops/work-packages/S1/ to ops/work-packages/S10/ (each plan.yaml and board.yaml)", serves: [S0/WP1a-G4]}
  - {id: S0/WP1a-D5, path: "org/tools/scheduled/ (committed definitions: Claude Code scheduled tasks for standup, sync, reporting window, register audit, watercooler, watch and chief engineer report; host-level jobs for the mechanical ones: watchdog, clean rebuild, running skeleton)", serves: [S0/WP1a-G5]}
  - {id: S0/WP1a-D6, path: "org/tools/scheduled/watchdog.py (a PEP 723 script) with its lock file (uv lock --script), the launchd user agent definition (org/tools/scheduled/launchd/), its tests (org/tools/scheduled/tests/) and ops/inbox/chief-engineer.yaml (the kill test's entry); the heartbeat is an untracked state file outside the repository", serves: [S0/WP1a-G6]}
  - {id: S0/WP1a-D7, path: "ops/records/S0/WP1a.yaml (the delivery record, with the fixture kill test's transcript and the wall-clock time the live run takes)", serves: [S0/WP1a-G6]}
  - {id: S0/WP1a-D9, path: "org/schemas/register.schema.yaml (an optional gate field, and the record requirement narrowed)", serves: [S0/WP1a-G1]}
  - {id: S0/WP1a-D8, path: "org/schemas/inbox.schema.yaml (watchdog_last_run removed from the inbox; an optional gate_pm_stamp field on the ACE's inbox) and org/signals.yaml (the watchdog's heartbeat wording)", serves: [S0/WP1a-G6]}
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
    text: >-
      The watchdog runs with no model, as a launchd user agent at the watchdog cadence, in a stated environment: HOME
      set and PATH holding only the directory of uv. It is a PEP 723 script with a locked dependency set
      (uv lock --script), so it runs offline
    traces_to: [R-31, MG9]
    verified_by: >-
      grep -inE "claude|model|anthropic|llm" over the script and the agent's definition finds only comments; the agent's
      EnvironmentVariables hold exactly HOME and a PATH of uv's directory; the script run as
      env -i HOME="$HOME" PATH="<uv's directory>" uv run --script --locked --offline org/tools/scheduled/watchdog.py
      against a fixture exits 0 and updates the heartbeat; uv lock --check --script reports the lock current
    validated_by: "launchd runs the agent every hour with no session open, shown over two intervals by the heartbeat advancing"
  - id: S0/WP1a-R9
    text: >-
      Each check of org/signals.yaml's watchdog (inbox-stale, alarm-stale, gate-pm-silent, inbox-incomplete,
      audit-missed, chief-engineer-waiting) raises one open entry in ops/inbox/chief-engineer.yaml, updated in place with
      its age and a count, from the thresholds in ops/limits.yaml. The gate PM's activity is the latest commit touching
      ops/inbox/ACE.yaml, which only the gate PM writes
    traces_to: [R-31, MG9]
    verified_by: >-
      tests in org/tools/scheduled/tests/, each shown failing before the script and passing after: one fixture per check
      that fires it, one that does not (no false alarm), a second run that updates the entry in place without adding
      another, gate-pm-silent not firing when no agent has committed or written the worklog within gates.moving_hours,
      and the three stamp cases of the kill test (below): the stamp alone keeps the gate PM alive (no entry); stamps stop
      while work moves (entry raised); a stamp committed by anyone but the gate PM's session is the known limitation,
      shown plainly, not detected
    validated_by: "the fixture kill test (S0/WP1a-R10) shows the same on a copy of the records"
  - id: S0/WP1a-R10
    text: >-
      The kill test passes on a fixture copy with lowered thresholds: with work moving, stopping the gate PM (its
      stamps and inbox writes end) leads to a gate-pm-silent entry in ops/inbox/chief-engineer.yaml and a desktop
      notification. One live run at the real thresholds follows in the first quiet window before gate:phase-0-accepted
      and its wall-clock time is recorded (revised 2026-12-31 at the ACE's direction: the live run is a condition of
      gate:phase-0-accepted, in org/gates.yaml, and not of this package's acceptance, which rests on the fixture and the
      other items)
    traces_to: [R-31, MG9]
    verified_by: >-
      the procedure below on the fixture: the entry appears no later than the fixture's gate_pm_silent threshold plus one
      watchdog interval after the gate PM's last commit touching ops/inbox/ACE.yaml, with state open, source watchdog, check
      gate-pm-silent; the control run (gate PM stamping) adds no such entry; the notification time is recorded; U4 records
      the wall-clock time the whole procedure takes, fixture and the live run's expected 3 hours (gate_pm_silent_hours 2 plus
      the hourly interval)
    validated_by: "the ACE accepts this package on the fixture transcript, and gate:phase-0-accepted's kill-test condition on the live run's"
  - id: S0/WP1a-R12
    text: >-
      A failed watchdog run alarms and never reads as health: the heartbeat is updated only by a run that completed every
      check; a run that fails (an unreadable record, an unparsable limits file, a lock mismatch) sends a desktop
      notification, writes a watchdog-failed entry to ops/inbox/chief-engineer.yaml where it can, and leaves the heartbeat
      stale, which the weekly report shows with the missed runs
    traces_to: [R-31, MG9]
    verified_by: "tests with a corrupt limits file and a missing records root: exit non-zero, heartbeat unchanged, notification attempted, entry written (or the failure logged where the inbox is unreadable)"
    validated_by: "the planted failure in the fixture kill test is seen by the ACE as an alarm"
  - id: S0/WP1a-R13
    text: >-
      The watchdog runs from a dedicated clean worktree of dev (never a person's or an agent's), fetches before each run, and
      keeps its heartbeat in an untracked state file outside the repository, which the weekly report reads. It notifies by
      desktop notification and an entry in ops/inbox/chief-engineer.yaml; it commits to dev, under the merge lock, only when
      an entry is raised or escalates a step of gates.watchdog_notify_hours, never to record a run
    traces_to: [R-31, MG9]
    verified_by: >-
      git -C <watchdog worktree> status --porcelain empty after every run; a run with no new entry makes no commit
      (git rev-list --count before and after equal); a run that raises an entry makes exactly one commit, on dev, taken
      under the merge lock, and the push is not a force-push; the state file's path is outside git rev-parse --show-toplevel
      and is not tracked
    validated_by: "dev's history shows watchdog commits only at raised or escalated entries over the shown period"
  - id: S0/WP1a-R14
    text: >-
      The register requires `record` only for an accepted entry with a package, and for a returned entry with a package
      unless it carries `gate: approval`: the register entry gains an optional `gate` field (enum: approval, acceptance),
      so that a scope returned at approval, before any delivery record exists, can be entered
    traces_to: [R-29, MG9]
    verified_by: >-
      validated with uv run --no-project --with pyyaml --with jsonschema python -I against register.schema.yaml as it
      stands on dev (U1's lettered patterns in place), with tests shown failing before and passing after: a returned entry
      with a package, gate approval and no record passes; a returned entry with a package, no gate and no record fails
      (unchanged); a returned entry with a package, gate acceptance and a record passes, and without the record fails; an
      accepted entry with a package and no record fails; every existing line of ops/logs/register.jsonl still validates
      (three returns with package null)
    validated_by: "a return of a scope at approval can be recorded in the register without a delivery record, and an acceptance still cannot"
  - id: S0/WP1a-R11
    text: "Public repository hygiene holds in everything written here: no secrets, no private paths, no personal names beyond published authorship, no AI attribution lines in commits or documents, product documents name no model vendor, and every Python invocation goes through uv"
    traces_to: [R-29, MG9]
    verified_by: >-
      grep over the diff of every unit (git diff dev...<unit branch>) for /Users/, home-directory paths, Co-Authored-By
      and model vendor names in README.md and docs/ finds none; grep for bare python or python3 invocations in
      org/tools/scheduled/ finds none outside uv run
    validated_by: "the reviewer's report on each unit states the grep was run and shows its output"
blast_zone:
  - "org/schemas/inbox.schema.yaml"
  - "org/signals.yaml"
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
    - "org/schemas/inbox.schema.yaml: remove watchdog_last_run (the heartbeat is now an untracked state file outside the repository) and add an optional gate_pm_stamp (utc) to the ACE's inbox; org/signals.yaml: the watchdog's wording on the heartbeat and on the gate PM's activity signal (ACE-approved shared-file changes, IN-ACE-9; they pass schema and diff checks and are listed in the chief engineer's next report; S0/WP1a-U3)"
    - "org/schemas/register.schema.yaml: an optional gate field and a narrowed record requirement (R14; ACE-approved under IN-ACE-9; S0/WP1a-U5)"
    - "org/records.yaml: a line naming org/tools/scheduled/** as S0's, only if the ACE prefers the path listed in the catalogue (default: it is not a shared file, since only S0 writes it)"
    - "none to .claude/agents/**, org/*.yaml rules, lockfiles, pins or .github/: those are S0/WP15 and S0/WP3"
team:
  - {role: build-engineer, units: 5, points: 7}
  - {role: reviewer}
depends_on: ["gate:mission-merge"]
---

# S0/WP1a: dev, the front doors, the subsystem folders, the scheduled tasks and the watchdog

## Purpose

Phase 0's first work package. Before anything else is built, the repository needs its trunk (`dev`), its schemas able to
describe phase 0's own lettered work packages, true front doors, a folder per subsystem for the PMs who start in phase
1, and the standing machinery that makes the organisation observable without anyone watching: scheduled tasks for the
cadences and a model-free watchdog whose silence cannot be mistaken for health. It is on the critical path: S0/WP2a
(the records tool) waits on it (`ops/work-packages/S0/plan.yaml`, estimate 8 as its upper estimate, critical). It serves D-1 (front doors and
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
3. **S0/WP1a-U3 (3 points, re-estimated from 2): the scheduled jobs and the watchdog.** The Claude Code task definitions
   for the model-driven cadences and the register-audit task dispatching the register auditors (registered by hand, names
   logged); the watchdog as a PEP 723 script with its lock, its launchd user agent, its dedicated worktree of `dev`, the
   heartbeat state file, the desktop notification, the commit under the merge lock; the heartbeat and stamp changes to
   `inbox.schema.yaml` and `signals.yaml`; tests for every check and for failure (R6 to R9, R12, R13). Sized at the top of
   the 2-hour target; if it overruns, the delivery PM splits it into the tasks and the watchdog, 2 points each. *Depends on U1.*
4. **S0/WP1a-U4 (1 point): the kill test and the delivery record.** The fixture kill test (rehearsal, control run, the
   three stamp cases, the planted failure), the transcript with the wall-clock time it takes and the live run's
   expected time, `ops/records/S0/WP1a.yaml` (with the live run named as a follow-up before the gate), the end of the bootstrap dispatch of audits in
   `ops/state.md` (the ACE's file; the build engineer reports it, the ACE writes it). *Depends on U2 and U3.*

**Points.** Units U1 to U5 sum 7 (1 + 1 + 3 + 1 + 1), and the team's points are stated as 7; no unit exceeds 8. The plan's
estimate was first 5; the ACE approved 7 at 537d35c, then accepted U5 and set the plan's estimate
(`ops/work-packages/S0/plan.yaml`) to 8, which stays as the upper estimate because the plan's estimate scale has no 7. If U3
overruns, the 2 + 2 split into the tasks and the watchdog (above) is the fallback.

5. **S0/WP1a-U5 (1 point): the register's `gate` field (R14).** Add the optional `gate` field to
   `org/schemas/register.schema.yaml`, narrow the `record` requirement as R14 says, tests first. Blast zone inside the
   package's: `org/schemas/register.schema.yaml`. *Depends on U1 (merged on `dev`, a04a87a); independent of U2 to U4.*

Units merge into `dev` as `org/PROTOCOL.md` §12 says, each reviewed.

## The kill test (procedure)

Thresholds come from `ops/limits.yaml`: `gates.gate_pm_silent_hours` (2), `gates.moving_hours` (2),
`gates.watchdog_notify_hours` ([0, 4, 24]) and `cadence.watchdog` (hourly). The gate PM's activity is the latest commit
touching `ops/inbox/ACE.yaml` (only the gate PM writes it).

**The stamp.** While its cadences are run by hand, the gate PM commits a stamp (`gate_pm_stamp`, a timestamp in
`ops/inbox/ACE.yaml`) so that a live gate PM with nothing to triage still shows as alive. The ACE has confirmed it.
Bound: at most one stamp per `gate_pm_silent_hours`, and only when nothing else has touched `ops/inbox/ACE.yaml` in that
window. The stamp is a liveness signal only. It is made by the gate PM's own session, by hand or in its by-hand cadence,
never by a script or scheduled job (the watchdog included), so stopping the gate PM stops the stamps and the watchdog raises
the entry. Limitation, stated plainly: a stamp committed by someone else is indistinguishable from the gate PM's
(commits carry no role), so the rule that no job or other agent stamps is kept by convention and by review; a
commit trailer naming the gate PM's session is a later refinement S0/WP2a may add.

**On a fixture copy** (a scratch clone of the records with `gate_pm_silent_hours` 5 minutes, `moving_hours` 10 minutes
and the watchdog interval 1 minute, the limits file and records root passed as arguments, the heartbeat state file in the
scratch directory):
1. **Precondition.** The watchdog has run and updated its heartbeat; no open `gate-pm-silent` entry.
2. **Keep work moving.** A commit or worklog write by someone other than the gate PM at least every `moving_hours`.
3. **Cases.** (a) Stamps alone: only the gate PM's stamps (one per silent threshold) touch `ops/inbox/ACE.yaml` and nothing
   else does: expected, no entry, the gate PM reads as alive. (b) Stop the gate PM: its stamps and writes end; its last commit
   touching `ops/inbox/ACE.yaml` is T0. (c) Limitation: a stamp committed by another actor after (b) masks the
   silence; expected and shown, not detected, recorded in the transcript as the known limitation.
4. **Expected for (b).** No later than T0 plus the fixture's threshold plus one interval, `ops/inbox/chief-engineer.yaml`
   holds one item with source `watchdog`, kind `escalation`, text naming `gate-pm-silent`, state `open`; a desktop
   notification is sent at once (step 0 of `watchdog_notify_hours`) and not again before step 1. A control run with stamps
   continuing adds no entry.
5. **Planted failure.** Corrupt the fixture limits file: expected, a notification, the heartbeat stale, a watchdog-failed
   entry where the inbox is readable (R12).
6. **Observe.** From a second session, `uv run --no-project --with pyyaml python -I -c` printing the item, its timestamp
   and the heartbeat file's content; the notification's time is noted by hand. U4 records the wall-clock time from
   precondition to cleanup.

**Live, once** (a follow-up named in the delivery record, before `gate:phase-0-accepted`), in the first quiet window the ACE
names, at the real limits: the same steps, the ACE ending the gate PM's session, the delivery PM covering the ACE's inbox by
hand meanwhile; the entry is expected within 3 hours of T0 (2 hours plus the hourly interval); afterwards the gate PM is
restarted and the ACE closes the entry (`state: done` with `closed_at` and `outcome` naming the test). Its wall-clock time
is appended to the record.

## Definition of good

The schemas, the folders, the doors and the tasks are such that phase 0's later work packages start from them without a
workaround; each cadence's interval is read from `ops/limits.yaml` so a retune needs no edit here; the watchdog has a locked dependency set that runs offline, a test per check and per failure,
and no commit unless an entry moves; the kill test is repeatable by anyone from the procedure above; the front doors send each reader to the right file in one step.

## Definition of good enough

R1 to R11 met; each unit reviewed; `git rev-list --count origin/dev..origin/main` is 0; `uv run` validation of every
record written here passes; the fixture kill test passed and is recorded with its wall-clock time, and the live run is named in the delivery record as the follow-up the phase 0 gate waits on; the delivery PM's bootstrap dispatch of
audits ended after the audit task's first dispatch.

## Definition of done

Good enough is met, no open item remains, and the ACE has accepted it by the record above.

## Agent's defaults

- *(default)* Committed task definitions live in `org/tools/scheduled/` (one file per task, plus `watchdog.py` and its
  `tests/`); a task's definition holds its name, its interval key in `ops/limits.yaml`, the prompt or command, the
  brief it runs. It is under `org/`, as a tool, and so changes only by the ACE's logged call; it is not on
  the shared-files list because only S0 writes it.
- *(default)* The watchdog is a PEP 723 script (`# /// script` header, `uv lock --script`, lock file beside it) run by a
  launchd user agent as `uv run --script --locked --offline`, with `HOME` set and `PATH` holding only uv's directory, from a
  dedicated worktree of `dev` (default `../glassbox-wt/watchdog`) that it fast-forwards before each run. The definition in
  `org/tools/scheduled/launchd/` is copied by hand to the user's launchd agents directory and loaded; the copy is
  logged `manual:`. Once `records.py` lands, S0/WP2a's `check` validates its entries.
- *(default)* The heartbeat is an untracked state file in the user's home (default `~/.glassbox/watchdog-last-run`, one
  timestamp), outside the repository; the weekly report reads it. Before S0/WP2b's `merge-lock` exists, the watchdog takes
  the lock by the lock-file convention of `org/PROTOCOL.md` §12 and uses the tool once it exists.
- *(default)* The desktop notification is the host's own notifier (on macOS, `osascript`'s `display notification`), sent at
  each step of `gates.watchdog_notify_hours`; the model-driven cadences are Claude Code scheduled tasks whose
  definitions (name, interval key, prompt, brief) are committed as files in `org/tools/scheduled/` and registered by hand.
- *(default)* The watchdog takes its limits file and its records root as arguments, defaulting to the repository's, so that the
  rehearsal and the tests run against fixtures.
- *(default)* `dev` is created by pushing `main`'s tip to `refs/heads/dev` as the first act of U1, since every unit
  lands there; the equality check applies at creation and the §12 count afterwards. A non-file deliverable: a git ref.
- *(default)* An empty plan is `subsystem: <S>`, `name: <the subsystem's name from mission.yaml>`, `work_packages: []`.
- *(default)* Package-null returns in `ops/logs/register.jsonl` (today's three) already validate; R14 fixes returns that name a package.
- *(default)* A manual cadence or tool step is a worklog line with event `done`, unit empty, package `S0/WP1a`, type
  `T8`, actor `S0`, note `manual: <what>` (worklog.schema.yaml has no event for it).
- *(default)* The kill test is accepted on a fixture copy; one live run on the real gate PM follows in the first quiet
  window before the phase 0 gate, because the gate condition names it.

## Open decisions

1. **How a Claude Code scheduled task is defined, run and observed.** *Could not be determined from the repository:* where
   Claude Code keeps a scheduled task's definition, and whether it can be committed and loaded, was not found. *Recommended
   default:* the committed file is the specification (name, interval key, prompt, brief), the task is registered by hand in
   Claude Code from it, its name and last-run time are logged `manual:`, and the build engineer reports what Claude Code
   allows; if it cannot run unattended at the interval, the ACE decides whether the cadence falls to a host-level job that
   starts a session, or stays by hand. Decided already (the ACE): the watchdog and the other mechanical jobs are launchd user
   agents, the notification is a desktop notification plus an inbox entry, the heartbeat is outside the repository, and
   the kill test is accepted on a fixture with one live run in a quiet window.
