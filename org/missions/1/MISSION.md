# Mission 1: glassbox v1

| | |
|---|---|
| **Status** | DRAFT. Approval is by the record named below, never by editing this line. |
| **Supervisor (accountable)** | `mzargham`, the chief engineer: final design authority. He approves this mission and every amendment, and accepts the delivery. |
| **ACE** | The main Claude session: runs the breakdown, approves revisions of subsystem scopes and every work package scope (except the low-risk ones a PM approves, `org/PROTOCOL.md` §4), decides interface contracts, and accepts work packages and subsystems under the delegation in Governance (OD-7), all exercised by its office (S0), whose own work comes to the ACE itself; his interface (`org/ORG.md`). |
| **Records** | Approval: his merge of the PR that adds this mission, `org/ORG.md`, `org/SCOPES.md`, `org/PROTOCOL.md` and the agent library to `main`, after the ACE has walked him through it and any ripple effects of iterations on the machine on the repository's state are resolved. Acceptance: his merge of each milestone PR from `dev` to `main`; the delivery is accepted by his merge at M3. Decision records: `ops/decisions.yaml`, posted to the PR thread. Structured content: `org/missions/1/mission.yaml`. |
| **Home** | `DynamicalSystemsGroup/glassbox` (public, Apache-2.0). Work on `dev`; merged to `main` by him at each milestone. |
| **Inputs** | The four context documents: `docs/users.md`, `docs/interpretation-loop.md`, `docs/glossary.md`, `docs/tools-inventory.md`. The spikes and their logs: `spikes/spike1` (its README) to `spikes/spike5`. The organisation: `org/ORG.md`, with its agent library in `.claude/agents/`. How work is cut: `org/SCOPES.md`. How it moves: `org/PROTOCOL.md`. The chief engineer's skills: `work-breakdown`, `scope-of-work`, `work-execution`, `work-acceptance`, and the decision loop. |

## Intent

glassbox gives scientists and engineers the superpowers of Lean while keeping them in their natural headspace:
Lean draws the formally correct line; glassbox turns it into directions a person can follow, explore and reuse. It
is an **interactive theorem interpreter**: not a prover itself, it depends on and leverages a trusted theorem
prover, Lean 4 (`docs/users.md` §1; DIR-23).

The context documents settle *what* glassbox is: the users and their goals, the interpretation loop and its
boundaries, the vocabulary, and the building blocks. The spikes show the riskiest claims hold. Mission 1 builds v1,
released as glassbox **0.1.0**: local only, with a small set of thin initial modules (DIR-22):
- the service, with three runtimes in one deployable container (Lean, Python, and a thin Rust orchestration
  layer);
- the service exposed as an MCP server, plus a `verify` CLI;
- work saved as git commits the user fetches into their own repository;
- the loop run end to end on a first worked example, an optimization claim;
- three thin domain modules (optimization, dynamical systems and topology) that demonstrate and test the
  module architecture, with a thin basic-maths test module as the contract's easiest test case;
- built as separate subsystems, each tested on its own against its interface contracts, then integration
  tested (OD-4).

**The spine is an optimisation** (`docs/users.md` §6). The objective is to maximise fit to the users' needs,
subject to the trust model and reproducibility, minus the cost of custom code and its upkeep. Every design choice
in this mission is judged by it, in the decision rule's order:
1. the Lean toolchain;
2. a maintained ecosystem tool;
3. a little glassbox code;
4. a little Lean metaprogramming;
5. larger components, only with a stated case.

glassbox wraps and exposes Lean's own tools and never builds them (B7). It bets on the Lean FRO and matures
alongside it.

**v1 stance** (`docs/users.md` §6): get the architecture right; do not future-proof.

## Users

One kind of user in three forms: a human, a human's AI assistant, or an autonomous agent. All three use the same
channel under the same requirements. Everything that crosses the boundary stays readable by a human
(`docs/users.md` §2).
- **The roles served:**
  - the practitioner (U1);
  - the assistant (U2);
  - swarms (U3);
  - reviewers and readers (U4).
- **The situations:** C1 to C8, from working a derivation to making sense of someone else's result
  (`docs/users.md` §3).
- **Not the design target:** formal-methods experts. They are welcome, and Lean stays reachable at full zoom.
- **The architecture serves them all:** evidence may change which user comes first (R-32), and so which features
  are prioritised, but never the architecture (R-39, DIR-24).

Who builds glassbox, and who answers for it, is in `org/ORG.md`; how work is cut into scopes is in `org/SCOPES.md`; how it moves is in `org/PROTOCOL.md`.

## What success looks like

A practitioner states a claim in their own notation, through any MCP client, and works it with glassbox:
- Lean checks every step.
- The practitioner follows the proof as directions, linked to an overview.
- They audit what it rests on, down to the floor.
- They see it reflected into sympy and numpy, faithfully, and experiment there.
- They, or someone they designate, confirm it means what they meant, or refuse it with the gap.

The work lands on a session branch they fetch and merge, and it rebuilds from a clean clone in the pinned image;
`verify` re-checks it with Lean alone. An agent can do the same over the same channel, under the same rules. Every
status shown comes from Lean or from the user, never from an LLM. Success is a mathematical object that is both
correct according to Lean and what the user meant according to the user (`docs/interpretation-loop.md` §1).

## Scope at a glance

| In scope | Out of scope |
|---|---|
| The service: the Lean, Python and Rust runtimes in one container; the MCP server; the `verify` CLI | A user interface (clients present glassbox's content) |
| Driving Lean from Rust: the REPL, Lean Beam, the language server, Loogle (`docs/users.md` §8 item 1) | Building Lean tools; Python drivers; a glassbox Python client library |
| The six transitions, with projection and reflection as separate components (B9) | A universal Lean ↔ Python mapping (`docs/interpretation-loop.md` §4) |
| Persistence through the user's git repository: the five rules, the repository template, the loop record and links (B12) | A hosted hub; storing users' work on the service |
| Three thin domain modules, **optimization**, **dynamical systems** and **topology**, each with just enough content to demonstrate and test the module architecture; a thin **basic-maths** test module (set theory, algebra, geometry), the contract's easiest-to-validate test case (OD-23); the first worked example, an optimization claim (OD-3) | Fleshed-out modules; thin modules for DSG's client domains (control theory, game theory, market design, and machine-learning systems with human behaviour in the loop): the contract is shown to fit them on paper (R-40) and their thin modules are stretch items (if time allows; not part of good enough); category theory and cryptography, which need an outside expert |
| The UX goals and practice principles, each subsystem's slice set in its own scope (OD-4) | Future-proofing beyond v1 |
| A documentation site on a standard toolchain (Sphinx or MkDocs Material), with API reference generated from the code (rustdoc, doc-gen4, Python autodoc), served locally for user testers (R-41, D-17) | Publishing it before the first release |
| A local single-user container, with contracts that leave room for hosting (OD-2) | Building hosting in v1: network transport, authentication, multi-user limits; and the later projects (a private hosted team instance, paid single- or multi-tenant access) |

## Goals

Nine goals, MG1 to MG9, in `org/missions/1/mission.yaml` (`goals`): a running service; the loop end to end; the trust model kept;
work that persists and rebuilds; one channel for every user; extensible by domain modules; Lean wrapped, not
rebuilt; the user experience; a repository others can build on, and a team that can be supervised.

## Non-goals

- A user interface of any kind (`docs/users.md` §4, Surfaces).
- Building Lean-native construction, import or analysis tools (B7).
- A glassbox Python API or client library: Python callers use the official MCP SDK.
- Hosting of any kind in v1: streamable HTTP, authentication and multi-user limits are designed for but not built (OD-2); multi-tenant or paid service; a hosted hub. The one exception: a hosted trial path, only if the trial test fails (R-33).
- WebAssembly as a requirement (it is a direction, `docs/users.md` §8 item 15).
- Natural language as a source of truth (B2).
- Fleshed-out domain modules: v1's three are thin, for demonstrating and testing the architecture (OD-3). DSG's
  client domains (control theory, game theory, market design, and machine-learning systems with human behaviour in the loop) are supported by the contract (R-40), so demos can follow;
  their thin modules are stretch items, built on the same contract if time allows, and are not part of good enough.
- Publishing: pushing the release tag, publishing images or packages or the documentation site, and deploying anything are his acts. Everything up to them is in scope: 0.1.0 is prepared and dry-run (D-16, R-38).

## Subsystems

Mission 1 is decomposed into subsystems. Each has its own scope of work and its own PM, and is built and tested on
its own, against its interface contracts. The subsystems are then integration tested. The ACE coordinates the
contracts between them: the PMs negotiate them, and every subsystem keeps to them (OD-4). The list below is the
proposed decomposition, with each subsystem's parts drawn from the context documents. Phase 1 confirms it or
revises it by a logged ACE call (OD-5); it may merge subsystems the capability map shows are too thin to stand
alone, each remaining subsystem keeping its own PM (OD-4, OD-12), recorded in the design record (D-3); `org/missions/1/mission.yaml` is brought in line in the
next milestone PR, which he merges.

The subsystems, S0 to S10, are in `org/missions/1/mission.yaml` (`subsystems`), each with what it is and what it is grounded
in: S0 the office of the ACE; S1 orchestration and the MCP server; S2 the Lean runtime and drivers; S3 routes
and directions; S4 the projection interface; S5 the reflection engine; S6 the interpretive runtime; S7
persistence and git; S8 `verify` and the trust ladder; S9 domain modules; S10 integration.

**One owner per capability.** Every capability in the system has exactly one owning subsystem, recorded in the
design record's capability map. The ACE preserves the system-level architecture: a subsystem scope or work package that
overlaps another subsystem's capability, or rebuilds something another provides (a parser, a driver, a git
wrapper, a renderer, a fake of a neighbour, which its provider ships with the contract), is refused at approval and sent back to use
that subsystem's interface contract. A capability no subsystem owns is assigned by the ACE before anyone builds it.

**Interface contracts** live in `docs/design/contracts/` *(default)*. Each names its providing subsystem, its
consumers and its version, has contract tests on both sides, and ships with a fake of the provider that consumers test against. A subsystem uses another only through its
contract.
Contract changes follow `org/PROTOCOL.md` §9; a change that alters what a user can rely on is an intent gap.

## How the work is organised

Who runs each protocol and who holds its gate is in `org/ORG.md` (the protocols table); how each runs is in
`org/PROTOCOL.md`. The gates this mission sets are in Governance below (the delegation, OD-7).

**When the PMs start.** S0's two PMs (the gate PM and the delivery PM, `org/ORG.md`) start at the mission merge and run
phases 0 and 1; in phase 1 the delivery PM drafts the
interface contracts with the systems architect, researchers and trade analysts, and the ACE decides them. Each
other subsystem's PM starts once its scope is approved, and then
renegotiates its contracts directly with the other PMs and the office as building teaches it. The ACE starts every PM session, new or replacement, without his click (OD-15), within `pm_sessions`
(`ops/limits.yaml`), in critical-path order: S2, S5, S1 and S7 first, S10 early (OD-20). Phase 1 merges
thin subsystems so the PMs active in phase 2 fit the cap; while a subsystem waits for its PM, its peer asks and
negotiations go to the office.

Every scope is explicit before work starts. Units are small, test first, and reviewed fresh before they are merged.
State lives in files.

## High-level plan (the breakdown)

| Phase | Work | Output | Gate |
|---|---|---|---|
| **0. Opening** | `dev` created from `main`; front doors and work records; the records tool's core; CI and the pins that can exist (all S0) | D-1 and D-2, their phase-0 parts (the rest by M1, OD-26) | ACE |
| **1. Architecture and contracts** | Confirm the subsystem decomposition and write the capability map. Resolve the open design items of `docs/users.md` §8 by trade studies under the decision rule (list below). S0 drafts the interface contracts and the ACE decides them (the office's own work goes to the ACE). Build the **walking skeleton**: the smoke claim end to end through minimal real components, throwaway under the spike rules, widened by one slice (a Mathlib real-number claim carried through reflection with a real-valued sum or derivative, OD-27; a stub module hook, a session commit and fetch, a Confirm, two sessions), against which the contracts are checked; contracts are versioned 0.x until M3 (OD-26). Run the **user-evidence test plan** (the market review's test cards) to confirm or revise the primary user and set MG8's outcome thresholds. Write the initial scope of work for each subsystem (for his approval at M1), the trace from them to the mission, and the integration test plan. Open the custom-code ledger and the risk register; draft the maintenance roles. Interviews, human tests and recruiting are human tasks, posted as issues and never blocking (`org/PROTOCOL.md` §17) | D-3, D-12 (opened), D-13, D-14 (draft), D-15 | **His design review**; **M1**, his merge |
| **2. Subsystems, built and tested individually** | S1 to S9 in parallel, each by its own PM, each tested against its contracts. Each provider ships the contract fake its consumers test against; no consumer builds its own. S9 builds the module contract, the basic-maths test module as its first and easiest-to-validate client, and a second thin module (dynamical systems), so the contract's generality is tested before M2. Integration (S10) starts with the phase: the walking skeleton's smoke claim `n - 1 + 1 = n` *(default; false at n = 0, which reflection must show)* runs end to end daily, its parts replaced by each subsystem's first cut as it lands (`org/PROTOCOL.md` §8); the running skeleton also carries one thin optimization claim through reflection from early in the phase (OD-27) | D-4, D-5, D-6, D-11 (first cut) | the ACE accepts each subsystem |
| **3. Integration** | The subsystems joined; integration tests for every contract pair; the six transitions end to end on the smoke claim through the basic-maths test module, and on one thin optimization claim (reflection, experimentation, Confirm), so the worked example's risk shows before M2 (OD-26); Confirm and refusal; both statuses at every level; fetch, merge and rebuild | D-11 | ACE; **M2**, his merge |
| **4. Domain modules and worked example** | Optimization and topology join dynamical systems through the one contract, optimization first; the paper fits for DSG's client domains (R-40) are confirmed against the built contract; the worked example through the integrated system | D-7 | ACE |
| **5. Acceptance** | The acceptance test (OD-6); the documents brought to the as-built state; the ledger reviewed; the maintenance roles handed over; a fresh acceptance review | D-8, D-9, D-10, D-12, D-14, D-16, D-17 | **His acceptance**; **M3**, his merge; the 0.1.0 tag, his |

**Phase 1 settles these open items of `docs/users.md` §8:**
- item 1: driver pools and how sessions map onto Lean processes;
- item 2: the projection tools, and the reflection architecture and its first fragment;
- items 6 and 10: the MCP tools and the content format;
- item 7: the sandbox and environment alignment;
- item 8: limits and concurrency, for one user and a swarm on one machine;
- item 9's open points;
- item 12: the domain-module contract;
- item 13: ids for levels, and relational meaning;
- item 14: the Lean namespace;
- item 15: the contract language and the git library;
- item 16: imports across toolchains;
- item 18: identity, for attributing Confirms locally, with the contracts leaving room for hosted authentication;
- items 19, 20 and 22: the session lifecycle, transport, and merges and Confirms;
- item 23: labels.

**Ordering.**
- No subsystem code starts before phase 1's design is accepted (his merge at M1) and that subsystem's scope is
  approved. Spikes are excepted:
  they live under `spikes/` and are never merged into the service.
- Phase 0's work packages are scoped once this mission is approved. Each subsystem's work packages are broken
  down by its PM once its scope is approved *(default)*.

## Deliverables

Seventeen deliverables, D-1 to D-17, in `org/missions/1/mission.yaml` (`deliverables`), each with the goals it serves.

## Requirements

Forty-two requirements, R-1 to R-42, in `org/missions/1/mission.yaml` (`requirements`), each with its source and how it is
checked; a requirement's `status` says whether it is firm (the default), conditional, stretch, or a process rule
binding the organisation rather than the product (OD-26). Every work package traces its requirements to these ids and to the goals. R-28 is the acceptance test
(OD-6).

## Definitions

- **Good:** a practitioner who is not a formal-methods expert works a claim from their own notation to a confirmed
  result through any MCP client, follows and audits every step, and trusts it for the right reasons. An agent
  does the same over the same channel. The custom code is small.
- **Good enough:** every firm and process requirement met, and each conditional one met where its condition fired
  (R-28 is the acceptance test; stretch items count for nothing); D-1 to D-17 complete; every subsystem accepted; the integration suite green.
- **Done:** good enough, no open item, and his acceptance by the record above.

## Governance

- **Sign-offs (the delegation, OD-7).** The chief engineer signs off on this mission and every change to the
  mission's own scope (only with his explicit approval; subsystem and work package scopes are not mission scope), on the **initial scope of each subsystem**, on the design review at M1, and on
  each milestone, by merging its PR (OD-1). After a subsystem's initial scope is approved, the ACE may update that
  scope, break it into smaller work packages, and define new work packages on its own, as long as each is
  demonstrably in service to the mission (**traceability**, below). He delegates every other sign-off to the ACE,
  exercised by its office (S0) on its authority, which clears what does not need him (OD-5): subsystem scopes and their
  work packages (low-risk ones by their PMs, `org/PROTOCOL.md` §4), interface contracts and their changes, subsystem and work package acceptance, and calls inside this mission,
  the office's decisions and the ACE's own calls recorded in the register (OD-18; the ACE's reasoning in
  `ops/driver-log.md`), each with
  its evidence.
- **Release authority (DIR-29).** Releases are the chief engineer's. He decides whether and when a release is cut,
  what version it carries, and when a `release/X.Y` branch opens; he pushes every release tag and publishes every
  artefact (images, packages, `verify` binaries, the documentation site). The ACE recommends a release with the
  rehearsal review below and its exit report (D-16); agents prepare it end to end and dry-run it, and never tag or
  publish. A patch release on a `release/X.Y` branch follows the same rule.
- **Traceability and V&V (OD-7).** Every work package, and every revision of a subsystem scope, carries a trace
  (its `requirements` entries): each of its requirements traces up to a mission requirement (R-n) and goal (MGn), and each states how it
  is verified (the check that it was built right) and validated (the evidence that it serves the mission's
  purpose). The ACE refuses a work package with an untraced requirement. Anything that would need a new mission
  requirement or goal is a change to the mission's scope, which only he approves. The trace lives in each scope's
  front matter; `records.py trace` assembles it and `records.py check` checks it on every push.
- **Changing this mission.** A change edits this document in place, so it always reads as a whole, and is approved
  by the same record as the mission: his merge of the PR that carries it, after a walkthrough. Decision records go to `ops/decisions.yaml`, with his words
  quoted verbatim. Structured content (subsystems, goals, deliverables, requirements) lives in `org/missions/1/mission.yaml`,
  approved with this document.
- **Rehearsal before every review he is asked for.** Before any request for the chief engineer's review (the
  design review, a milestone PR, a release, a mission change, an intent gap), the ACE runs a full rehearsal review itself, as
  he would. It clears everything that does not need him. It then briefs him on what is needed from him and why,
  and gives him what he needs to make an informed call: the evidence, the options and their consequences, and its
  recommendation. What milestone merges rest on: OD-22, `org/PROTOCOL.md` §8.
- **Intent gaps.** The ACE escalates only an **intent gap**: a question that this mission, the context documents'
  **[owner]** statements and his recorded decisions don't settle, and that changes what is built or whether it
  serves its purpose. A finding that changes what glassbox promises about mathematics or trust is always one.
  Escalations come one at a time, with a recommendation, while other work continues. This is the one definition;
  `org/ORG.md` points here.
- **The context documents** are inputs and change by logged ACE calls (`org/PROTOCOL.md` §9, the glossary rule). A change to
  an **[owner]** statement is an intent gap.
- **Hygiene and step-backs.** The workspace is kept clean (worktrees, branches, containers, images, volumes) and
  the ACE steps back periodically to look at the whole system, as `org/PROTOCOL.md` §10 and §11 set out.
- **Evidence.** The ACE runs a spike wherever the evidence for a call is missing. Reversing any call is his
  prerogative.
- **While he is away** (OD-16, OD-17): as `org/ORG.md` says (Keep moving while he is away).
- **His audit of what is not escalated** (OD-18): every call the ACE decides without escalating is in the register, and he
  samples them at will.
- **Outside advice.** Three consultants (Viable System Model, agile and PMP, market and UX) reviewed the mission and
  the organisation in three rounds before approval; their reports are non-binding records in `ops/consultations/`,
  and what was adopted is recorded as OD-12, OD-20 to OD-23 and OD-24. Consultants keep advising during the mission
  (`org/PROTOCOL.md` §18).
- **Public repository.** Apache-2.0. No private sources committed. No personal names beyond published authorship.
  No AI attribution.

## Timeline

No date is set. After phase 0 the ACE gives a forecast range for each remaining phase, from throughput and cycle
time in the worklog (`org/PROTOCOL.md` §10), and narrows it at each step-back. No constraint (his hours, the token budget,
the calendar) is assumed binding (OD-13): all three are measured, the tunable limits live in
`ops/limits.yaml`, and each step-back checks which is closest to binding and retunes the limits if one is
(`org/PROTOCOL.md` §14).

## After 0.1.0 (the first 90 days)

Mission 1 ends with the 0.1.0 tag; the evidence starts there (OD-26). One channel announces the release, chosen by
him (an outward act); one metric is watched, external users reaching a first reflected result (from the friction
form); one maintenance role, named before the tag, sweeps the issue forms and turns each into a card input or a fix
(D-14). The sweep is dated rather than weekly, and his report shows the date of the last one, so a lapse shows. A
floor with a decision (OD-27): fewer than 5 external users reaching a first reflected result by day 90 means a
debrief into the test cards and a change of cohort, not silence. The first quarter's read-out goes into
`docs/design/user-evidence.md`.

## Agent's defaults

Details the ACE proposed, approved by the chief engineer as one item (OD-5). The ACE may revise one by a logged call where it serves this mission
as written.
- Milestones: M1 at the end of phase 1 (with his design review), M2 at the end of phase 3, M3 at the close.
- Interface contracts in `docs/design/contracts/`; each subsystem's records in `ops/work-packages/<S>/`, laid out as
  `org/PROTOCOL.md` §1 says. *(Added after OD-5.)*
- Toolchain: Lean v4.37.x, the newest patch release with an upstream REPL tag and a bundled Lean Beam
  (`docs/users.md` §8 item 5); one toolchain bump moves Lean, Mathlib and every Lean-side dependency together.
- Layout: the repository's three parts (`org/README.md`): the product's source in `src/` (Rust crates, the Python
  package and glassbox's Lean, one crate or package per subsystem as phase 1's decomposition settles),
  cross-subsystem tests in `tests/`, user-test cards and runs in `evaluation/`, the image and pins in `build/`,
  `docs/` (with `docs/design/`), `spikes/`, and the repository template under `src/`; `org/` and `ops/` for the
  organisation.
- Rust stable, with `rmcp` (MCP's official Rust SDK) and `async-lsp` as first candidates, subject to phase 1's
  trade studies.
- Python through uv only, version 3.12 or later; Python never from the host.
- CI runs the tier 0 checks, the rebuild script and the vocabulary check, and fails on attribution lines.
- MCP over stdio; the git exchange between the client and the service's clone is local.
- The smoke claim `n - 1 + 1 = n` (reflection must show the gap at n = 0) is the first fixture.
- The worked example is chosen in phase 1 from optimization claims Mathlib can support (for example a descent lemma or optimality conditions for a constrained problem), as the one that best exercises all eight journeys; the choice is recorded in the design record.
- Integration starts with phase 2, on the running skeleton (OD-20).
- Each subsystem's work packages are broken down by its PM once its scope is approved.
- The subsystem list S0 to S10 is the starting decomposition; phase 1 may revise it as a logged ACE call.
- *(Added after OD-5)* Providers ship contract fakes; an image identified by a recorded digest per architecture (an OCI archive or a reproducible build, OD-26); the 8 GB pass bound;
  R-28 exercising Confirm and refusal at least once each; three known overlaps, assigned below; S0, the office
  of the ACE.
- *(Added after OD-12)* The limits' starting values in `ops/limits.yaml`; the risk register's seed;
  the alarm triggers (`org/PROTOCOL.md` §13); risk-tiered self-approval by PMs (`org/PROTOCOL.md` §4).
- *(Added after OD-5)* Known overlaps in S1 to S10, assigned now and confirmed in the capability map: the context
  bundle belongs to S6 (Ingest records it; S4 reads it); sessions' lifecycle and branches belong to S7 (S1 routes
  messages for them); the pinned environment belongs to S6 (S1 publishes what S6 declares).
- The `checked_by` methods in `org/missions/1/mission.yaml`.

## Decisions

Recorded in the context documents as **[owner]** statements; the main ones Mission 1 builds on:
- **Product and form factor:**
  - glassbox is an interactive theorem interpreter, not a prover: it depends on and leverages a trusted theorem
    prover, Lean 4 (DIR-23);
  - it is an MCP server whose tools are the API, plus a `verify` CLI;
  - there is no glassbox Python API (`docs/users.md` §1, §4).
- **Three runtimes:** Lean, the only trust root; Python, a sandbox for interpretation; Rust, for orchestration,
  holding no meaning (`docs/interpretation-loop.md` §1).
- **Driving Lean:**
  - Rust drives Lean directly, betting on the Lean FRO (may be revisited by S0/WP11's parity study, OD-26);
  - the Python drivers are reference implementations (`docs/users.md` §8 items 1 and 17), except lean-lsp-mcp,
    with which glassbox reaches parity, adopting it first (R-37).
- **Persistence:**
  - git is the protocol, with three clones and the five rules;
  - persistence is the client's responsibility, and sessions with no repository are ephemeral;
  - a commit is not a Confirm (`docs/interpretation-loop.md` §1).
- **One user in three forms:** same requirements; content readable by a human (`docs/users.md` §2).
- **Success:** correct according to Lean and what the user meant according to the user, with two statuses at every
  level (`docs/interpretation-loop.md` §1).
- **Domain modules are needed:** a universal mapping between Lean and Python is impossible
  (`docs/interpretation-loop.md` §4).
- **Vocabulary:**
  - eleven namespaces, three of them literature namespaces;
  - "black box" means opaque;
  - components, assembly, labels and the floor, with unrolling supported, never forced (`docs/glossary.md` §0,
    §2).
- **Licence and repository:** Apache-2.0, a public repository (2026-12-30).
- **Mission 1's own decisions and directions:** OD-1 to OD-29 and DIR-1 to DIR-36, recorded in `ops/decisions.yaml`.

## Open decisions (for the chief engineer)

None. Every item was resolved through the decision loop (SC-3 of the market and UX review was left unanswered, so U3
stays as `docs/users.md` states it): 24 raised (OD-6 by OD-4; OD-7 to OD-10 by the
rehearsal reviews; OD-11 by DIR-8; OD-12 to OD-18 by the consultants' reviews; OD-19 by the rehearsal review; OD-20 to OD-23 by the second consultant
round and the market and UX review; OD-24 by the third round; OD-25 by the factoring audit; OD-26 by the fourth round; OD-27 by the fifth; OD-28 and OD-29 on day one). 29 decided, 0 deferred. The records are in `ops/decisions.yaml`.
