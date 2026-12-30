# glassbox: will anyone care? A falsifiable market and UX read

> **Record.** An outside consultant's review (market research and user experience), commissioned by the chief
> engineer before the mission is locked in. One-off briefing; read-only on the repository; desk research only (no
> user contact). Advice only: nothing here is adopted unless the chief engineer decides it
> (`work-packages/decisions.yaml`). Saved verbatim. Citations are the consultant's; those marked "snippet" were
> seen only in search results.

Outside consultant, market research and UX. Non-binding. Written 2026-12-30.

**Evidence tags.** **[O]** means observed: past behaviour or a public trace, cited. **[I]** means inferred, with the chain of reasoning shown. **[C]** means conjecture. Citations [S1] to [S20] are listed in §9. Sources marked "snippet" there were seen only in search results, not read in full.

## 1. Verdict, stated falsifiably

**Yes, someone will care if TC-1, TC-2, TC-4 and TC-7 pass.** Today the evidence points to a different user than the one the mission names first.

The best-evidenced job glassbox can do is checking whether a Lean statement is the claim someone meant, and what it rests on. That job is real and painful, and experts are already paying for it:
- Tao's AI-drafted formalisation typechecked and "looked" right, but natural-number division had turned `n^(3/2)` into `n^1` [S1] **[O]**.
- An AI solution to an Erdős problem proved the easier of the two versions Erdős posed. It took a domain expert to notice [S2] **[O]**.
- In the Gauss Strong PNT project, critical statements were checked by hand. Misformalised lemmas were sometimes used anyway [S3] **[O]**.
- People hand-write prose versions of AI-produced Lean proofs [S5] **[O]**.

Today these people are mostly formal-methods experts and the consumers of AI-generated Lean (U4, U2). They are not the non-expert scientists and engineers (U1) that the mission names as its design target.

**The single card that would most undermine the mission if it failed is TC-1: U1 has the job at all.** That means non-expert practitioners have recent, concrete occasions where they needed a claim formally checked, or had to trust a formal artefact. If TC-1 fails, "for scientists and engineers" becomes aspiration rather than market. glassbox would then serve formalisers, the group the mission explicitly says it is not designed for.

## 2. Jobs

**U1, the practitioner.**
- **Job:** be sure a derivation in my own model is right, and know under what conditions it holds (C1, C2).
- **Desired outcomes:**
  - less time to find a missing premise or an edge-case failure;
  - fewer wrong results reaching papers or designs;
  - never having to learn Lean syntax.
- **Workaround today:** paper derivation, sympy or numerical spot checks (the hc-marimo pattern), asking a general LLM, or peer review. Its cost is undetected gaps. Mejari et al. formalised a textbook system-identification lemma and found it holds only almost surely, not for every realisation as its statement implies [S7] **[O]**.
- **Hypothesised gap:** high importance, low satisfaction, for the minority who already feel the pain **[C]**. Public traces of U1s using Lean are rare: one control paper [S7], plus PhysLean and Lean4Physics, which are formalisation projects rather than practitioners at work [S16] **[O]**. A survey of N=216 professionals in mission-critical domains rated formal methods useful but hard to use, with skills and education as the main barriers [S15] **[O]**. That supports the premise that U1 needs Lean abstracted away **[I]**. It does not show that U1 wants formal checking enough to change their workflow.

**U2, the assistant.**
- **Job:** produce Lean for my principal, and show them that it means what they asked.
- **Desired outcomes:**
  - fewer wasted repair loops;
  - a status the principal can trust that does not come from the LLM itself.
- **Workaround today:** Claude Code or Codex with lean-lsp-mcp (596 stars, 94 forks) and lean4-skills [S8] **[O]**. Its cost: loops, "poor lean code", and one-tactic-at-a-time workarounds [S9] **[O]**. Nobody in that thread mentions checking statement fidelity [S9] **[O]**, which suggests the gap is unrecognised rather than absent **[I]**.
- **Hypothesised gap:** medium importance, medium satisfaction **[C]**.

**U3, the swarm.**
- **Job:** none of its own. A swarm is a mode of U2 and has no desired outcomes independent of its principal **[I]**.
- **What is observed instead:** swarms produce large Lean artefacts, such as roughly 25k lines in Gauss's Strong PNT [S4, snippet], and nine Erdős problems out of 353 attempted at a few hundred dollars each (the DeepMind agent paper, read only in search results and not listed in §9). That output becomes U4's problem **[O]**.

**U4, the reviewer or reader.**
- **Job:** decide whether to accept a formal result I did not build (C5, C8).
- **Desired outcomes:**
  - less time to confirm the statement matches the intended claim;
  - knowing exactly what the result rests on;
  - an explanation pitched at my level.
- **Workaround today:**
  - reading Lean source;
  - `#print axioms` for the axioms (standard Lean knowledge);
  - blueprints, which are widely adopted outside Mathlib [S20, snippet];
  - hand-written informalisations [S5, S12];
  - asking an expert, which in practice meant Bloom and Buzzard [S2] **[O]**.
- **Cost:** expert hours, plus misses [S1, S3] **[O]**.
- **Hypothesised gap:** high importance, low satisfaction. **This is the strongest-evidenced gap [I from O].**

## 3. Substitutes and competition

| Job | Substitute today | glassbox's relative advantage |
|---|---|---|
| Explain a Lean proof (U1, U2, U4) | Claude Code with lean-lsp-mcp. Its own example prompt asks for the key proof steps explained in English [S8] **[O]**. Research summarisers: Hattori et al. [S11, snippet] | **Claimed, not real**, while "explain" means prose. A free substitute that already speaks MCP covers this. |
| Is this the claim I meant? (J1, P10) | Expert reading, back-translation by an LLM, waiting for someone to notice [S1–S3] | **Plausibly real.** Deterministic reflection (the spike-2 gap at n = 0), together with surfacing the types and coercions the drafter chose, attacks exactly the failure in [S1]. Unproven: TC-2. |
| What does it rest on? (J6) | `#print axioms`; reading the source | **Real but narrow.** The labels in R-7 go beyond axioms (pins, `implemented_by`, `extern`). Whether readers value the extra is untested. |
| Overview of a large result (C8, G11) | leanblueprint, LeanArchitect, Astrolabe; doc-gen4 for the API | **Partly claimed.** Blueprint users asked for a "digest" view and better status than one bit [S13] **[O]**. Blueprints need hand-written LaTeX; glassbox would compute the overview. That is a difference, not yet an advantage. |
| Step through with your own examples (J3, J7) | Explorable Theorems, a research prototype: mean score 2.58 versus 1.58 for a chatbot, with 16 undergraduates [S10, snippet] | **The same idea exists.** It is evidence for the concept, and a competitor if it ships. |
| Explore or search for routes (J2) | Aristotle, Gauss, Aesop, LLM provers | **None for U1.** This is the provers' territory. |

## 4. Assumption map

The columns are importance (Imp), evidence (Ev), evidence class, and basis.

| Bet | Imp | Ev | Class | Basis |
|---|---|---|---|---|
| U1 is the primary user and has the job | H | L | C | [S7, S15, S16]: thin |
| U4 needs fidelity and audit checks | H | M | O | [S1–S5] |
| U2 assistants will call richer tools than lean-lsp-mcp | H | L | C | [S8, S9] |
| U3 as a distinct user | L | L | I | §2 |
| MG8, G1–G11 as a whole | H | L | C | no outcome metric in R-1 to R-29 |
| P10, showing what the input attached to | H | M | O | [S1]; spike 2 |
| P1 structured legs; P2 assertion-level zoom; P3 chunking | M | L | I | navigation literature; [S12] says prose alone reads poorly |
| P4 user-controlled zoom; P9/G11 linked overview | M | L | I | analogy from navigation; [S13] digest request |
| P5 route model; P11 layers; P12 status | M | M | O | [S13] asks for richer status |
| P6 constraints; P7 alternatives; P8 simplicity ranking | L | L | C | none |
| P13 keep failed routes; P14 explanations on request | M | L | I | |
| P15 technique benchmarks | L | L | C | a U1 job not shown |
| J1 chart; J6 audit; J7 reflect | H | M | O/I | [S1–S3, S10] |
| J3 follow; J8 share | M | M | I | [S5, S10] |
| J2 explore; J4 pin and propagate; J5 reuse | M | L | C | |
| MCP as the only channel | H | M | O | MCP SDK and registry growth [S17, weak, secondary]; lean-lsp-mcp [S8]. U1's use of an MCP client is untested |
| Three domain modules | M | L | C | owner's priority. Mathlib's coverage of practitioner claims is unknown; Lean4Physics baselines topped out at 35% [S16] |
| Local-first, about 8 GB of Mathlib, 47 s cold start | H | M | O | `docs/users.md` §6; an Astrolabe user blocked by the local install asked for an online version [S14] |

The top-right quadrant (high importance, low evidence) holds: U1, U2 uptake, MG8 outcomes, and trialability under local-first.

## 5. Top ten test cards, ordered by risk

**TC-1, U1 has the job.**
- **Assumption:** non-expert scientists and engineers have recent occasions needing formal confidence in a claim.
- **User:** U1.
- **Metric:** out of 12 Mom Test interviews, recruited outside Lean channels (optimisation, control, dynamical systems), the number who name a specific past instance in the last 12 months and spent at least 2 hours on a workaround.
- **Pass:** 4 or more of 12.
- **Fail:** 1 or fewer.
- **Refuting evidence:** instances exist only as hypotheticals ("it would be nice").
- **Cheapest test:** 12 interviews, about 20 hours, 2 to 3 weeks. Alongside it, a public-trace count of 2025–26 papers in arXiv's eess.SY and math.OC categories that ship Lean artefacts, about 1 day.

**TC-2, reflection beats LLM explanation at catching misformalisation.**
- **User:** U4, with U1 as proxy.
- **Metric:** detection rate on 20 seeded misformalised claims (Nat division, Nat subtraction, quantifier swaps, easier variants of the intended claim), comparing hand-mocked glassbox reflections and audits with Claude plus lean-lsp-mcp explanations.
- **Pass:** the reflection arm detects at least 70% and beats the LLM arm by at least 25 points.
- **Fail:** a margin under 10 points.
- **Refuting evidence:** LLM explanations flag the same gaps.
- **Cheapest test:** agent user-testers on mocked content, about 3 days and under $100. Then 5 humans.

**TC-3, receivers of AI-generated Lean pay a real checking cost.**
- **User:** U4.
- **Metric:** distinct public incidents in the last 12 months where the fidelity or audit of an AI-produced Lean statement consumed expert effort.
- **Pass:** 10 or more.
- **Fail:** 3 or fewer.
- **Status:** 4 found already [S1–S3, S5].
- **Cheapest test:** a Zulip and arXiv trace, about 2 days.

**TC-4, U2 chooses glassbox over the incumbent.**
- **User:** U2.
- **Metric:** across 10 J1-plus-J6 tasks, task success and token cost with mocked glassbox tool responses (Wizard-of-Oz) versus lean-lsp-mcp.
- **Pass:** success up by 20 points or more, or the same success at 30% fewer tokens.
- **Fail:** no difference, or more tokens.
- **Cheapest test:** about 1 week, with a mock MCP server returning canned content.

**TC-5, trialability.**
- **User:** U1.
- **Metric:** time from a clean 16 GB laptop to a first reflected result.
- **Pass:** median 30 minutes or less, with at least 80% succeeding.
- **Fail:** median over 60 minutes, or under 50% succeeding.
- **Refuting evidence:** dropouts during the Mathlib and container setup.
- **Cheapest test:** now, time 5 non-Lean users installing lean-lsp-mcp plus the Mathlib cache as a lower bound, about 1 week. In phase 2, the real container.

**TC-6, Mathlib can state practitioners' claims.**
- **User:** U1.
- **Metric:** out of 20 claims taken from recent applied optimisation and control papers, the share statable without new foundational definitions.
- **Pass:** 50% or more.
- **Fail:** under 25%.
- **Cheapest test:** a lean-engineer desk study, about 3 days. Repeat for dynamical systems and topology.

**TC-7, the worked example and modules match U1's real claims.**
- **User:** U1.
- **Metric:** of the TC-1 interviewees with a real instance, how many claims fall within the optimisation module's thin content.
- **Pass:** 3 or more.
- **Fail:** 0.
- **Cheapest test:** folded into TC-1 and TC-6.

**TC-8, U1 already works in an MCP-capable client.**
- **User:** U1.
- **Metric:** share of interviewees using an MCP-capable client weekly, shown by screen-share.
- **Pass:** 60% or more.
- **Fail:** under 30%.
- **Cheapest test:** within the TC-1 interviews.

**TC-9, the linked overview improves comprehension (G11, P9).**
- **User:** U4 and U1.
- **Metric:** comprehension quiz on 3 proofs, comparing directions alone with directions plus a linked overview, all on mocked content.
- **Pass:** +1 or more on a 4-point scale.
- **Fail:** under +0.25.
- **Cheapest test:** agents first, about 2 days. Then 6 humans. Agents are weak proxies for human mental maps, so the human result decides.

**TC-10, reuse (J5) is a real behaviour.**
- **User:** U1.
- **Metric:** interviewees who keep and reuse a personal library of derivations, lemmas or snippets. Shown, not claimed.
- **Pass:** 4 or more of 12.
- **Fail:** 1 or fewer.
- **Cheapest test:** within the TC-1 interviews.

## 6. Adoption read

| Attribute | U1 | U2 | U4 |
|---|---|---|---|
| Relative advantage | Unproven: TC-1, TC-2 | Must beat a free incumbent: TC-4 | Highest: statement fidelity and audit [S1–S3] |
| Compatibility | Python and sympy: good. Chat-client habits: unknown (TC-8) | MCP: excellent [S8, S17] | Fits review; a `verify` that needs only Lean fits CI |
| Complexity | Low, if the Lean-free promise holds | Low | Moderate |
| Trialability | **Poor:** about 8 GB, a container, slow cold start (`docs/users.md` §6) [S14] | Moderate | Poor for casual readers |
| Observability | Low: private work | Low | High: public incidents spread on Zulip and in the press [S2, S6] |

**Likely early adopters [I].**
1. Teams verifying AI-generated proofs of open problems: the Erdős problem curators and the AI-for-maths labs [S2–S5].
2. Applied formalisers in engineering, such as systems identification and control [S7], and PhysLean contributors [S16].
3. The owner's own group (dogfood).

Mainstream U1 is the late majority, not the beachhead.

## 7. Test plan before the architecture freezes

**Phase 1, before M1.**
1. **Week 1:** TC-3 and the trace half of TC-1. About 3 days of desk work, cost near zero. These decide whether U1 or U4 is the beachhead.
2. **Weeks 1 to 3:** 12 Mom Test interviews covering TC-1, TC-7, TC-8 and TC-10. About 20 hours of interviewing, plus recruitment through professional networks outside Lean channels.
3. **Week 2:** TC-2 and TC-9 with agent user-testers on mocked content, using the existing `user-tester` agent with hand-written reflections. About 3 days, under $100.
4. **Week 2:** TC-6, a lean-engineer desk study of about 3 days.

**Phase 2.**
- TC-4 against a mock MCP server, or the first cut of S1.
- TC-5 on the real container.
- Human replication of TC-2 and TC-9 with 5 to 6 people each.

**Mom Test interview questions** (past behaviour only; never ask "would you use"):
1. Tell me about the last time you weren't sure a derivation in your work was right. What did you do next?
2. How long did that take, and who else got pulled in?
3. Have you ever found that a result you relied on was stated wrongly, for example a missing condition or an edge case? How did you find out?
4. The last time you got a result from outside your area, from a colleague or an AI, how did you decide to trust it?
5. Show me the last time you asked an LLM for help with maths. What did you do with the answer?
6. Have you ever tried a proof assistant or a symbolic checker on your own work? What happened, and is it still installed?
7. What is open on your screen when you derive things? Which AI tool did you use this week?
8. Do you keep derivations or lemmas you reuse? Show me one.

## 8. Implications for the mission (recommendations only)

1. **Re-test the primary user before locking MG8.** The mission optimises for U1 on the weakest evidence on the map. If TC-1 fails and TC-3 passes, lead with U4 and U2 (C5, C8, J1, J6, J7) and keep U1 as the long-run target. The architecture largely survives this. The emphasis among the journeys and in the acceptance test changes.
2. **Add an outcome requirement.** None of R-1 to R-29 measures whether users succeed. R-9 mentions "a user test" with no threshold. MG8 should get measurable outcomes, for example a misformalisation detection rate and time to the first reflected result.
3. **The acceptance test (R-28) needs an external user.** The human is the chief engineer or his designee. The author of hc-marimo is not a representative U1. Include one recruited U1 who is not an expert. Also add a seeded-misformalisation set; "reflection shows any gap" on one chosen example is a weak check.
4. **OD-6 ("all eight journeys") has a consequence.** It commits build effort to J2, J4 and J5, and to P6, P7, P8 and P15, which have the least evidence, before any evidence arrives. The choice is his; I would gate those journeys on TC-10 and TC-4.
5. **Position against lean-lsp-mcp, not against nothing.** "Explain" is already free and already over MCP. glassbox's defensible claim is deterministic reflection plus computed audit. Say that, and consider interoperating with or wrapping lean-lsp-mcp under the decision rule.
6. **Local-first is a trialability tax.** If TC-5 fails, a hosted trial becomes necessary, so keep "hosted-ready" (OD-2) genuinely cheap.
7. **The three domain modules follow owner priority, not user evidence.** Run TC-6 before the module contract freezes around optimisation, dynamical systems and topology. Topology has no observed U1 constituency in this research.

## 9. Sources

- [S1] Tao, "A small cautionary tale with autoformalization", Lean Zulip, 2026-01-10. https://leanprover-community.github.io/archive/stream/423402-PrimeNumberTheorem+/topic/A.20small.20cautionary.20tale.20with.20autoformalization.html
- [S2] "Erdos 124 AI Solution", Lean Zulip, 2025-11-30. https://leanprover-community.github.io/archive/stream/219941-Machine-Learning-for-Theorem-Proving/topic/Erdos.20124.20AI.20Solution.html
- [S3] "Math, Inc, and Gauss discussion", Lean Zulip, September 2025. https://leanprover-community.github.io/archive/stream/219941-Machine-Learning-for-Theorem-Proving/topic/Math.2C.20Inc.2C.20and.20Gauss.20discussion.html
- [S4] Math, Inc., Strong PNT project page (snippet). https://math-inc.github.io/strongpnt
- [S5] Sothanaphan, "Resolution of Erdős Problem #728: a writeup of Aristotle's Lean proof". https://arxiv.org/abs/2601.07421
- [S6] Moses, "Don't trust Lean4 alone", 2026-09-17. https://www.lesswrong.com/posts/jgmmMa7AqJNausrqx/don-t-trust-lean4-alone
- [S7] Mejari, Piga and Forgione, "From Pen-and-Paper to Machine-Checked Proofs: Lean for System Identification". https://arxiv.org/abs/2611.18220
- [S8] lean-lsp-mcp. https://github.com/oOo0oOo/lean-lsp-mcp
- [S9] "Claude Code", Lean Zulip, 2025. https://leanprover-community.github.io/archive/stream/219941-Machine-Learning-for-Theorem-Proving/topic/Claude.20Code.html
- [S10] Kambhamettu et al., "Making Written Theorems Explorable…" (snippet). https://arxiv.org/abs/2604.02598
- [S11] Hattori et al., informalisation along proof structure (snippet). https://arxiv.org/abs/2509.09726
- [S12] "Reverse direction - from Lean proof to human proof", Lean Zulip. https://leanprover-community.github.io/archive/stream/113489-new-members/topic/Reverse.20direction.20-.20from.20Lean.20proof.20to.20human.20proof.html
- [S13] "CFP: improved Blueprint UX", Lean Zulip, 2023-12. https://leanprover-community.github.io/archive/stream/113488-general/topic/CFP.3A.20improved.20Blueprint.20UX.html
- [S14] "Astrolabe - 3D dependency graph visualizer", Lean Zulip, January 2026. https://leanprover-community.github.io/archive/stream/113488-general/topic/Astrolabe.20-.203D.20dependency.20graph.20visualizer.html
- [S15] Gleirscher and Marmsoler, "Formal methods in dependable systems engineering: a survey of professionals" (snippet). https://arxiv.org/abs/1812.08815
- [S16] PhysLean (snippet): https://github.com/gloges/PhysLean. Lean4Physics (snippet): https://arxiv.org/abs/2510.26094
- [S17] DEV.co, MCP adoption statistics (secondary, weak). https://dev.co/statistics/mcp-adoption-statistics
- [S18] Rothgang, Mathlib introduction slides, 770 contributors (snippet). https://www.math.uni-bonn.de/people/rothgang/slides_IntroMathlib_Berlin.pdf
- [S19] lean4-mcp, explain_lean_tactic (snippet). https://lobehub.com/mcp/wxyshihxs-lean4-mcp
- [S20] On leanblueprint adoption (snippet). https://arxiv.org/abs/2601.22554
- Repository (read-only): `docs/users.md` §2–§8, `MISSION.md`, `mission.yaml`, `work-packages/decisions.yaml`.

**Not reached:** no published Lean FRO user survey was found, and no Zulip membership counts. No usage data for leanblueprint, doc-gen4 or Paperproof beyond what is cited.
