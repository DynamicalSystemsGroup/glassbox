# The ACE's response to the fifth consultant round

Five reviews, filed 2026-12-30:
- `vsm-review-5.md`
- `agile-pmp-review-5.md`
- `market-ux-review-5.md`
- `software-architecture-review-2.md`
- `systems-engineering-review-2.md`

The advice is non-binding (`org/PROTOCOL.md` §18).

## The round in one paragraph

All five reviewers found that round 4 was taken up. Four of them say, in so many words, that the mission is ready to merge. The fifth, the market review, says nothing it raises blocks phase 0. No finding is structural.

What remains falls into three groups:
- **The watchdog's own failure modes:** who watches it, what "moving" means, the path for audit exceptions, and alarm fatigue.
- **Phase 1's ordering:** measurement should come before the contract-shaping decisions, and reflection should be in the skeleton.
- **Estimates and verifiability:** WP2a, the phase-1 chain, M1 to M3 criteria that do not yet say how they are checked, and the human-time prior.

## Checked and set aside

Two systems-engineering claims do not hold:
- **R-20 tagged `process`.** It is not: the five process tags are R-22, R-25, R-27, R-29 and R-31.
- **The held-out partition missing.** It is in S0/WP6b.

The reviewer is right that R-40 carries `firm` while its text holds a stretch clause. WP18's split resolves it into a firm paper fit and a stretch module.

## For him: mission items (N)

- **N1. Reflection in the skeleton** (architecture 2). D-13's Mathlib real-number slice runs through reflection, with at least one real-valued sum or derivative. WP11..n adds a reflection-scale spike to size the intermediate representation. The thin optimisation claim moves from phase 3's exit into phase 2's running skeleton.
  - *Why:* the reflection representation is the contract everything hangs on, and today it is tested only on ℕ and ℤ arithmetic.
  - *Cost:* about one to one and a half weeks of phase-1 effort.
- **N2. The drive-Lean revisit becomes mandatory** (architecture 3). R-37's "may revisit" becomes "revisits". It uses a half-day wrapping spike: lean-beam-mcp or lean-lsp-mcp behind a trivial adapter, measured for latency, restart and version lag.
  - *Why:* item 1 is the largest custom component, and the decision rule discourages it.
- **N3. A first-quarter floor after 0.1.0** (market 1). The "After 0.1.0" section gets a number and a decision: fewer than 5 external first results by day 90 means a debrief into the cards and a cohort change. The weekly reader becomes a dated triage sweep, with the date of the last sweep shown in his report, which suits bursty availability. The reader is named before the tag.
- **N4. R-32's decision table** (market 3). R-32 gets a table of TC-1 band by TC-3 band, with the decision in each cell. "TC-3 passes" means 10 or more.
  - *Why:* today TC-1 failing with TC-3 between 4 and 9, the likeliest case, reads two ways.
- **N5. Two more M1 criteria** (market 2, systems engineering 4). First, the README names its first reader (WP6a's cohort) and gives a quickstart. Second, every hazard maps to a requirement or a risk, with a floor that a timeout, crash or out-of-memory kill reads "unknown", never "valid".

I recommend all five.

## Within my delegation (D), to apply with his go-ahead or on my own call

### Office health (VSM 1–3, 5–7; PMP 5)

- **"Moving":** defined from any agent's git or worklog activity in the last N hours, not from the gate PM's activity.
- **Watchdog heartbeat:** the watchdog writes a last-run stamp, and his report shows it with any missed runs. The phase-0 gate requires a kill test: stop the gate PM and see an entry arrive.
- **Inbox-incomplete check:** it also covers auditor exceptions and scout findings addressed to the ACE. The scheduled audit task may write auditor exceptions to the ACE's inbox itself, as a second writer in `records.yaml`.
- **Fewer repeat alarms:** one open entry per check, updated in place with its age and count. He is notified on first raise and again at 4 hours and at 24 hours.
- **New checks:** `audit-missed`, and "the oldest item in his inbox, and whether it blocks a phase".
- **Blocked-gate rule:** while his inbox blocks a gate, the office pre-stages the next phase's scopes and pulls forward work that is not gated, and records the idle time.
- **Burst brief:** a one-page digest whenever he opens a session, alongside the weekly report.
- **Cadence estimator:** answers are clustered into bursts, and burst gap and size are reported, not hours.
- **RK-14 trigger:** "no answer for N days while agents are blocked".
- **New risk:** a risk for false-alarm load on him.
- **Review dates:** RK-9, RK-11 and RK-14 get review dates.
- **Bootstrap end date:** the delivery PM's bootstrap dispatch of audits ends when S0/WP1a lands, written into the phase-0 gate.
- **Scout coverage:** the scout beats record what they covered, so a beat that found nothing differs from one that did not look.

### Plan and estimates (PMP 1–4; architecture 1, 5, 6; SE 1, 4)

- **Phase-0 gate:** remove its duplicated conditions and correct the WP3 note. WP17 lands by the phase-1 start, or is deferred by a logged call.
- **Points and calendar:** a point-to-hours guess in `limits.yaml`, recalibrated at the first step-back. The first forecast is marked "no cadence data".
- **WP2a:** re-estimated at 21, or the three OD-26 checks split off the critical path.
- **Missing estimates:** estimates for WP8, WP9, WP10, WP12, WP14 and WP16, and WP6c estimated in his hours.
- **Split WP4 in two:** WP4a covers the logical decisions. WP4b covers the representation, transport, pool keys, cache and lease, and stays provisional until WP7 reports. A half-skeleton starts as soon as WP4a lands. A WP7 finding reopens a WP4b decision at no change-control cost before M1.
- **Split the contracts work package:** WPn+1 is divided by contract group.
- **WP19 before the contracts:** WP19's control-structure pass comes before WPn+1, and its requirements feed WP18.
- **WP8 before WP18:** WP8's `trace` is accepted before WP18. WP18's acceptance needs a live check that every requirement has goals, subsystems and a method. It also needs a B1–B13 matrix with a named negative test in each cell, never "review", and no requirement over one "shall" or about 40 words without a reason. Ids stay stable through the split (R-28.1).
- **Client checks in WP7:** WP7 adds per-client rendering checks and Loogle's memory to the benchmark.
- **Breaking contract changes:** S10 sizes each one, and the register counts them.
- **The M1 pack:** treated as his largest ask, with an hours figure.

### Verifiability (SE 3, 5; architecture 4; market 4–6)

- **M1:**
  - the §8 items are listed by number;
  - "top risks" becomes every risk at or above a stated score;
  - the skeleton's evidence is a transcript per contract.
- **M2 and M3:**
  - M2 says what "accepted" means;
  - M3 names who runs the configuration audit and with what;
  - an M2 integration baseline is added to §9.
- **Baseline manifest:** a `baseline.yaml` listing configuration items and versions at M1: contracts, fixtures, thresholds and trade-study outputs.
- **"Rust relays" contract test:** a fake Lean emitter whose verdict Rust must pass through unchanged, and a check that no Rust crate parses status text.
- **Report lines:** his report gains a "human results received against needed" line.
- **WP6a's channel:** WP6a's one-pager names the channel that reaches its cohort, as one decision for him at M1.
- **Card-commit record:** who read the scout's output before a card was committed is recorded.

## Not adopted

- **Moving WP17 out of phase 0 now** (PMP 7). Decided at the phase-0 gate instead, as the reviewer suggests.
