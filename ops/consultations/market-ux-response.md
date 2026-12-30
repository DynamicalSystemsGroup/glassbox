# Response to the market and UX review: proposed revisions

> **Record.** The ACE's proposal, for the chief engineer's decision. Nothing here is applied. Source:
> `market-ux-review.md` (non-binding). Already adopted under OD-12, and not repeated here: D-15 (user evidence in
> phase 1), R-30 (MG8 measured), R-28's recruited practitioner and seeded set, the risk register's RK-1, RK-7,
> RK-8 and RK-10. Written 2026-12-30.
>
> **Decided (OD-23).** RQ-1 to RQ-5 adopted (R-9, R-30, R-32 to R-34); SC-1 option 2 (R-35); SC-2 not adopted (no
> module dropped; his own module tests as human tasks; a basic-maths test module added); SC-3 unanswered, U3
> unchanged; taglines removed (SC-4); parity with lean-lsp-mcp required, by adoption or own implementation (DIR-20, DIR-21, R-37). C, D and E applied by the ACE, except WR-3's marimo path, withdrawn by DIR-17 (R-36).

Each item says what it changes, which finding drives it, and who decides. **ACE** marks a change inside the
delegation (OD-7): user tests, work packages, trade studies, the watch, the risk register. **HIM** marks a change to
the mission (requirements, journeys, users, modules, positioning) or to his time.

## A. Requirements (mission.yaml; all HIM, since requirements change only with the mission)

- **RQ-1. Give R-9's user test a threshold.** R-9 is checked by "a user test" with no pass line (review §8.2). Make
  it: TC-9's comprehension gain with the linked overview, measured on humans, at least the threshold set at M1
  (R-30). The review proposes +1 on a 4-point scale.
- **RQ-2. Name the outcome measures in R-30 and their source.** R-30 names two measures and sets them at M1. Add
  that each comes from a pre-registered test card (C below) and that the human result decides wherever agents
  were used as proxies (review TC-9).
- **RQ-3. A pre-agreed branch for the primary user.** If TC-1 fails (at most 1 in 12 with a real instance) and
  TC-3 passes (10 or more public incidents), the acceptance test and the journeys' emphasis lead with U4 and U2
  (C5, C8, J1, J6, J7), keeping U1 as the long-run target (review §8.1). Today this would arrive at M1 as an intent
  gap with no prior view from him. Agreeing the branch now lets phase 1 plan both ways. The architecture survives
  either outcome; only emphasis changes.
- **RQ-4. Trialability as a requirement.** Time from a clean 16 GB laptop to a first reflected result is in R-30 as
  a measure, but nothing ties it to hosting. Add: if TC-5 fails (median over 60 minutes, or under half succeed),
  phase 4 includes a hosted trial path, which R-23's Hosting sections make cheap (review §8.6).
- **RQ-5. Fidelity is the headline capability.** Add a requirement that reflection surfaces the types and
  coercions the drafter chose (natural-number division and subtraction, casts, quantifier order) for every claim,
  since that is the failure in the review's strongest evidence (S1) and where glassbox's advantage is "plausibly
  real". This sharpens P10 and J1 rather than adding scope.

## B. Scope (all HIM)

- **SC-1. Gate the least-evidenced journeys on evidence (OD-6).** OD-6 commits build effort to all eight journeys.
  J2 (explore), J4 (pin and propagate) and J5 (reuse), and P6, P7, P8 and P15, have the least evidence (review
  §4, §8.4). Three options:
  1. keep OD-6 as is (all eight, full depth);
  2. keep all eight in the acceptance test, but build J2, J4 and J5 thin (one path each) unless TC-10 (reuse) and
     TC-4 (assistants choose glassbox) pass;
  3. drop them from the acceptance test until the evidence arrives.

  The ACE recommends 2: OD-6's breadth stays, and effort follows evidence.
- **SC-2. Topology waits on TC-6.** The review found no practitioner constituency for topology (§8.7). Keep it as
  the third thin module (OD-3's priority stands), but run TC-6 for each module before the module contract freezes,
  and let a failed TC-6 shrink that module to the stub that exercises the contract.
- **SC-3. U3 as a mode of U2.** The review finds the swarm has no job of its own (§2). U3 is an **[owner]**
  statement in `docs/users.md`, so only he can change it. The ACE recommends keeping U3 for its engineering
  consequences (concurrency, session branches) but stating that its outcomes are U2's. No build change.
- **SC-4. Positioning.** "Explain" is already free and over MCP (lean-lsp-mcp). The defensible claim is
  deterministic reflection plus computed audit (§3, §8.5). The tagline "Python explains" invites the comparison
  glassbox loses. Options: keep the taglines; or lead with "Is this the claim you meant, and what does it rest on?"
  The words are his.

## C. User tests (ACE, within the delegation; the interview items need his time)

- **UT-1. Pre-register every test card.** Before a T9 work package runs, its scope records, per card: the
  assumption, the user, the metric, the pass and fail lines, and the refuting evidence, copied from the review or
  set by the office, and committed before any data is gathered. Results are recorded against them unchanged; a
  changed threshold after the fact is a returned work package. This is what makes the evidence falsifiable. Change:
  T9's `scope_adds` and verification in `work-package-types.yaml`.
- **UT-2. Split S0/WP6 by kind of evidence**, so each part is accepted on its own:
  - WP6a, desk (week 1): TC-3, the trace half of TC-1 (eess.SY and math.OC papers with Lean artefacts), TC-6 for
    each of the three modules;
  - WP6b, agent user-testers on mocked content (week 2): TC-2 (20 seeded misformalisations, reflection against
    Claude with lean-lsp-mcp) and TC-9;
  - WP6c, interviews (weeks 1 to 3): TC-1, TC-7, TC-8, TC-10 through 12 Mom Test interviews, recruited outside Lean
    channels, using the review's eight past-behaviour questions.
- **UT-3. Phase-2 user tests** (new T9 work packages, owner S0 with S1 and S6):
  - TC-4 against a mock MCP server returning canned content (Wizard-of-Oz), then against S1's first cut;
  - TC-5 on the real container: 5 people who are not Lean users;
  - human replications of TC-2 and TC-9, 5 to 6 people each.
- **UT-4. The seeded misformalisation set is a fixture.** The 20 claims built for TC-2 become a versioned fixture
  (S5 owns it once reflection exists), reused by R-28 and by every reflection change as a regression set.
- **UT-5. Agents are proxies, not users.** Every agent user-test report states what it cannot show (mental maps,
  trust, habit). Where a human run follows, the human result decides.
- **UT-6. Dogfood.** The owner's group is an early adopter (§6). Offer its members as the first human testers for
  UT-3, recruited by him.

## D. Watch and risk (ACE)

- **WR-1.** Add to the outside watch (S0/WP5): Explorable Theorems (S10; a competitor if it ships), lean-lsp-mcp
  and lean4-skills releases, leanblueprint and LeanArchitect (the "digest" request, S13), Astrolabe.
- **WR-2.** A trade study in phase 1: wrap or interoperate with lean-lsp-mcp, or not, under the decision rule
  (review §8.5; "don't roll our own Lean tools").
- **WR-3.** New risk: U1 does not work in an MCP-capable client (TC-8 under 30%). Response: a notebook path
  (marimo) through the same MCP server, assessed by the office.

## E. What he is asked to give (as human tasks, never blocking: DIR-12, `PROTOCOL.md` §17)

- **Interviews:** 12 Mom Test interviews need a human interviewer and recruitment outside Lean channels: about 20
  hours over 2 to 3 weeks (review §7). Agents cannot do them. Posted as human tasks. Fallback: TC-1's
  public-trace count and TC-3's desk trace decide the primary-user recommendation at M1, marked provisional; the
  interviews confirm or revise it whenever they happen.
- **Human testers in phase 2:** about 16 people across UT-3 (5 for TC-5, 5 to 6 each for TC-2 and TC-9), posted
  as human tasks. Fallback: the agent user-tester results stand, marked provisional.
