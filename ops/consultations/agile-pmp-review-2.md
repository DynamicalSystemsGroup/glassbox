# Second review of the glassbox Mission 1 organisation: agile and PMP view

> **Record.** An independent, non-binding desk review by an outside consultant (PMP programme manager and scaled-agile coach), commissioned by the chief engineer before anything structural is locked in. Read-only and advice only. `work-packages/decisions.yaml` governs.

## 1. Verdict

The set-up can deliver Mission 1, but at roughly half the parallelism the documents suggest. Three serial points will set the pace: the M1 batch gate, the office and ACE gates, and the merge lock with tier 1 run while the lock is held. The newer mechanisms will cost more in coordination than they return until they are trimmed or tested.

Each claim below can be checked against the worklog.
- **Merge lock.** In phase 2, the merge lock is held for more than 40% of wall-clock time once four or more PMs are active.
- **Gate waits.** Median gate wait (`scoped`→`approved` plus `delivered`→`accepted`) is more than the median build time of the units in the same work package.
- **M1.** M1 is the single longest wait in the mission.

If none of these is true by the first phase-2 step-back, my verdict is too pessimistic.

## 2. Strengths worth keeping

- Contract-first work. Providers ship fakes, and fakes are checked against the provider's contract tests in CI (PROTOCOL §7).
- One owner per capability.
- The blast zone is the diff.
- Fresh reviewers who run the work. Tests are written first and the failing run is shown.
- Trunk-based git with union-merged append-only logs (§12).
- A walking skeleton before contracts freeze (D-13, S0/WP7).
- A risk register (`risks.yaml`).
- Forecasts by Monte Carlo over throughput, plus a burnup with a scope line (§10).
- All three constraints are measured, with one file of limits and a calibration loop (§14, OD-13).
- Risk-tiered PM self-approval, audited in full (§4).
- A traced delegation with V&V (OD-7).
- OD-19's "work continues while his gate waits".

## 3. Risks to delivery, ranked

**R1. The merge lock serialises tier 1.** §12 says to take the lock, fetch, merge, run tier 1 ("the full suite"), push, then release. Lean builds plus the Rust and Python suites mean minutes to tens of minutes per merge, all of it under the lock. Every record append also commits to `dev`: worklog, register, postboard, alarms and id allocation, the last "under the merge lock". Records therefore compete with code for the same lock and the same CI. CI runs on two architectures for every push to `dev`. Little's law applies: lock hold time × merges per hour caps throughput for the whole organisation, whatever `agents_per_subsystem` says.

**R2. The office and the ACE as a single gate, with a widening remit.**
- *The office.* One Sonnet PM session (ORG roles table; pm.md) does all of the following:
  - approves every non-T4/T10 work package;
  - accepts every work package;
  - decides contracts;
  - keeps all shared files;
  - dispatches auditors for every PM self-approval;
  - runs the outside watch, the risk register, the sync and the watercooler;
  - delivers phases 0, 1 and 5 itself.
- *Office overflow.* `office_inbound_queue: 10` is a number with no defined behaviour when it is exceeded.
- *The ACE in phase 1.* Almost all phase-1 work is the office's own: T1, T2, T3 and T9. That work goes to the ACE (§4, §8), which also holds the step-backs, the audits, the calls and the driver log in one context. In phase 1, the ACE is the gate.
- *Gate latency.* The 24-hour target is slow for agents whose units land in hours. A work package can spend about 48 hours in two gates for a few hours of build.

**R3. M1 is one large batch.** At one gate he approves:
- the design review;
- eleven initial scopes;
- the user evidence and the primary user;
- MG8's thresholds;
- any revised decomposition.

R-22 holds all kept code until then. OD-19 allows preparation to continue, but the critical path idles. This is also the point of greatest governance load on the chief engineer.

**R4. Half the plan's parallelism is capped away, unsequenced.** `pm_sessions: 6` covers S0 plus S1–S10, which is eleven, against "S1 to S9 in parallel". The remaining subsystems wait their turn (§14), with no rule for which goes first. Claude Code usage and rate limits are a fourth constraint. They are not tokens or calendar time, and they will cap the effective concurrency of about 6 PMs × 4 agents. Neither appears in `risks.yaml`.

**R5. Integration between M1 and S10's first cut.**
- The skeleton is thrown away under the spike rules.
- Phase 2 accepts S1–S9 against fakes.
- S10 begins "as soon as two subsystems have a first cut", but nothing enforces it.
- Between M1 and that first cut, nothing runs end to end.

RK-2 (wrong contracts at the S3–S6 seams) stays live through phase 2.

**R6. The records tool is the critical path, and it is oversized.** S0/WP2 bundles all of the following:
- CI on two architectures;
- the pins;
- the image;
- `records.py` with fourteen subcommands, including forecast, watercooler, learnings and id allocation.

That cannot fit in 21 points, so it breaks SCOPES §2 rule 4. S0/WP1 is similarly bundled. Every agent writes through `records.py` and CI runs `check` on every push. A defect in it stops the organisation.

**R7. Calibration lacks data.**
- `tokens` is recorded "where known" (§10). If per-agent tokens cannot be read in Claude Code:
  - the 10% watercooler ceiling cannot be enforced;
  - the token constraint cannot be measured;
  - cost per accepted work package is unknown.
- Phases 0–1 are T8, T2, T3 and T9 work, so the Monte Carlo has no T4 history until well into phase 2.
- `step_back_units: 10` will fire every few hours at phase-2 rates, and each firing is a ten-question driver-log entry. Step-backs that frequent give noise, not calibration.

**R8. Lateral mechanisms don't fit stateless agents.** §5 says "agents keep no memory between units", so the registry lists agents that live for one unit.
- *Peer asks* reach an agent mid-task that may retire within the hour.
- *The watercooler* would interrupt agents working in a bounded blast zone, and fill their context with chat the task does not need. "Favouring agents who have not met" is close to empty when every agent is new.
- *Budget wording.* The watercooler budget is "over its life" in §15 but "in a reporting window" in `limits.yaml` and DIR-9.
- *Where knowledge lives.* The durable holders of knowledge are the PMs and the files. The postboard fits this; the watercooler mostly doesn't.
- *Reachability.* Whether any of this is technically possible is still open (S0/WP1).

**R9. Alarm noise and governance load.** "A guard or permission refusal" is an alarm trigger (§13). Each alarm blocks merges in its scope and notifies the chief engineer within the hour. Permission prompts are routine in Claude Code, so this trigger alone could make alarms noise. Every overturn raises an alarm too, including overturns of self-approvals found by audit.

**R10. Red `dev` with no revert-first rule.** A red head is "fixed forward at once by the unit that owns it" (§12). That agent has already retired. With one trunk, red blocks every PM's tier 1. Four hours (`dev_red_hours`) is long when ten teams are blocked.

**R11. Verification is layered six deep on trust work.** The same evidence is rerun by:
1. the unit reviewer;
2. the PM's merge gate;
3. the tier-2 rerun;
4. the acceptance reviewer;
5. the specialist reviewer;
6. the register auditor.

Tier 2 also requires a clean-clone rebuild at every work-package acceptance. This spends Lean-heavy slots, of which there are four, on re-checking.

**R12. Debriefs and learnings risk rule churn.** A debrief at every delivery is cheap, because it works from reports. The risk is that the ACE turns clusters into changes to briefs, roles or rules at every step-back. Shared files would then change during flight, and every PM would have to re-read them.

**R13. Scope and traceability: low risk.** The trace in front matter, `records.py trace` and the untraced-requirement refusal are sound. The collective checkpoint is rare under OD-17. Its cost is that draining eleven PMs through one lock may take hours.

## 4. Recommendations, ranked

1. **Get tier 1 out of the lock.** Run tier 1 on the unit branch merged onto the current `dev` before taking the lock. Under the lock, only fast-forward and push; if `dev` moved, re-merge and run affected tests only. Batch record appends: one records commit per PM per hour, ids drawn from per-writer ranges rather than under the lock. *Cost:* a few lines in §12 and in `records.py`. *Success:* lock held less than 20% of the time; push rejections under 10%.
2. **Split the office and staff phase 1.**
   - Let S0's PM self-approve phase-1 T1 and T9 work under the same audit rule.
   - Give the office a second gate session, or move its delivery work (WP4–WPn+2) to a separate S0 delivery PM.
   - Cut `latency_target_hours` to 8.
   - Define what happens past `office_inbound_queue`: PMs stop submitting and pull from their own ready queue.

   *Cost:* one more session and one logged call. *Success:* median gate wait under 25% of work-package lead time.
3. **Spread M1 out.** Send scopes and the design for his pre-reading in tranches as they settle. M1 stays one merge (OD-1, OD-7), but the review work happens before it. Rehearse with the walking skeleton running in front of him. *Cost:* ask events spread over phase 1. *Success:* elapsed time from the last scope ready to the M1 merge under 3 days.
4. **Keep the skeleton running.** Keep the smoke claim's end-to-end test as S10's first test, swapping fakes for real components as they land. The spike code stays throwaway, so R-22 holds. Make "a first cut joins the skeleton within N days" an acceptance condition for S1–S9. *Success:* an end-to-end job green on `dev` every day from early phase 2.
5. **Sequence PMs, and merge subsystems where the map allows.** Use the phase-1 latitude to group subsystems (OD-12) so that subsystem PMs fit `pm_sessions`. Order starts by the critical path: S2, S5, S1, S7, with S10 started early. Add a risk for Claude Code rate and usage limits. *Success:* no subsystem waits for a PM slot for more than a reporting window.
6. **Cut S0/WP2 down.** First: CI, pins, `check`, `append`, `merge-lock`, `board`. Later work packages: `trace`, `burnup`, `forecast`, then `team`, `post`, `watercooler`, `learnings`. *Success:* each work package is under 21 points and phase 0 is accepted without the lateral tooling.
7. **Prove token measurement in S0/WP1.** Before anything relies on it, show that per-agent tokens can be read. If they can't, record the fact and enforce the watercooler limit by count and duration. *Success:* `tokens` present on over 90% of `done` records.
8. **Run lateral mechanisms as experiments.**
   - Peer asks go through PMs by default.
   - The watercooler samples PMs and long-running agents only, starting at the lowest cadence the ACE judges useful.
   - Record a hypothesis now, for example "an accepted postboard answer or avoided push-back per N watercooler sessions", and a review point at which to retune it.

   DIR-9 to DIR-11 stand; this is the calibration they foresee. *Success:* a measured return, or a lowered cadence by logged call.
9. **Fix the alarm noise.** Drop the routine permission-refusal trigger, keeping refusals that block a unit for over an hour. Add revert-first: whoever sees a red `dev` reverts the merge commit, and the owning PM reworks it. Set `dev_red_hours` to 1. *Success:* alarms under one a week, with none withdrawn as noise.
10. **Set step-backs by time or phase, not unit count.** Use `step_back_units` of at least 50, or weekly. Apply learnings-driven rule changes at phase boundaries only. *Success:* the driver log holds step-backs that change limits, not routine ones.

## 5. Process overhead

These are heavier than eleven or fewer sessions on one machine need:
- **Six reruns of the same evidence.** Keep the unit reviewer, the specialist at acceptance, and auditors for self-approvals. Make tier 2's clean-clone rebuild a milestone-only and nightly check, not a per-work-package one.
- **Daily auditors on trust, contract and scope entries** that specialists already reviewed. Sample them instead.
- **Debriefs at every work-package delivery.** Make it every milestone, plus any returned work package.
- **A ten-question step-back every 10 units.**
- **The watercooler as specified for one-unit agents.**
- **Fourteen `records.py` subcommands before phase 1.**
- **Per-append commits to `dev`.**
- **Eleven boards and team files** where four or five teams would do.

Individually each is defensible; together they turn an agent organisation into a bureaucracy that measures itself. My test for each: if the worklog shows it never changed a decision in two reporting windows, cut it.

## 6. Against the earlier review

**Resolved**
- *Risk register:* `risks.yaml`, RK-1–RK-10.
- *Forecasting:* Monte Carlo over throughput, a burnup and tokens (§10).
- *Asks of his time:* the `ask` event.
- *WIP limits and a merge queue:* `limits.yaml`; `merge-lock`.
- *Fakes:* checked against contract tests in CI.
- *Second module stub* in phase 2.
- *Agent user-testers early:* D-15, T9 in phases 1–2.
- *Team-level learning loop:* §16.
- *Parallel reviewer sessions and risk-tiered approval:* §4.
- *Auditing* moved from the ACE to fresh auditors.
- *Trade-study time box.*
- *Weekly reporting window.*
- *DIR-7 correction:* COR-1.
- *PM starts without his click:* OD-15.
- *Constraints:* OD-13 answers the earlier question about what binds.

**Partly resolved**
- *Late integration.* The skeleton exists, but it is thrown away, and nothing runs end to end between M1 and S10's first cut (R5).
- *Team count.* Phase 1 may merge subsystems, but each keeps a PM, and `pm_sessions: 6` now caps parallelism with no sequencing rule (R4).
- *Merge queue.* It exists, but it holds the lock across the full suite (R1); "affected tests" was not adopted.
- *Booking the human pass early* and *rehearsing the agent pass in phase 3:* I found neither stated.

**Made worse**
- *Office load.* The office now also runs the watercooler, auditor dispatch for self-approvals, the outside watch and the risk register. Separating its delivery work from its gate role, recommended last time, was not done (R2).
- *Records.* Lock contention and commit volume on `dev` grew with each new log (R1, R6).
- *Alarms* carry a noisy trigger that reaches the chief engineer (R9).
- *Overhead.* The improvement loop I asked for is now a debrief at every delivery, learnings, push-back mining and step-backs every 10 units: more process than the problem needs (§5).
