# Response to the second VSM and agile/PMP reviews: proposed changes

> **Record.** The ACE's proposal, for the chief engineer's decision. Nothing here is applied. Sources:
> `vsm-review-2.md` and `agile-pmp-review-2.md` (non-binding). Written 2026-12-30.

Both reviewers find the organisation can deliver Mission 1; neither finds a missing system. Both say the same thing
about what is left: variety and work queue up at a few serial points (the merge lock, the office, the ACE's gate in
phase 1, M1), and the newer mechanisms add more coordination than an organisation of memoryless agents on one
machine can use. Where they agree, the item says **both**.

**ACE** marks a change within the delegation (process, limits, work packages). **HIM** marks his call: his gates,
or a change to something he directed.

## A. Serial points (ACE)

- **A1. Tier 1 outside the merge lock** (PMP R1). A PM runs tier 1 on the unit merged onto current `dev` before
  taking the lock; under the lock it only re-merges, runs the affected tests if `dev` moved, and pushes. Record
  appends are batched into one records commit per PM per hour; unique ids come from per-writer ranges, not the lock.
  *Check:* lock held under 20% of the time in phase 2.
- **A2. Separate the office's outward watch from its gates** (VSM gap 1, PMP R2: both). The outside watch, user
  evidence and walking-skeleton findings get their own S0 stream with its own target ("each window's watch done by
  its end", in `limits.yaml`) and its own line in the weekly report, run by a second S0 session, so gate load cannot
  starve it. The office's delivery work in phase 1 (WP4 onward) moves to that session too.
- **A3. Faster gates.** `latency_target_hours` from 24 to 8; past `office_inbound_queue`, PMs stop submitting and
  work from their own ready queue (PMP R2).
- **A4. The ACE's phase-1 gate** (VSM gap 4, PMP rec. 2: both). S0's PM self-approves its phase-1 spikes and user
  tests (T1, T9) under the same full audit as §4; for S0's trade studies and contracts, fresh specialist reviewers
  give first-pass acceptance that stands unless the ACE dissents within the latency target. The ACE keeps sign-off
  on contracts and the decomposition.
- **A5. PMs sized to the machine** (VSM gap 6, PMP rec. 5: both). Phase 1 uses its licence (OD-12) to merge thin
  subsystems so active phase-2 PMs fit `pm_sessions`; PMs start in critical-path order (S2, S5, S1, S7, with S10
  early); a queued subsystem's asks and negotiations go to the office. New risk: Claude Code usage and rate limits.
- **A6. Lockfiles** (VSM gap 2). A unit that adds a dependency in its own crate's or package's manifest may update
  the root `Cargo.lock` or `uv.lock` mechanically, which puts them in its blast zone by rule; the office audits the
  week's new dependencies against the decision rule.

## B. Integration (ACE)

- **B1. Keep the skeleton running** (PMP R5, rec. 4). The smoke claim's end-to-end test becomes S10's first test,
  with fakes swapped for real components as they land; the spike code stays throwaway (R-22 holds). Each of S1 to
  S9 is accepted only once its first cut has joined it. *Check:* an end-to-end run green on `dev` daily from early
  phase 2.
- **B2. Revert first** (PMP R10). Whoever sees `dev` red reverts the merge commit; the owning PM reworks it.
  `dev_red_hours` from 4 to 1.

## C. Quieter signals and lighter process (ACE)

- **C1. Alarm triggers** (VSM gap 3, PMP R9: both). Drop "an overturned register entry" (overturns stay in the
  register and the weekly report, so correcting the office is not penalised). Narrow "guard or permission refusal"
  to one that blocks a unit longer than an hour or touches the trust path.
- **C2. Step-backs** by phase, subsystem acceptance and weekly, not every 10 units (`step_back_units` 50); rule
  changes drawn from the learnings log land at phase boundaries only (PMP R7, R12).
- **C3. Verification depth** (PMP R11). Tier 2's clean-clone rebuild runs nightly and at milestones, not at every
  acceptance; register auditors keep auditing every trust entry in full and sample contract and scope entries.
- **C4. A sampled audit of merge gates** (VSM gap 7): auditors rerun a sample of merged units daily.
- **C5. ACE rule changes in his view** (VSM, the audited party setting the standard). Every change the ACE makes to
  a rule in `PROTOCOL.md`, `SCOPES.md` or `ORG.md` between milestones is listed in the weekly report and always
  included in his OD-18 sample.
- **C6. Split S0/WP2** (PMP R6): first CI, the pins, `check`, `append`, `merge-lock`, `board`; then `trace`, `burnup`,
  `forecast`; the lateral tools last. Each under 21 points.
- **C7. Prove token measurement in S0/WP1** (both). If per-agent tokens cannot be read, record that, and enforce the
  watercooler limit by count and duration instead. One wording for the share (per agent's life, and per subsystem
  per window) in `limits.yaml` and §15.

## D. Lateral information and debriefs (HIM: these adjust what he directed)

- **D1. Lateral channels as calibrated experiments** (both; DIR-11 lets the ACE tune them, but the reviewers propose
  changing who takes part, which is his design). Peer asks go through PMs by default; the watercooler samples PMs and
  long-lived agents (reviewers in standing roles), not one-unit agents, and starts only once S0/WP1 shows sessions can
  talk; a stated hypothesis (for example, an accepted postboard answer or avoided push-back per N sessions) and a
  review point. The team registry lists PMs and standing roles; unit agents are derived from the board.
- **D2. Debriefs.** He said "ideally coupled with milestone delivery (debrief regardless of whether the delivery was
  accepted)". The ACE read "delivery" as every work package delivery. Both reviewers propose debriefs at each
  milestone, each returned work package and long work packages, with one learnings line for each accepted one. Which
  did he mean?

## E. His gates (HIM)

- **E1. Spread M1's review** (PMP R3, VSM: both). M1 stays one merge (OD-1, OD-7), but scopes and the design go to
  him for pre-reading in tranches as they settle, and the rehearsal includes the walking skeleton running in front
  of him. His decisions still come at M1.
- **E2. What M2 is** (VSM). M2 is in effect his confidence in the ACE's rehearsal review of integration; the
  documents should say so plainly, or name what he would check himself.
