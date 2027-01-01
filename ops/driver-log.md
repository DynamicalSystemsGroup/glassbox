# Driver log

Append-only. The ACE's calls, step-backs and hygiene checks, each with its time and evidence.

## 2026-12-30 16:06: step-back (before the mission walkthrough)

- **On mission?** Yes. The work is still the chief engineer's request: ORG.md and MISSION.md, following the
  scoping, contracting and acceptance loops. Every decision point is closed (OD-1 to OD-6).
- **Architecture intact?** Ten subsystems proposed (S1 to S10), with one owner per capability as the rule. Whether
  the list itself has overlaps (routes vs projection vs reflection) is checked by the rehearsal review now running.
- **Burndown:** 3 units left before his merge: rehearsal review, walkthrough, mission PR (5 points estimated).
- **Plan change:** none.
- **Needs him:** the walkthrough, then his merge.
- **Hygiene:** no worktrees or extra branches. Stale copies removed from the working tree (the superseded design
  doc is kept outside the repository). Spike images glassbox-spike and glassbox-spike4 and volumes spike2vol and
  spike4cargo removed. Kept on purpose: volume mlvol (Mathlib cache, 7.7 GB). Other projects' containers untouched.

## 2026-12-30 16:09: rehearsal review of MISSION.md and ORG.md

- A fresh reviewer read both against the decisions, the skills and the prior art. Fixed by the ACE: single-PM
  wording; package breakdown held by each subsystem's PM in `work-packages/<S>/plan.yaml`; one records folder per
  subsystem; phases 2 to 4 reordered so S9 ships its contract and a stub module first, and M2 runs the smoke claim;
  providers ship contract fakes (no duplicated fakes); R-25 excludes S10 from isolated acceptance; checkable bounds
  for R-14 and R-23; R-9 and R-20 marked *(default)*; R-28 aligned to "a Confirm or a refusal"; a locally built
  image pinned by digest; no milestone PR over unaccepted packages; who runs phases 0 and 1; the cost of PM clicks
  stated; three overlaps assigned; the organisation's words added to the glossary; MG8 and MG9 reworded; details
  added after OD-5 marked.
- Cleared: tradespace and byoo are public, so citing them is fine; the stale trees were already removed.
- For him: OD-7 (confirm the delegation and milestone acceptance by merge) and OD-8 (who the human is in the
  acceptance run).

## 2026-12-30T21:33Z: third rehearsal review; step-back before the walkthrough

- Fixed: agent pointers into the right files; rules stated once (dev creation, milestone PRs, red heads, amend and
  reset, attribution); thrash signals now trigger step-backs; worklog events for every lifecycle state; records
  before the mission merge exempt; S0's scope approved by the mission merge; the S8 example consumes S2's audit
  instead of re-implementing it; the contract-change exception carried into SCOPES.md; the full keeper list for
  shared files; a "scope adds" column per type; templates completed; an iteration is one week *(default)*; git:
  PM merge worktrees with detached merges and no rebase of dev, record commits, milestone branches, mission
  branches, unit branches local until merge; S0's plan seeded; worklog union merge.
- Step-back: on mission (the org and protocol layer he asked for); architecture intact; no duplicated rule found
  by the third review beyond those fixed; nothing for him except the two brief items.
- Hygiene: no worktrees, no extra branches, no containers created since the last check.

## 2026-12-30T21:53Z: records as YAML (DIR-8)

Structured content moved out of markdown tables: `mission.yaml` (his choice: mission.yaml + MISSION.md),
`work-package-types.yaml` (team templates now roles + one_of/some_of), `work-packages/decisions.yaml` (every
verbatim quote checked against the old file before it was removed), S0's `plan.yaml`, YAML front matter for
scopes, `board.yaml`, `WPn-review.yaml`; `WPn-decisions.md` folded into the register. Fourteen schemas in
`schemas/`; every structured file in the PR validates; seven planted errors caught. The records tool
(`records.py`: check, query via in-memory SQLite, append, set, board, burndown) replaces the three worklog tools
as S0/WP2's deliverable.

## 2026-12-30T22:21Z: responding to the consultants (OD-12 to OD-18)

Three outside reviews (VSM, agile/PMP, market/UX) saved verbatim in `work-packages/consultations/`. He approved
A, B and C (OD-12) and answered the six questions (OD-13 to OD-18). Applied: the self-approval wording bug; COR-1;
register auditors reporting exceptions; the ACE's calls in the register for his audit; alarms (PROTOCOL §13);
limits and calibration (§14, `limits.yaml`, nothing assumed binding); risk register seeded with ten risks;
risk-tiered self-approval by PMs; parallel gate reviewers with a latency target; merge queue; fakes checked in CI;
forecasts from throughput and cycle time, burnup; the ACE's state file and the collective checkpoint; PMs started
by the ACE; walking skeleton (D-13), role-based maintenance (D-14), user evidence (D-15); R-22, R-24, R-28, R-29
revised; R-30 (MG8 measured) and R-31 (signals not suppressed) added; S0's plan gains the watch, the evidence plan
and the skeleton.

## 2026-12-30T22:30Z: lateral information (OD-19, DIR-9)

He confirmed his gates stay his under OD-16 (OD-19). He directed a team registry, asks between agents, a postboard
and a watercooler (DIR-9). Applied as PROTOCOL.md §15: per-subsystem `team.yaml` plus `ace-team.yaml`, read as
one; asks bounded per unit and logged as `peer-ask`; one YAML file per postboard question; a scheduled, sampled,
time-boxed, ephemeral watercooler capped at 10% of an agent's tokens by schema. Open: whether agents in different
sessions can message each other directly in Claude Code (checked in S0/WP1; until then asks route through PMs).

## 2026-12-30T22:36Z: tuning, debriefs and learnings (DIR-10, DIR-11)

Direct asks are targeted, with a stated reason; the postboard is broadcast; 3 free asks per unit, more with the
PM's permission (DIR-10). The ACE tunes the watercooler and messaging rules in `limits.yaml`; the 10% ceiling stays
his. PMs debrief at every delivery, accepted or returned, and at milestones; abstract lessons go to
`learnings.jsonl`, reviewed at step-backs for patterns that change briefs, roles, types or rules (PROTOCOL §16).
The register's per-acceptance `lesson` field was folded into this.

## 2026-12-30T22:47Z: audit and reconciliation

Two fresh read-only audits (prose coherence; records and schemas) after his iterations. Fixed: OD-19 in ORG; PM
self-approval excludes shared files and is audited in full by register auditors; the PM tier pointed to from every
approval statement; who writes each record (§12); §6 every agent names alarms and debriefs; one list of triggers;
register `by` and overturn/audit-exception rules; alarms reach him by app notification; checkpoint approvals recorded
as CKPT records; push-backs logged; outside watch given a home (§10); reviewers and user-testers kept out of lateral
channels; watercooler share per agent life and per subsystem window; peer asks renamed; glossary gaps filled.
Records: worklog carries peer-ask, ask-granted, pushback and watercooler fields; postboard answers moved to a
union-merged log; ids allocated under the merge lock; alarm closing and plan placeholder rules; limits schema closed,
history updated; empty log files created. My own error: OD-12 to OD-19 and DIR-9 to DIR-11 carried hand-typed times,
some in the future; corrected by COR-2 with bounds from the worklog. Fresh VSM and agile/PMP reviews launched.

## 2026-12-30T22:52Z: second consultant round; human tasks (DIR-12)

Fresh VSM and agile/PMP reviews saved verbatim (`vsm-review-2.md`, `agile-pmp-review-2.md`); proposal in
`round-2-response.md`. DIR-12 applied as PROTOCOL §17: human tasks posted as `human-task` issues with a fallback,
never blocking; recorded in `human-tasks.jsonl`. First issue waits on his yes.

## 2026-12-30T23:01Z: round 2 applied (OD-20 to OD-22, DIR-13, DIR-14)

A to C applied (OD-20) and its review's 22 findings fixed: ids carry their writer (no lock), S0 two PMs named
throughout, records batched hourly, revert-first wording, inner loop matches §12, MISSION S10 start aligned, S0 plan
re-split (WP2 core, WP8 reporting, WP9 lateral, WP10 image and fakes job, trades WP11..n). D1, D2 (OD-21): lateral
channels as experiments with hypotheses and review points; registry for PMs and standing roles; debriefs at
milestones, returns and long packages. E1, E2 (OD-22): M1 in prescreened tranches; consultants (§18, new agent);
simulated user tests on the skeleton each window; milestone merges rest on his spot checks. DIR-13 stated as §14's
principle. DIR-14: product and org trade analysts with tradespace (from PyPI, never a local clone).

2026-12-30T23:04Z: second review of round 2 fixed (19 findings): debrief once for long packages; tranches may be decided early; milestone consultant is the ACE's default reading; registry and watercooler wording; S0 board and team written by the delivery PM; consultations/ and trades/ in the records list (ACE); standing simulated user tests as S0/WP12; lateral review owner and record.

2026-12-30T23:06Z: two clocks (DIR-15, DIR-16): agent-clock limits ballparked at about 10x a human org, around the clock; human clock (his report, his sample, human tasks, the watch) unchanged; limits stated as a design space to calibrate.

2026-12-30T23:15Z: market and UX decided (OD-23): R-32 to R-35 added, R-9 and R-30 sharpened; modules kept (his domains, his tests as human tasks), basic-maths test module added, control theory a stretch item; taglines removed; S0/WP6 split into WP6a-c, phase-2 user tests WP13, watch list and lean-lsp-mcp trade added, RK-12; T9 cards pre-registered; user-testers state what proxies cannot show.

2026-12-30T23:19Z: DIR-17: users bring an MCP-capable client (R-36); setup guides for the two acceptance clients; RK-12 reworded; marimo fallback withdrawn.

2026-12-30T23:21Z: DIR-18: standard MCP only; client matrix (Claude, ChatGPT, Codex, a third-party model in an open harness); conformance check in CI; R-28 clients from different vendors.

2026-12-30T23:21Z: DIR-19: product vendor-neutral like OS-neutral; acceptance agent users and user-testers on two or more vendors; proposal marking no longer names a model.

2026-12-30T23:25Z: DIR-20: lean-lsp-mcp capability subsumed by adoption (R-37); trade study settles how; RK-13 maintainer risk; RK-10 response now include, not compete.

2026-12-30T23:27Z: broad review (three fresh consultants: mission, org docs, readiness). Fixed: R-28 fallback and wording, R-33 as the one hosting exception, R-35 card mapping, R-36 remote-only clients via a test-only bridge with his yes, module counts (basic maths), R-25, R-22 source, S10 vs S9 on the worked example, TC cards located (D-15); PROTOCOL bootstrap clause, phase-0 gate defined, spend and restart alarms (limits added), ace-state refreshed with day-one steps; B5 no longer names the org. Layout change proposed, not applied.

2026-12-30T23:29Z: DIR-21: R-37 is parity with lean-lsp-mcp; adopt first, own implementation if immature; RK-13 response updated.

2026-12-30T23:46Z: DIR-22: 0.1.0 local-only release readiness (D-16, R-38); release tags his; release branches after 0.1.0; S0/WP14 release engineering; release manager in D-14.

2026-12-30T23:53Z: layout change (approved "Go ahead"): product at the root (docs, src, tests, evaluation, build, .github, spikes); org/ for stable structure (rules, mission, schemas, tools, org glossary); ops/ for working data (state, decisions, limits, risks, work-packages, records, logs, teams, postboard, consultations). Delivery records replace reviews and hold acceptance once; register points to them. Front doors AGENTS.md, CLAUDE.md, org/README.md, ops/README.md (old-to-new map) written. History records keep old paths. Fresh review findings fixed.

2026-12-30T23:56Z: third consultant round after the layout change: vsm-review-3.md and agile-pmp-review-3.md saved verbatim. Both: rearrangement better for identity, recursion, traceability and gates; main risk now missing machinery (records tool), unsequenced PM concurrency, unmeasured tokens. Response proposed, not applied.
2026-12-30T23:57Z: market-ux-review-3.md saved verbatim: framing better, evidence none yet; asks for builder-user labelling, expiring provisional locks, a trigger table, recruiting independence, post-release feedback channel, per-vendor TC-2; flags tools-inventory still saying lean-lsp-mcp read-only.

2026-12-31T00:01Z: OD-24 ("Apply all"): third-round response applied: builder-user label, provisional locks expiring at 0.1.0, independent recruiting, human results in the 0.1.0 exit report, per-vendor TC-2 in R-36, TC-4 retargeted, R-37 demand check; lean-lsp-mcp wording fixed in context docs; evaluation/triggers.yaml, docs/design/user-evidence.md, two feedback issue forms; S0/WP2 split (WP15 for CI and pins), both a hard phase-0 gate; PM start order in WPn+2; session-hours spend cap until tokens measured, token proof in WP1; unit_target_hours 2; red-dev alarm on unreverted time; gate PM closes non-trust alarms; report opens with gates waiting by age; daily watch for 14 days.
2026-12-31T00:04Z: DIR-23 (walkthrough stop 1): glassbox depends on and leverages a trusted theorem prover, Lean 4; MISSION intent, owner statements, README and users.md updated.
2026-12-31T00:11Z: walkthrough stop 1 answers: DIR-24 (architecture independent of primary user, R-39), DIR-25 (DSG client domains supported by the module contract, R-40), DIR-26 (docsite required, local for testers, published at first release by him; D-17, R-41, S0/WP16); stop 2 wording fixes (smoke claim false at n = 0; phase 4 modules).
2026-12-31T00:16Z: DIR-27: documentation site on a standard toolchain (Sphinx or MkDocs Material, by trade study in S0/WP16), API reference from rustdoc, doc-gen4, Python autodoc or mkdocstrings.
2026-12-31T00:18Z: DIR-28: scouts added to the office (role, PROTOCOL §7, limits scouts_in_flight 2, scout_hours 1).
2026-12-31T00:20Z: DIR-29: release authority added to governance (MISSION, ORG protocols table, PROTOCOL §12).
2026-12-31T00:24Z: DIR-30: scouts are standing roles with beats (ops/scouts/); the Lean 4 ecosystem beat carries the outside watch, now daily; delivery PM keeps user evidence and the risk register.
2026-12-31T00:34Z: DIR-31, DIR-32: the ACE runs on events only, with the gate PM as chief of staff triaging its inbox (office, queue, now); audits by scheduled task; step-back packs and report drafts by the delivery PM; gate PM on Opus 5.5 at medium effort with a bounded stance.
2026-12-31T00:39Z: DIR-33: alarms go through the ACE inbox; trust and spend to the ACE now and to him the same hour; the rest closed by the gate PM, escalating after alarm_open_hours; all in his weekly report.
2026-12-31T00:40Z: inboxes kept as data (his note: inboxes are more like databases than documents): ops/inbox/ACE.yaml (gate PM) and ops/inbox/chief-engineer.yaml (ACE), schema inbox.schema.yaml; the queue section left ops/state.md.
2026-12-31T00:51Z: OD-25: factoring moves 1-4 applied (records, gates, lifecycle, signals as YAML with schemas; prose cut to context and pointers; fresh review fixes applied); S0/WP17 takes moves 5-10. DIR-34 recorded for the YAML inboxes.
2026-12-31T00:55Z: DIR-35: token and session-hour figures are guidance; spend alarm only on paid extra usage in 2 windows within 7 days; one window goes to his inbox and report.
2026-12-31T00:57Z: stop 7 ripple fixes: TC-7 and TC-8 decided by the ACE (mission change to him); README and .github note the documentation site (local now, published at first release).
2026-12-31T01:04Z: fourth consultant round commissioned at his request (VSM, PMP, market, and first software-architecture and systems-engineering reviews); reports filed verbatim; response written (12 mission items for him, the rest within delegation).
- 2026-12-31T01:14Z OD-26 and DIR-36 applied: the fourth consultant round (M1 to M12 and the delegated set) and his availability as bursty cadence; ripple review's 22 findings fixed; validate, plant and links clean.
- 2026-12-31T01:27Z OD-27 applied: the fifth consultant round (N1 to N5 and the delegated set); ripple review's 15 findings fixed; validate, plant and links clean.
- 2026-12-31T01:56Z Day one: mission merged (d973863); dev created; S0's two PMs started; the five phase-0 scopes approved; S0/WP1a executing.
