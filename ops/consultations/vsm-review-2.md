# VSM review of the glassbox organisation, second pass (outside consultant, non-binding)

> **Record.** An independent desk review through Stafford Beer's Viable System Model, commissioned by the chief engineer before structural choices are locked in. Read-only, advice only. Sections 1 to 5 were written before reading the earlier review.

## 1. Verdict

**The design is viable in Beer's sense for Mission 1, on conditions.** All five systems, an algedonic channel and a recursive audit chain are now present and each has a file behind it. The remaining risks are not missing systems. They are about where variety concentrates. I make four predictions. If phases 1 and 2 run without any of them coming true, this verdict was too cautious:

1. **Phase 1:** the ACE's gate for S0's own work goes past `latency_target_hours` (24) for most of the phase. In phase 1 nearly all the work is S0's, and S0's work goes to the ACE (ORG.md, Authority).
2. **Phase 2:** the outside watch (S0/WP5) and the user-evidence refresh slip, or run late, in reporting windows where the office's gate queue is full. S3 and S4 share one Sonnet session, and only S3 has a latency target.
3. **Phase 2:** build units that add a crate or Python dependency are refused at the merge gate because `Cargo.lock` or `uv.lock` falls outside their blast zone. These units are routed through S0 often enough to count as a thrash signal.
4. **The first weeks of execution:** most alarms are guard or permission refusals, not trust breaches.

## 2. Mapping

**Recursion 0 (Mission 1):**
- **S1:** subsystems S1 to S10, each with a PM and unit agents (mission.yaml `subsystems`; ORG.md chain). S10 is an enabling S1 whose output feeds S3 (PROTOCOL.md §8, R-25).
- **S2:** the capability map and one owner per capability (SCOPES.md §2, rule 1); contracts with fakes checked in CI (PROTOCOL.md §7); the union board and its conflict flags (§1); the merge lock and `merge=union` logs (§12); the PMs' channel and sync (ORG.md); `limits.yaml` concurrency (§14); the team registry (§15). This is the strongest system in the design.
- **S3:** the office (S0) holds approvals, acceptances, contracts and team additions (ORG.md protocols table). The ACE holds dependencies, conflicts, shared-file changes and limits (ORG.md, Who answers what; SCOPES.md rule 5).
- **S3\*:** fresh unit reviewers, acceptance and specialist reviewers, and planted failures (PROTOCOL.md §7, §8). Register auditors audit the office for the ACE (ORG.md; register-auditor.md). All PM self-approvals are audited after the fact (§4). The chief engineer samples the ACE's own calls (OD-18). Audit is recursive at every level.
- **S4:** the outside watch (§10; S0/WP5); user evidence (S0/WP6, D-15); the walking skeleton (S0/WP7); trade studies (T2); the step-back question on what has changed outside (§10).
- **S5:** the chief engineer, through [owner] statements, the decision rule, decisions.yaml verbatim, and the mission and milestone merges. Between milestones the ACE acts as his proxy (MISSION.md Governance, OD-7).
- **S3–S4 homeostat:** the ACE's step-back checklist (§10), triggered by events (`step_back_units: 10`, subsystem acceptance, phase boundaries, thrash).
- **Algedonic channel:** `alarms.jsonl` with five triggers. It reaches the ACE at once and the chief engineer the same hour, and blocks merges in its scope (§13).
- **Amplifiers:** templates, schemas, the agent library, type team templates, `records.py`, the learnings log feeding brief changes (§16).
- **Attenuators:** intent-gap filtering, rehearsal reviews, auditors reporting exceptions only, weekly status reports (§10), and the postboard's search-first rule.

**Recursion 1 (a subsystem):**
- S1: unit agents.
- S2: disjoint blast zones.
- S3: the PM's merge gate.
- S3\*: the fresh reviewer.
- S4: thin. The PM reads learnings before planning and negotiates contracts (pm.md).
- S5: `scope.md` plus the handover note.

**Recursion 2 (the unit):** a stateless S1 cell (§5). This is correct.

## 3. Variety

**The ACE.** Commissioned audit and the state file (§10, `ace-state.md`) took load off it, but the newer mechanisms put load back. The ACE now:
- dispatches auditors daily and reads every exception;
- closes every alarm (§13) and holds every logged call;
- holds dependencies and approves every change to shared files (SCOPES.md rule 5: lockfiles, schemas, `records.py`, the glossary, the capability map);
- gates all of S0's work, which in phase 1 is most of the mission's work;
- retunes `limits.yaml`, calibrates the lateral rules (§14), mines the learnings log and push-back rates (§16), and reviews the watercooler share (§15);
- writes `ace-team.yaml`, orchestrates checkpoints, writes weekly reports, runs rehearsal reviews and starts PMs.

Its attenuators work for audit and alarms. They do not work for shared-file changes, which arrive one request at a time.

**The lockfile mechanism.** A subsystem owns its crate manifest, but the root `Cargo.lock` and `uv.lock` are shared files (SCOPES.md rule 5), and "the blast zone is the diff" (§12). `cargo` and `uv` rewrite the lockfiles whenever a dependency changes. So every dependency-adding unit in phase 2 either fails the merge gate or turns into an S0 unit plus an ACE approval. This is a variety sink built into the design.

**The office.** S3 (gates) and S4 (watch, evidence) sit in one PM session. Gates carry a 24-hour latency target and an inbound queue cap (`limits.yaml` `gates`). S4 has only a cadence (`watch: weekly`). Under load, the system with the measured target wins. This is Beer's classic S3-over-S4 pathology, and here it would happen inside a single context window. Risk-tiered self-approval (§4) relieves the queue only for T4 and T10, and phase 1 is mostly T2 and T3.

**The chief engineer.**
- At M1 he takes ten initial scopes plus the design review in one batch. The rehearsal review attenuates this, but it is still the largest single variety spike in the mission.
- Alarm notifications reach him the same hour (§13). With the guard-refusal trigger in Claude Code, where background agents hit permission refusals routinely, this channel can become noise. A noisy algedonic channel gets ignored.
- The overturn trigger raises an alarm every time the ACE corrects its office, which makes correction costly. That is a perverse incentive on S3's most important corrective act.

**The PMs.**
- `pm_sessions: 6` against S0 to S10 means at most five subsystems have an S3 at any time. A queued PM cannot relay peer asks, negotiate a contract or join the sync. Its consumers stall, and for that period the subsystem is not viable.
- Each PM, and each replacement, must read MISSION.md, ORG.md, SCOPES.md and PROTOCOL.md (564 lines, 16 sections) before working (pm.md).
- New per-PM duties include keeping `team.yaml` current for every unit agent, relaying asks, granting extra asks, debriefing at every delivery, and posting learnings.

**The newer mechanisms, one by one:**
- **Register auditors and self-approval:** sound S3\* and sound autonomy. One gap remains: the PM merge gate, the most frequent decision in the system, is not a register entry. No sampled audit reruns merged units before WP acceptance.
- **Alarms:** keep the trust, red-`dev` and thrash triggers. Nothing counts thrash signals automatically. The worklog `pushback` events could be counted, but no tool does so (§1 `records.py` lists no such check).
- **Limits and calibration:** good homeostatic design. However, the 10% watercooler cap needs per-agent token figures, and `tokens` is recorded only "where known" (§10, pm.md). The cap cannot be enforced until tokens are measured. `limits.yaml` defines the share per reporting window, while §15 defines it per agent over the agent's life and per subsystem per window. The records already disagree.
- **Lateral information:**
  - Unit agents are fresh, background and memoryless (§5). A peer ask can reach one only if it is still alive.
  - The watercooler would have to place three mid-task subagents from different sessions into a 15-minute chat. Whether that is possible at all is deferred to S0/WP1 (§15).
  - The long-lived actors, the PMs, already mix through the channel and the sync.
- **Debriefs and learnings:** the learnings loop is real double-loop learning (S4 feeding S3). It is one of the best additions. But the "direct reports" have mostly retired by delivery, so a debrief becomes a PM retrospective written from reports (§16).
- **The ACE changing rules:** §16 lets the ACE change "a rule here" in PROTOCOL.md by a logged call. PROTOCOL.md is part of what the chief engineer approved by the mission merge, and the register auditors audit against it. The audited party can therefore change the audit standard. The chief engineer sees this only when he merges the next milestone.

## 4. Gaps and remediations (ranked)

1. **Separate S4 from S3 inside the office.**
   - *Change:* give the watch, the user evidence and the walking-skeleton findings their own owner, either a standing S4 session or a dedicated S0 work stream with its own latency-style target ("each window's watch completed by its end"). Report its slippage in the weekly report.
   - *Cost:* one more session, or one more limit and one report line.
2. **Take dependency and lockfile changes off the ACE's critical path.**
   - *Change:* a standing rule that a unit may update root lockfiles mechanically when it adds a dependency inside its own crate's or package's manifest. The lockfile is then in its blast zone by rule, and the office audits a list of new dependencies weekly against the decision rule.
   - *Cost:* a rule change and one audit line. A two-unit conflict on the same lockfile is already handled by the merge lock.
3. **Make the algedonic channel quiet.**
   - *Change:* drop "an overturned register entry" as a trigger and log overturns in the register and the status report instead. Narrow "guard or permission refusal" to refusals that block a unit for longer than a set limit, or that touch the trust path.
   - *Cost:* two trigger edits. The trust and red-`dev` triggers keep the channel meaningful.
4. **Split the ACE's phase 1 gate.**
   - *Change:* for S0's phase 1 T2 and T3 work, let the ACE delegate first-pass acceptance to fresh specialist reviewers whose verdict stands unless the ACE dissents within a stated time, keeping the ACE's sign-off for contracts and decomposition.
   - *Cost:* a little less independence, which the register auditors partly restore.
5. **Put PROTOCOL.md rule changes under the chief engineer's eye between milestones.**
   - *Change:* list ACE-made rule changes in the weekly report, and include every such change in OD-18's sample.
   - *Cost:* nil.
6. **Size subsystems to the machine.**
   - *Change:* use phase 1's licence to merge thin subsystems (MISSION.md, Subsystems) so that the number of PMs active in phase 2 is close to `pm_sessions`, or let a queued PM's peer asks and negotiations route to the office.
   - *Cost:* a decomposition decision that is already planned for.
7. **Add a sampled S3\* on merge gates.**
   - *Change:* register auditors rerun a sample of merged units each day.
   - *Cost:* a few auditor runs a day.
8. **Measure tokens before enforcing token caps.**
   - *Change:* make `tokens` mandatory on unit `done` events once S0/WP2 can capture it, and reconcile the watercooler-share wording in `limits.yaml` with §15.
   - *Cost:* tooling already scoped.

## 5. Over-engineered for one machine in Claude Code

- **The watercooler.** It has the highest variety cost for an unmeasurable benefit: a scheduler, a sampler, token accounting, exclusions and an ephemeral transcript that leaves no evidence of value. Memoryless unit agents forget what they heard when the unit ends. If it is kept, sample PMs and long-lived reviewers, not unit agents, and defer it until S0/WP1 shows sessions can talk to each other.
- **A team registry entry per unit agent.** Every provision and retirement becomes a record commit to `dev` under the merge lock. The registry earns its place for PMs and standing roles. For unit agents, the board already carries role and blast zone (§1), so `records.py team` could derive it.
- **A debrief at every delivery.** Keep debriefs for returns, milestones and long work packages. For accepted work packages, the acceptance review plus one learnings line is enough.
- **The number of streams.** The design has six JSON-lines logs, the driver log, decisions, risks, limits, the ACE's state file, and 11 each of plans, boards and team files, plus postboard questions and debriefs. Each new stream adds reading cost for every PM and every replacement. Before adding more, consider folding the postboard answers and the learnings into `records.py` query views over fewer files.
- **Calibration machinery before data.** Monte Carlo forecasts and the lateral tuning knobs are cheap to have, but are not worth tuning until throughput and token data exist.

## 6. Against the earlier review

**Resolved:**
- **ACE overload (its S1):** commissioned register auditors reporting exceptions only, plus the ACE's state file and drain (ORG.md; §10).
- **No standing S4 (its S2):** the outside watch (§10, S0/WP5), the outside-facing step-back question, and user evidence moved to phase 1 (S0/WP6, D-15).
- **No algedonic channel (its S3):** §13 and `alarms.jsonl`.
- **Resource bargain (its S4):** the `limits.yaml` concurrency caps and the shared Mathlib cache (§11).
- **Human in the S1 loop (its S5):** OD-15.
- **Closure while he is away (its S6):** settled by rule rather than by a deputy (OD-16, OD-19). The rule is acceptable.
- **Narrow subsystem autonomy (its S7):** partly resolved by risk-tiered self-approval (§4).
- **Phase 1 self-approval wording (its S8):** fixed in MISSION.md's phase 1 row.
- **Correlated reviewers (its S9):** partly resolved (§7; `limits.yaml` `models`). Because §5 requires the ACE's word for any model other than Sonnet or Haiku, a "different model" means Haiku or a change of stance, which buys little independence.
- **Prose drift (its S10):** COR-1, and `records.py check` flags file names.
- **No post-M3 owners (its S11):** D-14 roles (OD-12).
- **Pull-only channels:** scheduled tasks (OD-17).
- **The ACE holding its own attenuator:** OD-18.

**Remain:**
- The M2 merge is in effect a vote of confidence in the ACE's rehearsal, not a review. Nothing says so.
- The fixed context cost per PM and per replacement remains.
- The 3–4 homeostat still lives in one session, now as a checklist.
- S10 is clarified as an enabling team but is still a full subsystem with its own PM.

**Made worse:**
- **ACE load has partly come back** through calibration, lateral review, learnings mining, alarm closure and the gate on S0's work.
- **The earlier review's own trigger list causes noise.** The overturn and guard-refusal triggers it suggested will be noisy in Claude Code, and the overturn trigger penalises correction (my gap 3).
- **Putting the watch in S0 joined S4 to S3** in the same session. That is my top gap.
- **Channel volume grew.** The earlier review warned that channel capacity grows linearly. Since then the team registry, postboard, watercooler, debriefs and learnings log were added, and PROTOCOL.md grew to 16 sections, raising the reading cost the earlier review flagged.
