# Market and user review, round 4 (glassbox, branch mission/1)

Method: I read the files named in the brief, the mission requirements R-30 to R-41, and `evaluation/`. I ran only read-only checks.

## Verdict

The evidence machinery has improved a lot since round 3. Almost all of my round-3 "not enough" items now exist on paper. The market itself is still unnamed. The mission has an evidence plan but no adoption plan.

- **What 0.1.0 will test.** A local-only 0.1.0 will test trialability and fidelity. It will not test demand.
- **Who will install it.** The likely installers are Lean and MCP early adopters, plus the chief engineer's own network.
- **Deliberate wording.** I say "on paper" because `evaluation/cards/` does not exist at all, and `docs/design/user-evidence.md` has an empty table (its text: "No evidence yet").

## What improved since round 3

I checked each of these against the files.

1. **Provisional locks now expire.** R-30 and R-32 say a lock resting on agent stand-ins and desk data expires at 0.1.0. Until a human result replaces it, the mission "does not call that measure measured". This was my round-3 item 1, now addressed.
2. **A trigger table exists.** `evaluation/triggers.yaml` has all ten cards (TC-1 to TC-10), each with a fail line, a change, a decider and `days_to_decide`. This was my round-3 item 2.
3. **The recruiting split is a rule.** At least 6 of 12 interviewees must be unconnected to the chief engineer (R-32; `plan.yaml` WP6c). This was my round-3 item 3.
4. **Builder-user results are quarantined.** They are labelled in R-30, `user-evidence.md` and `evaluation/README.md`, and kept out of the thresholds.
5. **A feedback channel exists.** There are two issue forms, `claim-not-stated.yml` and `first-result-friction.yml`. They collect the fields I asked for: client and model, machine, minutes, and the claim in the user's own notation.
6. **Per-vendor drafter miss rates are in R-36's check.** This is my round-3 item 5.
7. **R-39 makes the architecture independent of the primary user.** This removes my worry that the primary-user decision could force a redesign.

## Findings, ranked

### 1. Pre-registration is claimed but not yet checkable (high; cost: low)

- `evaluation/README.md` says each card is "committed before any data is gathered (its commit proves it came first)". `evaluation/cards/` does not exist.
- The agent runs (WP6a and WP6b) can start in phase 0 or 1 without a card. Nothing in CI or the records check enforces card-before-run.
- **Recommendation.** Make the check mechanical:
  - Add a `records.py check` rule that every `evaluation/runs/<date>-<card>/` has a card file whose first commit is earlier.
  - Commit all ten card skeletons as the first act of WP6a.
- **Cost.** About half a day for the rule, and a small amount of agent time for the card text.
- **Refutable.** It fails if any run directory predates its card in `git log`.

### 2. The R-32 branch has a gap, and the TC-1 and TC-3 thresholds do not line up (high; cost: low)

- R-32 fires on TC-1 "at most 1 in 12" real U1 instances and TC-3 "10 or more" public incidents.
- `triggers.yaml` says TC-3 fails at "3 or fewer".
- If TC-3 lands between 4 and 9, neither the branch nor the "U4 emphasis drops" outcome is defined. The same applies to TC-1 results between 2 and 5.
- That middle band is the most likely outcome for a niche subject like this.
- **Recommendation.** Add a third state, "inconclusive", with a named default, such as "keep U1 first and re-run TC-1 with a different recruit pool". One line per row in `triggers.yaml`.
- **Refutable.** The test is whether a reader can derive the decision for TC-3 = 6 from the files alone. Today they cannot.

### 3. Sample sizes cannot carry the thresholds, and no decision is tied to their confidence (medium; cost: low)

- TC-5 uses 5 non-Lean-users (WP13) with "under half succeed". Three of five meeting the bar passes, and 2 of 5 fails.
- Per-card replications for TC-2 and TC-9 use 5 to 6 people.
- A median over 5 timings is fragile. TC-5 also counts the time spent connecting the client, which varies widely by client.
- **Recommendation.**
  - Report intervals, or at least the raw times and the failures.
  - Treat TC-5 as a screen for blocking problems, not a measurement.
  - State in `triggers.yaml` that one more round is allowed before the hosted path (R-33) is triggered.
- **Cost.** A few sentences. The R-33 hosted path is the expensive branch, so it is worth guarding against a false positive from 5 people.
- **Refutable.** It fails if TC-5 can fire R-33 on a 2-versus-3 split.

### 4. Deciders are mostly the ACE, who also owns the evidence (medium; cost: low)

- Eight of the ten cards have the ACE as decider. The ACE's agents run the agent stand-ins and write `user-evidence.md`.
- The mission-changing rows say "mission change to him", but the row "changes" for TC-2, TC-7 and TC-8 are product-shaping.
- R-31 and the register give the chief engineer an audit, but nothing makes him see a failed card.
- **Recommendation.** Add a trigger-fired line to the periodic report: card, result, decision taken. This is a reporting rule only, not a new gate.
- **Refutable.** It fails if a fired trigger can be absent from what he reads.

### 5. The market is described by hypotheses, not by a named first user (high for adoption; cost: medium)

- U1 (the non-expert practitioner) is still `docs/users.md`'s first row. Its only support is the chief engineer's own domains, as I said in round 3.
- R-32 plans to move the acceptance test toward U4 and U2 if U1 fails.
- This is a good hedge, but it is a hedge for the acceptance run, not an answer on who installs 0.1.0.
- **Recommendation.** Before M1, name one concrete reachable cohort for the release. Examples: control-systems researchers who already post Lean artefacts to arXiv (TC-1's trace half), or Lean users who also use AI assistants. Write a one-page job-to-be-done for them.
- **Cost.** About one day of desk work, and WP6a can do it.
- **Refutable.** It fails if 0.1.0's README does not name its first reader.

### 6. The client-domain additions (R-40) are scoped correctly but their value is untested (medium; cost: none)

- R-40 says "on paper" at M1, with thin modules as stretch and "not part of good enough". That protects focus. R-39 makes the contract independent of the primary user.
- Weakness. The paper fits are reviewed by "the chief engineer and his team as builder-users". These are the same people who defined the domains, and their results count toward nothing (R-30).
- So R-40 shows the contract can express those domains. It does not show anyone outside the team wants them.
- **Recommendation.** Ask each TC-1 interviewee which of the four client domains, if any, matches their work, and record the answer.
- **Cost.** One question per interview.
- **Refutable.** It fails if no outside interviewee names one of the four.

### 7. The docsite helps trial but adds risk to the trial clock (medium; cost: low)

- R-41 serves adoption in three ways: testers read it locally, the MCP schemas render from the server, and publishing waits for the first release.
- Risk 1. The site is a new prerequisite for TC-5, because the local serve command and the client setup guides (R-36) are both in the trial path. If the site build or serve step adds friction, TC-5 measures the site as well as the product.
- Risk 2. Phase 1 gains WP16, which is a trade study plus a skeleton. This is not the heaviest item, but it takes effort from the evidence work.
- **Recommendation.**
  - Record time-to-first-result with and without the site step.
  - Keep a plain README quickstart as the fallback, so the 60-minute clock does not depend on the site.
- **Cost.** Almost nothing.
- **Refutable.** It fails if TC-5's timing cannot be split by step.

### 8. The path from 0.1.0 to real users is not planned (high; cost: low to medium)

- Mission 1 ends at the 0.1.0 tag. The two issue forms and the quarterly read-out are the whole post-release loop.
- Things not found anywhere in the files I read:
  - an owner for issue triage after the maintenance roles are handed over (WP14 delivers the templates but no staffed duty);
  - a place to announce 0.1.0 (the Lean Zulip, the MCP community, arXiv-adjacent groups);
  - a minimum success definition for the first quarter (for example, number of external first reflected results);
  - a rule for how reported issues become card inputs.
- Without these, the evidence plan stops at the tag, which is exactly when real demand data begins.
- **Recommendation.** Add a short "first 90 days" section to the mission or the release checklist with:
  - one channel;
  - one metric: external users who reach a first reflected result, from the friction form;
  - one named reader for the issue forms.
- **Cost.** About half a day of writing. The channel choice is an outward act and so is the chief engineer's.
- **Refutable.** It fails if the 0.1.0 handoff documents name no triage owner.

### 9. TC-7 and TC-1 fail lines are weak or hard to falsify (low to medium; cost: low)

- TC-7 fails only if "0 claims fall within the optimisation module's thin content". One claim passes. That does not tell you whether the module meets real need.
- TC-1 counts "a real instance" with no definition. Define it in the card: a named person who wrote, within the last year, a claim of the kind glassbox would state.

## Regressions and watch items

- **Scope.** The mission has gained R-39 to R-41 and WP16 without losing anything from phase 1. The effort has to come from somewhere. Protect WP6a to WP6c.
- **Duplicated labels.** The builder-user rule appears in at least six places (R-30, R-32, WP6c, WP13, `user-evidence.md`, `evaluation/README.md`). That is fine now, but check them again whenever one changes.
- **Round-3 items still open:**
  - TC-4's retargeting to "does reflection change the choice" is done in `triggers.yaml`, but R-37's parity checklist still measures only "met in the acceptance run", plus TC-4 for use.
  - The conflicting `docs/tools-inventory.md` and `docs/glossary.md` wording on lean-lsp-mcp: I did not re-check it this round. Confirm it is fixed.

## What I would do before the merge, in order

1. Commit the ten card skeletons and the card-before-run check (finding 1).
2. Add the "inconclusive" band to `triggers.yaml` (finding 2).
3. Add the first-90-days note and a named triage reader (finding 8).
4. Name the 0.1.0 cohort (finding 5).
5. Add the interview question for client domains (finding 6).

Together these cost about two days. Items 1 and 2 should not wait for M1.

Files read: `org/missions/1/mission.yaml`, `evaluation/README.md`, `evaluation/triggers.yaml`, `docs/design/user-evidence.md`, `.github/ISSUE_TEMPLATE/`, `ops/work-packages/S0/plan.yaml`, `ops/consultations/market-ux-review-3.md`.
