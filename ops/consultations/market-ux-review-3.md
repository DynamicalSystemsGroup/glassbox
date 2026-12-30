> **Record.** A fresh market and user-research consultant's third-round review, after OD-23, DIR-17 to DIR-22 and
> the layout change. Saved verbatim; non-binding (`org/PROTOCOL.md` §18). Written 2026-12-30.

# Market and user research: third pass (after OD-23, DIR-17 to DIR-22 and the reorganisation)

**Verdict.** The market picture is better framed and still unevidenced. The mission now says how it would learn who its user is. Nothing has been learned yet, and `evaluation/` is empty.

## 1. Did the market view change?

**Better, on the beachhead.**
- R-32 (`org/missions/1/mission.yaml:449`) pre-commits the fallback I asked for. If TC-1 finds at most 1 real U1 in 12 and TC-3 finds 10 or more public incidents, the acceptance test leads with U4 and U2.
- R-30 (`mission.yaml:433`) makes MG8's thresholds measured, from pre-registered cards, with the human result deciding.
- R-33 and R-34 cover trialability and fidelity.

**Better, on competition.**
- R-37 and DIR-20/21 change the lean-lsp-mcp position from competing to including.
- This removes my SC-4 risk: no one has to choose glassbox over a free tool, because it contains that tool's capabilities.

**Neutral, on the user.**
- `docs/users.md:57` still names U1, the non-expert practitioner, as the first row.
- The only support is the chief engineer's own domains (`users.md:65`).
- My earlier finding that U1's evidence is the weakest stands (`ops/consultations/market-ux-review.md:15,25`).

## 2. Earlier findings and test cards

**Addressed on paper:**
- Primary-user branch: R-32.
- Hosted-trial trigger: R-33.
- Fidelity first: R-34.
- Effort follows evidence for J2, J4, J5: R-35.
- Vendor neutrality: R-36.
- TC-2, TC-3, TC-6 and TC-9 are scheduled in S0/WP6a-b.

**Open:**
- TC-1, TC-5, TC-7, TC-8 and TC-10 need humans (WP6c, WP13) and have fallbacks only.
- TC-4 (assistants choose glassbox) is now partly moot, because of parity. Keep it, but retarget it. The question is now whether adding reflection and audit changes the choice, not whether glassbox beats the incumbent.

**New:**
- **Conflict with the adopt decision.** `docs/tools-inventory.md:31` and `:279` still say lean-lsp-mcp is "read, don't depend". `docs/glossary.md:370` says the same. R-37 says adopt first. An agent reading the context documents gets the opposite instruction.
- **Missing evidence file.** `evaluation/README.md:10` and `S0/WP12` point to `docs/design/user-evidence.md`, which does not exist. `evaluation/cards/` is empty, so no card is pre-registered yet.
- **Weak parity measure.** R-37's parity checklist is only "met in the acceptance run". It does not say whether users want the parity features, so adoption could succeed technically and matter to no one.

**Does the chief engineer as practitioner user help or bias?** Both.
- **Helps:** he is a real domain user with fast access, and he can run realistic claims in his own fields.
- **Biases:** he co-designed the theory and the modules, and he knows what reflection means. His results will overstate comprehension and fidelity for U1, who is by definition not a formal-methods expert. This is a confirmation risk, not a validity risk for his own use.
- **Falsifiable:** if his and his team's time-to-first-reflection beats the TC-5 recruits' median by more than 3 times, his results do not transfer.
- **Rule needed:** label his tests "builder-user" and do not count them toward TC-1, TC-5, TC-7 or R-30 thresholds.

**Is local-only 0.1.0 a reasonable first market test?** Yes, for trialability and fidelity. No, for demand.
- It tests TC-5 honestly, with a hosted fallback if TC-5 fails.
- It will attract Lean and MCP early adopters, not scientists. The U1/U4 question will not be answered by who installs it.
- Add the recruited TC-1 and TC-5 humans to the 0.1.0 exit criteria as reported, not blocking.

## 3. Readiness to learn and change course

**Enough:**
- Pre-registration by commit order, which is cheap and checkable.
- The "never blocking" human tasks, with a mandatory fallback and a "provisional" mark (`org/PROTOCOL.md:683`).
- The `evaluation/` split between cards and runs, with anonymisation rules.

**Not enough, ranked:**
1. **Agent stand-ins can quietly become the evidence.** WP13's fallback is "the agent results stand, marked provisional" (`plan.yaml:~137`). WP6c does the same for the primary user. If humans never arrive, M1 locks MG8 thresholds and the primary user on agent plus desk data. Cheapest fix: R-30 and R-32 each need a stated "provisional lock" that expires, for example at the first release or a set number of weeks. Until then the mission cannot claim "measured".
2. **No evidence-to-mission trigger table.** Each card has pass and fail lines, but nothing maps a fail to a named mission edit and an owner, except R-32 to R-35. Cheapest fix: add one `evaluation/triggers.yaml` with columns card, fail line, mission item changed, who decides, within how many days. Test it: every TC should have a row.
3. **Recruitment is the real bottleneck and it is outside the repo.** Twelve Mom Test interviews outside Lean channels depend on the chief engineer's network, with "his group first". That is the same population that biases. Cheapest fix: a recruiting criterion in the TC-1 card, such as at least 6 of 12 with no connection to the chief engineer or his team, and report the split.
4. **Feedback after release has no channel.** DIR-22 covers release mechanics but not how users report. Cheapest fix: GitHub issue templates for "first reflected result" friction and "claim I could not state", with a quarterly read-out.
5. **MCP client matrix tests tool use, not comprehension.** R-36 tests whether clients connect and call tools. It does not test whether a ChatGPT or open-model drafter produces comparable projections. Cheapest fix: run the 20-claim seeded set (TC-2) across at least two vendors' models. Add the per-vendor miss rate to R-36's check.

**What makes the loop fast and honest:**
- Triggers pre-committed per card.
- Human-result expiry on provisional locks.
- Builder-user results kept separate.
- A single dated evidence summary (the missing `user-evidence.md`) that is the only thing M1 may cite.
