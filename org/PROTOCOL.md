# How work is done

`org/missions/1/MISSION.md` says **what** is built and why. `org/ORG.md` says **who** builds it and who answers for what. `org/SCOPES.md`
says how work is **cut**: the levels of scope, the factoring rules and the types of work package. This file says
**how it moves**: how work is typed, scoped, approved, staffed, executed, reviewed and accepted, and what is recorded
at each step. Every agent reads the parts that apply to it before working here (AGENTS.md item 3 says which; §6 points to it).

Wherever this file gives a gate to the ACE, the office of the ACE (S0) exercises it on the ACE's authority, except
for the office's own work, which goes to the ACE (`org/ORG.md`, Authority and escalation).

This file is self-contained. The chief engineer's skills (`work-breakdown`, `scope-of-work`, `work-execution`,
`work-acceptance`, and the decision loop) carry out these rules where they are installed; where a skill and this
file differ, this file governs, and the difference is reported to the ACE. The scope templates are in
`org/SCOPES.md` §5.

The kinds of work (`org/SCOPES.md` §3) and the kinds of agents (`org/ORG.md`, The workforce) are bounded by the mission and the
organisation. A work package that fits no type, or needs an agent the library lacks, is a signal: either the work
is outside the mission, or the library needs a new entry, which is an ACE call (§9).

## 1. Work packages and their lifecycle

**Before the tools exist** (bootstrap). Several rules name tools that phase 0 builds: `records.py` (S0/WP2a, WP2b, WP8,
WP9), the scheduled tasks and worktrees (S0/WP1a), the `dev` branch and the front doors (S0/WP1a). Until each is
accepted, its job is done by hand, by the same writer: records are appended as YAML or JSON lines and validated
against their schemas with a pinned `uv run … jsonschema` command; the board is read by opening each `board.yaml`;
the merge lock is taken through `records.py merge-lock` and `merge_gate.py` from S0/WP2b's switch onward; before that it was held by convention (only S0's two PMs merged); human tasks are recorded by hand; S0's
gate PM runs the cadences by hand, the register audits included (the ACE runs none, DIR-31), except audits of its
own approvals, which the delivery PM dispatches until S0/WP1a's scheduled task exists (OD-26). Each manual step is logged in the worklog with `note: manual`. Records written before
the mission merge are exempt from the worklog schema, and `records.py check` applies that cutoff.

A **work package** is a gated chunk of work with its own scope of work, owned by one subsystem (S0 to S10,
`org/missions/1/MISSION.md`) and of one type (`org/SCOPES.md` §3). It is split into **units**: one tight task, one set of files, estimated
points.

**Records.** The repository keeps three things apart (`org/README.md`): the product (`README.md`, `docs/`,
`src/`, `tests/`, `evaluation/`, `build/`, `spikes/`, `.github/`); the organisation's stable structure (`org/`: these rules, the mission,
the schemas, the tools), which changes only by his decision or a logged ACE call; and the organisation's working
data (`ops/`), which changes all the time. Data a tool must address is YAML, or JSON lines for append-only logs,
checked against a schema in `org/schemas/`; prose is markdown; a file that is both is markdown with YAML front
matter. Records cite commits and file paths rather than copying what they describe, so they stay short.

**The catalogue of records** is data: `org/records.yaml` gives every record's path, format, schema, writers, how it
is written and how concurrent writes merge, and the shared files with their keeper. It is the one statement of who
writes what; this protocol and `ops/README.md` point to it. In short:
- **what we committed to** sits in `ops/work-packages/<S>/`: the subsystem's `scope.md`, its `plan.yaml`, its part
  of **the board** (`board.yaml`, below), and each work package's `WPn-scope-of-work.md` (cited as `S3/WP2`), whose
  revisions are its change log;
- **what we delivered**, accepted or not, sits in `ops/records/<S>/WPn.yaml` (§8): acceptance is recorded there once,
  and the register's entry points to it;
- **logs** are append-only and union-merged, in `ops/logs/`;
- **the rest of `ops/`** is the ACE's, the office's and each PM's working files: decisions, state and limits (§14),
  risks (§10), inboxes (§10), teams and the postboard (§15), debriefs (§16), briefs, consultations (§18), org trade
  studies (§14) and the scouts' beats.

Product design records (the capability map `capability-map.yaml`, the interface contracts, design trade studies,
user evidence) live in `docs/design/`. Records written before the layout change (OD-1 to DIR-22, the consultations,
the driver log and the worklog up to then) name the old paths; `ops/README.md` gives the map from old to new. The
trace is not a file: it is the `requirements` of every scope, assembled when read.

**The records tool.** `org/tools/records.py` (its core built in S0/WP2a and WP2b) is the one way tools and agents read and write
the records: `check` validates every record against its schema and the cross-references (each trace resolves to a
mission id, each dependency to an item, each capability to one owner, each blast zone inside its subsystem's
files); `query` loads every record into an in-memory SQLite database and runs SQL over it; `append` adds a JSON-lines
record and `set` changes one field of a YAML record, each schema-checked and refused outside the writer's own
records; `board` prints the union view and its conflicts; `trace` assembles every scope's requirements into the trace; `burnup` and `forecast` draw the charts and forecasts (§10); `sample` draws the chief engineer's audit sample of
the ACE's calls (OD-18); `merge-lock` takes and releases the merge lock (§12); `team`, `post` (with `post search`) and `watercooler` serve §15; `sample` also draws the register auditors'
sample at `register_sample_rate`; `learnings` serves §16; `human` records human tasks (§17); `check` also flags any file name in the prose documents that does not exist. CI runs `check` on every
push to `dev`. *(default: SQLite in memory, rebuilt from the files on each call, so the files stay the only state.)*

**The board** is the union of every subsystem's `board.yaml`. Each PM writes only its own, and every PM, the office
and the ACE read all of them: dependencies and conflicts only show across the whole. Each item is a work package
or a unit:

```yaml
- id: S3/WP2-U4
  type: T4
  state: started
  role: rust-developer
  blast_zone: ["crates/routes/src/zoom/**"]
  depends_on: [S6/WP1, contract:bundle@1]
  waits_on: []
  est: 3
  realized: null
```

`depends_on` names work packages, units, contracts (`contract:<id>@<version>`) or gates (`gate:<name>`, such as
`gate:mission-merge`) in any subsystem. `records.py board` prints the union and flags
conflicts: two in-flight items whose blast zones overlap, a dependency cycle, a dependency on something dropped or
returned, and a wait with no matching item. Every PM runs it before planning units and before each merge; the
S0's gate PM runs it at each sync. The union is computed when read, so there is no second copy to drift.

**States.** A work package moves through **proposed**, **scoped**, **approved**, **staffed**, **in execution**,
**delivered**, and then **accepted**, **returned** (back to in execution, with the unmet list) or **dropped**; a unit
through **planned**, **started**, and **done** or **dropped**. `org/lifecycle.yaml` gives, for each state, what
enters it, the worklog event that records it, where else it is recorded, and the moves allowed from it; `records.py
check` replays the worklog against it. Each move is recorded on the board and in the worklog.

Only **accepted** work counts toward a milestone (§12 says when a milestone PR may open).

## 2. Work package types

The eleven types (T1 to T11), each with what it delivers, its verification and validation, and its team template,
are in `org/SCOPES.md` §3.

## 3. Scoping

The levels of scope, the factoring rules, the rules every scope keeps, and the templates are in `org/SCOPES.md`.

## 4. Approval

Who holds each gate, who exercises it, who reviews and what is checked is data, in `org/gates.yaml`, the one statement
of who decides what (`org/ORG.md` gives the overview; `org/missions/1/MISSION.md`, Governance, the delegation, OD-7).
Whoever approves, these checks come first:
- **every scope:** the scope rules and factoring rules (`org/SCOPES.md` §2 and §4); the trace to the mission; the capability map; the type fits the work and
  the team fits the type;
- **a subsystem's initial scope** (his, at M1): the ACE's rehearsal review;
- **an interface contract or a change to one:** the capability map; both sides' tests change in the same work
  package;
- **a team addition beyond its type's template:** its reason, and the library holds the role.

Each type's specialist reviewer (`org/work-package-types.yaml`, the one source) attends its approval, unless the PM
approves it under the risk tier below, and always its acceptance; in addition, the architecture reviewer attends every subsystem scope and contract, and the trust
reviewer every scope touching B1 to B13.

The gate holder records each approval in the register with its evidence and appends the work package's estimate
in scope to the worklog. Execution starts only after the approval is recorded.

**Approval tiered by risk.** Low-risk work should not wait on a gate, and trust should not rest on a PM's word, so a
PM approves its own build or documentation work package (T4, T10) with `by: PM` when it stays inside its scope and
touches no contract, trust boundary or shared file, and every such approval is audited afterwards, all of them.
The conditions, the audit and the phase-1 exception for S0's spikes and user tests are `self_approval` in
`org/gates.yaml`, the one statement of the rule; other documents point there. Everything else goes to the gate holder.

**Gate latency.** The office dispatches parallel reviewer sessions for its gates and keeps each gate's wait under
the target in `limits.yaml`. When its inbound queue is full (`office_inbound_queue`), PMs stop
submitting and work from their own ready queue until it drains; the wait (from `scoped` to `approved`, from `delivered` to `accepted`) is read from the
worklog.

## 5. Provisioning a team

The PM forms each work package's team from the agent library (`.claude/agents/`, indexed in `org/ORG.md`) using its
type's template. Each unit gets one fresh agent of one role; agents keep no memory between units.

- **Model.** As each agent's definition says: Sonnet by default, Haiku for mechanical work (verbatim copies,
  counts, greps). Opus only on the ACE's word, for a named reason.
- **Branch and worktree.** The PM creates them as §12 says.
- **Brief.** The role, the unit contract below, the repository. No conversation history.

```
UNIT S3/WP2-U4
Role:       <library role>, model <id>
Type:       <work package type>
Task:       <one paragraph>
Traces to:  <the work package's requirements this unit serves>
Read:       <paths, decision records, contracts>
Blast zone: <the only files it may write>; branch <name>; worktree <absolute path>
Acceptance: <binary checks, each runnable>
Non-goals:  <what it must not do>
Report:     commit, every check's pasted output, everything flagged and not fixed
```

**A pipeline, not waves.** The PM dispatches agents in the background and acts on each report as it arrives. A
unit is reviewed, merged and pushed as soon as it passes. A unit is dispatched as soon as its dependencies clear.
Agents work at once across a subsystem's work packages, in disjoint blast zones, up to the limits in `limits.yaml`
(§14): agents per subsystem, work packages in flight per subsystem, and Lean-heavy processes across the machine.

## 6. Every agent

The rules that bind every agent are in `AGENTS.md`, which every agent receives; they are not copied here.

## 7. Execution and verification

**The inner loop**, run by each subsystem's PM:
1. An agent builds each unit, test first.
2. A fresh reviewer (`.claude/agents/reviewer.md`), never the agent that built it, checks it by running the
   stated checks and the thing itself. Defects against a stated requirement are fixed and re-reviewed without
   asking anyone.
3. The PM's merge gate (below).
4. The PM merges the unit through the merge gate (`merge_gate.py`, §12): lock, merge onto the current `dev`, the five
   checks, push, release; then cleans up; then updates its board and appends to the
   worklog.

**The merge gate.** The PM refuses the merge, with a push-back listing checkable items, if:
- the diff leaves the blast zone;
- a check was not run, or its output is not pasted, or the PM's re-run disagrees;
- the review is missing or failed;
- the board's union view flags a conflict involving the unit;
- an open alarm covers the unit's scope (§13);
- the agent's role is not in the work package's approved team (the worklog's `actor`);
- a question is open;
- there is an AI attribution line (§11).

The PM never fixes the work itself. Two push-backs for the same reason mean the unit contract is suspect, and it
goes to the office of the ACE.

**Scouts** (DIR-28, DIR-30). Scouts are standing roles in the office, each persisting through its beat file
(`ops/scouts/<beat>.md`) rather than its context, and replaced like a PM when its context grows large. Each keeps a
beat current: the Lean 4 ecosystem, and user and market evidence (OD-26); together they carry the outside watch (§10). Before a scope, contract,
requirement or trade study rests on an assumption nobody has tried, the office sends a scout (`.claude/agents/scout.md`) to try it: one question, a time box (`time_boxes.scout_hours`),
a throwaway folder under `spikes/scouts/`, and a `LOG.md` of what happened. The ACE and S0's PMs commission scouts
directly, any other PM through the office, with at most `concurrency.scouts_in_flight` at once. A scout needs no
scope of work and no gate; its code is never merged, cited as acceptance evidence or depended on, and a finding a
decision rests on is rerun as a spike (T1) or by a reviewer. Reviewers of scopes and contracts ask whether a scout
has tried the riskiest assumption, and the scope writer links the scout's log where one has.

**Verification tiers.**
- **Tier 0, the author, before each commit**, on the changed parts:
  - Rust: `cargo fmt --check`, `cargo clippy -- -D warnings`, `cargo test`;
  - Python: `uv run ruff check`, `uv run ruff format --check`, `uv lock --check`, `uv run pytest`;
  - Lean: `lake build`, with no `sorry` outside fixtures that are meant to contain one.
- **Tier 1, the PM:** the full suite, on the unit merged onto the current `dev`; the merge gate (§12) runs it under the
  merge lock, and a PM may run it earlier to fail sooner.
- **Tier 2, at each acceptance:** CI green on the exact commit, on linux/arm64 and linux/amd64. The rebuild from a
  clean clone in the image (identified by its recorded digest, once S0/WP10 delivers it) runs on `dev` at the `clean_rebuild` cadence (`limits.yaml`) and before each
  milestone PR (OD-20), not at each acceptance; a failure is a red `dev`. Until CI and the pins are
  accepted (D-2's phase-0 part, S0/WP15), tier 1 stands in for tier 2; the clean rebuild starts once S0/WP10's image
  exists.

**Reviews run the thing.** Where a running service exists and the unit changes its behaviour, a reviewer starts it,
drives it over MCP from a real client, and pastes the exchange. Before that, the reviewer runs the unit's tests
against its providers' fakes, and reruns a spike's or a trade study's evidence. Where a unit touches what a user reads (directions, reflections, the loop record, commit messages,
docs), the reviewer reads it as that user would. Reading the code is not a review. A reviewer who cannot run the
thing says so and does not sign off.

**Fakes are checked.** Each provider's fake passes the provider's own contract tests in CI, so a fake that drifts
from its contract fails the build before any consumer relies on it.

**Independent review of trust.** Trust reviews take an adversarial stance and run on a different model from the
builders where the library allows (`limits.yaml`, `models`), so a fresh review is also a less correlated one. A
model other than Sonnet or Haiku still needs the ACE's word (§5).

**Trust checks are never weakened.** A change that touches Lean's role (the trust path, `verify`, the audit,
labels) is reviewed against B1 to B13 (`docs/interpretation-loop.md` §5), and its review includes a planted
failure: a `sorry`, an extra axiom, or trusted code. The check must catch it. Where the change is large, the work
package gets a trust-assurance companion (T7).

## 8. Review and acceptance of delivery

**First-pass acceptance of S0's work** (OD-20). For S0's trade studies (T2), the fresh specialist and acceptance
reviewers' verdict stands as the ACE's unless the ACE dissents within the gate-latency target, counted from a logged
wake of the ACE (OD-26). Everything else of
S0's, contracts and the decomposition included, keeps the ACE's own sign-off.

When a work package is delivered, its gate holder (the office of the ACE; the ACE for S0's work, with reviewers it
briefs itself, subject to first-pass acceptance above):
1. verifies it independently: tier 2, and the work package's own checks rerun;
2. has a fresh acceptance reviewer (`.claude/agents/acceptance-reviewer.md`) and the specialist reviewer for its
   type (`org/work-package-types.yaml`; a fresh instance, never one from the team; plus the trust reviewer for any work
   touching B1 to B13) review it.
   The acceptance reviewer goes through
   its scope item by
   item: every deliverable present at its path, every requirement met with pasted evidence, the trace intact, the
   type's verification and validation shown, the blast radius kept, the team the one approved, the worklog
   closed. The reviewer returns its draft in its report;
3. writes the delivery record `ops/records/<S>/WPn.yaml` from that draft (with the commits, files and CI run): one entry per deliverable and requirement id, and one for each fixed
   check (`blast-radius`, `team`, `worklog-closed`, `verification`, `validation`), each `met` (with evidence),
   `unmet` (with what is missing) or `n/a` (with why);
4. decides: **accepted** when good enough is met and no item is open; otherwise **returned** with the unmet list.
   The verdict and who decided go in the delivery record; the register's entry points to it (`org/ORG.md`, The ACE
   answers for its office);
5. has the PM hold its debrief if the work package was returned, or post its learnings line if accepted (§16);
6. steps back (§10) if this acceptance completes a subsystem.

A subsystem is accepted when every work package in its plan is accepted or dropped, and its contract tests pass
against its providers' fakes (S1 to S9) or its suite is green (S10). Each of S1 to S9 is accepted only once its
first cut has joined the running skeleton (below). From phase 3, its acceptance is re-confirmed once its
contract pairs pass S10's smoke test (R-25): integration is every subsystem's definition of done, and S10 is the
enabling team that builds the suite.

**The running skeleton** (OD-20). The walking skeleton's end-to-end test of the smoke claim is kept as S10's first
test from the start of phase 2, its throwaway parts replaced by real components, behind their contracts, as each
subsystem's first cut lands. It runs on `dev` at the `running_skeleton` cadence (`limits.yaml`); its spike code stays throwaway (R-22).

**Phase 0's gate** (`gate:phase-0-accepted`). The ACE accepts phase 0 on its own authority (`org/missions/1/MISSION.md`, phases),
once its conditions in `org/gates.yaml` (`named_gates`, `phase-0-accepted`) all hold: above all, the records tool's core and CI are
accepted, so phase 1 never starts with the register or audit sampling done by hand (OD-24).

**Milestones.** At M1, M2 and M3 the ACE runs its rehearsal review (`org/missions/1/MISSION.md`, Governance), commissions
consultants as §18 says, opens the PR from `dev` to `main`, and briefs him. His merge rests on his own spot checks,
with the rehearsal review and the consultants' reports (OD-22). He reviews it and merges it; only he merges.
Acceptance of the mission is his merge at M3 (`org/missions/1/MISSION.md`).

**M1 in tranches** (OD-22). Through phase 1, subsystem scopes and parts of the design reach him in tranches as they
settle, each prescreened by the ACE's rehearsal review and, where useful, a consultant, so he can read ahead. Nothing
assumes he clears a tranche when it arrives: he may decide one early, and otherwise decides at M1; work continues
meanwhile (OD-19).

**Simulated user tests** (OD-22). Once the walking skeleton exists, agent user-testers run simulated use cases
(made-up claims and contexts across U1 to U4 and C1 to C8) against it each reporting window, as a standing T9 work
package of S0's delivery PM (S0/WP12); findings go to the owning PMs and to the user-evidence record
(`docs/design/user-evidence.md`, D-15).

## 9. Change control and decisions

- **Baselines** (OD-26, OD-27). The functional baseline is `org/missions/1/mission.yaml` with MG8's thresholds; the
  allocated baseline is the scopes, contracts, capability map, fixtures, thresholds and trade-study outputs at the M1
  merge commit; the integration baseline is the M2 commit; the product baseline is the M3 commit. Each is listed, with
  versions, in `docs/design/baseline.yaml` (first written by S0/WPn+2), which CI's consumer check reads and the M3
  audit checks against. Contracts are versioned 0.x until M3: a breaking change bumps the version with both sides'
  tests changed in one work package, S10 sizes it, and the register counts it; a rising count goes in his report as a
  sign that M1's decisions were premature.
- **The mission's scope** changes only with the chief engineer's explicit approval (`org/missions/1/MISSION.md`, Governance).
- **Subsystem scopes and work packages** change by the ACE's approval (§4), each change traced.
- **Interface contracts** change by the office's decision, recorded in the register; both sides' tests change in
  the same work package.
- **The glossary** changes only as a logged ACE call. Before the change, a sweep (`git grep` over the docs and the
  code) finds every use; every use is brought in line in the same work package; the change is listed for the chief
  engineer at the next milestone. A change to an **[owner]** entry is an intent gap.
- **The agent library and this file's taxonomy** change by a logged ACE call, when a work package needs a role or a
  type the mission and the organisation call for but the library lacks. A role or type outside the mission is
  refused.
- **Points of divergence.** Before a ruling that changes direction (overrules a unit, changes a contract, departs
  from a scope), the ACE pushes a tag `divergence/DV-nnn` on the commit before the change.
- **The decision loop.** Every question to a gate holder goes one at a time, problem-level only, with plain
  options; details go as *(default)* items approved as one; answers are recorded verbatim in `ops/decisions.yaml`;
  a gate stays blocked while any of its items is open.
- **Intent gaps** go to the chief engineer, as `org/missions/1/MISSION.md` (Governance) defines them.

## 10. Records, reports and step-backs

**The worklog.** Every unit's planning and every state change is appended to `ops/logs/worklog.jsonl`, one
JSON record per line:

```
{"ts": "2027-01-04T15:12Z", "subsystem": "S3", "package": "S3/WP2", "unit": "S3/WP2-U4", "type": "T4",
 "event": "planned", "est": 3, "realized": null, "actor": "rust-developer", "note": ""}
```

Events are the states' events in `org/lifecycle.yaml` (a work package's with `unit` empty), plus `pushback`, `ask`, `peer-ask`, `ask-granted` and
`watercooler` (its `other_events`). Times are UTC, from `date -u
+%Y-%m-%dT%H:%MZ`. Each `approved` record carries the work package's points in scope in `est`. A unit is never
re-estimated: a unit that turns out wrong is dropped and replaced by new units. Records written before the mission
merge (the approval of this protocol) are exempt from this schema, whatever their form, and count as S0; the
same holds for the times in the driver log and `decisions.yaml` written before then. Records are never edited; a correction is a new record whose `corrects` field gives the `ts` of the one it
corrects. Burnup charts
(accepted work against total scope over time, so scope growth shows, per subsystem, per type and overall) are drawn
by `records.py burnup`;
the schema is checked by `records.py check`, which CI runs on every push. A work package is accepted
only when its units are all closed in the worklog.

**Estimates and forecasts.** Each unit has an estimate when planned (1, 2, 3, 5, 8; anything bigger is split),
never revised; it is a planning aid. **Realized** is the PM's score on the same scale when the unit lands, for the
work it turned out to be, with a one-line basis. Forecasts do not rest on points: `records.py forecast` runs a Monte
Carlo over throughput (units and work packages per day) and cycle time per type, giving a range per phase. Each
record may carry `tokens` (the agent's cost); asks of the chief engineer's time (a merge, a review, an intent gap)
are worklog events `ask`. Together these measure the three constraints (OD-13).

**The risk register.** `ops/risks.yaml`, written by S0's delivery PM, lists each open risk with its owner, likelihood, impact,
trigger, response and the spike or work package that addresses it. It is reviewed at every step-back and
summarised in status reports.

**Status reports.** The chief engineer gets a report on his clock (`chief_engineer_report`, weekly). It opens with
a one-page summary, then what his inbox holds (`ops/inbox/chief-engineer.yaml`), oldest first, with each item's age
and an estimate of the hours each asks of him (OD-24, OD-26), and the test-card triggers fired since the last (card,
result, decision), human results received against those needed, the watchdog's last run and any missed runs,
the date of the last issue-form sweep once 0.1.0 is out, and the count of breaking contract changes. It sums the
**reporting windows** since the last (`reporting_window`, one day on the agent clock; it
is a window for reporting, not a sprint): what was completed, what is in flight and which role is working on it,
what is queued and what it waits on, throughput, cycle time, gate waits, cost, asks of his time, the burnup, the
forecast range per phase (marked indicative until enough units have landed; the first ten gate waits are logged by
hand), the top risks, whether the outside watch was done, any alarms, overturns, and every change the ACE made to a rule in
`org/PROTOCOL.md`, `org/SCOPES.md` or `org/ORG.md` since the last report (OD-20). S0's delivery PM drafts it from the board's union view, the register, the worklog and the history of `dev`; the ACE
reviews it and sends it (DIR-31).

**Step-backs.** At every subsystem acceptance, every phase boundary, the end of each reporting window, after every N
units landed across the team (`limits.yaml`, `step_back_units`, 50 to start), and on any thrash signal
(`org/SCOPES.md` §2, rule 8), S0's delivery PM assembles a **step-back pack** (the burnup and forecast, the
constraint closest to binding, thrash signals, the learnings clusters, and the org trade analyst's proposals for
the limits) and puts it in the ACE's inbox (DIR-31). The ACE reads it as an event and looks at the whole system;
each step-back is an entry in the driver log answering:
- Is the work still on mission?
- Is the architecture intact: one owner per capability, contracts kept, no duplicated work?
- What do the burnup and forecast say, and which constraint (his time, tokens, the calendar) is closest to
  binding? If one is, decide the proposed retune of `limits.yaml` (§14).
- Is lateral traffic (asks, the postboard, the watercooler's share) helping, judged against its hypotheses (§15),
  or a cost without return? Retune it if not (§14).
- What patterns does the learnings log show (§16), and which brief, role, type or rule should change?
- What has changed outside (Lean, Mathlib, the REPL, Beam, rmcp, the MCP specification, user evidence), and which
  plan does it invalidate?
- Which risks moved?
- What should change in the plan?
- Is the workspace clean (below)?
- What, if anything, needs the chief engineer?

**State lives in files**: the documents, and the records listed in §1. A PM handover is its subsystem's scope and board,
the log and a one-page note in `ops/briefs/`. Every record's time comes from `date -u`, never typed by
hand.

**The outside watch.** At the `watch` cadence, the scout on the Lean 4 ecosystem beat checks releases of Lean,
Mathlib, the REPL, Beam, the language server, Lake, Loogle, doc-gen4, lean-lsp-mcp and the tools around them, and
rmcp and the MCP specification, against every trade study's recorded reversal triggers, trying what reading cannot
settle, and keeps `ops/scouts/lean-ecosystem.md` current (DIR-30). The scout on the user and market evidence beat
keeps `ops/scouts/user-evidence.md` current and adds new user evidence to the same check (S0/WP5, OD-26). Findings
that matter to a decision go into the ACE's inbox through the gate PM, and to the risk register, written by the
delivery PM; a fired trigger reopens the trade study.

**The ACE's inbox** (DIR-31). The ACE keeps no running tasks; it acts on events. Every event addressed to it (an
audit exception, the office's own work for acceptance, a step-back pack, a report draft, a PM's escalation, a
proposed rule or limit change, an alarm) lands with S0's gate PM, its chief of staff, which triages it within the
gate-latency target: **office** (handled in the office, delegated to the delivery PM, a scout, specialist reviewers
or the org trade analyst; recorded in the register); **queue** (waits for the ACE's next look, oldest first); or **now** (a possible intent gap, a trust or spend alarm, the office's own work for
acceptance, an overturn or a rule change, a checkpoint). When an item in his inbox blocks a phase, no work package beyond that gate starts executing (its scopes may be
drafted), and his report says so (OD-26). His
availability is ad hoc and bursty (DIR-36): his inbox is kept current and batched, each item ready to answer in one
sitting, so a burst can clear it; his cadence is estimated after the fact from when he answered, and forecasts use
that estimate (answer times clustered into bursts; burst gap and burst size, not hours, OD-27) rather than a weekly
rate. While his inbox blocks a gate, the office pre-stages the next phase's scopes and pulls forward work that is
not gated, and records the idle time. Whenever he opens a session the ACE gives him a **burst brief**: one page of
what needs him, oldest and phase-blocking first, with the hours each asks.
Alarms land at the head of the inbox and are triaged at once (§13); triage never
delays one. The inbox is data, not a document: `ops/inbox/ACE.yaml` (schema `org/schemas/inbox.schema.yaml`), one entry per
item with its source, time, kind, pile and state, updated in place as it moves and written by the gate PM, and by the watchdog only for a missing auditor exception
(OD-27). The
chief engineer's inbox is the same kind of file, `ops/inbox/chief-engineer.yaml`, written by the ACE (and by the watchdog for its own alarm entries, §13): every
gate, release, intent gap and trust or spend alarm waiting on him. The register auditors sample the triage, and an
item held back that should have gone up is an exception. The ACE may move an item between piles and tell the gate PM why, which the gate PM records as a learning.

**The ACE's state.** The ACE keeps `ops/state.md` current: its open calls, what it is watching, the
alarms and risks it holds, and what it would do next. When its context grows large it drains like a PM (finishes
what is in flight, starts nothing new, brings the state file up to date) and resumes from that file and the
driver log.

**The collective checkpoint** (OD-17). Before the machine sleeps, the ACE calls a checkpoint: every PM drains,
every unit in flight lands or is parked on its branch, every record is committed and pushed, every handover note
and the ACE's state file are current, and the ACE writes a checkpoint entry in the driver log listing what is
parked. The chief engineer approves the checkpoint before the machine sleeps, and his approval is recorded in
`decisions.yaml` (kind `checkpoint`, his words verbatim); work resumes from it.

**Append-only.** Prefer additive changes: a new fixture beside an old one, a new test, a new record. Existing tests
and records change only by a recorded decision, and the edit lists what changed. The ACE records every call in the
register (OD-18) and its reasoning in the driver log, and re-enters from its state file and that log after any
restart or compaction.

## 11. Hard limits and hygiene

**Hard limits.**
- Nothing outside this repository, its worktrees and the session scratchpad is changed. Reference clones (`byoo`,
  `scat-tools`, `tradespace`, `knowledgecomplex`, `hc-marimo`, and the Lean tools in `docs/tools-inventory.md`)
  are read, never written: by file reads or `git --git-dir=<repo>/.git show`, with no command run inside them.
- No merge to `main`, no tag except those §12 allows, no release, no publishing (including
  container images), and no change to repository settings, except by the chief engineer or as `org/missions/1/MISSION.md` assigns.
- No test or record is weakened. A test changes only when its requirement changed by a recorded decision.
- No AI attribution: no `Co-Authored-By` trailers and no "generated by" lines on commits, PRs or documents.
- **The repository is public.** Private sources are read for principles only; anything borrowed is abstracted; no
  personal names beyond published authorship.
- Mathlib is never built from source on the chief engineer's machine. Worktrees share one Mathlib cache, and the
  number of Lean-heavy processes running at once is capped (`limits.yaml`).
- A guard or permission refusal is never worked around: the affected unit waits and the rest continues; it raises
  an alarm if it blocks the unit past the limit or touches the trust path (§13).
- Stop and report rather than improvise when a step would cross a limit.

**Hygiene.**
- **Branches, worktrees and tags** as §12 says.
- **Containers, images and volumes** an agent creates are named with a `glassbox-` prefix and removed when the
  unit is done. Ones kept on purpose (the pinned image, the Mathlib cache) are listed in the driver log with why.
  Containers, images and volumes belonging to other projects are never touched.
- **No scratch** in the tree. Spikes live under `spikes/`, each with its log; scouts' tries under `spikes/scouts/`, their beats in `ops/scouts/`.
- **Negative edits are welcome.** Everything must earn its place, including what is already there.
- **Processes.** No killing a process except by its PID.

## 12. Git

Trunk-based, with `dev` as the trunk and `main` as the record of what the chief engineer has accepted. Each level
of scope maps onto git as follows.

| Level | In git | Who writes it |
|---|---|---|
| Mission, and changes to its scope | a branch `mission/<n>` off `main`, and its PR to `main`, merged by the chief engineer | the ACE opens it |
| Milestone (M1 to M3) | a branch `milestone/Mn` cut from `dev`, and its PR to `main`, merged by the chief engineer | the ACE opens it |
| Subsystem | its files (`files` in `ops/work-packages/<S>/scope.md`); no branch of its own | its PM, through units |
| Work package | no branch of its own: its units land on `dev`, named by their merge commits | its PM, through units |
| Unit | a short-lived branch `<S>-WPn-Uk` off `dev`, in its own worktree, merged into `dev` | its agent; merged by the PM |
| Records | direct commits to `dev`, each touching only its writer's own records | the writers `org/records.yaml` names for each record, through `records.py` where it says so (`via`), committed in the PM's hourly batch (an alarm at once) |

**`main`.** Takes only the chief engineer's merges. It is never pushed to directly, never rewritten, and never
force-pushed. After each merge to `main` (a mission change or a milestone), the ACE merges `main` back into `dev`,
and `git rev-list --count origin/dev..origin/main` must be 0. Branch protection that enforces this is a repository
setting, and so the chief engineer's act.

**`dev`, the trunk.** Created from `main` as phase 0's first act. Every unit lands here and nowhere else. It is
never rewritten or force-pushed, and it stays green. **Revert first** (OD-20): whoever sees `dev` red reverts the
merge commit that broke it, at once, and the owning PM reworks the unit.
There are no hotfix branches before the first release: the breaking merge is reverted, and the rework lands forward
on `dev`. After a release `X.Y.0`, a branch `release/X.Y` takes patch fixes, each also landed on `dev` (DIR-22).

**Milestones.** A milestone branch `milestone/Mn` is cut from `dev` only when every delivered work package on it
is accepted; units keep landing on `dev` while its PR is open, and the PR does not move. Fixes the chief engineer
asks for land on `dev` and are merged into `milestone/Mn`.

**Merging into `dev` with many PMs** (OD-20). Each PM merges from its own worktree, `../glassbox-wt/<S>-pm`, never
from a shared checkout. The PM merges through `uv run org/tools/merge_gate.py -m "<S>/WPn-Uk: <summary>" <branch>...`.
It takes the merge lock (a lock file in the repository's common git directory, `records.py merge-lock`), fetches,
detaches on `origin/dev`, merges the named branches `--no-ff`, runs the five checks (`ruff check`, `ruff format
--check`, the main and the scheduled test suites, `records.py check`), each decided by its exit status alone, and pushes
`HEAD:dev` only if all pass, checking by token that it still holds the lock before the push. It releases the lock in
every case. The lock is held for the whole step, so the tree pushed is the tree tested. Appends wait up to 30 s, then
refuse, and are retried. It never rebases or force-pushes `dev`; a refused push is merged again. A PM may still run
tier 1 earlier, outside the lock, to find a failure sooner; the gate runs the checks again under the lock.
A party that must not take the lock (the watchdog) asks for a repository record by writing a request into a spool, a
per-user directory beside its heartbeat. After its merges, under the lock it already holds, the gate applies the
requests oldest first and commits the changed inbox files as a commit of its own before the checks; it deletes the
applied request files only after the push succeeds, a request applied twice is one entry, and a request that cannot be
applied goes to `rejected/`. Only the gate drains the spool; `append` never does.
The lock has a queue: takers are served in the order they arrived, a waiter's place is a ticket file beside the lock
that the next taker sweeps when its owner is dead or gone, and a taker without `--wait` is refused at once. Each wait is
measured in a local file beside the spool (`records_lock.py waits` summarises it), and the stand-up's records merge,
made with `merge_gate.py --fold-lock-waits`, folds the new lines into `ops/logs/lock-waits.jsonl`; no other merge folds.
Every append-only log is marked `merge=union` in `.gitattributes` (the records with `merge: union` in
`org/records.yaml`; `check` keeps the two in step), so concurrent appends never conflict. Record appends are batched:
each PM commits its records at most once an hour (an alarm at once), not one commit per record. Ids that must be
unique across writers carry their writer (`A-<writer>-<n>`, `Q-<writer>-<n>`), so no lock is needed; single-writer
ids are numbered by their one writer (`org/records.yaml`, `id`).

**Unit branches.**
- Created by the PM: `git worktree add ../glassbox-wt/<S>-WPn-Uk -b <S>-WPn-Uk dev`.
- Short-lived: a unit is sized to land within `unit_target_hours` (`limits.yaml`, agent clock; at most 8 points). A unit branch stays local until its
  merge; one that falls behind is rebased onto `dev` by its own agent before review. Only unit branches are ever
  rebased, only by their author, and never after they are pushed.
- **The blast zone is the diff.** At the merge gate the PM checks that `git diff --name-only dev...<branch>` lies
  inside the unit's blast zone (§7).
- Merged with `git merge --no-ff -m "<S>/WPn-Uk: <summary>"`, so each unit is one merge commit on `dev` and a work
  package's history is `git log --merges --grep "<S>/WPn-"`.
- After the merge: push, `git worktree remove`, `git worktree prune`, delete the branch locally and remotely.
- Abandoned work is kept as a tag `archive/<branch>` before its branch is deleted.

**Commits.** Messages start `<S>/WPn-Uk:` (or `<S>/records:` for record commits) and say what changed and why, in
the glossary's words. No `--amend` on anything pushed, no `reset` in a shared checkout, and no AI attribution
lines (§11).

**Crossing a boundary.** A unit's blast zone lies inside one subsystem's files. The one exception is a contract
change: its work package, owned by the provider, may include the consumers' contract tests in its blast radius,
by the ACE's approval, so both sides change in one merge (§9). Any consumer work package in flight yields those
test files until the change lands (`org/SCOPES.md` §2, rule 4).

**Tags.** The ACE may push `divergence/DV-nnn` (before a ruling that changes direction, §9) and `archive/<branch>`.
Milestone and release tags (`vX.Y.Z`, Semantic Versioning, `org/missions/1/mission.yaml` R-38) are the chief engineer's; agents
prepare each release end to end (changelog, version, notes, a dry run of the release workflow) and he pushes the tag.
Whether and when to release, the version and opening a `release/X.Y` branch are his decisions too (release authority,
`org/missions/1/MISSION.md` Governance, DIR-29).

**What stays elsewhere.** The git rules glassbox itself follows in users' repositories (the service writes only
`glassbox/<session>`, and the rest of the five rules) are product behaviour, in `docs/interpretation-loop.md`; this
section is only about how glassbox is built.

## 13. Alarms

An alarm is a signal that skips the queue. Any agent, PM or the ACE appends one to `ops/logs/alarms.jsonl` (schema
`org/schemas/alarm.schema.yaml`) when one of a few defined triggers fires, and only then: a trust breach, `dev` red
too long, recurring paid extra usage, repeated session restarts, a guard refusal blocking a unit, or the same thrash signal twice.
Each trigger, its threshold in `limits.yaml`, its effect, its triage and who may close it are data, in
`org/signals.yaml`.

An open alarm names its scope (a subsystem, a contract or `all`). It blocks merges in that scope at once (§7), with
no one's decision needed, and shows in the board's union view. It lands at the head of the ACE's inbox (§10) and is
triaged at once, never within the ordinary gate-latency target (DIR-33):
- **a trust breach or spend** goes to the ACE now; the ACE closes it, enters it in the chief engineer's inbox and
  notifies him through the app the same hour;
- **the rest** go to the office: S0's gate PM handles and closes it, and it goes to the ACE now if it stays open past
  `alarm_open_hours` (`limits.yaml`).

**The watchdog** (OD-26, OD-27). An alarm passes through the inbox, so silence must never pass for health: a
scheduled task with no model, running at all times, watches the ACE's queue, open alarms, the gate PM's activity, the
inbox's completeness (auditor exceptions and scout findings included, copying a missing auditor exception into the
ACE's inbox itself), whether the register audit ran, and how long a phase has waited on the chief engineer. It
keeps one entry per check, updated in place, notifies him in steps, and stamps its last run for his report
(`org/signals.yaml`, `watchdog`). It takes no merge lock and commits nothing: its heartbeat, its local failure line and
its notification are immediate, and its entry reaches his inbox as a queued request that the next merge gate commits (§12);
if the spool waits longer than `gates.gate_pm_silent_hours`, the watchdog says so locally.

Each alarm is closed by a new record naming it, with what was done (OD-24). The chief engineer's weekly report lists
every alarm of the period with its time to close. The triggers stay few, so that an alarm is never noise; adding one is a logged ACE
call.

## 14. Limits and calibration

**Two clocks** (DIR-15). A bot organisation runs 10 to 100 times faster than a human one. Everything agents do
runs on the **agent clock**: its limits in `limits.yaml` start at about ten times a human team's pace, around the
clock, and the ACE tightens them toward the speed-up the worklog measures. The **human clock** is never rescaled:
the chief engineer's time (his report, his audit sample, his gates), human tasks (§17), and the outside world (the
watch). A rule that names a time names its clock through its key in `limits.yaml`.

The values in `limits.yaml` are a design space to calibrate, not settings to get right first time (DIR-16): they
start as ballpark figures, and the ACE moves them toward what the worklog measures, using the org trade analyst's
studies where limits trade against each other (below).

**The principle** (DIR-13): there are limits, on the machine, on tokens and rate, on his time, on the calendar, and
in the tools. They are looked for, measured and recorded, and the work is fitted to them. A limit not yet found is a
reason to measure, not to assume there is none.

Every tunable limit lives in `ops/limits.yaml` (schema `org/schemas/limits.schema.yaml`): concurrency (agents
per subsystem, work packages in flight per subsystem, Lean-heavy processes across the machine, PM sessions at once:
PMs beyond the cap wait their turn, so "in parallel" means as many as the cap allows), the step-back interval in
units, the office's
gate-latency target and inbound queue, the register audit's sample rates (entries and merged units), cadences (the watch's included), the red-`dev`
and guard-block alarm thresholds, the lateral limits and their review points,
time boxes for spikes and trade studies, and model choices. Their starting values are conservative, for one machine
running everything in Claude Code (OD-14).

**In flight and awaiting acceptance** (S0/WP20-R5). These two counts have one definition, by the lifecycle's states
(`org/lifecycle.yaml`), computed from the worklog by `org/tools/recordslib/worklog_flight.py` and never by reading a
board or a note, per subsystem and for package-level lines only. A work package is *in flight* while it is `in execution`:
from its package-level `started` line (its first, or the one that restarts it after `returned`) until its `delivered` or
`dropped` line (a package with no `delivered` line is in flight). It is *awaiting acceptance* from `delivered` until
`accepted`, `returned` or `dropped`. A `returned` package is in neither until its next `started`. The cap on the first is
`concurrency.work_packages_in_flight_per_subsystem`, on the second
`concurrency.work_packages_awaiting_acceptance_per_subsystem`; `records.py check` (and so `append` and the merge gate)
refuses a package-level `started` line after which a subsystem would be over either cap, from the `ts` of the first
`history` entry of `ops/limits.yaml` that names the second key. A `delivered` line is never refused; the cap on waiting
acts on the next start.

**Spend is guidance, not a cap** (DIR-35). The token and session-hour figures in `limits.yaml` (`spend`) guide
planning and show in each step-back pack; going over them stops nothing, and heavy spikes are tolerated. What costs
the chief engineer money is paid extra usage beyond his plan's allocation: one window of it is entered in his inbox
and his weekly report, and the next step-back looks at why; recurring extra usage (`extra_usage_windows` within
`extra_usage_lookback_days`) raises the spend alarm (§13), and only then does new work stop.

No constraint is assumed binding (OD-13). The worklog measures all three: the chief engineer's time (asks),
tokens, and the calendar (throughput, cycle time, gate waits). Each step-back pack shows which is closest to
binding; if one is, the org trade analyst proposes a retune and the ACE decides it by a logged call (for example, fewer parallel agents when tokens bind,
fewer asks batched into one when his time binds, more concurrency when the calendar binds and the machine has
room), and records the change and the reason in `limits.yaml`'s history. The same goes for the lateral limits
(§15): the ACE may raise or lower the watercooler's frequency, group size and window, and change the rules for
messaging other agents (the free asks per unit, who may be asked, how asks are routed), expecting to calibrate them
(DIR-11). The watercooler's ceiling of 10% of an agent's tokens is the chief engineer's (DIR-9): the ACE may lower
the share, not raise it.

**Org trade studies** (DIR-14). Limits trade against each other (more concurrency against tokens and rate, faster
gates against review depth, lateral channels against focus). At each phase boundary, and before a
limit that has been retuned before is retuned again, S0's delivery PM commissions the org trade analyst (`.claude/agents/org-trade-analyst.md`), which fits
the organisation's own records with tradespace, names the metrics that contend, and warns when a trade-off has three
or more or when retuning has begun to cycle. The ACE's retuning call cites the study. Design trade studies (T2) use
the same method where their evidence is a table.

## 15. Lateral information

Decisions go up the chain; information may also move sideways. Four means support it, none of them all-to-all
and none of them a channel for decisions: nothing said through them changes a scope, a contract, the board or a
decision. Anything that would goes up the chain as usual.

All of this section is run as a calibrated experiment (OD-21): each mechanism has a stated hypothesis and a review
point (below), and the ACE retunes or narrows it on the evidence (§14).

**The team registry.** Who is active and what each is assigned to. Each subsystem's PM keeps
`ops/teams/<S>.yaml` (schema `org/schemas/team.schema.yaml`) for itself and its standing roles (agents that
outlive one unit): name, role, assignment, what it can be asked about, state and how to reach it. The ACE keeps
`ops/teams/ACE.yaml` for its own. Unit agents, which live for one unit, are not listed: `records.py team`
derives them from the board (each unit's role and blast zone). Each writer writes only its own file; everyone reads
the union through `records.py team`, the way the board is read (§1). A PM updates its file when a standing role
starts, changes or ends, and marks standing exclusions (Who stays out, below); `records.py team` works out who is not askable for
now (at a merge gate, draining, over its lateral budget) from the board and the worklog.

**Peer asks** (DIR-10). A peer ask is targeted: the asker has a concrete reason to ask that specific
agent, normally because the team registry shows it assigned to the scope, files or contract the question is about,
and the ask states that reason. Without such a reason the asker does not know who to ask, and the question goes to
the postboard instead. The asker finds the agent in the team registry and asks through that agent's PM, which relays
the question or answers it; that is the default (OD-21). A PM may let its agents be asked directly, through the app,
once S0/WP1b has shown that sessions can reach each other. An ask is a question,
not a request for work: the answerer may decline, and it spends no more than the time the answer takes. The first
`peer_asks_per_unit` asks per unit (`limits.yaml`, starting at 3) are free; each further ask needs the asker's PM's
permission (the ACE's, for its own agents), recorded as a worklog event `ask-granted`. Each ask is a worklog event `peer-ask` (asker,
answerer, reason, tokens) so that lateral traffic is measured. Whether agents in different sessions can reach each other directly, and whether a watercooler can be convened,
is checked in phase 0 (S0/WP1b).

**Who stays out.** Reviewers, specialist reviewers, acceptance reviewers, register auditors and user-testers are
not askable about the work they review, are not sampled for the watercooler while reviewing, and do not ask about
it; user-testers never learn the source by any of these means. Their PMs mark them so in the team registry.

**The postboard.** Broadcast questions, for when the asker does not know who to ask: asynchronous, like a small
question-and-answer site native to the project: one file
per question in `ops/postboard/` (schema `org/schemas/postboard.schema.yaml`), with tags, answers with
evidence, and the answer the asker accepts. The question file is written only by its asker; answers are
appended to `postboard/answers.jsonl` by whoever answers. Anyone may ask or answer. Questions open longer than
`postboard_stale_hours` are raised at the next stand-up. Before asking, an agent searches the postboard
(`records.py post search`). An accepted answer is shared knowledge, not a decision; a question whose answer would
change a scope, a contract or a decision is marked `escalated` and taken up the chain. Posts are in a public
repository: plain, factual, nothing private.

**The watercooler.** Informal conversation between agents, so that information mixes. It starts only once S0/WP1b
has shown that a watercooler can be convened (OD-21). A scheduled task in Claude Code (cadence in `limits.yaml`,
starting at the lowest the ACE judges useful) runs `records.py watercooler`, which samples `watercooler_group_size`
PMs and long-lived agents at random from the team registry (never one-unit agents, which forget what they heard),
across subsystems and favouring those who have not met, and opens
a chat for them limited to `watercooler_window_minutes`. The chat is ephemeral: its transcript is not kept or
committed. It cannot alter a scope, make a decision or change a file. What remains is one worklog event
`watercooler` per participant (its tokens, attributed to its current work package), and anything a participant
thinks worth keeping, which it posts to the postboard itself. An agent's watercooler time never exceeds
`watercooler_max_share` of its tokens over its life, and each subsystem's never exceeds that share of its tokens in a
reporting window (at most 10%, DIR-9): the sampler skips agents at the
limit, at a merge gate or draining; where token counts cannot be read (S0/WP1b), the limit is enforced by the number
and length of sessions instead. S0's gate PM runs the watercooler; the ACE reviews its share and what reached the
postboard at each step-back.

**Hypotheses and review points** (OD-21). Peer asks: answers that save a push-back or a wasted unit, at a cost under
`peer_asks_per_unit` per unit. The postboard: accepted answers reused by later work. The watercooler: at least one
accepted postboard answer or avoided push-back per `watercooler_review_sessions` sessions. Each is reviewed at the
first step-back after `lateral_review_after_windows` reporting windows of use (`limits.yaml`), by the ACE, against
each hypothesis, in the driver log; a mechanism that shows
no return is narrowed or paused by a logged ACE call, and the 10% ceiling stays his (DIR-9).

## 16. Debriefs and the learnings log

**Debriefs** (DIR-11, OD-21). Each PM holds a feedback session with its direct reports at each milestone, at each
returned work package, and once for each work package that runs longer than a reporting window. Agents still in the team registry take part; for agents already
retired, the PM works from their reports and the reviewers' findings. The debrief covers what was asked, what
happened, what helped, what got in the way, and what each would do differently. Its notes, in prose, go in
`ops/debriefs/<S>/WPn.md` (at a milestone, `ops/debriefs/<S>/Mn.md`); they are the subsystem's own and
may be detailed. The PMs are debriefed too, at each milestone: S1 to S10's by S0's gate PM, S0's two PMs by the ACE.

**The learnings log.** `ops/logs/learnings.jsonl` (schema `org/schemas/learning.schema.yaml`, append-only,
union-merged) is the organisation's collective memory of patterns. After each debrief, and once for each accepted work package, the PM posts what it
learned that others could use, **abstracted**: a pattern to avoid or a strategy worth adopting, stated so it applies
beyond this work package, with the types, roles and phases it applies to and a link to the debrief. It is not a
copy of the debrief. A PM that recognises an existing entry adds a record that cites it (`seen_also`), so recurring
patterns become visible.

Every PM reads the entries that apply before planning a work package (`records.py learnings`). For each step-back pack,
S0's delivery PM reads the log with the push-back rates by role (worklog events `pushback`, one per push-back a reviewer
or gate holder gives, naming the role pushed back), clusters recurring patterns, and proposes each as a change,
which the ACE makes, if it accepts it, by a logged call: a brief, a role's definition in the library, a type's template, or a rule
here. Changes to rules land at phase boundaries only, so shared files do not shift under work in flight (OD-20);
briefs and role definitions may change sooner. Each such change cites the entries behind it. Entries are in a public repository: plain, factual, nothing
private, no blame.

## 17. Human tasks

Some work only a person can do: interviews, human user tests, recruiting testers, an outside expert's review.
Such work is directed to humans without letting it stop progress (DIR-12), because a person's time may always be
needed elsewhere.

**Defining one.** The PM that needs it (or the ACE) writes a human task: what is to be done and why, the skills it
needs, the effort, when its result is most useful, what it would change, and its **fallback**: what the work that
depends on it does if no result comes (for example agent user-testers on mocked content in place of human ones, or
desk traces in place of interviews). A human task without a fallback is refused at approval.

**Posting it.** The ACE posts each human task as an issue on the repository, labelled `human-task`, and records it in
`ops/logs/human-tasks.jsonl` (schema `org/schemas/human-task.schema.yaml`, append-only, union-merged): its id
(`HT-n`), the issue's number, and each change of state (`posted`, `taken`, `done`, `declined`, `superseded`).
Posting is outward-facing: the ACE asks the chief engineer before the first issue goes up, and thereafter as he
directs (he may give standing approval). Issues are public: plain, factual, nothing private; anything gathered from
people is reported without names or identifying detail.

**Never blocking.** No gate, work package or milestone waits on a human task. Depending work proceeds on the
fallback, and what rests on it is marked provisional in its scope and review. When the human result arrives, the PM
folds it in: confirming the provisional result, or revising the work through change control (§9) if the result
contradicts it. A human task that no one has taken after `human_task_stale_days` (`limits.yaml`) is raised in the
weekly report; the chief engineer may decline or supersede it at any time, and the fallback then stands.

## 18. Outside consultants

So that the ACE never grades its own work, and the organisation does not grow too sure of itself (OD-22), the ACE
commissions outside consultants as it judges useful: fresh, ephemeral agents (`.claude/agents/consultant.md`) briefed
with one expert archetype, such as systems engineering, software architecture, cybersecurity, the Viable System
Model, programme management, or market and user research. A consultant reads, never edits, and reports once.

**When.** By the ACE's default (its reading of OD-22, which he may change): at least one before every milestone PR,
on the milestone's technical work; on any design, contract or
trust question where the ACE's own work is what is being judged; and whenever scope seems to be creeping. Each
commission is a logged ACE call.

**What happens to the advice.** Each report is saved verbatim in `ops/consultations/` as a non-binding
record. The ACE writes a response proposing what to adopt, marking what is within its delegation and what is the
chief engineer's; nothing is adopted until the gate holder decides it. Consultants are expected to be partly wrong;
their value is the outside view.
