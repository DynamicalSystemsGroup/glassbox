> **Record.** A fresh Viable System Model consultant's third-round review, after the layout change (commit
> ee67d3a). Saved verbatim; non-binding (`org/PROTOCOL.md` §18). Written 2026-12-30.

# VSM pass 3: effect of the rearrangement (outside consultant, non-binding)

Checked at commit ee67d3a. I read `org/README.md`, `ops/README.md`, `org/PROTOCOL.md` §12 to §13, `ops/limits.yaml` and `ops/decisions.yaml` OD-20 to DIR-22. I did not run `records.py`, because it does not exist yet.

## 1. Effect on each system

**Overall: better on identity and recursion, neutral on S1 to S3, better on S3\* and the algedonic channel, and unchanged on the ACE's load.**

- **S5, identity: better.** `org/` holds stable policy and `ops/` holds working data (`org/README.md` table, lines 7-11). That is the policy/operations split Beer asks for.
  - The "stable org changes only by the chief engineer's decision or a logged ACE call" rule is now one visible sentence. It also appears in `AGENTS.md` item 1.
  - Residual: "or a logged ACE call" still lets the audited party edit the audit standard. C5 (`PROTOCOL.md:370`) mitigates this by listing every ACE rule change in the weekly report. It is a report line, not a gate.
- **S4: better, but not fixed.** A second S0 session now runs the watch and user evidence, with its own target (`ORG.md:57-59`, OD-20/A2). That was my round-2 gap 1.
  - That session also carries all of S0's own delivery work for phases 0, 1 and 5. The outside view therefore still competes with the ACE's heaviest build workload, though no longer inside the gate queue.
  - `watch: weekly` is on the human clock (`limits.yaml`). Everything else is now about 10x faster, so S4 is the slowest loop in the system.
- **S3: neutral to better.** The gate target fell from 24 to 1 hour (DIR-15). The A4 first-pass delegation to specialist reviewers is in place (`PROTOCOL.md:260-262`). The ACE still signs contracts and the decomposition.
- **S3\*: better.**
  - Delivery records replace reviews, and one named writer, the gate holder, owns each record (`PROTOCOL.md:263-278`).
  - Merged-unit reruns are sampled at 0.1 (`limits.yaml`, C4), which closes my round-2 gap 7 on paper.
  - Only the register auditors audit the ACE's S0 gate, which is the ACE's own records.
- **Algedonic channel: better.** The overturn trigger is gone. The guard-refusal trigger now needs a block longer than `guard_block_hours` or contact with the trust path (`PROTOCOL.md:513-526`). That is my round-2 gap 3.
  - New: the token-overspend trigger is inert while `tokens_per_window_max: null`.
  - New: the rule "the ACE notifies the chief engineer the same hour" was written for a human-clock channel. On the agent clock, alarms fire at 15-minute thresholds, so volume could rise.
- **S2: neutral.** Lockfiles are now in the blast zone by rule (`SCOPES.md:60`, A6). Hourly record batching and writer-scoped records (`PROTOCOL.md:454`) reduce lock pressure.
- **Variety balance: neutral.**
  - Down: lockfile rule, delegated first-pass acceptance, `step_back_units` 50.
  - Up: the front doors, the `ops/` tree and the old-to-new path map (`ops/README.md`). These add reading cost for every agent. `PROTOCOL.md` is 704 lines, up from 564 at my round-2 review.
- **Recursion: better.** `ops/work-packages/<S>/`, `ops/records/<S>/`, `ops/teams/<S>.yaml` and `ops/debriefs/<S>/` repeat per subsystem. A PM can find its own S3, S4 and S5 artefacts by path.
  - Gap: recursion 1's S4 is still only "read learnings" (`pm.md`).

## 2. Round-2 findings

**Resolved on paper:**
- S3/S4 separation (partly).
- Lockfile rule.
- Noisy alarm triggers.
- ACE phase-1 gate.
- Sampled audit of merge gates.
- ACE rule changes visible (C5).
- Debrief load (OD-21).
- Watercooler sampling, with a hypothesis and review point.

**Remain:**
- The M2 merge is a vote of confidence in the ACE's rehearsal. OD-22 accepted that and added spot checks and consultants, but `MISSION.md` does not say so plainly.
- Per-PM fixed reading cost.
- The homeostat is a checklist in the ACE's session.
- Token measurement: it is only scheduled, in S0/WP1. The share wording still has two definitions in `limits.yaml` (lines 51-52) and §15.
- `pm_sessions: 6` includes S0's two sessions, so only four subsystem PMs run at once (S0 plus S1 to S10).

**New:**
1. **Every control loop depends on tooling that does not exist.** `org/tools/` is empty and `ops/records/` is empty. Schemas, `check`, `merge-lock`, `sample`, thrash counting and the weekly report all need `records.py`. The design is viable on paper. The first days run on manual bootstrap (`state.md`, day one).
2. **The ACE is still one session.** It gates S0's non-delegated work, closes every alarm, owns limits, writes S0's delivery records and runs the step-backs.
3. **Speed mismatch.** 15-minute and 1-hour agent loops sit beside weekly human loops, with no stated rule for what happens when the chief engineer is away for weeks. OD-19 only says "never waits".

## 3. Top three viability risks and the cheapest fix

1. **Ungrounded control loops, because the tools are missing (new finding 1).** Falsifiable: if `check`, `append` and `merge-lock` are not green by the end of phase 0, the register and audit sampling were manual in phase 1 and log lines contain schema errors.
   - Cheapest fix: make S0/WP2's first slice (`check`, `append`, `merge-lock`) a hard phase-0 gate. The phase-0 acceptance in `state.md` already points this way. Add "no phase 1 start with the audit sampler unbuilt". Cost: one gate line.
2. **The ACE as the sole S3 and S3\* point, so its overload hides.** Falsifiable: in phase 1 the median office gate latency exceeds 1 hour, or an alarm waits more than 1 hour for the ACE to close it.
   - Cheapest fix: allow the gate PM to close non-trust alarms (guard blocks, session restarts) and keep only trust and token alarms for the ACE. Report closure latency in the weekly report. Cost: one rule edit and one report line.
3. **S4 at the pace of the slowest clock, paired with a weak S5 channel.** Falsifiable: no watch outputs reach a decision in the first 4 weeks, or the chief engineer's weekly report goes unanswered for more than 2 cycles and gates pile up unseen.
   - Cheapest fix: run a trial watch each day in the first two weeks, then relax to weekly. Add a "gates waiting on him, by age" line at the top of the report. Cost: a limits entry and one report line.

Verdict: viable in structure, unproven in operation. The next autonomy risk is missing machinery, not missing systems.
