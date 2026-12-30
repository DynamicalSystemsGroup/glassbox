# Review of the glassbox Mission 1 organisation: an outside view from agile and PMP practice

> **Record.** An outside consultant's review (PMP-certified programme manager and scaled-agile coach), commissioned
> by the chief engineer before the mission's structure is locked in. One-off briefing; read-only; advice only.
> Nothing here is adopted unless the chief engineer decides it (`work-packages/decisions.yaml`). Saved verbatim.

*Independent and non-binding. The lens is program management and scaled agile; the VSM review is separate.*

## 1. Summary verdict

The set-up can deliver this mission, but not yet in its current shape. Its controls on engineering quality are unusually strong:
- contracts come first, and each provider ships the fake;
- every capability has one owner;
- every unit gets a fresh reviewer who must run the work;
- the blast zone is the diff;
- trunk-based git;
- a schema-checked, append-only record.

Most human-led programmes never get that far. The weaknesses are in the programme layer:
- **No risk management.** There is no risk register at all.
- **Late integration.** Ten subsystems are built against fakes and only then joined (phases 2 to 3). Combined with design done up front in phase 1, this is a hidden waterfall.
- **One overloaded gate.** The office of the ACE (S0) is a single gate for every approval, acceptance, contract and shared file across ten teams, and the ACE re-audits it.
- **Planning by agent story points.** These will not forecast well. There is no roadmap the chief engineer can steer by.
- **Cost is invisible.**

None of this is fatal. Two parts are costly to reverse later: the team count fixed in R-25, and the phase order. Revisit both before the merge.

## 2. Mapping to practice

| Element (source) | Agile / scaled equivalent | PMBOK equivalent | What it is really doing | Load |
|---|---|---|---|---|
| Chief engineer (ORG.md, The chain) | Product owner / business owner | Sponsor; change control board (CCB) for mission scope | Sponsor, plus final acceptance at milestones | Light by design; his clicks and merges are on the critical path (see §5) |
| ACE (ORG.md, Who answers what) | Product manager, solution train engineer (STE) and chief architect combined | Programme manager | Programme manager, design authority and auditor of its own delegate | Heavy: audits the register daily (ORG.md, The ACE answers for its office) and owns every lockfile and dependency |
| Office of the ACE, S0 (ORG.md, roles table; mission.yaml S0) | Release train engineer (RTE), architecture board, system team, plus product owner acceptance | Programme management office (PMO), CCB, QA, configuration management | All of these, and also the delivery team for phases 0, 1 and 5 | **Overloaded** |
| Subsystem PM (pm.md) | Called a "scrum master"; actually a team lead and release manager (it plans, assigns, gates merges) and holds the team's product-owner backlog | Project manager for one control account | A dispatcher and merge gatekeeper, not a servant leader | Heavy at 4 to 8 agents in the pipeline plus syncs |
| Activity agents (PROTOCOL §5) | Team members, but contractors hired per task with no memory | Resources | Single-task executors | — |
| Reviewer / acceptance reviewer / specialist reviewers (§7, §8) | Peer review; product-owner acceptance; architecture and security review | Quality control | Independent verification, a real strength | — |
| MISSION.md + mission.yaml | Product vision + top of the backlog | Charter, scope statement, requirements matrix (RTM) | Charter with a requirements baseline | — |
| Subsystem scope (SCOPES §5.2) | Team charter / component area | Control account / WBS branch | Ownership boundary (Conway) | — |
| Work package (SCOPES §5.3) | Epic or feature, capped at 21 points | WBS work package | Gated increment | — |
| Unit (PROTOCOL §5) | Story or task | Activity | Single task | — |
| plan.yaml / board.yaml / union view (PROTOCOL §1) | Team backlog; SAFe programme board with dependency strings | Schedule network | Dependency and conflict detection, done well | — |
| Register (ORG.md) | Decision log | CCB minutes / approval log | Audit trail of delegated authority | — |
| decisions.yaml / driver-log.md | Decision record (ADR) log | Decision log / issue log | Sponsor decisions; PM journal | — |
| channel.jsonl, daily and weekly sync (ORG.md, The sync) | Scrum of scrums; ART sync | Communications plan (internal only) | Coordination between teams | — |
| Step-backs (PROTOCOL §10) | Inspect and adapt, roughly | Phase review / lessons learned | System health check by the ACE only | No team-level retrospective |
| M1–M3 merges (MISSION, plan) | PI boundaries without system demos | Stage gates | Sponsor acceptance gates | — |
| Rehearsal review (MISSION, Governance; OD-5) | — | Gate-readiness review | Pre-clears what the sponsor sees | Expensive, but it protects the scarcest resource |
| Worklog points and burndown (§10; R-29) | Velocity and burndown | Earned-value raw data (no cost or time baseline) | Activity log | See §4 |
| Tiers 0–2 and merge gate (§7) | Definition of done; CI; merge policy | Quality assurance | Quality gate per unit | — |
| Trace with V&V (OD-7; SCOPES §4) | — | RTM; V-model | Delegation boundary for scope | — |
| Types T1–T11 with team templates | Kanban classes of service | Process tailoring / resource plan | Staffing rules | — |
| S10 Integration | A separate integration team (a known anti-pattern) | Integration management | Test-after team | See §3 |

## 3. Delivery flow

**The unit pipeline is sound.** It runs build test-first, fresh review, the merge gate, then `--no-ff` into `dev`. Short-lived branches, worktrees and "the blast zone is the diff" are textbook trunk-based development, made checkable.

**Flow will stall in three places.**

1. **The office's queue.** Every work package needs two office touches: approval, then acceptance (PROTOCOL §4, §8). Each needs specialist reviewers. Every shared-file change (`Cargo.toml`, `uv.lock`) is an S0 unit approved by the ACE (SCOPES §2 rule 5). With ten PMs feeding one Sonnet PM session, this is a single-server queue. No service level is set for gate latency, and nothing in the worklog measures queue time.
2. **`dev` contention.** Ten PMs each run "tier 1, the full suite" before pushing. A rejected push means fetch, merge and run tier 1 again (PROTOCOL §12). With Lean builds, the suite gets slow. Contention grows with team count and suite time, and there is no merge queue.
3. **Human clicks.** Every PM session starts on his click, and a PM is replaced "when its context grows large" (ORG.md, roles table). Each replacement is presumably another click, at an unpredictable time.

**No WIP limits at system level.** "4 to 8 agents" per subsystem across ten subsystems means 40 to 80 concurrent agents. There is no cap on work packages in flight per subsystem, and none on the office's inbound queue. Agents are cheap; review, gate and merge capacity is not. Set the limits there.

**Dependencies.** The union view, with its flags for overlapping blast zones, cycles and dropped dependencies, is better than most SAFe programme boards. "Contracts first, consumers build on fakes" (SCOPES §2 rule 2) is correct.

**The weak link is fake drift.** Nothing requires the provider's fake to pass the same contract tests as the real provider in CI. Without that, every consumer is "done" against a hypothesis.

**Integration risk is retired late.** The sequence is:
1. R-22: no service code before M1.
2. Phase 1 writes all the contracts in the abstract.
3. R-25: S1–S9 are "accepted on their own … before they are integrated".
4. Phase 3 joins them.
5. Phase 4 then tests whether the module contract generalises (R-24).

That is a waterfall drawn as phases, with fakes standing in for the big-bang integration. The rule "S10 starts at two first cuts" is a mitigation, but it is not a gate, and nothing enforces it. The first real joining of meaning-bearing parts (S4 projection, S5 reflection, S6 Ingest, S3 routes) happens after their contracts have been frozen and gated.

**Definitions of done** exist at three levels: the unit's acceptance checks, the work package's good enough plus the register record, and a subsystem accepted when "contract tests pass against its providers' fakes" (PROTOCOL §8). The subsystem definition certifies isolation, not working software. It is weaker than a SAFe system demo.

## 4. Planning, estimation and forecasting

- **Points suit humans, not agents.** Points abstract human effort and variance. Here, effort is token spend and wall-clock time, and parallelism is nearly free. Velocity in points per week measures how fast PMs dispatch and gate work, not team capacity.
- **"Realized points" are not real data.** A PM rescores after the fact "with a one-line basis" (§10). This is subjective, and the PM is grading its own estimate. Comparing estimates with realized points tells you little.
- **Capping work packages "at most 21 points … fits one iteration"** (SCOPES §2 rule 4) mixes size with time.
- **Use throughput and cycle time instead.** The worklog already timestamps `planned`, `started`, `done`, `approved` and `accepted`. That gives:
  - throughput (units and work packages per day);
  - cycle time per type;
  - gate wait (`delivered`→`accepted`, `scoped`→`approved`);
  - Monte Carlo forecasts on work package counts per phase.

  These need no estimates and cannot be gamed. Keep points if he wants them, but forecast from counts.
- **Use a burnup, not only a burndown.** Burndown "points remaining in scope" hides growth in scope, and the ACE may add work packages on its own (OD-7). A burnup with a scope line shows it.
- **The one-week iteration** is a reporting window, not a sprint: there is no sprint goal, commitment, review or retrospective. Call it that, and drive cadence from the milestones and his review slots.
- **No roadmap.** "No date is set; a date waits until velocity is established" (MISSION, Timeline). The chief engineer has phases with no forecast range, so he has nothing to steer by until well into phase 2. A rough range per phase after phase 0, narrowed at each step-back, would give him one.
- **No cost.** Token and compute spend is the programme's real budget, and it is absent: no cost baseline, no cost per accepted work package. The PMBOK cost domain is simply missing.

## 5. Governance, risk and stakeholders

**Gates.** The delegation (OD-7), bounded by traceability, is workable and well designed. The sponsor keeps the mission, the initial scopes and the milestones; everything else is delegated with a V&V trace. The rehearsal review earns its cost.

**The problem is double gating.** The office decides, then the ACE re-examines every trust, contract and scope decision in full, plus 20% of the rest, by rerunning the evidence (ORG.md). In practice the ACE re-does the riskiest half of the office's work, in the second-scarcest context in the system. Either the office is trusted for those classes or it is not. Auditing should go to fresh auditor agents, with the ACE reading their verdicts.

**Risk: none.**
- `grep -i risk` across MISSION.md, ORG.md, PROTOCOL.md, SCOPES.md and mission.yaml finds one hit, about the spikes.
- The spikes retired the technical risks known up front.
- Nothing tracks the open ones:
  - 14 open design items;
  - whether reflection can be made faithful;
  - the 8 GB memory bound (R-14);
  - Lean toolchain churn;
  - MCP client capability;
  - agent failure modes (hallucinated evidence, quietly weakened tests);
  - the chief engineer's availability for R-28.
- Step-backs ask "what does the burndown say", never "what could sink us".

**Change control** is clear and proportionate. The contract-change rule (both sides in one work package, consumers yield their test files) is good. Expect, though, that contracts frozen in phase 1 will trip the "contract changed twice in a phase" thrash signal as a matter of course.

**Escalation.** "Intent gaps, one at a time" is a strong filter. It is also serial. If several pile up in phase 1, one at a time becomes his bottleneck.

**Stakeholders and communications.** The chief engineer is effectively the only stakeholder:
- Real users (U1–U4) first appear in T9, in phases 3 to 5.
- The UX principles P1–P15 are still "proposals" (MG8).
- The Lean FRO is a critical upstream dependency with no owner or watch.
- The status-report cadence is "periodic".

**Is the chief engineer a bottleneck?** Not for decisions; the design keeps him out of them. He is a bottleneck for **mechanics**:
- PM-session clicks;
- milestone merges;
- the M1 review of ten initial scopes at once;
- the human pass of R-28.

Nobody measures how much of his attention the programme uses.

## 6. Findings

**Strengths**
- Contract-first development with fakes shipped by providers.
- Capability map with one owner per capability (OD-4a).
- Fresh reviewers who must run the thing (PROTOCOL §7).
- Blast zone checked as the diff.
- Union board with automated conflict flags.
- Schema-checked, append-only, union-merged records: this beats most enterprise tooling.
- A trace with V&V as the boundary of the delegation.
- Thrash signals defined as triggers.
- Planted-failure checks on the trust path.
- An explicit intent-gap filter that protects the sponsor.

**Structural**

1. **Integration comes late; a hidden waterfall.**
   - *Practice:* walking skeleton and continuous integration; SAFe system demo every PI.
   - *Evidence:* R-22, R-25; MISSION plan (phases 1 to 3).
   - *Failure:* contracts designed in the abstract are wrong at the meaning-bearing seams (S3/S4/S5/S6). Fakes encode the errors. Phase 3 becomes rework across many teams after M1 has frozen the scopes.
   - *Remediation:* make a thin end-to-end smoke claim (`n - 1 + 1 = n`) through minimal real components an M1 exit criterion. Allow it under the spike exemption, or relax R-22 for it. Make provider fakes pass the provider's contract tests in CI. Run an end-to-end job nightly from the first cut.

2. **One gate for everything (S0) and double review.**
   - *Practice:* flow (Kanban); separation of PMO and delivery; risk-tiered approval.
   - *Evidence:* ORG.md, roles table and The ACE answers for its office; SCOPES §2 rule 5; PROTOCOL §4 and §8.
   - *Failure:* queues at the office; idle teams; pressure to rubber-stamp; the ACE's context fills with re-audits.
   - *Remediation:*
     - Run the office as a function staffed by parallel reviewer sessions, not one PM.
     - Tier approval by risk: low-risk T4 and T10 work packages approved by template check.
     - Set a target for gate latency and record queue time.
     - Move the ACE's re-audit to fresh auditor agents.
     - Separate S0's delivery work (phases 0, 1, 5) from its gate role.

3. **Team count fixed before the architecture is known.**
   - *Practice:* Conway's law and Team Topologies (cognitive load; avoid separate integration teams).
   - *Evidence:* R-25 ("each of S0 to S10 … its own PM"); S10 as a separate team; the driver log's "routes vs projection vs reflection" overlap question; MG7 ("custom code stays small").
   - *Failure:* 11 PM sessions, up to 55 contract pairs and 11 boards for a deliberately small codebase. Coordination costs more than the build. S10 tests after the fact.
   - *Remediation:* change R-25 to "each subsystem has an owning PM", so one PM can own several subsystems. Let phase 1 group them into roughly four stream or complicated-subsystem teams. Make integration everyone's definition of done, with S10 as an enabling team.

4. **No risk management.**
   - *Practice:* PMBOK uncertainty domain.
   - *Evidence:* there is no risk register.
   - *Failure:* known unknowns surface as surprises at M2 or M3.
   - *Remediation:* a `risks.yaml` under a schema (id, owner, likelihood, impact, trigger, response, linked spike or work package), reviewed at each step-back and summarised in status reports.

**Significant**

5. **Forecasting on agent points; no roadmap; no cost.**
   - *Evidence:* PROTOCOL §10; MISSION, Timeline.
   - *Remediation:* throughput and cycle-time Monte Carlo; a burnup with a scope line; forecast ranges per phase; a token and compute budget with cost per accepted work package.

6. **No WIP limits and no merge queue.**
   - *Evidence:* PROTOCOL §5 and §12.
   - *Failure:* `dev` churn, a growing review backlog, more red heads.
   - *Remediation:* cap work packages in flight per subsystem and the office's inbound queue; serialise merges into `dev` through a merge queue running affected tests. Track the DORA-style measures that apply: lead time from unit plan to merge, red-head rate, time to green.

7. **Module contract generality tested too late.**
   - *Evidence:* R-24; phase 4.
   - *Failure:* the second module forces changes to the core after M2.
   - *Remediation:* build a second thin module stub (dynamical systems) against the contract in phase 2.

8. **Users and UX validated late.**
   - *Evidence:* T9 in phases 3 to 5; MG8 "proposals".
   - *Remediation:* agent user-testers on mocked content (directions, reflections) in phase 1 or 2. The content format is testable before the service exists.

9. **No team-level improvement loop.**
   - *Evidence:* step-backs are ACE-only; S0/WP3 tries the agent library once.
   - *Remediation:* each acceptance records a lesson for the brief, role or type, and push-back rates per role drive revisions to the library.

10. **Attention spent by the chief engineer is unmeasured.**
    - *Remediation:* log every ask of him (click, merge, intent gap) in the worklog and report the count.

**Minor**

11. In decisions.yaml, DIR-7's outcome cites `board.md` and `board.py`. The current text uses `board.yaml` and `records.py`. Append a correcting record.
12. The status-report cadence is undefined. "Realized points" is undefined. The 1-in-5 audit is fixed, not tied to risk.
13. Trade studies (T2) have no time box; spikes (T1) do. Phase 1 holds about 14 of them.
14. R-28 needs the chief engineer or his designee at the very end. Rehearse the agent pass in phase 3, and book the human pass early.

## 7. Hard-to-change items

- **R-25** (one PM per subsystem) and the separate S10 team. This is a mission requirement, so changing it later needs his approval and reorganises the records. Revisit it now.
- **The phase order and R-22.** Once M1 freezes scopes and contracts written without code, rework costs the most.
- **The office as a single session holding every gate.** Authority, register semantics and pm.md all assume it.
- **The records schemas** (worklog, board, register). Add queue-time, cost, ask and risk fields now; adding them to append-only logs later breaks history.
- **Points as R-29's mandated measure.** It is a requirement, so it is hard to drop later. Reword it as "estimates and throughput".

## 8. Questions for the chief engineer

1. What binds you most: your hours per week (clicks, reviews), the token budget, or the calendar? Is there a date or budget, even an informal one?
2. Is "one PM per subsystem" (R-25) your intent, or a means? Would you accept fewer, larger teams if the architecture warrants it?
3. Would you accept a walking skeleton (the smoke claim end to end through minimal real parts) as an M1 exit criterion, relaxing R-22 for it?
4. Can the office's gate be several parallel reviewer sessions rather than one PM, and can low-risk work packages be approved by template check?
5. How many concurrent PM sessions can you realistically keep running, and does each PM replacement need your click?
