# How the team runs

This follows the organisation DSG has used before. Tradespace set it up
(`DynamicalSystemsGroup/tradespace`, `work-packages/PM-BRIEF.md`). scat-tools made it leaner
(`scat-tools/ORG.md`). byoo made it explicit (`byoo/ORG.md`). glassbox takes byoo's chain and
scat-tools' gates and checks, and adds what a Lean-backed service needs.

`org/missions/1/MISSION.md` says what is built; this file says who builds it and who answers for what; `org/SCOPES.md` says how work
is cut into scopes and typed; `org/PROTOCOL.md` says how it is approved, staffed, executed, accepted and merged. Each protocol is run by one role and gated by
another (the protocols table below).

## The chain

- **The chief engineer** interfaces with the **ACE**, and only with the ACE.
- **The office of the ACE** (S0) is the team directly supporting the ACE, run by two PMs of its own: a gate PM and a
  delivery PM (OD-20).
- **A PM for each subsystem** (S1 to S10).
- **Each PM provisions its own team** of agents to deliver the scopes it owns.

The PMs work together: they maintain the board and a clean git state per `org/PROTOCOL.md`, and negotiate scopes and
contracts with each other and with the ACE's office (How the PMs work together, below). In agile terms, the chief
engineer is the product owner, the ACE the product manager, the PMs the scrum masters, and the agents the teams.

**Authority and escalation.** The office of the ACE approves scopes and accepts work on the ACE's authority.
Wherever these documents give a gate to the ACE, its office exercises it, except for the office's own work, which
goes to the ACE itself. The office escalates to the ACE what it cannot stand behind; the ACE escalates to the chief
engineer intent gaps (`org/missions/1/MISSION.md`, Governance) and anything outward-facing (Who answers what, below).

**The ACE answers for its office.** Everything the office approves or accepts is the ACE's responsibility, so the
ACE tracks it all:
- **The register.** `ops/logs/register.jsonl`, append-only and union-merged, holds every gate decision:
  approvals, acceptances, returns, contract decisions, team additions, overturns, the ACE's calls and audit
  exceptions, each with time, subsystem, work package, decision, `by` (office, ACE, PM or auditor), the reviewers,
  evidence links and a note.
- **Audit by agents.** At the `register_audit` cadence while work is moving (`ops/limits.yaml`), a scheduled task
  (neither the office, which would be auditing itself, nor the ACE, which keeps no running tasks) dispatches fresh register auditors (`.claude/agents/register-auditor.md`). They rerun the evidence of every
  register entry that touches the trust model and of every PM self-approval of S0 (`org/PROTOCOL.md` §4); of a sample
  of contract, scope and other entries; and of a sample of units merged that day, rerunning the merge gate's checks
  (the rates are in `ops/limits.yaml`, OD-20). It also dispatches the auditors for every S1 to S10 PM self-approval, so the gate PM never dispatches its own
  audit (OD-26). They also sample the gate PM's triage of the ACE's inbox (below) for anything held back that should
  have gone up, any settled call that new evidence (the scouts' beats among it) contradicts, and every rule change to
  `org/*.yaml`, checked against its schema and diff. They report exceptions only; each reaches the ACE as an event, and the
  ACE acts on it; it does not re-review entries itself.
- **The ACE's own calls.** Every call the ACE decides without escalating is a register entry (`decision: call`,
  `by: ACE`, with why it is not an intent gap), so the chief engineer can audit what was not escalated (OD-18;
  `records.py sample`). Every rule change the ACE makes is always in his sample (OD-20).
- **Overturning.** A decision the ACE does not stand behind is taken back by an `overturned` register entry naming
  it, listed in the weekly report, and a logged call in the driver log, with
  a `divergence/` tag where it changes direction (`org/PROTOCOL.md` §9), and the office reworks it.
- **Reporting.** The register feeds the ACE's status reports to the chief engineer.

**The ACE runs on events, not schedules** (DIR-31). The ACE owns no scheduled or recurring work, so it cannot be
locked up by it. Everything addressed to it goes first to S0's gate PM, its chief of staff, which triages each item
(`org/PROTOCOL.md` §10, The ACE's inbox): the office handles it (passed to the delivery PM, a scout, reviewers or the
org trade analyst, and seen by the ACE in the register); it waits in the ACE's queue for its next look, oldest
first; or it goes to the ACE now. Only these go now: a possible intent gap, a trust or spend alarm, the office's own
work for acceptance, an overturn or a rule change, and a checkpoint. The recurring work that used to be the ACE's is
done by others and reaches it as an event: register audits by a scheduled task, the step-back pack and the weekly
report's draft by S0's delivery PM, limit proposals by the org trade analyst. This is how the ACE keeps the chief
engineer's attention for what only he can do, applied to the ACE itself.

**Alarms skip the queue, not the inbox** (DIR-33). Any agent may raise an alarm (`ops/logs/alarms.jsonl`,
`org/PROTOCOL.md` §13) on a few defined triggers, such as a breach of a trust boundary. It blocks merges in its scope
at once, without waiting for anyone, and lands at the head of the ACE's inbox, triaged at once: a trust breach or
spend goes to the ACE now, and the ACE notifies the chief engineer the same hour; the rest the gate PM handles and
closes, going to the ACE if one stays open past `alarm_open_hours`, and they reach the chief engineer in his weekly
report.

| Role | Who | Model |
|---|---|---|
| **Chief engineer** (the supervisor, accountable; the product owner) | `mzargham` | — |
| **ACE** (assistant to the chief engineer; the product manager) | The main Claude session | the main session's model |
| **Office of the ACE** (S0) | Its **gate PM** (its own session), which dispatches parallel reviewer sessions for each gate rather than reviewing serially (gate-latency target in `ops/limits.yaml`), and the team it provisions: by default a scope writer, the systems architect, the build engineer, acceptance reviewers, and the specialist reviewers (architecture, trust, code, the vocabulary reviewer for documents). It approves scopes and accepts work on the ACE's authority, records every such decision in the register for the ACE, keeps the shared files, convenes the PM sync. As the ACE's chief of staff it triages everything addressed to the ACE (DIR-31). It runs on Opus 5.5 at medium effort, with a bounded stance (DIR-32). A second S0 session, the **delivery PM**, does S0's own work packages (the mission-wide work
of phases 0, 1 and 5), user evidence, the walking skeleton and the risk register, assembles the step-back pack and
drafts the weekly report (DIR-31), and receives the outside watch's findings, so gate load cannot starve it (OD-20). The office keeps **standing scouts** (DIR-28, DIR-30): persistent
roles, each with a beat it keeps current and run-ahead tries for anyone who asks ("just let me try it"); the beats
are the Lean 4 ecosystem and user and market evidence (OD-26), which together carry the outside watch (`org/PROTOCOL.md` §7, §10) | the gate PM Opus 5.5 at medium effort (DIR-32); the delivery PM Sonnet; agents as their definitions say |
| **Subsystem PMs** (scrum masters, one per subsystem, S1 to S10) | Each its own session in the app, following `.claude/agents/pm.md` and its subsystem's scope. The ACE starts each one, new or replacement, without the chief engineer's click (OD-15). A PM is replaced by a fresh session when its context grows large and at each phase boundary. A PM being replaced drains: it finishes the units in flight, starts nothing new, and leaves `ops/briefs/<subsystem>-handover.md` current. PMs talk to each other directly (below) | Sonnet |
| **Activity-specific agents** | Fresh subagents the PM provisions per unit from the library (The workforce, below), each bound to one task and one blast zone | as each role's definition says (`org/PROTOCOL.md` §5) |

## The workforce

Agents are provisioned from a library of roles, each defined in `.claude/agents/<role>.md`: its expertise, its
stance, what good looks like, what it reads, and its model. The PM forms each work package's team from its type's
template (`org/SCOPES.md` §3 and `org/PROTOCOL.md` §5). The roles are bounded by the mission: a role outside it is refused, and a role
the mission needs but the library lacks is added by a logged ACE call (`org/PROTOCOL.md` §9).

| Role | Definition | Does |
|---|---|---|
| PM | `pm.md` | runs one subsystem: scopes, plans, provisions teams, runs the merge gate, keeps the board. Its own session, started by the ACE; never spawned as a subagent |
| Scope writer | `scope-writer.md` | drafts a work package's scope of work from the template, with its trace and team |
| Researcher | `researcher.md` | reads the ecosystem, reference implementations and literature; gathers evidence |
| Scout | `scout.md` | for the office, a standing role: keeps a beat current (the Lean 4 ecosystem, or user and market evidence: together, the outside watch) and runs ahead to try things thinly, so scopes and contracts are not over- or misspecified (DIR-28, DIR-30) |
| Trade analyst (product) | `trade-analyst.md` | weighs design options by the decision rule and, from data, by tradespace; records the choice |
| Org trade analyst | `org-trade-analyst.md` | for the ACE: quantitative trade studies of how the organisation is run, with tradespace; warns of limit cycles |
| Systems architect | `systems-architect.md` | subsystem decomposition, capability map, interface contracts, integration test plan |
| Rust developer | `rust-developer.md` | the orchestration runtime, the MCP server, the drivers, `verify` |
| Lean engineer | `lean-engineer.md` | Lean projects, claims and fixtures; the sparing metaprogramming the ledger allows |
| Python developer | `python-developer.md` | the interpretive runtime, reflection targets, domain modules' readers |
| Domain modeller | `domain-modeller.md` | a domain's mathematics, as Lean claims and Python readers (optimization, dynamical systems, topology; DSG's client domains as stretch: control theory, game theory, market design, machine-learning systems with humans in the loop) |
| Test engineer | `test-engineer.md` | contract tests, providers' fakes, integration tests, end-to-end runs |
| Trust auditor | `trust-auditor.md` | adversarial checks of B1 to B13; planted failures |
| Build engineer | `build-engineer.md` | CI, pins, the image, the rebuild script, the worklog tools |
| Technical writer | `technical-writer.md` | documents, front doors, user-test reports |
| Vocabulary reviewer | `vocabulary-reviewer.md` | documents and words: namespaces, references, truth to what is built, readability |
| User tester | `user-tester.md` | plays a user (U1 to U4) in a context (C1 to C8) through an MCP client only |
| Reviewer | `reviewer.md` | reviews a unit fresh by running the checks and the thing |
| Acceptance reviewer | `acceptance-reviewer.md` | reviews a delivered work package against its scope, item by item |
| Architecture reviewer | `architecture-reviewer.md` | for the office: subsystem scopes, the capability map, contracts, trade studies |
| Trust reviewer | `trust-reviewer.md` | for the office: Lean work and anything touching B1 to B13 |
| Code reviewer | `code-reviewer.md` | for the office: Rust and Python code, tests, dependencies |
| Register auditor | `register-auditor.md` | for the ACE: reruns the evidence behind register entries and reports exceptions only |
| Consultant | `consultant.md` | for the ACE: an ephemeral outside expert, one archetype per brief, non-binding (`org/PROTOCOL.md` §18) |

Each role's model and tools are in its definition's front matter; which types use it, and as what, is in
`org/work-package-types.yaml` (team templates and specialist reviewers). Neither is repeated here.

## The protocols and who runs them

This table is the overview. Who holds each gate, who exercises it, who reviews and what is checked is data, in
`org/gates.yaml`, which `records.py check` reads; where the two differ, `org/gates.yaml` wins and the table is fixed.

| Protocol (skill) | Run by | Gate held by | Record |
|---|---|---|---|
| **The mission** (`scope-of-work`, at mission level) | the ACE, drawing the content from the chief engineer | **the chief engineer**: he approves the mission and every amendment | as `org/missions/1/MISSION.md`'s header says |
| **Breakdown** (`work-breakdown`): the phases and the ordered work packages | the ACE for the phases and the subsystems; each subsystem's PM for its work packages | the chief engineer for the phases and subsystems (in `org/missions/1/MISSION.md`); **the office of the ACE**, on its authority, for each subsystem's work packages (the PM for low-risk ones, `org/PROTOCOL.md` §4), revised at each acceptance | `org/missions/1/MISSION.md`, `org/missions/1/mission.yaml`; `ops/work-packages/<S>/plan.yaml` |
| **Work package types** (`org/SCOPES.md` §3): which type each work package is, and its team template | the PM proposes; the scope writer drafts | **the office of the ACE**, on its authority, at approval | the scope |
| **Scope** (`scope-of-work`): a subsystem's scope, and each work package's, with its blast radius | the subsystem's PM, through the scope writer; checked against the scope rules (`org/SCOPES.md` §4) | **the chief engineer** for each subsystem's initial scope (at M1); after that **the office of the ACE**, on its authority, under the delegation in `org/missions/1/MISSION.md` (Governance, OD-7), after checking it against the capability map and the trace to the mission; a low-risk work package by its PM (`org/PROTOCOL.md` §4) | `ops/work-packages/<S>/` |
| **Provisioning** (`org/PROTOCOL.md` §5): forming a work package's team from the library | the PM, from the type's template | **the office of the ACE**, on its authority, for any role beyond the template | the scope; the board |
| **Interface contracts**: what each subsystem provides to the others | the PMs concerned negotiate them directly | **the office of the ACE**, on its authority, decides each contract and each change | `docs/design/contracts/`; the register |
| **Execution** (`work-execution`; `org/PROTOCOL.md` §7): the inner loop | each subsystem's PM, splitting work packages into units; activity-specific agents building them; fresh reviewers checking them | that PM's merge gate into `dev` | `ops/work-packages/<S>/board.yaml`; commits on `dev` |
| **Acceptance** (`work-acceptance`; `org/PROTOCOL.md` §8): a work package or a subsystem against its scope and contract tests | the office of the ACE, with a fresh acceptance reviewer (never the context that built the work) | **the office of the ACE**, on its authority, for work packages and subsystems; **the chief engineer** for milestones, by merging the milestone PR from `dev` to `main` | `ops/records/<S>/WPn.yaml`; the register; the merge |
| **Integration**: the subsystems tested together | the integration subsystem's PM (S10) | **the office of the ACE**, on its authority | the integration suite; its review |
| **Release** (`org/PROTOCOL.md` §12, Tags; `org/missions/1/MISSION.md`, Governance): whether and when to release, the version, `release/X.Y` branches, tags and publishing | the ACE recommends, with its rehearsal review and the exit report; S0's agents prepare and dry-run the release | **the chief engineer**: he decides, pushes the tag and publishes (DIR-29) | the release PR; the tag; `ops/decisions.yaml` |
| **The decision loop** (`org/PROTOCOL.md` §9): every question to a gate holder | whoever holds the question | the gate holder asked | `ops/decisions.yaml`, answers quoted verbatim |

## How the PMs work together

The PMs (the office's two and the subsystems') are one team of peers, with S0's gate PM convening.
- **The board** is the union of the subsystems' boards (`org/PROTOCOL.md` §1). Each PM writes only its own and reads
  all of them, so dependencies and conflicts across subsystems are visible to every PM. At each sync the office's
  PM runs the union view and raises what it shows.
- **A clean git state.** Together they keep `dev` green and tidy per `org/PROTOCOL.md` §11 and §12: no stray branches
  or worktrees, `main` merged back after each milestone. A PM that sees another's mess says so in the channel; the
  owner fixes it.
- **Negotiation.** PMs negotiate scopes and interface contracts directly with each other and with the office. What
  they agree goes to the office for approval on the ACE's authority; what they cannot agree goes to the office,
  then the ACE.
- **The PMs' channel.** One shared channel for the PMs and the office: `ops/logs/channel.jsonl`, append-only, one
  JSON record per post (time, from, to or `all`, topic, text, links), merged with `merge=union`. Posts are work
  records in a public repository: plain, factual, no private information. PMs may also message each other
  directly through the app; anything agreed there is posted to the channel.
- **The sync.** A recurring sync, convened by S0's gate PM and woken by scheduled tasks in Claude Code (OD-17;
  cadence in `ops/limits.yaml`):
  - **each stand-up** (`standup` in `limits.yaml`), asynchronous: each active PM posts a stand-up to the channel (done, next, blocked, contract or scope
    questions);
  - **each reporting window's end** (a day on the agent clock): a live round in the channel, covering the board, the burnup, git
    state, open negotiations, cross-team blockers and thrash signals (`org/SCOPES.md` §2, rule 8). S0's gate PM
    posts the minutes and takes anything needing a decision to the office's gate or to the ACE.

**Information moves sideways too** (DIR-9 to DIR-11). Decisions go up the chain; questions and knowledge may cross
it, without everyone talking to everyone: the **team registry** (who is active on what), **peer asks** (a targeted
question to a specific agent, for a stated reason), the **postboard** (broadcast questions) and the **watercooler**
(brief, sampled, informal chats, at most 10% of any agent's tokens). None of them changes a scope, a contract or a
decision. The rules, and what the ACE may tune, are in `org/PROTOCOL.md` §15.

**Learning together** (DIR-11, OD-21). Each PM debriefs its direct reports at each milestone, each returned work
package and each long one, and posts abstract lessons (one line for each accepted work package) to the collective learnings log, which every PM reads before planning
and S0's delivery PM mines for patterns for each step-back pack (`org/PROTOCOL.md` §16).

## Who answers what

- **Activity-specific agents** decide how their task is done inside its brief. They do not leave the brief
  without the PM's approval.
- **A subsystem's PM** decides how a unit is built inside its subsystem's scope, the order of its units, which
  agent owns which files and which roles staff its team, fixes to defects against a stated requirement, and
  procedural merge conflicts. It approves its own low-risk work packages under the risk tier (`org/PROTOCOL.md` §4), each audited afterwards. It
  negotiates scopes and contracts with the other PMs and the office; it never
  changes another subsystem's files or a contract on its own.
- **The office of the ACE** approves scopes, contracts and team additions, and accepts work packages and
  subsystems, on the ACE's authority, logging each decision. Its own work goes to the ACE, which briefs fresh reviewers for it and records its decisions in the register with
  `by: ACE`.
- **The ACE** decides everything else inside the approved mission, and records each call in the register
  (`decision: call`, with why it is not an intent gap) for the chief engineer's audit (OD-18), with its reasoning in
  `ops/driver-log.md`. That includes:
  - details a scope leaves open;
  - conflicts between work packages;
  - dependencies: `Cargo.toml` and `Cargo.lock`, `pyproject.toml` and `uv.lock`, `lean-toolchain` and
    `lake-manifest.json` are the ACE's;
  - whether a problem is a defect or a question about the bar;
  - design and trade-study outcomes;
  - spikes, where evidence is missing.
- **The chief engineer** decides the mission and any change to its scope, approves each subsystem's initial scope
  (OD-7), accepts each milestone by merging its PR, and holds release authority: whether and when to release, the
  version, release branches, tags and all publishing (DIR-29).
  Before then he hears only **intent gaps** (defined in `org/missions/1/MISSION.md`, Governance), one at a time, with what was
  tried, plain options and a recommendation.

Before asking him for any review, the ACE runs a full rehearsal review first (`org/missions/1/MISSION.md`, Governance).

The ACE also goes to him with:
- any finding about the mathematics or the trust model that changes what glassbox promises: a claim Lean
  proves that does not mean what the docs say, a reflection that cannot be made faithful, a boundary (B1 to B13)
  that cannot be kept as written;
- anything outward-facing.

**Work for humans** (DIR-12, `org/PROTOCOL.md` §17). Work only a person can do, such as interviews or human user tests,
is posted as a `human-task` issue on the repository with a fallback. Nothing waits on it: the work proceeds on the
fallback and folds in the human result whenever it comes.

**The ACE preserves the system architecture**: one owner per capability (`org/missions/1/MISSION.md`, Subsystems), enforced at
every scope approval and acceptance. It keeps the subsystems negotiating their contracts and keeping to them, and
resolves conflicts between them. Two subsystems never build the same thing.

**Escalation** (his words, from tradespace): "don't just stop and complain to me. interrogate and resolve if
possible, escalate to me only once there is no path forward that you can stand behind." This holds at every level.
Find the cause, fix what can be stood behind, and record it. Escalate with what was tried and the options left,
not the bare problem.

**Keep moving while he is away.** Everything continues except what is his: changes to the mission's scope (OD-16),
the milestone merges, the initial subsystem scopes, releases (DIR-29) and anything outward-facing (OD-19). Work that depends on one of
those waits; everything else continues. Nothing waits on the chief engineer that the ACE can decide and log; questions for him queue, one at a
time, while the rest of the work continues. Before the machine sleeps, every session winds down into a collective
checkpoint he approves (OD-17, `org/PROTOCOL.md` §10).

**After the mission.** The roles that own glassbox once Mission 1's PMs are retired (toolchain bumps, the
custom-code ledger, the trust model, each subsystem's code) are defined as roles in D-14; who fills them is decided
later (OD-12).
