# VSM review of the glassbox organisation (outside consultant, non-binding)

> **Record.** An outside consultant's review through Stafford Beer's Viable System Model, commissioned by the
> chief engineer before the mission's structure is locked in. One-off briefing; read-only; advice only. Nothing
> here is adopted unless the chief engineer decides it (`work-packages/decisions.yaml`). Saved verbatim.

## 1. Summary verdict

As written, this organisation can deliver Mission 1, but only if three structural weaknesses are fixed. It is not yet viable in Beer's sense. Coordination (System 2) and audit (System 3*) are unusually strong, stronger than in most human organisations, because fresh AI reviewers are cheap and the contracts, fakes and blast-zone rules really do damp oscillation. The weaknesses all sit above that.

- **The ACE is overloaded.** It holds the S3 oversight, all of S4 and the delegated S5, all in one session with a finite context and no handover protocol of its own. With ten subsystems running in parallel, that session, not the chief engineer, is where variety will run out.
- **System 4 is a phase, not a function.** Outside intelligence is concentrated in phase 1's trade studies and in late user tests.
- **There is no algedonic channel.** The escalation culture ("escalate only once there is no path forward") suppresses alarm signals instead of routing them.

The organisation is also built for the mission's duration. Nothing in it says what persists after M3, although the product's own constraints include a recurring external shock: toolchain bumps.

## 2. The mapping

**Recursion −1 (environment and metasystem above):** DSG and the chief engineer's portfolio (tradespace, scat-tools, byoo), cited in ORG.md's preamble.

**Recursion 0 (system in focus: Mission 1, glassbox v1):**

| VSM element | Placed as | Evidence |
|---|---|---|
| **S1** (operations) | S1–S9, each a PM plus agent teams. S10 (integration) is operational in form (it produces D-11) but cohesive in function. | mission.yaml `subsystems`; MISSION.md High-level plan |
| **S2** (coordination) | The capability map (one owner per capability); interface contracts with fakes; the union board and `records.py board` conflict flags; blast zones checked as diffs; `merge=union` logs; the PMs' channel, stand-ups and weekly sync; the shared-file keeper rule; the thrash triggers | SCOPES.md §2 rules 1–8; PROTOCOL.md §1 (board), §12; ORG.md How the PMs work together |
| **S3** (inside-and-now control) | The office of the ACE (S0): scope approval, acceptance, team additions, contract decisions. The ACE: dependencies, conflicts, lockfiles, step-backs. | ORG.md Authority, Who answers what; PROTOCOL.md §4, §8, §10 |
| **S3*** (audit) | Fresh unit reviewer; acceptance reviewer plus specialist reviewer; trust auditor with planted failures; tier-2 rerun; the ACE re-examining the register (all trust, contract and scope entries, plus 1 in 5 of the rest) | PROTOCOL.md §7, §8; ORG.md "The ACE answers for its office" |
| **S4** (outside-and-then intelligence) | Phase 1 trade studies (T2) and spikes (T1, run "wherever evidence is missing"); user tests (T9, phases 3–5 only); the ACE's step-backs, whose questions are all inward-facing | MISSION.md phase 1, Governance (Evidence); work-package-types.yaml T9; PROTOCOL.md §10 |
| **S5** (identity, policy, closure) | The chief engineer: [owner] statements, the decision rule (users.md §6), the mission, decisions.yaml quoted verbatim. The ACE acts as his delegate inside the approved mission. | MISSION.md Governance; ORG.md chain; decisions.yaml OD-7 |
| **3-4 homeostat** | Implicit, inside the ACE's head. No artefact holds it. | (absent) |
| **Algedonic channel** | None. Escalation goes hop by hop: agent → PM → office → ACE → chief engineer. | ORG.md Escalation; PROTOCOL.md §6 |
| **Environment** | Practitioners (U1–U4); MCP clients and the MCP specification; the Lean FRO's releases, Mathlib, the REPL, Lean Beam, rmcp; the host machine (8 GB, the Mathlib cache) | users.md §2, §6, §8 |

**Recursion +1 (a subsystem, e.g. S3 routes):**

| Element | Placed as | Evidence |
|---|---|---|
| S1 | Units, each a fresh agent in one blast zone | PROTOCOL.md §5 |
| S2 | Disjoint blast zones; the board; the 4–8 agent pipeline | PROTOCOL.md §5, §12 |
| S3 | The PM's merge gate and unit planning | PROTOCOL.md §7; pm.md |
| S3* | The fresh unit reviewer | PROTOCOL.md §7 |
| S4 | **Absent.** The PM has no outward-looking duty. | pm.md |
| S5 | **Absent.** The subsystem's identity is just its scope; "everything else goes to the office". | pm.md |

**Recursion +2 (unit):** one agent with its brief. This is a pure S1 cell, which is correct.

**Elements playing two systems:**

- **S0 is both S1 and S3.** It does operational work (phases 0, 1 and 5: CI, trade studies, contracts) and also controls everyone else. It also convenes S2, so coordination and control share one session. The worst instance is in MISSION.md's phase 1 row: "S0 drafts the interface contracts and the office decides them." That is self-approval. ORG.md says the office's own work goes to the ACE, so the mission text contradicts its own organisation. Fix the wording.
- **The ACE is S3 (oversight), S3* (register audit), S4 and S5-delegate at once.** This is the structural problem; see §4.
- **S10 is an S1 unit doing S3 work** (testing the whole). That is acceptable if its findings go straight to S3 rather than through peer negotiation.

## 3. Variety and channels

**Attenuation to the chief engineer.** Attenuation is strong, maybe too strong:
- He sees intent gaps one at a time, rehearsed reviews, and three milestone merges (MISSION.md Governance; OD-5).
- The defect is that the attenuator is run by the system being regulated. The ACE alone decides what counts as an intent gap. Nothing lets him sample what was *not* escalated.
- Between M1 and M2 (phases 2–3, most of the work) his only inputs are status reports and whatever the ACE judges to be a gap.
- The M2 pull request will cover all subsystem code. He cannot absorb that variety, so his merge is effectively a vote of confidence in the ACE's rehearsal. That is fine if it is stated as such. It is dangerous if he believes the merge is a review.

**Amplification downward.** Amplification is good at the policy level:
- Verbatim decisions, the decision rule, [owner] markers, templates, schemas and the agent library are all strong amplifiers.
- It is weak at the session level. The ACE amplifies into eleven PMs through files alone, and PMs read the four governing documents in full (pm.md). That is a large fixed context cost per PM, paid again at every replacement.

**Channels and transduction.**
- Contracts with fakes are the best transducers in the design: a consumer never needs the provider's internals.
- decisions.yaml is a faithful S5 transducer.
- The board and the register are well formed, but they are **pull** channels. Nothing pushes. AI sessions do not wake on a clock, yet the design assumes cadences: "daily" register review, daily stand-ups, a weekly round (ORG.md). Without a scheduler, the S2 and S3 rhythms only run when the human opens sessions, so the human becomes the system's clock.
- Channel capacity grows linearly: 11 PMs posting daily, plus the register and the worklog. `records.py query` helps, but every reader still pays to read it.
- Drift has already started. DIR-7's outcome names `board.md`/`board.py`, while PROTOCOL.md §1 uses `board.yaml`/`records.py`. Minor, but it shows the records will diverge from the prose unless `check` covers prose references.

## 4. Fitness findings

**Strong:**
- **S2 (anti-oscillation).** SCOPES.md §2's eight rules, contract-before-code and the conflict detection in the union board are the best part of the design.
- **S3*.** It is pervasive and cheap, and it uses planted failures (PROTOCOL.md §7).
- **S5 policy.** It is explicit and traceable (OD-7's V&V trace).
- **State lives in files.** This correctly solves the memory problem of AI sessions.

### Structural gaps

**S1. The ACE is the variety bottleneck and a single point of failure.**
- *Principle:* Ashby's law of requisite variety, and the separation of S3, S4 and S5.
- *Evidence:* ORG.md "The ACE answers for its office" (read every entry daily; re-examine trust, contract and scope entries in full plus 20% of the rest, rerunning the evidence); Who answers what (dependencies, conflicts, defect-versus-bar calls, trade outcomes, spikes); MISSION.md (rehearsal before every review); PROTOCOL.md §10 (step-backs every ten units, plus status reports). PMs have a drain and handover protocol; the ACE only "re-enters from that log after any restart or compaction" (§10).
- *Failure it would produce:* in phase 2 the register grows faster than the ACE can re-examine it. Sampling quietly degrades. Compaction loses the judgement context behind earlier calls. The human's only interface ("only with the ACE", ORG.md) becomes lossy.
- *Remediation:* make the ACE's audit a commissioned S3* function. Fresh auditors rerun the register's evidence and report exceptions only, so the ACE reads exceptions, not entries. Give the ACE a drain and handover protocol and a state file, like the PMs have. Split S4 out (next finding).

**S2. System 4 is not a standing function, and there is no 3-4 homeostat.**
- *Principle:* viability needs continuous outside-and-then intelligence in dialogue with inside-and-now control.
- *Evidence:*
  - The trade studies are phase 1 work (MISSION.md).
  - T9 user tests come only in phases 3–5 (work-package-types.yaml).
  - The step-back questions are all internal (PROTOCOL.md §10).
  - The mission "bets on the Lean FRO" (MISSION.md Intent), pins v4.37.x, and has a custom-code ledger "reviewed at each bump" (users.md §6). No one is charged with watching releases of Lean, Mathlib, the REPL, Lean Beam, rmcp or the MCP specification, or with bringing user evidence in before phase 3.
- *Failure it would produce:* a phase 1 trade decision is overtaken upstream mid-phase 2 (for example, a REPL or Beam change, or an MCP specification revision), and it is discovered at integration. Separately, the UX bet (MG8, built on proposals P1–P15) is first validated by users after the architecture is frozen.
- *Remediation:*
  - Add a standing S4 role, or give S0 a recurring T1/T2 "watch" package each iteration, covering upstream changes, user evidence and the trigger conditions under which a trade's recorded reversal applies. Each T2 already records "what would reverse it", so watch those triggers.
  - Add a fixed step-back question: "What has changed outside, and which plan does it invalidate?"
  - Pull a lightweight T9 (agent user-testers working against the contract fakes) into phase 2.

**S3. There is no algedonic channel.**
- *Principle:* alarm signals must bypass the hierarchy in real time.
- *Evidence:*
  - Escalation is "interrogate and resolve... escalate only once there is no path forward" at every level (ORG.md; PROTOCOL.md §6).
  - Agents report "never to the chief engineer" (PROTOCOL.md §6).
  - The only stop condition is "dev stays green" (§12).
- *Failure it would produce:* a reviewer in S8 finds that `verify` passes a planted `sorry`, a breach of B1/B2. That is a finding that changes what glassbox promises about trust. The protocol makes the reviewer push back to its PM, which fixes it locally, while other subsystems keep merging against the broken assumption for days.
- *Remediation:* an `alarms.jsonl` record, writable by any agent and schema-checked. Define a small set of triggers: a trust-boundary breach; dev red past N hours; an overturned register entry; a guard refusal; the same thrash signal twice. An open alarm blocks the merge gate for its scope (the board already blocks on conflicts) and is surfaced to the ACE and the chief engineer at once. Keep the triggers few; algedonic channels that cry wolf get ignored.

### Significant gaps

**S4. The physical resource bargain is missing.**
- *Evidence:* S3's bargain covers points and roles only. Meanwhile:
  - ten PMs × 4–8 agents (PROTOCOL.md §5) run in per-unit worktrees (§12);
  - Lean needs 2–4 GB of RAM per process and about 8 GB of disk per Mathlib checkout, and an 8 GB machine is "tight" (users.md §6);
  - "Mathlib is never built from source on the chief engineer's machine" (§11).
- *Failure it would produce:* phase 2 thrashes on memory and disk, not on files. The thrash detectors cannot see it.
- *Remediation:* an office-held allocation of concurrent Lean-heavy units, a shared Mathlib cache policy per worktree, and an explicit concurrency cap across all PMs.

**S5. The human is inside the S1 loop.**
- *Evidence:* every PM session, including each replacement "when its context grows large", starts on his click (ORG.md roles table).
- *Failure it would produce:* "keep moving while he is away" does not hold. PMs at their context limit drain and stop, and no new PM can start until he returns.
- *Remediation:* a standing authorisation for the ACE to replace a PM in an existing subsystem, keeping his click only for new subsystems.

**S6. S5 closure.**
- Identity held by one human is normal in VSM, and the verbatim decisions make it unusually durable.
- What is missing is a named deputy, or a stated rule for what halts and what continues if he is unreachable past some threshold. OD-8 already accepts a "designee" for acceptance runs; extend the idea.

**S7. Subsystems are not recursively viable, and autonomy is narrow.**
- *Evidence:* subsystems have no S4 or S5. The PM decides only unit order, staffing, defects and procedural conflicts (pm.md). Every other question goes to one Sonnet session (S0's PM), which also does phase 0/1/5 work and convenes the sync.
- For a finite mission, departments rather than viable units is defensible. Three things make it costly here:
  - S0 becomes a queue;
  - autonomy is spent on mechanics instead of judgement;
  - after M3 the subsystems persist as code with no persistent owner.
- *Remediation:* let PMs approve their own work packages of type T4 or T10 when the work is within the subsystem's approved scope, needs no contract change and touches no B1–B13 boundary. The office audits those approvals afterwards (S3*) instead of gating them. Reserve the S0 gate for contracts, trust and scope.

### Minor gaps

- **S8.** The phase 1 self-approval wording noted in §2.
- **S9.** Every S3* reviewer is the same model family. "Fresh" is not the same as independent, because errors are correlated. Vary the model or the prompt stance for trust reviews, and keep the human-run R-28 run.
- **S10.** Prose and records are already drifting (DIR-7).
- **S11.** No post-M3 recursion is defined: who owns toolchain bumps and the ledger once the PMs are retired.

## 5. Hard-to-change items

**Costly to reverse:**
- the subsystem decomposition and capability map once he approves the initial scopes at M1;
- interface contracts once fakes and consumers exist;
- the ACE as his only interface;
- S0's fused S2/S3/S1 role;
- records as the only state, with the schemas;
- trunk-based `dev` with direct record commits.

**Revisit before locking in:**
1. Split the ACE's load (commissioned audit, a standing S4, an ACE handover protocol).
2. Add the algedonic record before phase 2, not after the first incident.
3. Decide S10's status: a subsystem, or the office's integration arm.
4. Fix the resource allocation for parallel Lean work.
5. Decide the click rule for PM replacement.

The other items (cadences, sampling rate, Sonnet for PMs) are cheap to change later and need not block the merge.

## 6. Questions for the chief engineer

1. How many PM sessions and agents do you expect to run at once, on what hardware, and who arbitrates RAM, disk and the Mathlib cache between them?
2. What wakes the sessions? Is there a scheduler for the daily and weekly cadences and the ACE's register review, or does the organisation only move when you open the app?
3. If you are unreachable for two weeks, what should continue, what should halt, and may the ACE start replacement PM sessions without your click? Is there a designee for System 5?
4. Does "v1 stance: do not future-proof" exclude a standing watch on Lean, Mathlib and MCP upstream and on early user evidence, or would you fund that as a recurring S0 package?
5. Would you periodically audit a random sample of what the ACE chose *not* to escalate, so that you, not the ACE, hold the attenuator?
