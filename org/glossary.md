# The organisation's glossary

Words for how glassbox is built: the organisation, its rules and its records (`org/ORG.md`, `org/PROTOCOL.md`,
`org/SCOPES.md`, the mission in `org/missions/1/`, and `ops/`). They appear in the org documents and the work records,
never in user-facing content. Product vocabulary is in `docs/glossary.md`; where a word has a product meaning too
(unit, package), `docs/glossary.md` §15 has the conflict.

| Term | Meaning |
|---|---|
| **ACE** | the assistant to the chief engineer: the main session, which drives the mission and holds the gates he delegates, exercised by its office |
| **ACE state file** | `ops/state.md`: the ACE's open calls, watches, alarms, risks and next steps (`org/PROTOCOL.md` §10) |
| **ACE's inbox** | `ops/inbox/ACE.yaml`, data, not a document: where every event addressed to the ACE lands; S0's gate PM triages each into office, queue or now, so the ACE keeps no running tasks (`org/PROTOCOL.md` §10, DIR-31) |
| **agent library** | the roles agents are provisioned from, one definition each in `.claude/agents/` (`org/ORG.md`, The workforce) |
| **alarm** | a signal on a few defined triggers that blocks merges in its scope at once and lands at the head of the ACE's inbox: a trust breach or spend goes to the ACE, which tells the chief engineer the same hour; the rest the office closes, and he sees them in his weekly report (`org/PROTOCOL.md` §13, DIR-33) |
| **blast radius** | the files a work package owns, and nothing else |
| **blast zone** | the files one unit may write: part of its work package's blast radius |
| **board** | the union of every subsystem's `board.yaml`: work packages and units, states, blast zones and dependencies; each PM writes only its own and reads all (`org/PROTOCOL.md` §1) |
| **burnup** | a chart of accepted work against total scope over time, so scope growth shows |
| **capability map** | the record of which subsystem owns each capability, one owner each (`docs/design/capability-map.yaml`) |
| **channel** | the PMs' shared, append-only message log, `ops/logs/channel.jsonl` (`org/ORG.md`) |
| **chief engineer** | the accountable supervisor; final design authority; approves the mission and merges milestones |
| **collective checkpoint** | every session wound down, records committed and parked work listed, approved by the chief engineer before the machine sleeps (`org/PROTOCOL.md` §10) |
| **consultant** | an ephemeral outside expert agent the ACE commissions, one archetype per brief; reports once, non-binding (`org/PROTOCOL.md` §18) |
| **contract fake** | the stand-in a provider ships with its interface contract, which every consumer tests against |
| **custom-code ledger** | the record of every piece of glassbox's own code: what it buys, why no ecosystem option suffices, its size, what breaks on a bump |
| **debrief** | a PM's feedback session with its direct reports at each milestone, each returned work package, and once for one longer than a reporting window (`org/PROTOCOL.md` §16) |
| **delivery record** | `ops/records/<S>/WPn.yaml`: what a work package delivered, accepted or not: its commits, files, the CI run, the acceptance review item by item, and the verdict with who decided; the one place acceptance is recorded (`org/PROTOCOL.md` §1, §8) |
| **divergence tag** | `divergence/DV-nnn`, pushed by the ACE before a ruling that changes direction (`org/PROTOCOL.md` §9, §12) |
| **drain** | finishing what is in flight, starting nothing new and bringing the handover or state file up to date |
| **driver log** | the ACE's append-only log of calls and step-backs (`ops/driver-log.md`); unrelated to the internals' **driver** |
| **gate holder** | whoever holds a given approval or acceptance: the chief engineer, the office of the ACE, the ACE (for S0's work), or a PM under the risk tier (`org/ORG.md`, the protocols table; `org/PROTOCOL.md` §4) |
| **gate latency** | the wait at a gate, from `scoped` to `approved` or `delivered` to `accepted`, read from the worklog |
| **human task** | work only a person can do, posted as a `human-task` issue with a fallback; nothing waits on it (`org/PROTOCOL.md` §17) |
| **intent gap** | a question the mission, the **[owner]** statements and his recorded decisions don't settle, and that changes what is built (`org/missions/1/MISSION.md`, Governance) |
| **learnings log** | `ops/logs/learnings.jsonl`: abstract patterns to avoid and strategies to adopt, posted by PMs after debriefs (`org/PROTOCOL.md` §16) |
| **level of scope** | mission, subsystem or work package (`org/SCOPES.md` §1) |
| **limit cycle** | retuning that swings back and forth across a trade-off instead of settling on it; the org trade analyst watches for it (`org/PROTOCOL.md` §14) |
| **limits** | `ops/limits.yaml`: every tunable limit, retuned when a constraint binds (`org/PROTOCOL.md` §14) |
| **merge gate** | the PM's checks before a unit is merged into `dev` (`org/PROTOCOL.md` §7) |
| **merge queue** | merges into `dev` taken one at a time under a lock (`org/PROTOCOL.md` §12) |
| **milestone** | M1 to M3: a PR from `dev` to `main` that the chief engineer merges |
| **office of the ACE** | S0: the team directly supporting the ACE, run by its gate PM and its delivery PM; approves scopes and accepts work on the ACE's authority, keeps the shared files, convenes the PM sync, and does phase 0, 1 and 5 mission-wide work |
| **outside watch** | the check, at the `watch` cadence, of upstream releases (by the scout on the Lean 4 ecosystem beat) and user evidence (by the scout on the user and market evidence beat, OD-26) against trade studies' reversal triggers (`org/PROTOCOL.md` §10) |
| **peer ask** | a targeted question from one agent to a specific other agent, for a stated reason such as its assigned scope; `peer_asks_per_unit` free (starting at 3), more with the PM's permission; not a request for work, and not the core **Ask** or the worklog's `ask` (`org/PROTOCOL.md` §15) |
| **PM** | a subsystem's project manager (scrum master): its own session, running that subsystem's work packages |
| **points** | estimated and realized effort per unit, on the scale 1, 2, 3, 5, 8 |
| **postboard** | broadcast questions, for when the asker does not know who to ask; asynchronous questions and answers, one YAML file per question in `ops/postboard/` (`org/PROTOCOL.md` §15) |
| **push-back** | a refusal with checkable items, by a reviewer or the PM at the merge gate, or a gate holder at acceptance; logged as a worklog `pushback` |
| **records tool** | `org/tools/records.py`: the one way to read and write structured work records, each checked against its schema in `org/schemas/` (`org/PROTOCOL.md` §1) |
| **register** | `ops/logs/register.jsonl`: the append-only log (acceptance by pointer to the delivery record) of every gate decision made on the ACE's authority (by the office, the ACE or a PM under the risk tier), the ACE's calls and audit exceptions; audited by register auditors (`org/ORG.md`) |
| **register auditor** | a fresh agent that reruns the evidence behind register entries and reports exceptions only (`.claude/agents/register-auditor.md`) |
| **rehearsal review** | the ACE's full review, as the chief engineer would do it, before any review he is asked for |
| **reporting window** | the agent clock's window (one day to start) for step-backs, debriefs and the burnup; his report sums them weekly; not a sprint |
| **risk register** | `ops/risks.yaml`: open risks with owner, likelihood, impact, trigger and response (`org/PROTOCOL.md` §10) |
| **risk tier** | a PM's approval of its own low-risk work package, audited afterwards (`org/PROTOCOL.md` §4; `self_approval` in `org/gates.yaml`) |
| **scout** | a standing role in the office of the ACE: keeps a beat current in `ops/scouts/<beat>.md` (first, the Lean 4 ecosystem) and, as the "just let me try it" agent, tries untried assumptions thinly within `scout_hours`, logging them under `spikes/scouts/`; never merged or cited as acceptance evidence (`org/PROTOCOL.md` §7, §10; DIR-28, DIR-30) |
| **specialist reviewer** | the reviewer a work package type pairs with at approval and acceptance (`org/work-package-types.yaml`) |
| **spike** | a throwaway experiment that gets the evidence a call needs (type T1) |
| **step-back** | the ACE's periodic look at the whole system, recorded in the driver log (`org/PROTOCOL.md` §10) |
| **step-back pack** | what S0's delivery PM assembles for each step-back: burnup and forecast, the constraint closest to binding, thrash signals, learnings clusters and proposed limit changes (`org/PROTOCOL.md` §10, DIR-31) |
| **subsystem** | a part of the system with its own scope and tests, coupled to others only through interface contracts: S0 to S10, each with its own PM |
| **sync** | the PMs' recurring coordination: an asynchronous stand-up every few hours and a round each reporting window, convened by S0's gate PM |
| **team registry** | the union of each subsystem's `ops/teams/<S>.yaml` and the ACE's `ops/teams/ACE.yaml`: PMs and standing roles and what each is assigned to, with unit agents derived from the board (`org/PROTOCOL.md` §15); not the register |
| **team template** | the roles a work package type calls for; the PM provisions a team from it |
| **the PMs' channel** | see **channel**; always so qualified in work records, since the core's "channel" is the one channel every user shares |
| **thrash signal** | a sign that teams are working against each other (`org/SCOPES.md` §2, rule 8); the same one twice raises an alarm |
| **thrashing** | teams undoing or waiting on each other's work: duplicated capabilities, shared files, moving contracts (`org/SCOPES.md` §2) |
| **trace** | each scope requirement's link up to a mission requirement and goal, assembled by `records.py trace` |
| **trade study** | a recorded choice, by the decision rule, of something hard to undo (type T2) |
| **tradespace** | DSG's published package that learns which metrics trade, and how many contend, from a table of evaluated designs or observed cases; used by both trade analysts (DIR-14) |
| **trunk** | `dev`, where every unit lands (`org/PROTOCOL.md` §12) |
| **two clocks** | the agent clock, rescaled for a bot organisation's speed, and the human clock, never rescaled (`org/PROTOCOL.md` §14) |
| **unit** | the smallest piece of a work package: one tight task, one blast zone, estimated points |
| **walking skeleton** | the throwaway end-to-end run of the smoke claim through minimal real components, before M1 (D-13) |
| **watchdog** | the scheduled check that uses no model: it writes straight to the chief engineer's inbox when the ACE's queue, an alarm, the gate PM, the inbox's completeness or the register audit goes stale, or a phase has waited on him too long; it runs at all times and shows its last run (`org/signals.yaml`, OD-26, OD-27) |
| **watercooler** | a scheduled, time-boxed, ephemeral chat between PMs and long-lived agents sampled at random; at most 10% of an agent's tokens (`org/PROTOCOL.md` §15) |
| **work package** | a gated chunk of work with its own scope of work; always written in full, never "package" alone |
| **work package type** | one of T1 to T11 (`org/SCOPES.md` §3): sets what the scope must contain, how it is verified and validated, and its team template |
| **worklog** | the append-only record of work package and unit events, with estimates, cost and asks, from which burnup charts, throughput, cycle time and forecasts are drawn (`org/PROTOCOL.md` §10) |
