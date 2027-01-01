# glassbox — users, use contexts, UX goals, theory core and build constraints

**Purpose.** The source of truth for *who glassbox is for*, *what they are doing when
they use it*, *what the experience must achieve*, *the theory it rests on*, and *the
constraints on building it*. How glassbox works as a procedure (the interpretation loop
and its boundaries) is in `interpretation-loop.md`; building blocks in
`tools-inventory.md`; terms in `glossary.md`. §8 lists the decisions these documents
leave to the mission.

**Marking.** **[owner]** = the owner's stated intent (2026-12-30 conversation).
**[proposal]** = a proposal, open to correction. Citations: §9.

## 1. Statement **[owner]**

glassbox gives scientists and engineers the superpowers of Lean while keeping them in
their natural headspace. Lean draws the formally correct line; glassbox turns it into directions a person can follow, explore and reuse.

glassbox is an **interactive theorem interpreter**, not another interactive theorem
prover: it depends on and leverages a trusted theorem prover, Lean 4. It hosts provers and abstracts their formal detail away while keeping Lean as
the canonical representation. A **Lean
runtime** owns syntax and theoretical semantics; a **Python runtime** owns interpretive
semantics and pragmatics (DSG's terms, after Morris: `glossary.md` §12). A thin Rust layer between them passes messages and enforces
the rules, and holds no meaning. You work in your own Python; glassbox has a matching
one, and your work is saved as git commits that you fetch into your own repository. An LLM helps turn your inputs and your
narration of them into Lean (**projection**); Lean checks it; glassbox brings the
result back into your Python runtime without an LLM (**reflection**), so you can judge
whether it says what you meant. **Success** **[owner]** is a mathematical object that
is correct according to Lean and what you meant according to you: Lean is the
authority on the formal object, you are the authority on what you meant, and the
Python runtime exists to make aligning the two quick. This holds at every level: a
single claim, a chain of reasoning, or the whole body of work you are curating. How this works:
`interpretation-loop.md`.

**A service with an API, not a UI** **[owner]**. glassbox exposes an API and provides
no user interface of its own. The UI is whatever client the user brings: a chat tool,
an IDE, JupyterLab, something else, or any combination of these. Every experience goal
below is therefore a requirement on what the API returns, so that any client can
present it (§4, Surfaces).

## 2. Intended users

**One kind of user, three forms** **[owner]**. The user is modelled on a human but not
assumed to be one: a human, a human's AI assistant, or an autonomous agent, any of
which produces and consumes text, code, data, images and the like. The purpose of the
communication, the channel and what flows over it are the same in all three cases, so
glassbox has **no requirements that differ by kind of user**. One requirement follows
from the user being modelled on a human: **everything that flows across the boundary
stays interpretable by a human**, even when the user is an agent (human-readable
legs, directions and reflections), so a person can always inspect what passed between
glassbox and any user. The rows below describe
who is served and in what situations; they do not set different rules. Where these
docs say "the practitioner", they mean the user in the scientist-or-engineer role,
whichever of the three forms it takes.

| User | Who | How they drive glassbox |
|---|---|---|
| **U1 Practitioner** **[owner]** | a scientist or engineer doing their job; *not* a formal-methods expert. Fluent in their own maths (equations, linear algebra, ODEs, optimization, statistics) and in the scientific Python stack | the MCP server, through any client: a chat tool, an IDE, notebooks, or several at once |
| **U2 Assistant** **[owner]** | the practitioner's AI assistant, whichever model it runs; working for a practitioner, or the user in its own right; it may draft candidate Lean (projection) | the MCP server, through any client |
| **U3 Swarm** **[owner]** | agents the practitioner (or assistant) delegates exploration to | the MCP server; many concurrent sessions, each agent on its own session branch, which the user merges (§8 items 8, 22) |
| **U4 Reviewer / reader** **[proposal]** | a colleague, supervisor, reader or auditor receiving a result, inside or outside their own area (C5, C8) | directions and audit through any client, plus a self-contained Lean project |

**Not the design target:** formal-methods experts. They are welcome, and Lean stays
fully reachable on zoom, but no part of the experience may *require* their expertise.

**Owner's domains (first problems):** dynamical systems, optimization, machine
learning, control theory, topology and game theory, where the owner and his team are
practitioner users and run the module user tests themselves, as non-blocking human tasks
(OD-23); category theory and cryptography, where an outside expert is needed. DSG's
client work is in control theory, game theory, market design, and machine-learning
systems with human behaviour in the loop: v1's module contract must support these
domains, so that demos can be written in them (DIR-25). Basic
mathematics (set theory, algebra, geometry) serves as easy-to-validate test cases for
the module contract. Science and engineering modules matter most. **[owner]** Each is
expected to need a **domain module**, because connecting Lean's formal semantics to
the domain's interpretive semantics in Python cannot be done universally in advance
(`interpretation-loop.md` §4). **[owner]**

## 3. Use contexts **[proposal, drawn from owner's statements and hc-marimo]**

| Context | What the practitioner is doing | What they need from glassbox |
|---|---|---|
| **C1 Working a derivation** | deriving a result in their model (as in hc-marimo, the owner's notebook derivation of an optimal-control problem, §5: Hamiltonian, costate, bang-bang control) | each step checked, assumptions explicit, the chain inspectable and re-runnable |
| **C2 Stress-testing a claim** | "is this actually true as I stated it, and under what conditions?" | counterexamples, missing premises, the region where the claim holds (hc-marimo's regularity boundary) |
| **C3 Exploring routes** | trying approaches without knowing which will work; delegating to a swarm | cheap attempts, nothing lost, comparable outcomes |
| **C4 Reusing know-how** | recognising "this is the same structure as …" | saved routes, schemas and techniques, suggested when structure matches |
| **C5 Validating a result** **[owner]** | checking their own work, an agent's, or a peer's *within their own area of expertise*. Familiar starting point: they know the notation, the standard results and what the answer should look like | directions, the assumption audit, which black boxes were used; quick confirmation that the claim says what they meant (contrast C8) |
| **C6 Building intuition** | plotting, simulating, poking a reflection | numpy / scipy / sympy views that are faithful to what Lean proved, marked as such |
| **C7 Explaining / teaching** | communicating a result to others | directions at the right zoom for the audience |
| **C8 Making sense of someone else's result** **[owner]** | interpreting a result from outside their core area, or someone else's work they did not follow as it was built. Unfamiliar starting point: notation, definitions, standard moves and even what counts as obvious may be new to them | start from the big picture and orient before any detail; definitions and imported results explained in terms they know; step in only where they choose; examples and reflections into Python to build intuition; "what does this rest on?" in their own vocabulary |

**C5 vs C8** **[owner]**: both end in judging a result, but the starting point differs. In
C5 the practitioner already knows the territory and can start at the legs and check;
in C8 they need orientation first: overview, then definitions and imported results in
familiar terms, then the steps they choose to enter. So the default starting zoom and
the amount of translation depend on the context (G1, G11, P4).

## 4. UX goals

These are requirements on the API's content, not on a UI (§1): what glassbox returns
must carry enough structure for any client to present the experience described.
"Shows" below means "the API returns, so a client can show".

| # | Goal | Source |
|---|---|---|
| **G1** | **Natural headspace.** The practitioner works in their own notation (equations, plots, sympy/numpy, graphs and ontologies) and their own vocabulary: user-facing surfaces speak the glassbox core and the active domain modules' vocabulary, kept apart from Lean's and every other namespace's (`glossary.md` §0). They never *need* to read Lean syntax; they can zoom into it. | owner |
| **G2** | **Glass box.** Every intermediate object is inspectable, every step justified, every step re-runnable with different inputs, even when the practitioner did not perform it. | owner; theory T3 |
| **G3** | **Directions people can follow.** Lean's blue line becomes legs in plain language (from deterministic templates, P1) and the user's notation: from where, which road, why it applies, where you arrive. | owner |
| **G4** | **The map is not a trip.** Proving `A → B` never shows A as true. API results always distinguish reachable from the origin, reachable from pins, and merely connected (`glossary.md` §2). | owner |
| **G5** | **Explore freely.** Many attempts, cheap to start, cheap to abandon, nothing lost. | owner |
| **G6** | **Reuse.** Save routes; save and reapply schemas and techniques when structure matches. | owner |
| **G7** | **Zoom** (after Buchberger's recursive "white box / black box", T2). Black boxes, in the ordinary sense of opaque (automation, imported results, computation: built by someone, packaged so you need not look inside, sometimes hard to open; `glossary.md` §2), are usable unopened and openable on demand. **Assembly and unrolling [owner]**: users combine components into higher-level claims and definitions (systems), package them again, and keep going; glassbox supports unrolling any component level by level, down to the floor (axioms, `sorry`, sealed constants, trusted code), but never forces it. Every component carries a computed label (`glossary.md` §2). | owner; theory T2 |
| **G8** | **Honest audit.** What was derived vs. what was assumed, imported or left open, computed by Lean, never self-declared (hc-marimo's assumption audit, made mechanical). | owner (hc-marimo); theory T5 |
| **G9** | **Validation through reflection.** Practitioners judge whether a Lean claim means what they intend through reflections into their notation, examples and counterexamples, derived deterministically from the Lean artefact (`interpretation-loop.md` B3). Reflections never feed back into proofs (B6). | owner (deterministic reflection); proposal (wording); theory T5, T9 |
| **G10** | **One user, whatever its form.** A human, an assistant and an autonomous agent use the same channel, receive the same reflections and trust signals for the same node under the same environment lock (the active modules and their versions), and run the whole loop, Confirm included, under the same requirements (§2; `interpretation-loop.md` B5). | owner |
| **G11** | **Big picture and step-by-step, both, linked.** The overview (the whole shape of the argument: claims, routes, pins, open roads) and the directions (leg by leg) are always both available and always connected (the API links them by id in both directions, so any client can do the following): selecting a leg highlights where it sits in the overview; selecting a region of the overview opens its directions. The user can **step in** (expand a leg into its sub-legs or the black box beneath it), **step out** (collapse back to the enclosing claim), and step over (treat a leg as done). You never lose your place when changing zoom. At every level the overview shows both statuses: what is proved, and what is confirmed, by whom. Turn-by-turn without the map produces people who can follow a proof without understanding it. | owner (2026-12-30); P9; evidence: turn-by-turn guidance alone weakens mental maps (Ishikawa et al. 2008; Münzer et al. 2006; `glossary.md` §14) |

**Anti-goals** **[proposal]**: a chat transcript or NL summary standing in for a proof;
a result shown as true when it rests on pins; a claim treated as meaning what was
intended just because Lean proved it (Lean status is not validation status: owner); an
assistant's explanation standing in for the deterministic reflection (assistants may
explain, reading the Lean and Python runtimes' content through the API, but Confirm judges the reflection); black boxes rendered as ordinary steps;
directions that cannot be traced to the blue line; API content so rich it becomes
the black box.

### Experience sketch: Google Maps → glassbox **[proposal]**

| Google Maps | glassbox |
|---|---|
| search a destination | state a claim in your own media and say what you mean by it; your assistant drafts it in Lean, and you confirm it through reflections, counterexamples and checks against your own inputs |
| "you are here" | pins: the premises assumed (or none: the origin) |
| nearby places | library search for results that fit the destination or the pins |
| alternative routes, with time, distance and tolls | proof attempts with Lean status, legs, premises used, axioms touched, black boxes, open roads |
| "avoid tolls" | route constraints: avoid junk-value lemmas, avoid autopilot, only these results |
| blue line / turn-by-turn | kernel-checked proof term / legs in the user's notation |
| zoom, street view | tactic · inference · kernel steps; the exact destination (Lean's goal) at any point |
| rerouting, road closed | backtrack to a waypoint; `sorry` or a failed attempt with Lean's error |
| saved places, share a route | saved lemmas, schemas, techniques; export a self-contained Lean project with directions and audit |

**Journeys** (each is a stage running the interpretation loop, with its own Confirm
question: `interpretation-loop.md` §6):
- **J1. Chart a claim.** State it and see its inputs, premises, results and nearby
  roads. Supports C1 and C2.
- **J2. Explore routes,** alone or with a swarm. Supports C3.
- **J3. Follow directions,** expanding any leg. Supports C1, C5, C7 and C8.
- **J4. Pin and propagate.** Assume premises and see what becomes reachable, or find
  the missing premises. Supports C2.
- **J5. Save and reuse.** Supports C4.
- **J6. Audit.** Supports C5.
- **J7. Reflect into Python** to build intuition. Supports C6 and C8.
- **J8. Share.** Supports C5, C7 and C8.

### Surfaces **[owner: an MCP server, no UI]**

What glassbox exposes:

| Surface | For |
|---|---|
| MCP server | the API: the tools it exposes, for any MCP client (chat tools, IDEs, agents, scripts and notebooks through the official MCP SDKs); served by the Rust orchestration layer. No glassbox-specific Python library is planned; revisit only if MCP proves insufficient |
| `verify` CLI | re-checks a given commit (any branch, including a fetched `glassbox/<session>`) on the trust ladder with Lean/Lake only, no Python (U4, CI); checking `links/` is the repository's rebuild script, not `verify` |

What glassbox does not provide: the UI. Clients do, in any combination: chat tools,
IDEs (including Lean's own infoview), JupyterLab or marimo notebooks (hc-marimo is the
precedent for the practitioner's notebook world), or others. Client-side rendering
packages (Paperproof, ProofWidgets) are candidates for clients, not parts of glassbox.

## 5. Theory core

Each entry: the idea, the canonical source for it, and what it requires of glassbox.
Theory is here only insofar as it shapes requirements. Sources' terms are quoted and
attributed; each "→" names the core term the requirement lands on (`glossary.md` §0).
Concept-vs-term detail for each entry, by literature namespace: `glossary.md` §12
(foundations), §13 (navigation), §14 (cognition).

**Lineage.** glassbox is an operational, general-purpose, Lean-backed successor to
hc-marimo (Zargham 2026, SciPy), which showed these ideas working in reactive
notebooks with SymPy as the formal world. That work is lineage: it identified the
sources below; the sources themselves are canonical.

**T1. Three worlds of mathematics** (Tall 2004, 2008, 2013). Thinking develops in
three interacting worlds: conceptual-embodied, symbolic (Tall 2013: "operational"
symbolism) and axiomatic-formal. → three places the practitioner meets mathematics
**[owner anchor]** (not the service's three runtimes: the orchestration runtime is none
of Tall's worlds):
axiomatic-formal = **Lean**; operational-symbolic = **the practitioner's sympy,
numpy, data and relational (graph) content, and the reflections into them**; embodied
= **figures and whatever the client presents (for example reactive notebooks)**. The practitioner lives
in the last two; Lean is behind the glass.

**T1a. Process becomes object** (Gray & Tall 1994, "procept"; Sfard 1991,
"reification"). A process comes to be handled as an object. → a tactic run (process)
yields a lemma (object); saving routes, **techniques** and **schemas** turns processes
into objects the user can reuse (Sfard's "reification").

**T2. White box / black box, recursive** (Buchberger 1990; consistent with Heid
1988). Study a method (white box), then let software do it (black box); mastered
layers become building blocks for the next. → **zoom**, and stepping in and out (G7,
G11). glassbox takes the recursion, not the word's sense: a **black box** here means
opaque (packaged, possibly hard to open), never "mastered" (`glossary.md` §2).

**T3. Glass box.** *Term:* Beeson (1998), Mathpert's principle that "you can see how
the computer solves the problem": step-by-step solutions, each step justified,
details visible on demand, black-box sub-steps allowed inside. Beeson equates it with
Buchberger's white box. *Concept, refined:* Drijvers (2003) makes **transparency**
(users can "look through" how the tool got its result) and **congruence** with the
user's own techniques conditions for meaningful tool use; Artigue (1997, 2002) warns
of **pseudo-transparency** and explains why transparency matters (technical and
conceptual work are linked). → **glass box** (G2). glassbox's definition adds "re-runnable with
different inputs", which is ours.

**T4. Instrumentation** (Vérillon & Rabardel 1995; Artigue 2002). A tool becomes an
instrument as the user develops "schemes" for using it. → glassbox helps users *learn
to use* Lean through it rather than hiding Lean entirely; saved **techniques** support
the user's own ways of working (Rabardel's "schemes", not the core's **schema**).

**T5. Syntax, semantics, pragmatics** (Morris 1938, "syntactics"; DSG's account of
models; "semantics" in Morris's and DSG's sense, not RDF's or programming languages').
Syntax is *verified*; semantics splits into theoretical constraints
(*verified*) and the mapping to referents (*validated*); pragmatics (fitness for user,
purpose, context) is *validated*. → **Lean owns verification; glassbox makes
validation easy**: does this claim mean what the practitioner intends, and are these
directions fit for this person and purpose? (G8, G9.)

**T6. Verification and validation** (Boehm 1984; SEBoK). Built right vs right thing
built: T5's split in the systems engineer's own words. → **verification** and
**validation**, adopted as core terms (`glossary.md` §3).

**T7. Proofs are routes** (Gentzen 1935; Curry & Feys 1958; Howard 1980; de Moura &
Ullrich 2021). Assumptions are introduced and discharged (natural deduction);
propositions are types and proofs are terms, so a proof of `A → B` is a road from A
to B; Lean checks terms with a small kernel. → claims, routes, pins and discharge
(`glossary.md`) are faithful readings of the foundations, not metaphors laid on top.

**T8. Plans are proofs; proof planning** (Green 1969; Bundy 1988; Melis & Siekmann
1999). Plans can be extracted from proofs; in proof planning a "method" specifies a
"tactic" (LCF-style, not Lean's) by preconditions and effects, "critics" repair failed
plans, and plans are "expanded" from methods down to calculus steps. → **technique**
(≈ Bundy's "method") and **schema** (≈ a reusable proved claim); the route-planning
reading has precedent (`glossary.md` §13).

**T9. The interpretation loop** (DSG's Ask–Ingest–Conform–Confirm loop, AICC;
eBike-library design principles; byoo). Ask any source; ingest it so the system can
work with it (for glassbox: code and data reach the service's Python runtime, which can run them); conform to the formal structure through typed tool calls, which is
verification; confirm by rendering back to a designated responsible agent, which is
validation; on refusal, ask again. → every glassbox interaction: Conform is
**projection onto valid Lean** (LLM-drafted, or built by the user through construction methods, from the practitioner's inputs and
narration, checked by Lean), which makes Lean-native analysis possible through the
API; Confirm is **reflection back** (deterministic) then
the practitioner's experimentation and interpretation,
with the boundaries B1–B13 that keep Lean canonical. Full statement:
`interpretation-loop.md`.

**Prior art for the experience:** Explorable Proofs (Kambhamettu et al. 2026; step
through a proof linked to Lean, test your own examples); Hattori et al. (2025;
summaries along proof structure); Paperproof (proof trees); Aesop's white-box search
tree (Limperg & From 2023).

## 6. Build constraints: the optimization **[owner]**

**maximize** utility = fit to §2–§5 and §7 (building the right thing)
**subject to** a deployable service in a container that can be hosted and used as is;
Lean as the only trust root; proofs self-contained in Lean; everything pinned and
reproducible (multi-arch, arm64 Linux first-class; Python managed only by uv)
**minus** λ₁ · custom code − λ₂ · maintenance cost.

- Use the Lean ecosystem; do not roll our own Lean tools. Some custom code, including
  some Lean metaprogramming, is acceptable when its utility offsets its cost.
- Dependencies are managed carefully so the work stays maintainable.
- **v1 stance:** get the architecture right; do not future-proof. Existing tools, even
  immature ones, signal what will be around later.

**[proposal] Decision rule.** Take the cheapest option that delivers the needed
utility, in this order:
1. something in the Lean toolchain;
2. a maintained ecosystem tool;
3. a little glassbox code over stable outputs (Rust in the orchestration layer;
   deterministic code or Lean metaprogramming for extraction and reflection; the Python
   runtime only for interpretation);
4. a little Lean metaprogramming (costlier per line: Lean internals change between
   releases);
5. larger custom components, only with an explicit case for the utility they buy.

A dependency is not free: weigh version lag, bus factor, licence, trust-path
position, trajectory and backfill cost (`tools-inventory.md` §1). Third-party
dependencies sit behind thin adapters; only checkers sit on the trust path.

**Custom-code ledger:** each custom piece records the utility it buys, why no
ecosystem option suffices, its size, and what breaks on a toolchain bump; reviewed
at each bump. **One toolchain bump** moves Lean, Mathlib and all Lean-side
dependencies together, gated by CI. Each domain module is its own ledger entry
(`interpretation-loop.md` §4). The largest entry is the orchestration
layer (Rust), which every pass goes through. Entries spike 2 already shows are needed:
the reflection engine (spike 2 built it as a Lean metaprogram; v1's implementation is
open, §8), grouping steps into legs, and a structured export of Aesop's search tree
(`spikes/spike2/LOG.md`).

**Resource envelope (measured, spike 2 E1):** per Mathlib checkout, about 8 GB of
disk; 2 GB RAM for a targeted import, about 4 GB for `import Mathlib`; 18 s and 47 s
to start a fresh Lean process for those two (single runs; the 18 s includes uv fetching
Python on first use). The linux/arm64 Mathlib
cache works with no source build. An 8 GB machine works but is tight, so a long-lived
Lean process (REPL or language server, not a process per request) is a requirement
whichever core architecture is chosen (§8), and examples should use targeted imports.

**Three runtimes in one deployable [owner]:** the container hosts the Lean runtime
(toolchain, Mathlib, a long-lived Lean process; the resource envelope above is mostly
its cost), the Python runtime (a uv-managed sandbox for experimentation and
interpretation), and the orchestration runtime (Rust; WebAssembly where it helps keep it fast
and tight) that passes messages between them and enforces the rules
(`interpretation-loop.md` §1, B11).

**The user's repository [owner]:** the user has a git repository they can read and
write, normally a clone on their machine (the hub) with its own upstream. Git is the
protocol: the service keeps a per-session clone, writes only `glassbox/<session>`
branches there, and the client pushes the starting point and fetches the session
branch back; the user merges and pushes upstream. The service needs no access to the
user's repositories, and no work is stuck on the server or lost. Persistence is the
client's responsibility: without a repository glassbox warns but still works, and the
session is ephemeral (`interpretation-loop.md` §1, the user's repository; B12).

**Environment alignment [owner]:** the user has their own Python runtime, and Python
executables flow across the API in both directions, so the service's environment is
pinned with uv, published, and reproducible on the user's side; inputs arrive with
their environment specification (`interpretation-loop.md` §1).

**Deployment trajectory [owner]:** an open-source public repo
(`DynamicalSystemsGroup/glassbox`) anyone can run; later, separate projects for a
private hosted team instance and paid single- or multi-tenant access.

## 7. Practice-derived UX requirements **[proposal; owner may add, amend or veto]**

From how route planning is done in practice (navigation engines, robot motion
planning) and from the literature on proof search, planning and explanation (§5 T8).
Non-Lean packages cited here are pattern sources, not dependencies.

| # | Requirement | Source |
|---|---|---|
| P1 | **Separate structure from wording.** Emit structured legs (kind, claim used, goal before/after); render text per audience in a separate, deterministic step (templates; reflection, `interpretation-loop.md` B3) | OSRM engine + osrm-text-instructions; Valhalla's maneuver and narrative builders |
| P2 | **Default zoom: one leg per named theorem or definition** (Huang & Fiedler's "assertion level"); merge legs where no decision is made. No existing tool groups steps into legs; `simp?` / `exact?` supply each leg's "by …" (spike 2, E6) | Huang & Fiedler 1997; OSRM/Valhalla step merging; Denis 1997 |
| P3 | **Chunk close steps into one cue** ("rewrite with A, then simplify") | Valhalla multi-cue; Richter & Klippel 2005 |
| P4 | **Detail level is a user control**: none / legs / full / kernel | Valhalla `directions_type`; T2 |
| P5 | **Route → leg → step**, with waypoints (intermediate `have` lemmas, placed by the user) splitting legs | OSRM route model; DeepSeek-Prover-V2 subgoal sketches |
| P6 | **Preferences separate from hard exclusions** ("prefer no junk-value lemmas" vs "never `sorry`"); say which constraint blocked a route. Not "no classical axioms": Lean's own automation and Mathlib use them throughout (spike 2, E1–E2) | Valhalla `use_*` vs `exclude_*`; Nav2 error codes; Fox et al. 2017 |
| P7 | **Few, genuinely different alternatives**, labelled by how they differ | Abraham et al. 2013 |
| P8 | **Rank by simplicity for the reader, not length** | Duckham & Kulik 2003 |
| P9 | **Overview and turn-by-turn, both, linked, with step in / out** (G11). Turn-by-turn alone weakens understanding | Münzer et al. 2006; Ishikawa et al. 2008; Agrawala & Stolte 2001; Shneiderman 1996; Cockburn et al. 2009 |
| P10 | **Show what the input attached to**: how a stated claim elaborated (the types the drafter chose, coercions, instances, junk values). Spike 2 (E2): choosing `Nat` for "nonnegative integer" silently changed the claim | Valhalla `/locate` |
| P11 | **Layered views with toggles** (search tree, black boxes, axioms, pins: separable layers in the API's results, which clients toggle) **and replay** of a recorded exploration | Nav2 layered costmaps; RViz with recorded runs |
| P12 | **Visible status on every claim and leg** (and on every search node during exploration): Lean status (proved / open / failed), plus Aesop's "irrelevant" in search trees, and validation status where a Confirm applies | Aesop (Limperg & From 2023); behaviour-tree monitors |
| P13 | **Failed routes kept and shown on request**, with Lean's reason. Learned provers hide them; this is a glassbox addition | Lean Beam "failure is data"; MoveIt Task Constructor |
| P14 | **Explanations on request**: why? why not? why impossible? why replan? Deterministic, from Lean (which constraint blocked, Lean's error, what was assumed), in API content; an LLM's explanations are assistant support, not reflection. Always-on explanation raises workload | Fox, Long & Magazzeni 2017; Krarup et al. 2021 |
| P15 | **Benchmark techniques as distributions** (success rate, time) across claims | OMPL Planner Arena (Moll et al. 2015) |

**Where the analogy breaks (do not copy):** precomputed route hierarchies (proof
states are generated on the fly); one additive cost (a proof has no travel time;
"simpler" means fewer ideas); continuous rerouting (nothing drifts; replan only when
the destination or the pins change); approximate solutions shown as solutions (a proof is checked
or it is not).

## 8. Decisions left to the mission

What these documents deliberately do not settle:
1. **How glassbox drives Lean behind its API.** Settled **[owner]**: glassbox does not
   build Lean-native construction, import or analysis tools; it wraps and exposes them
   through the orchestration runtime (`interpretation-loop.md` B7, B11). Settled **[owner]**, though phase 1's parity study revisits it (R-37): the Rust orchestration
   runtime drives Lean directly: the REPL for batch checks, saved states and InfoTrees;
   Lean Beam (bundled in the toolchain) and the language server for interactive proof
   states; Loogle run directly. glassbox bets on the Lean FRO and matures alongside it
   (complement, don't compete); the Python drivers are reference implementations
   (`tools-inventory.md` §1, §13; spike 4). Open: pool sizes and recycling policy, and
   how sessions map onto Lean processes.
2. **Projection and reflection, separately** (`tools-inventory.md` §8). For
   projection: the typed tools the drafter works through and what of the bundle they
   expose. For reflection: which architecture makes it faithful, and how large a Lean
   fragment the reflection engine covers first. Settled: they are distinct, directed
   capabilities; projection is LLM-drafted or user-built, reflection deterministic
   (`interpretation-loop.md` §3, B2, B3, B9).
3. **First worked example and first domain module**: the claim that exercises J1–J8
   end to end, and the domain module it needs. Settled **[owner]** (Mission 1, OD-3):
   **optimization first**; the particular claim is chosen in Mission 1's phase 1. Settled **[owner]**:
   v1 has three thin modules (optimization, dynamical systems, topology, his next most important), each
   with just enough content to demonstrate and test the module architecture, plus a thin
   basic-maths test module (OD-23); DSG's client domains (control theory, game theory, market
   design, machine-learning systems with humans in the loop) are supported by the contract,
   shown on paper, with thin modules as stretch items (DIR-25). **[proposal]** Add a smoke test from spike 2
   (`n - 1 + 1 = n`, where reflection must show the gap at n = 0).
4. **v1 slice and acceptance test**: which of G1–G11 and P1–P15 ship first, and which
   journeys' loops (`interpretation-loop.md` §6). **[proposal]** Acceptance: the worked
   example runs over MCP, from at least two different clients, through J1, J3, J6 and J7; reflection shows any gap; a
   confirm or refusal is recorded by the responsible agent, run once with a human and
   once with an agent as the user, over the same channel; the session branch is
   fetched into a client-side repository, merged by the user, and rebuilds from a
   clean clone in the pinned image; `verify` re-checks the result with Lean only.
   Settled **[owner]** (Mission 1, OD-4 and OD-6): v1 is built as subsystems, each with
   its own scope (which sets its slice of the goals), its own PM and its own tests, then
   integration tested; the acceptance test runs the worked example through all eight
   journeys, J1–J8, from two clients, with a human and an agent.
5. **Toolchain pin.** Spikes 2–4 used v4.37.0; v4.37.1 is current. The pin must have
   an upstream REPL tag and a Lean Beam that the toolchain bundles (v4.37.0 has both);
   Paperproof supports ≤ v4.36, which matters to clients, not to glassbox
   (`tools-inventory.md` §12).
6. **The MCP tools.** **[proposal]**, grouped by transition: ingest
   (inputs and narration); import existing Lean (straight to the Lean runtime);
   Lean-native construction methods and submit Lean
   (projection, returning valid-or-not); Lean-native analysis methods (check, proof search, counterexample, audit, routes and legs);
   reflect (at a chosen level); run in the interpretive runtime (experimentation);
   record Confirm (by the responsible agent, at a level, `interpretation-loop.md` B5);
   query both statuses by level; publish the service's environment and accept the
   user's; start or resume a session from a pushed commit or a bundle; report the
   starting commit; commit on demand; report what is uncommitted or not yet fetched;
   hand over the session branch as a bundle; create a repository from the template. One surface for every
   kind of user. The `verify` CLI is installed on the user's side and needs only Lean
   and Lake.
7. **Isolating user code in the service's runtime and aligning environments**: a
   sandbox per session (network, CPU, memory, time caps), since executables are
   accepted as inputs; how data gets in; the format for exchanging environment
   specifications (uv lockfile, inline script metadata) and what Ingest does on a
   mismatch (refuse, warn, or build the user's environment in the sandbox).
8. **Limits and concurrency for swarms** (U3): sessions per worker, Lean heartbeat and
   wall-clock limits, queueing; one session branch per agent, so the user consolidates
   N branches; disk for one service clone per session (shared object stores and
   shared Mathlib caches); REPL pools and language-server workers per session
   (`tools-inventory.md` §13).
9. **The loop record's format and the repository layout.** Settled **[owner]**: the
   Lean work, the Python work and how they relate are all persisted; users starting
   from scratch get a repository made from a glassbox template. Proposed and tested in
   spike 3 (`interpretation-loop.md` §1, the user's repository): `links/` and `record/`
   as Markdown with YAML front matter, a rebuild script, the image pinned by digest.
   The loop record and commit messages cross the boundary, so they are human-readable
   (§2) (B12). A commit saves work and is never a Confirm **[owner]**. Git is the
   protocol, with the five rules for three clones **[owner]** (`interpretation-loop.md`
   §1, the user's repository). Open: whether the Confirm *record* carries the
   responsible agent's signature (made on their side; never a signed commit as the
   Confirm); the git transport (item 20) and its authentication (item 18); whether
   reflections are committed or regenerated; vendoring versus a Lake `require` at a
   commit for imports; publishing the image so it has a real registry digest.
10. **The channel.** One channel serves every kind of user (G10, B5): reflections
    arrive unaltered as structured content (text, code, data, images) that a human, an
    assistant or an agent consumes alike, and a Confirm is recorded over the same
    channel. glassbox ships no UI (§1): clients (chat, IDE,
    notebook) present this same content. Open: the content format, and how much
    presentation hinting (layout, zoom level, linked ids) it carries for clients.
11. **Projection when the user brings no LLM.** Settled: they project directly through
    the exposed construction methods (B7). Open: the minimum construction surface that
    makes this workable for a non-expert, and whether glassbox ever offers a default
    drafter.
12. **The domain-module contract**: package shape (Python package plus Lake
    package?), registration, versioning, the interface to the core.
13. **Representing levels and relational meaning** (`interpretation-loop.md` §1, §2):
    how elements, neighbourhoods and the body of work get ids that both statuses can
    attach to, and how relational meaning is held in the Python runtime.
    **[proposal]** RDF with named graphs for collections, with knowledgecomplex (DSG's
    own OWL/SHACL/SPARQL library) as the first candidate; v1 needs only id-addressable
    levels, both statuses at any id, and graph-shaped reflection alongside sympy.
14. **glassbox's own Lean namespace**: a root namespace and naming rule for the
    reflection engine's and domain modules' Lean declarations, within B10.
15. **The orchestration runtime.** Settled **[owner]**: Rust, thin, fast and robust;
    WebAssembly is a direction, not a requirement. Open: which parts, if any, run as
    WebAssembly components (wasmtime is the proposal for those), the contract language
    (WIT or JSON Schema; MCP uses JSON Schema), and the git library.
16. **Importing Lean built on another toolchain.** Someone else's project brings its
    own `lean-toolchain` and Mathlib version, while §6 pins one: refuse, port, or run
    per-project toolchains?
17. **Where glassbox's own analysis-side and reflection code runs** (route graph, legs,
    attachments, search-tree export, reflection engine: Lean metaprogram, Rust, or the
    Python sandbox). Settled **[owner]**: the Lean drivers are Rust, in the orchestration
    runtime; there are no Python drivers (item 1).
18. **Identity and authentication** for API and MCP callers and for responsible
    agents, so every Confirm is attributable (B5) and designation can be expressed;
    authenticating the client's git push and fetch (and bundle tools) to the service's
    clone, with authorization per session branch; handling the opt-in upstream token.
19. **Sessions against the user's repository.** Settled **[owner]**: sessions are
    stateful; work is durable once its commits reach the client-side repository; the
    service's clone has the client-side repository as its remote, and the user, not
    the service, holds access to the upstream (`interpretation-loop.md` §1, sessions
    and persistence). Settled by the git rules: one branch per writer (per session, and per swarm agent);
    conflicts arise only at the user's merge. Open: the session-branch lifecycle and
    cleanup; whether the service offers a merge preview on a branch of its own; how a user who
    wants persistence from the start gets a first commit (a forge template, or the
    service hands a bundle of the template). Settled **[owner]**: a repository is not
    required; without one the session starts from the template, glassbox warns, and
    the work is ephemeral; commit granularity beyond
    the proposed minimum; how long idle sessions keep working state.
20. **Transport between clients and the service**: MCP transport (stdio locally,
    streamable HTTP hosted); the git transport between the client and the service's
    clone (smart HTTP or SSH served by the Rust layer, or bundles through MCP only),
    and bundle size limits; in the local case, whether the service's clone is a
    separate clone or shares objects with the client's repository (keeping rule 1);
    how live objects and
    executables cross (code plus data plus lockfile, rather than pickles), and the
    safety of running reflection-returned code on the user's side.
21. **v1 hosting**: a local single-user container or a hosted service. This drives
    items 7, 8, 18, 19, 20 and 22. Settled **[owner]** (Mission 1, OD-2): **local first,
    hosted-ready**: v1 is a local single-user container; its contracts leave room for
    hosting, but no hosting is built in v1.
22. **Branches, merges and Confirms under the git model** (consequences of item 9's
    rules): `links/` and `record/` must merge cleanly across parallel session branches
    (record file names unique per session; derived fields such as a collection's Lean
    status regenerated on rebuild, never merged); a Confirm should pin what it judged
    (a declaration or content hash) so rebuild flags a Confirm whose object a merge or
    rebase changed, without ever recomputing validation status; a lease or a fresh
    branch per resume, so two live services never write one session branch; large data
    inputs (Git LFS or references rather than blobs). Settled **[owner]**: persistence is the
    client's responsibility; a client with no git and no filesystem (a browser chat) is
    supported, warned, and ephemeral; there is no hosted hub.
23. **Computing labels** (spike 5): a component's label (kind, reducibility, exposure,
    axioms, floor items beneath it, Lean status, validation status) is readable through
    the REPL with a few lines of Lean's own metaprogramming API (`getReducibilityStatus`,
    the environment's constant kinds, `implementedByAttr`, `isExtern`, `collectAxioms`);
    neither the REPL nor Lean Beam reports it natively. Open: whether those lines are
    glassbox's sparing metaprogramming or worth upstreaming to the REPL; that
    `#print axioms` misses trusted code (`implemented_by`, `extern`) and `partial def`,
    so the label checks them separately, reporting project and library uses, not core
    Lean's own runtime (`Nat.add` is `extern`); how labels aggregate up an assembly
    (Lean status and floor items carry up; validation status never does); and the
    Lean module system (`module`, `@[expose]`, `import all`), new in this toolchain,
    which changes what an importer can unfold (item 16). Beam's `serve` refuses a
    session directory the service user does not own: a deployment note.

Settled since the first draft: the arm64 packaging question (§6, resource envelope);
domain modules rather than a universal Lean ↔ Python mapping (§2 above).

## 9. References

Verified 2026-12-30 against publisher or index records unless marked. PARTIAL =
record confirmed, a detail from secondary sources.

- Abraham, I., Delling, D., Goldberg, A. V., & Werneck, R. F. (2013). Alternative routes in road networks. *ACM Journal of Experimental Algorithmics*, 18. (SEA 2010.)
- Agrawala, M., & Stolte, C. (2001). Rendering effective route maps: Improving usability through generalization. *SIGGRAPH 2001*. doi:10.1145/383259.383286
- Artigue, M. (1997). Le logiciel 'Derive' comme révélateur de phénomènes didactiques liés à l'utilisation d'environnements informatiques pour l'apprentissage. *Educational Studies in Mathematics*, 33, 133–169. PARTIAL.
- Artigue, M. (2002). Learning mathematics in a CAS environment: The genesis of a reflection about instrumentation and the dialectics between technical and conceptual work. *International Journal of Computers for Mathematical Learning*, 7(3), 245–274. doi:10.1023/A:1022103903080
- Beeson, M. (1998). Design principles of Mathpert: Software to support education in algebra and calculus. In N. Kajler (Ed.), *Computer-Human Interaction in Symbolic Computation* (pp. 89–115). Springer. doi:10.1007/978-3-7091-6461-7_9 (text checked)
- Boehm, B. W. (1984). Verifying and validating software requirements and design specifications. *IEEE Software*, 1(1), 75–88. doi:10.1109/MS.1984.233702
- Buchberger, B. (1990). Should students learn integration rules? *ACM SIGSAM Bulletin*, 24(1), 10–17. doi:10.1145/382276.1095228
- Bundy, A. (1988). The use of explicit plans to guide inductive proofs. *CADE-9*, LNCS 310. doi:10.1007/BFb0012826
- Cockburn, A., Karlson, A., & Bederson, B. B. (2009). A review of overview+detail, zooming, and focus+context interfaces. *ACM Computing Surveys*, 41(1). PARTIAL.
- Curry, H. B., & Feys, R. (1958). *Combinatory Logic*, Vol. I. North-Holland. PARTIAL.
- de Moura, L., & Ullrich, S. (2021). The Lean 4 theorem prover and programming language. *CADE-28*, LNAI 12699, 625–635. doi:10.1007/978-3-030-79876-5_37
- Denis, M. (1997). The description of routes: A cognitive approach to the production of spatial discourse. *Cahiers de Psychologie Cognitive*, 16, 409–458. PARTIAL.
- Drijvers, P. (2003). *Learning algebra in a computer algebra environment*. PhD thesis, Utrecht University. (text checked)
- DSG (n.d.). eBike-library design principles: the Ask–Ingest–Conform–Confirm loop, semiotic architecture, V&V and determinism boundaries, view integrity. Internal design document.
- DSG (n.d.). byoo: lifecycle stages built from AICC loops; byoo's `ORG.md` defines the agentic engineering org and ACE, the assistant to the chief engineer. Internal repository.
- Duckham, M., & Kulik, L. (2003). "Simplest" paths: Automated route selection for navigation. *COSIT 2003*, LNCS 2825, 169–185. doi:10.1007/978-3-540-39923-0_12
- Fox, M., Long, D., & Magazzeni, D. (2017). Explainable planning. IJCAI-17 Workshop on XAI. arXiv:1709.10256
- Gentzen, G. (1935). Untersuchungen über das logische Schließen. *Mathematische Zeitschrift*, 39, 176–210, 405–431. doi:10.1007/BF01201353
- Gray, E. M., & Tall, D. O. (1994). Duality, ambiguity, and flexibility: A "proceptual" view of simple arithmetic. *Journal for Research in Mathematics Education*, 25(2), 116–140.
- Green, C. (1969). Application of theorem proving to problem solving. *IJCAI-69*. PARTIAL.
- Hattori, S., Matsuzaki, T., & Fujiwara, M. (2025). Natural language translation of formal proofs through informalization of proof steps and recursive summarization along proof structure. INLG 2025. arXiv:2509.09726
- Heid, M. K. (1988). Resequencing skills and concepts in applied calculus using the computer as a tool. *Journal for Research in Mathematics Education*, 19(1), 3–25. doi:10.2307/749108
- Howard, W. A. (1980). The formulae-as-types notion of construction. In *To H. B. Curry* (pp. 479–490). Academic Press. PARTIAL.
- Huang, X., & Fiedler, A. (1997). Proof verbalization as an application of NLG. *IJCAI-97*. PARTIAL.
- Ishikawa, T., Fujiwara, H., Imai, O., & Okabe, A. (2008). Wayfinding with a GPS-based mobile navigation system: A comparison with maps and direct experience. *Journal of Environmental Psychology*, 28(1), 74–82.
- Kambhamettu, H., Crichton, W., Welleck, S., Goldstein, H., & Head, A. (2026). Explorable proofs. arXiv:2604.02598
- Krarup, B., et al. (2021). Contrastive explanations of plans through model restrictions. *JAIR*, 72. PARTIAL.
- Limperg, J., & From, A. H. (2023). Aesop: White-box best-first proof search for Lean. *CPP 2023*. doi:10.1145/3573105.3575671
- Melis, E., & Siekmann, J. (1999). Knowledge-based proof planning. *Artificial Intelligence*, 115. PARTIAL.
- Moll, M., Sucan, I. A., & Kavraki, L. E. (2015). Benchmarking motion planning algorithms. *IEEE Robotics & Automation Magazine*. PARTIAL.
- Morris, C. W. (1938). *Foundations of the Theory of Signs*. University of Chicago Press. PARTIAL.
- Münzer, S., Zimmer, H. D., Schwalm, M., Baus, J., & Aslan, I. (2006). Computer-assisted navigation and the acquisition of route and survey knowledge. *Journal of Environmental Psychology*, 26(4), 300–308.
- Richter, K.-F., & Klippel, A. (2005). A model for context-specific route directions. *Spatial Cognition IV*, LNAI 3343, 58–78.
- SEBoK. System Verification; System Validation. https://sebokwiki.org
- Sfard, A. (1991). On the dual nature of mathematical conceptions. *Educational Studies in Mathematics*, 22(1), 1–36. doi:10.1007/BF00302715
- Shneiderman, B. (1996). The eyes have it: A task by data type taxonomy for information visualizations. *IEEE Symposium on Visual Languages*. PARTIAL.
- Tall, D. O. (2004). Thinking through three worlds of mathematics. *Proceedings of PME28*, Vol. 4, 281–288.
- Tall, D. O. (2008). The transition to formal thinking in mathematics. *Mathematics Education Research Journal*, 20(2), 5–24. doi:10.1007/BF03217474
- Tall, D. O. (2013). *How Humans Learn to Think Mathematically*. Cambridge University Press. doi:10.1017/CBO9781139565202
- Vérillon, P., & Rabardel, P. (1995). Cognition and artifacts. *European Journal of Psychology of Education*, 10(1), 77–101. PARTIAL.
- Zargham, M. (2026). Derivations, not just simulations: Teaching applied mathematics with scientific Python. *Proceedings of the SciPy Conference 2026*. doi:10.25080/wdyr6752. Code: github.com/mzargham/hc-marimo (lineage)

Other senses of "glass box" and further lineage sources are in `glossary.md` §14.

