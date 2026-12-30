# glassbox glossary

**Purpose.** The source of truth for vocabulary. glassbox's words come from several
**namespaces** that already use the same words for different things, so this glossary
keeps them apart (§0), gives each its own sections, and settles known conflicts in
advance (Part D). Users, goals and citations: `users.md`. The interpretation loop and
its boundaries: `interpretation-loop.md`. Tools: `tools-inventory.md`.

**As of** 2026-12-30, Lean v4.37. "(Mathlib)" marks features that need Mathlib;
everything else is core Lean. Of the tactics named here, `omega`, `grind`, `simp`,
`simp?`, `exact?`, `aesop` and `plausible` were run in spike 2; the rest are from Lean's
documentation.

## 0. Namespaces **[owner]**

A universal vocabulary is impossible here, for the same reason domain modules are
needed: the ecosystems glassbox draws on already use the same words for different
things. So glassbox keeps **eleven namespaces**, explicitly apart.

| # | Namespace | Audience | Owned by | Rule | Sections |
|---|---|---|---|---|---|
| 1 | **glassbox core** | users | glassbox | the product's language from the user's side; the only language user-facing content speaks, with the active modules' | §1–§4 |
| 2 | **domain modules** (one per module) | users | each module | a module's own vocabulary for its domain of mathematics, science or engineering, qualified by the module's name (as `scipy.signal` and `scipy.stats` sit side by side); extends the core, never overrides it, never adds authority | §5 |
| 3 | **Lean** | builders | Lean, Mathlib, Lake | never renamed; the most important to respect | §6 |
| 4 | **Python ecosystem and W3C** | builders | sympy, numpy, scikit-learn, uv; RDF, OWL, SHACL | each library and vocabulary keeps its own names | §7 |
| 5 | **MCP and AI engineering** | builders | the MCP specification; LLM practice | keep the specification's names | §8 |
| 6 | **git** | builders | git | keep git's names | §9 |
| 7 | **glassbox internals** | builders | glassbox | the service's own machinery, including persistence internals | §10 |
| 8 | **DSG discipline** | builders | DSG | keep DSG's names: AICC, the responsible agent, the facilitator, the boundaries | §11 |
| 9 | **foundations** (literature) | builders | the cited works | logic, and meaning and V&V: which side verifies and which validates | §12 |
| 10 | **navigation** (literature) | builders | the cited works | finding, building and choosing routes in Lean's own representation: search, planning, routing | §13 |
| 11 | **cognition** (literature) | builders | the cited works | how mathematics is learned, understood and worked with, so the user can build the intuition to confirm | §14 |

**Rules.**
- **User-facing content** (directions, reflections' words, API content, user-facing
  docs) uses only glassbox core and the active modules' vocabulary. A word from any
  other namespace appears only **qualified**: "Lean's `simp`", "an MCP tool", "git's
  `merge`", "Buchberger's 'black box'".
- **External namespaces are never renamed** (3–6, 8–11). The namespaces glassbox owns
  (core, internals) adapt to avoid clashes with them.
- **Literature terms enter the core only by adoption**, a recorded decision ([owner] or
  [proposal]) that gives the term a core definition and a **drift note** wherever the
  core meaning departs from the source's (§12–§14). Otherwise a source's term is
  **mapped** to a core term (with its fidelity: exact, applied, synthesis) or **cited
  only**.
- **Requirements are written in core terms** (`users.md` §4, §5, §7;
  `interpretation-loop.md`). Every "→" from theory to a requirement names the core
  term it lands on.
- **Conflicts are expected, not errors.** Every word used in two or more namespaces
  has one row in the conflict index (§15), with its meaning in each and the rule.
- **The namespace boundary follows the runtime boundary** **[proposal]**: the Lean
  runtime speaks Lean; the Python runtime speaks the core, the active modules and the
  Python ecosystem; projection and reflection translate between them, with domain
  modules supplying each domain's vocabulary (`interpretation-loop.md` B10). Which
  namespace each part of the system speaks: §17.
- **Orchestration content** (interface contracts' field names, commit messages, the
  loop record) is core and human-readable; Lean payloads inside it keep Lean's names.
- **Retired words.** "Strategy" is not a glassbox term: it is split into **schema** and
  **technique**. Nor is "seam": it bundles two directed capabilities with different
  requirements; say **projection** or **reflection**.

**Columns** in the Lean tables (§6): **Lean** (the term), **Lean meaning**,
**Practitioner says**, **Core reading** (the glassbox core's route-planning word), and
**M/T** (on the **M**ap, what is possible, or on a **T**rip, what was actually driven).

---

# Part A. User-facing namespaces

## 1. Core: the map and the trip

The route-planning reading that the core's words come from, and the words themselves.

- **Lean checks roads, not places.** Lean never says "A is true" by itself. It accepts
  a derivation of A *from stated assumptions*. A proof of `A → B` is a road from A to B
  and says nothing about whether you can get to A.
- **Map vs trip.** The map (atlas) is every road proved so far: Mathlib plus the
  project. A trip starts from pins (assumptions), or from the origin (no assumptions),
  and drives roads to a destination.
- **The one sense in which Lean says "A is true":** a *closed proof*. A is reached from
  the origin, resting only on Lean's axioms.
- **Not a truth table.** `decide` can evaluate a literal truth table over Booleans.
  For arbitrary propositions Lean checks derivations, because most statements (about
  all reals, all `n`) have no finite table.

**Core readings.** The core words for what Lean holds (each row's Lean term is in §6).

| Core word | Meaning | Lean term (§6) |
|---|---|---|
| **place** | a statement | proposition |
| **coordinates** | an object and its type | term, type |
| **road**; **surveyed road**; **unpaved road** | an implication; a proved theorem; a step still resting on `sorry` | `A → B`; `theorem`; `sorry` |
| **road template** | a road for every value of a variable | `∀ x, P x`; induction |
| **bedrock** | what the logic itself accepts without proof; one part of the floor (§2) | Lean's axioms |
| **atlas**; **map tiles** | every proved road; the libraries in scope | the environment; `import`, Mathlib |
| **terrain type**; **terrain survey** | a structure a space carries; evidence that it does | typeclass; instance |
| **district** | a naming scope | namespace |
| **destination** | what remains to prove on the current leg | goal |
| **trip status** | where the derivation stands | proof state |
| **waypoint** | an intermediate fact established on the way | `have` |
| **blue line** | the checked proof object behind the directions | proof term |
| **auditor** | Lean's trusted checker | kernel |
| **autopilot** | automation that moves without visible steps (a black box unless traced) | `simp`, `omega`, `decide`, … |
| **written directions**; **trip log** | the steps as written; every step with goals before and after | tactic script; InfoTree |
| **reroute** | resume from an earlier state and try another way | proof-state ids, Beam handles |
| **scouting** | testing values to see whether a place is where you think | Plausible, `#eval` |

**Where the reading bends.**

- **Junctions need several arrivals.** A claim with premises A and B can only be passed
  once both are reached: routes are hyperpaths (AND-OR graphs), not simple paths.
- **Pins are scoped.** A pin vanishes at discharge; naive reachability over the graph
  misattributes dependencies (seen in spike 1, `spikes/spike1/`).
- **Some roads are invisible.** Definitional unfolding and decision procedures move
  you without visible steps; glassbox flags them as black boxes.
- **Witnesses.** Reaching `∃ x, P x` means bringing an `x`; directions must say which.
- **Lean is classical.** `Classical.choice` lets you reach places without constructing
  a witness. Core automation (`omega`, `grind`) and Mathlib use it throughout (spike 2),
  so nearly every route touches it: on its own it is not a useful warning sign.
- **The terrain type is a choice.** The same practitioner claim lands in different
  places depending on the types chosen when it is projected: "nonnegative integer" as
  `Nat` brings truncated subtraction, as `Int` with `0 ≤ n` does not (spike 2). The
  map is correct either way; which place was meant is for Confirm.
- **Junk values.** A route can be valid only because of Mathlib's conventions
  (`x / 0 = 0`): the map is correct, but the place may not be where the practitioner
  thinks.

## 2. Core: claims, routes and the map

| Term | Definition | Lean underneath | Practitioner gloss |
|---|---|---|---|
| **claim** | `inputs; premises ⇒ results`, a conditional, true whether or not the premises hold | a theorem statement `∀ inputs, H₁ → … → Hₙ → R` | a result with its assumptions |
| **inputs / premises / results** | the objects; the facts required; what is delivered | ∀-bound variables; hypotheses; conclusion | givens; assumptions; conclusion |
| **atlas** | the graph of all known claims and how they compose | the environment, as a graph | the literature plus your work |
| **route** | claims composed so that results feed premises; may branch (AND) | a proof term viewed as a graph | a derivation |
| **leg** | one human-readable segment of a route | a collapsed group of kernel steps | a step of the derivation |
| **pin / scope / discharge** | a local assumption; where it is in force; sealing it into a claim | hypothesis; λ-body; implication introduction | "suppose …"; "under this assumption"; "hence, if … then …" |
| **reachable / merely connected** | reachable from the origin: proved with no pins; reachable from pins: proved under assumptions in force; merely connected: a route exists (`A → B`) but its start is not established (`users.md` G4) | a closed theorem; a proof under hypotheses; an implication | "true"; "true if …"; "would follow from …" |
| **open road** | a road not yet paved: a step or claim still resting on `sorry` | `sorry` | TODO |
| **schema** | a reusable claim applied by recognising structure | a general theorem with structural hypotheses | "an instance of Banach's fixed-point theorem" |
| **technique** | a reusable move sequence applied by goal shape | a tactic or tactic macro | "the usual trick" |
| **zoom** | the level of detail shown, after Buchberger's recursive white box / black box | tactic · inference · kernel term | summary vs full detail; step in / out |
| **overview** | the whole shape of an argument (claims, routes, pins, open roads), linked to the directions (`users.md` G11) | import graph, route graph | the big picture |
| **directions** | a route rendered for people: legs extracted in analysis, rendered in the user's notation by reflection | derived from InfoTrees and proof terms | the worked derivation |
| **exploration** | the tree of proof attempts (routes tried, kept or abandoned), produced in analysis; not the user's experimentation in Python | proof states and backtracking; Aesop's tree | scratch work |
| **attachments** | what a stated claim attached to when Lean elaborated it: the types chosen, coercions, instances, junk-prone operations (`users.md` P10) | elaboration results | "what it quietly assumed" |
| **Lean artefact** | what the Lean runtime holds about a claim: definitions, statement, proof (or attempts), Lean status, extracted routes and legs, as objects and files | declarations, `.lean` files, build outputs | "the formal version" |
| **canonical / interpreted** | Lean is canonical: the only source of mathematical truth; Python, words and figures interpret it | the Lean artefact | the official statement vs the explanation of it |
| **interactive theorem interpreter** | what glassbox is: a service that hosts provers and interprets their results for practitioners, keeping Lean canonical | provers inside analysis | "Lean, explained in my terms" |
| **black box / glass box** | opaque: something someone built and packaged so you can use it without looking inside, and that may be hard to open (automation, imported results, computation) / inspectable on demand. glassbox never uses "black box" to mean *mastered* | automation, imports, computation / traces, `simp?`, `show_term` | "trust me" / "show your work" |
| **component** | a packaged claim or definition, usable by name without opening it, openable on demand; a black box until opened. Lean's own packaging levels are components already (spike 5) | a `theorem`; a `def` (default, `@[reducible]` or `@[irreducible]`); a `structure`; an unexposed module definition | "a result I can just use"; a subsystem |
| **assembly** | combining components into a higher-level claim or definition, and the hierarchy that results; any level can be packaged again and assembled further | a theorem citing theorems; a `structure … extends …`; a `def` built from `def`s | "putting the pieces together"; system / subsystem |
| **package** | to close a route or an assembly into a component, with a name and a **label** | naming a `theorem` or `def`; `@[irreducible]`; not exposing a module definition | "wrap it up" |
| **label** | what a component shows on the outside: its statement, Lean status, audit (pins, axioms, open roads, floor items beneath it) and validation status. Computed from Lean and the record, never written by hand (`interpretation-loop.md` B13) | kind, reducibility, exposure, `#print axioms`, trusted-code attributes: each readable through the REPL (spike 5) | "what it says on the tin" |
| **unroll** | to open a component, level by level down its assembly; always available, never required | `#print`; `unfold`; the source | step in, repeatedly |
| **open to the reader / to the reasoner** | the reader: a person can see inside (glassbox always offers this, down to the floor); the reasoner: Lean will unfold it while checking a proof (Lean's property, set by the author; glassbox shows it on the label and never changes it) | `#print`, source / reducibility, exposure, `unfold`, `unseal`, `import all` | "can I see it?" / "can the proof use what's inside?" |
| **floor** | where unrolling stops: what cannot be opened. **Bedrock** (axioms), **unpaved roads** (`sorry`), **sealed constants** (Lean's `opaque`, including every `partial def`), **trusted code** (`native_decide`, project and library `implemented_by` / `extern`), and the auditor itself. Every floor item beneath a component appears on its label | `axiom`, `sorryAx`, `opaque`, `partial def`, `native_decide`, `implemented_by`, `extern`, the kernel | "what we take on trust" |

**"Black box" means opaque [owner].** The core uses the sense most people expect:
something packaged so you don't need to look inside, though someone had to build it,
and sometimes hard to open. Buchberger's (1990) black box is a method the learner has
*mastered* and then delegates to software; glassbox does not use the word in that sense.
The two overlap because a packaged step is usable without being understood, which is
exactly what glassbox lets the user open (§14).

## 3. Core: the loop, statuses and success

| Term | Definition | Lean underneath | Practitioner gloss |
|---|---|---|---|
| **user** | whoever closes the loop: modelled on a human but not assumed to be one (a human, a human's AI assistant, or an autonomous agent), producing and consuming text, code, data and images. Same channel, same requirements in every form, and what crosses the boundary stays interpretable by a human (`users.md` §2) | — | "you" |
| **client** | whatever presents glassbox to the user: a chat tool, an IDE, JupyterLab or marimo, a script, or several at once. glassbox is a service with an API and ships no UI (`users.md` §1) | — | "where I work" |
| **narration** | the practitioner's account, in words, of what their inputs mean and what they expect; supplied with the inputs at Ask | outside Lean | "here's what I'm getting at" |
| **functional view** | the loop as six **transitions** between three spaces (inside the user, the Python runtime, the Lean runtime): expression, projection, analysis, reflection, experimentation, interpretation (`interpretation-loop.md` §2). "Transition", not "map": map is the atlas | — | who does what, where |
| **expression** | transition: inside the user → Python runtime (`interpretation-loop.md` §2) | outside Lean | "writing it down my way" |
| **projection** | transition Python runtime → Lean runtime: the user's inputs and narration → candidate Lean, drafted by an LLM or built by the user through construction methods, checked by Lean. Directed; distinct from reflection (`interpretation-loop.md` §3, B9) | the resulting Lean artefact | "write that down formally" |
| **analysis** | transition: Lean runtime → Lean runtime, by Lean-native methods invoked through glassbox's API; not an AICC step; made possible by Conform: elaboration, checking, proof search, audit, counterexamples (seeded), extraction of routes and legs; Lean-checked and reproducible | the Lean toolchain, Mathlib, automation | "Lean works on it" |
| **reflection** | transition Lean runtime → Python runtime: a Lean artefact → live objects (words from deterministic templates, drawings, data, code, typed graph content), computed without an LLM (B3); never fed back into proofs. Directed; distinct from projection | outside Lean | the formula in sympy; the plot; what it assumed |
| **experimentation** | transition: Python runtime → Python runtime: running, plotting, comparing and deriving from the user's inputs and the reflections | outside Lean | "trying things out" |
| **interpretation** | transition: Python runtime → inside the user; where validation happens. (The **interpretation loop** is the whole cycle of six transitions, named for the one that closes it) | outside Lean | "making sense of it" |
| **level** | the granularity at which success, Lean status and validation status apply: **element** (one definition or statement), **neighbourhood** (a collection: a chain, route, section, or a result's dependencies), **body of work** (what the user curates, not all of Lean) | a declaration; a set closed under dependencies; a project | a step; an argument; the paper |
| **Lean status** | proved / open / failed, at any level (composes: a collection is proved when all its elements are); an open claim may carry the note **counterexample found** (Plausible refuted it; not a proof of the negation) | no `sorry` / contains `sorry` / error | done / TODO / doesn't work / "this is false as stated" |
| **validation status** | confirmed / refused (with the gap) / not yet confirmed, at any level, with who confirmed; independent of Lean status, and does not compose across levels | outside Lean: recorded in `links/` and `record/`, never computed | "yes, that's what I meant" |
| **success** | a mathematical object correct according to Lean (valid, and proved where it is a claim) and what the user meant according to the user: Lean status *proved* and validation status *confirmed*. Two authorities, each final in its own domain; the Python runtime is not a third (`interpretation-loop.md` §1) | a proved declaration | "right, and what I meant" |
| **verification** / **validation** | built right: Lean's judgement that an object is well formed and proved (Conform, analysis) / the right thing built: the user's judgement that it is what they meant (Confirm). Adopted from Boehm and SEBoK (§12) | elaboration, proof checking / outside Lean | "is it correct?" / "is it what I meant?" |
| **audit** | what a result rests on: axioms, pins, imports, black boxes, open roads (journey J6) | `#print axioms`, hypotheses | "what does this rest on?" |
| **Lean runtime** | the runtime that owns conformance and correctness: elaboration, type checking, the kernel, proof search, the trust ladder; owns syntax and theoretical semantics; the only trust root | the toolchain, Mathlib, the REPL / language server | "the checker" |
| **interpretive runtime** (Python runtime) | the runtime that owns interpretive semantics and pragmatics, where both directions meet: Ingest loads the user's code and data into it; reflection puts Lean's results into it as live objects. Two instances, aligned: the **service's** (inside glassbox) and the **user's own**; executables, data and objects cross the API between them. Holds meaning side by side; asserts nothing | outside Lean (never on the trust path) | "my Python" |
| **import** | bringing existing Lean (files or a project) straight into the Lean runtime through the orchestration runtime, bypassing Python; the Lean-first entry | `import`, Lake dependencies | "bring in their Lean" |
| **assistant support** | an LLM assistant helping the user: it may read the Lean and Python runtimes' content through the API and paraphrase, explain or suggest experiments. Support tooling on the user's side, not reflection and not a transition; never replaces the reflection judged at Confirm (`interpretation-loop.md` §2, B3) | reads the Lean artefact | "my assistant walking me through it" |
| **drafter** | the LLM performing projection (usually the user's assistant); a facilitator in DSG's terms | — | "the assistant writing the Lean" |
| **Confirm** / **refuse** | the responsible agent's judgement that an object at some level is (or is not, with the gap) what the user meant; recorded, never computed (DSG's term, §11; `interpretation-loop.md` B5) | outside Lean | "yes, that's what I meant" / "no, because …" |

## 4. Core: saving your work

Persistence is the client's responsibility: work outlives a session only in the user's
own repository. Builder-side mechanics: §10, persistence internals.

| Term | Definition | Lean underneath | Practitioner gloss |
|---|---|---|---|
| **user's repository** | the client-side repository (and its upstream), with read and write access held by the user (the service needs none), where the Lean work, the Python work, the links between them and the loop record become durable once session branches are fetched in and merged by the user; made from the glassbox repository template when the user starts from scratch; the system of record (B12) | a Lake project in a git repo | "my repo" |
| **session** | a stateful working context with the service: a starting commit, a `glassbox/<session>` branch in the service's clone, and live Lean and Python state plus uncommitted files; durable once committed and fetched by the client (`interpretation-loop.md` §1, sessions and persistence) | — | "my open workspace" |
| **ephemeral session** | a session whose client provided no repository: it works normally, glassbox warns in every response that changes work, and nothing outlives the session unless the client attaches a repository and fetches before it ends | — | "unsaved", "scratch" |
| **commit** | saving work (on the session branch, durable once fetched by the client); says nothing about whether the work is what the user meant, and carries no validation status (`interpretation-loop.md` §1, the user's repository) | a git commit | "save" (not "approve" or "sign off": approval is a Confirm) |
| **merge (the user's)** | taking a session branch into the user's own branches; always a client-side git operation by the user | `git merge` | "accept the changes" (a merge is not a Confirm either) |
| **repository template** | the starting layout for a new user's repository: version locks (image digest, toolchain, `uv.lock`), `lean/`, `python/`, `links/`, `record/`, and a rebuild script | a Lake project template (`lake new`) | "the starter repo" |
| **links** (`links/`) | the persisted record of how Lean and Python work relate: one file per element or collection, naming its Lean declaration, Python files, level, members, Lean status and validation status (`interpretation-loop.md` §1, the user's repository) | — | "the index", "the map file" |
| **loop record** | every pass of the loop, in `record/`, committed by the orchestration runtime on the session branch and durable once fetched into the user's repository, in human-readable form: expression and narration, projection and drafter, analysis results (including exploration), reflection, the Confirm decision and validation status | `.lean` files, build outputs, REPL states | the lab notebook |
| **saved / not yet fetched** | saved: on a session branch that has reached the client-side repository; not yet fetched: committed in the session but still only in the service's clone, so lost if the session ends | — | "saved" / "unsaved" |

## 5. Domain modules

| Term | Definition | Lean underneath | Practitioner gloss |
|---|---|---|---|
| **domain module** | the per-domain link between Lean's formal semantics and the domain's interpretive semantics in Python: narration vocabulary, Ingest readers, Lean definitions and drafter context, reflection entries and checks; extends the core, adds no authority | Lean definitions and structures (Mathlib's first) | "the control-theory pack" |

**How module vocabulary works [proposal].**
- A module's terms are qualified by the module's name wherever two modules, or a
  module and the core, could read a word differently: "stability (control)" versus
  "stability (numerics)". Inside one module's own content, its terms stand alone.
- A module may give a core term a domain reading only by mapping, never by
  redefinition; Lean's names are untouched.
- Each module ships its vocabulary as a glossary of its own, in this format, with its
  own conflict rows; this glossary records only the convention and the conflicts with
  the core.
- Universal coverage is not a goal: a single library covering every domain would die
  of conflicts (`interpretation-loop.md` §4).

---

# Part B. Builder-facing namespaces

## 6. Lean

Lean terms keep their Lean meaning. The **Core reading** column is the glassbox core
word (§1–§3).

### Statements and objects

| Lean | Lean meaning | Practitioner says | Core reading | M/T |
|---|---|---|---|---|
| proposition (`p : Prop`) | a statement that may or may not be proved | statement, claim, condition | **place** | M |
| term / object (`x : ℝ`, `n : Nat`) | a value of some type | variable, parameter, quantity | **coordinates** | M |
| type (`ℝ`, `Fin n → ℝ`, `Matrix …`) | the kind of thing a term is | domain, space, "x is a real vector" | the space the coordinates live in | M |
| `∀ x, P x` | P holds for every x | "for all x", "for any x", an identity | **road template** (one road per x) | M |
| `∃ x, P x` | some x satisfies P | "there exists", "a solution exists" | a place reached only by **bringing a witness** | M |
| `A → B` | from a proof of A you get a proof of B | "if A then B", "A implies B", "under A, B" | **one-way road** | M |
| `A ↔ B` | A and B imply each other | "iff", "equivalent", "necessary and sufficient" | **two-way road** | M |
| `a = b` | propositional equality | equation; an identity when ∀-quantified | **two addresses of the same place** | M |
| definitional equality | equal by unfolding definitions; checked by the kernel | "by definition", "trivially" | same place, recognised **without driving** | M |
| `A ∧ B`, `A ∨ B` | and; or | "both"; "either … or" | compound place; "one of these: route from both" | M |
| `False`, `¬A` | the impossible statement; A leads to `False` | contradiction; "A cannot happen" | unreachable place; **dead end** | M |
| `def` | a named definition | definition, model equation, "let f be …" | **place name / address scheme** | M |
| `structure` | a record bundling data and properties | a model: "a system with state x, input u, satisfying …" | a **packaged set of coordinates and pins** | M |
| typeclass (`MetricSpace`, `Group`) | a named structure a type may carry | "x lives in a complete metric space", "a vector space" | **terrain type** | M |
| instance | evidence that a type carries a typeclass | "ℝⁿ is a normed space" | **terrain survey** | M |
| `theorem` / `lemma` | a named, proved proposition | theorem, result, lemma, standard result | **surveyed road** | M |
| axiom (`propext`, `Classical.choice`, `Quot.sound`) | accepted without proof by the logic itself | no everyday equivalent (see §15) | **bedrock** | M |
| `sorry` | placeholder for a missing proof; Lean warns | "left as an exercise", "assume for now", TODO | **unpaved road** | M |
| `import`, Mathlib, environment | loaded libraries; everything in scope | the literature, the textbook, "standard results" | **map tiles**; the **atlas** | M |
| namespace (`Real.`, `Matrix.`) | naming scope | chapter or field | **district** | M |
| `opaque` (keyword); `partial def` | a constant Lean never unfolds; it is reasoned about only through its type. Lean compiles every `partial def` to one | "an implementation detail" | **sealed constant**: part of the floor | M |
| reducibility: `@[reducible]`, default, `@[irreducible]`; `unseal`, `with_unfolding_all`, `attribute [local irreducible]` | how readily the elaborator and automation unfold a definition; changeable on request or locally | — | how sealed a component is **to the reasoner** (shown on the label; never changed by glassbox) | M |
| module system: `module`, `public`, `@[expose]`, `import all` | a module's definitions are public by name but their bodies are unexposed unless marked; importers as modules cannot unfold unexposed bodies; `import all` can. An exported theorem must be provable from exposed definitions | "the public interface" | packaging at the library boundary; still **open to the reader** | M |
| `private` | a name usable only in its own file; theorems about it remain usable elsewhere | — | packaging by name, not content | M |
| `implemented_by`, `extern` | compiled code that replaces a definition when run; proofs use the definition. Not reported by `#print axioms` | "the fast version" | **trusted code** (floor for computation: affects `#eval`, not proofs) | M |

### Proving

| Lean | Lean meaning | Practitioner says | Core reading | M/T |
|---|---|---|---|---|
| hypothesis (`h : A` in context) | an assumption available here | assumption, given, premise, "suppose" | **pin** | T |
| goal (`⊢ B`) | what remains to prove | "we want to show", "it suffices to show" | **destination** of the current leg | T |
| proof state | all open goals with their contexts | where the derivation stands | **trip status** | T |
| proof term | the object the kernel checks | the proof, fully expanded | the **blue line** | T |
| kernel | the small trusted checker | the referee | the **auditor** | T |
| elaborator | turns source and tactics into terms | — | turns **directions into the blue line** | T |
| tactic script (`by …`) | instructions that build a proof | the derivation as written, "the steps" | **written directions** (compressed) | T |
| `intro h` | assume the premise of an implication goal | "suppose A; we show B" | **drop a pin** (local) | T |
| `apply t` | reduce the goal to t's premises | "by theorem t, it suffices to show …" | **work backward** | T |
| `exact e` | close the goal with a term | "which is exactly …", "hence" | **arrive** | T |
| `have h : A := …` | establish an intermediate fact | "first note that …" | **waypoint** (forward step) | T |
| `calc` | a chain of equalities or inequalities | a displayed derivation `a = b = c ≤ d` | a **sequence of legs** | T |
| `rw [e]` | rewrite with an equation | "substituting", "using (3)" | **re-address** the destination | T |
| `cases`, `rcases` | split on how a fact can hold | case analysis | **fork**: every branch must arrive | T |
| `induction` | base case + inductive step | proof by induction | build a **road template** from a start road and a step road | T |
| `by_contra` (Mathlib) | assume the negation, reach `False` | proof by contradiction | "if not here, we'd be somewhere impossible" | T |
| `wlog` (Mathlib) | reduce to a special case by symmetry | "without loss of generality" | a **shortcut justified by symmetry** | T |
| `simp`, `simp?` | rewrite with a lemma set; `simp?` lists the lemmas used | "simplifying" | **autopilot**; `simp?` prints its route | T |
| `omega`, `decide`, `grind`; `linarith`, `norm_num`, `positivity` (Mathlib) | decision procedures and automation | "by arithmetic", "clearly", "routine calculation" | **autopilot in a bounded region** (black box unless traced) | T |
| `exact?`, `apply?`, `rw?` | search the loaded library for a fitting result | "by a standard result" (which one?) | **find a road nearby** | T |
| `trace.*` options, `show_term` | log what automation did; show the term built | "show your work" | **turn-by-turn for the autopilot** | T |
| proof-state ids (REPL), handles (Beam) | resume from an earlier state | "go back and try another approach" | **reroute** from a waypoint | T |
| InfoTree | elaboration log: each tactic, goals before and after | the worked derivation, every step | the **trip log** | T |
| `#print axioms` | the axioms a declaration depends on | "what does this rest on?" | which **bedrock** a route touches | T |
| closed proof | a proof with no remaining hypotheses | "proved unconditionally" | **reachable from the origin** | T |

### Lean-side checks that feed validation (analysis evidence, reflected for Confirm)

| Lean | Lean meaning | Practitioner says | Core reading |
|---|---|---|---|
| `#eval`, `decide` | compute a value; decide a decidable proposition | spot check, plugging in numbers | **looking at the place from the road** (not a proof, unless `decide` closes it) |
| Plausible (`plausible`) | random testing for **counterexamples** | sanity check, "try some values" | **scouting**: is this place where you think it is? |
| `example` | an unnamed check | worked example | **test drive** |

## 7. Python ecosystem and W3C

Names belong to their libraries and vocabularies; glassbox uses them as they are.

| Term | Owner | Meaning there | Note for glassbox |
|---|---|---|---|
| sympy **expression** | sympy | a symbolic expression tree | Ingest keeps it unevaluated: sympy evaluates on parsing and under its own assumptions (`a / a` becomes `1`; `Eq(…)` can become `True`, spike 3) |
| sympy `simplify` | sympy | heuristic rewriting, unproved | not Lean's `simp`, which yields a checked proof (§15) |
| numpy / pandas / polars objects | each library | arrays, frames | live objects in the Python runtime; floating point, unlike Mathlib's `ℝ` |
| scikit-learn **model**, **kernel** | scikit-learn | a fitted estimator; a similarity function | §15 (model, kernel) |
| **uv**: environment, lockfile (`uv.lock`), inline script metadata | uv | a project's virtual environment and its exact versions | the only way Python is managed; the environment-alignment artefact (§10) |
| **RDF**, triple, named graph | W3C | data as subject–predicate–object statements, grouped into graphs | interpretive relational content in the Python runtime (knowledgecomplex) |
| **OWL**, ontology | W3C | a vocabulary of classes and properties with formal semantics | interpretive only: if an ontology and Lean disagree, Lean wins (`interpretation-loop.md` B1) |
| **SHACL**, shape, **validation** | W3C | checking that a graph conforms to shapes | a deterministic interpretive check, not Lean verification and not Boehm's validation (§15) |
| **SPARQL** | W3C | a query language over RDF | queries over relational content |

## 8. MCP and AI engineering

Names belong to the MCP specification and to common LLM practice. Several collide
with core and Lean words (§15).

| Term | Owner | Meaning there | In glassbox |
|---|---|---|---|
| MCP **host** | MCP | the application a person uses (a chat tool, an IDE) | part of what the core calls a **client** |
| MCP **client** | MCP | the connector inside a host that talks to one server | narrower than the core's **client** (§15) |
| MCP **server** | MCP | a program offering tools, resources and prompts | glassbox's form factor: the MCP server, served by the orchestration runtime |
| **MCP** | Model Context Protocol | the standard for offering tools to AI clients | glassbox's API (`users.md` §4) |
| MCP **tool** | MCP | a callable operation a server offers | glassbox's API is its MCP tools; not a Lean tactic, not an entry in the tools inventory (§15) |
| MCP **resource**, **prompt** | MCP | readable content; a reusable prompt template | candidates for exposing Lean artefacts and worked examples |
| MCP **sampling**, **roots**, **elicitation** | MCP | a server asking the client's model to generate; filesystem roots the client exposes; a server asking the user for input | collide with statistics' sampling and polynomial roots (§15) |
| MCP **transport**: stdio, streamable HTTP | MCP | how messages travel | stdio locally, streamable HTTP hosted (`users.md` §8 item 20) |
| MCP **session** | MCP | one connection's lifetime | not the core's **session**, which outlives connections (§15) |
| **LLM**, **model** | AI practice | a language model | never the trust root; a model drafts, never asserts (B2) (§15, model) |
| **context window** | AI practice | what a model can see at once | not Lean's local context, not the core's context bundle (§15, context) |
| **agent**, **assistant** | AI practice | an LLM acting with tools; one working for a person | a user may be an agent (§3); not the **responsible agent** unless designated (§15) |

## 9. git

Names belong to git. Users and the service both use them; the core says **save**,
**saved** and **merge (the user's)** (§4).

| Term | Meaning in git | In glassbox |
|---|---|---|
| **commit** | a snapshot of files with a message | saving only; never a Confirm (§4, §15) |
| **branch** | a movable name for a line of commits | the service writes only `glassbox/<session>` (§10) |
| **remote**, **upstream** | another repository you fetch from or push to; the one a branch tracks | to the service, the client-side repository is the remote; to the client, their upstream is (§15) |
| **clone** | a full copy of a repository | the client-side repository and the service's clone (§10) |
| **fetch**, **push** | bring commits in; send commits out | the client starts every exchange (§10) |
| **merge** | join two lines of commits | always the user's, client-side (§4) |
| **bundle** | a file carrying commits | how commits cross through MCP without a direct git connection (§10) |

## 10. glassbox internals

The service's own machinery. Users meet none of these words.

### Runtimes and code

| Term | Definition | Lean underneath | Note |
|---|---|---|---|
| **orchestration runtime** | the third runtime in the service: a Rust layer (WebAssembly where it helps) that passes messages and data between the Lean and Python runtimes and enforces processes, rules and boundaries through interface contracts; holds no meaning (`interpretation-loop.md` §1, B11) | — | "the plumbing" |
| **sandbox** | the service's Python runtime as an isolated place for thinking: user code runs there with capped network, CPU, memory and time, supervised by the orchestration runtime | — | — |
| **worker** | a supervised Lean or Python process serving sessions | a REPL or language-server process | — |
| **round trip** | reflecting a Lean statement and checking, in Lean or on sample points, that the reflection says the same thing; tests reflection, not projection | an `↔` proof, or `#eval` comparisons | — |
| **interface contract** | a typed, language-neutral definition of what may pass between runtimes, or between subsystems, and in which direction (WIT or JSON Schema), enforced by the orchestration runtime; each names its provider, consumers and version (`MISSION.md`, Subsystems) | — | — |
| **WIT** | WebAssembly Interface Types, the component model's interface language: a candidate for interface contracts | — | — |
| **driver** | glassbox's Rust code in the orchestration runtime that speaks Lean's own protocols (the REPL, the language server, Lean Beam); carries projection and reflection traffic, implements neither, never runs inside the Python sandbox. The Python drivers (LeanInteract, leanclient, lean-lsp-mcp) are **reference implementations**, not dependencies | — | — |
| **reference implementation** | an existing tool read as a blueprint: what glassbox needs and which issues to pre-empt, without depending on it or covering all its features (`tools-inventory.md` §13) | — | "prior art" |
| **projection interface** | glassbox's typed tools through which the drafter (or the user) reads the context bundle and builds Lean: they wrap and expose Lean-native construction methods, which glassbox does not build | — | — |
| **reflection engine** | glassbox's deterministic code computing reflections (core Lean logic and arithmetic; domain modules add entries) | in spike 2, a Lean metaprogram | — |
| **context bundle** | what Ingest produces: a live Python runtime holding the inputs as given (code callable, data loaded, sympy unevaluated), the structure tools read off them, and the narration; makes no claim about meaning in Lean | outside Lean | "my inputs, with my note on what I'm getting at" |
| **environment alignment** | keeping the service's and the user's Python environments the same (uv lockfiles, declared dependencies, an environment fingerprint on each reflection) so executables behave the same on both sides (`interpretation-loop.md` §1) | — | "same versions as me" |
| **trust ladder** | the four rungs of what "verified" can mean: interactive check; build + `#print axioms`; kernel replay; independent kernel (`tools-inventory.md` §9) | `lake build`, `leanchecker`, `nanoda_bin` | how sure are we |
| **trust path** | the components whose correctness a "verified" result depends on: only Lean's checkers (`tools-inventory.md` §9) | the kernel, `leanchecker`, `nanoda_bin` | — |
| **verification-only gate** | a check in Conform or analysis with a yes/no answer that needs no judgement of meaning (does it elaborate, is it proved, does it re-check on the trust ladder); an automated check may pass it. Not a Confirm (B4) | build and checker results | "does it check?" |
| **`verify` CLI** | re-checks a given commit on the trust ladder using Lean and Lake only, no Python (`users.md` §4); checking `links/` is the repository's rebuild script | `lake build`, checkers | "check it independently" |
| **custom-code ledger** / **toolchain bump** | the record of each piece of glassbox's own code (utility, size, what breaks on a bump) / moving Lean, Mathlib and all Lean-side dependencies to a new version together (`users.md` §6) | `lean-toolchain`, `lake-manifest.json` | — |

### Persistence internals

The mechanics behind §4. Git is the protocol; the five rules are in
`interpretation-loop.md` §1, the user's repository.

| Term | Definition | Lean underneath | Note |
|---|---|---|---|
| **upstream** / **client-side repository** / **service's clone** | the three clones: the user's own remote (a forge or server; the service never writes to it); the user's working clone on their machine, **the hub**; the per-session clone inside the service, a remote of the client-side repository. Git is the protocol, under five rules (`interpretation-loop.md` §1, the user's repository) | git remotes | "GitHub" / "my clone" / "glassbox's copy" |
| **session branch** / **starting commit** | `glassbox/<session>`, the only branch the service writes, in its own clone / the commit the client pushed to start or resume a session, recorded and reported so a stale start is visible | git branch / commit | "glassbox's branch" / "where it started" |
| **working / durable / disposable state** | session state that can be lost, including commits still only in the service's clone / work committed and fetched into the client-side repository, the only safe place / service caches rebuildable from pins, never holding work | — | "unsaved" / "saved" / "cache" |
| **version locks** | what makes a repository rebuildable: the service image by digest (`glassbox.toml`), `lean-toolchain` and `lake-manifest.json`, `pyproject.toml` with `uv.lock` | `lean-toolchain`, Lake manifest | never a tag |
| **`record/`**, **rebuild script** | the loop record's directory, one human-readable file per pass / `scripts/rebuild.sh`: rebuilds from a clean clone in the pinned image and re-checks every link against Lean | — | spike 3 |

## 11. DSG discipline

The loop is DSG house discipline (Ask–Ingest–Conform–Confirm, "AICC"; eBike-library
design principles; byoo). In glassbox prose the steps are plain words; the acronym is
named here. Concept source: `interpretation-loop.md`.

| glassbox term | DSG term | Plain meaning | V&V | In glassbox | Nearest Lean / practitioner terms |
|---|---|---|---|---|---|
| **interpretation loop** | AICC loop | ask, take in, formalise, check back | both | every interaction: expression → projection → analysis → reflection → experimentation → interpretation | "iterate until it's right" |
| **Ask** | Ask (source-agnostic) | get input from any source | — | narration with words, images, data, code; agents; search; someone else's Lean | the question; the request |
| **Ingest** | Ingest | take the input in so the system can work with it | — | code and data reach the service's Python runtime, sent over MCP or present in the session's starting commit (environment checked against the user's spec); narration recorded (the context bundle); existing Lean takes the import path, straight to the Lean runtime | "load it up" |
| **Conform** | Conform (typed tool calls) | coerce into the formal structure and check it | **verification** (well-formed) | projection onto valid Lean (an LLM drafts, or the user builds through construction methods; Lean elaborates and type-checks). Makes analysis possible: Lean-native methods the user calls through the API, outside AICC proper | elaborate, type-check |
| **Confirm** | Confirm (responsible agent) | render back and judge intended meaning and fitness; refusal returns to Ask | **validation** | reflection (deterministic) into the Python runtime, then the practitioner's experimentation and interpretation | "is this what I meant?"; sign-off (not a commit, not a merge) |
| **responsible agent** | responsible agent (designated, not inferred) | who may confirm a given step | — | the user whose intent is validated, or whoever they designate; any form of user, same requirements (B5) | reviewer; sign-off authority |
| **facilitator** | facilitator | an LLM that translates and mediates, making no authoritative claim | — | the **drafter** in projection; may relay reflections as a client, unaltered; never authors them | assistant |
| **determinism boundary** (B2) | determinism boundary | authoritative claims come only from deterministic tools, through typed calls | — | Lean and its tools vs LLMs, which may draft but never assert; MCP tool calls | — |
| **view integrity** (B3) | view integrity | views are derived from the formal artefact; the carrier does not author them | — | every reflection derived deterministically from the Lean artefact; an assistant's explanations are support, never a substitute | "show me what Lean actually says" |
| **canonical boundary** (B1) | semiotic architecture (layering) | one layer holds the truth; others interpret | — | the Lean runtime verifies; the Python runtime interprets; Python-side checks (SHACL, sympy) stay interpretive, and on disagreement Lean wins | — |
| **V&V boundary** (B4) | V&V boundary through semantics | verification of syntax and theoretical semantics; validation of interpretive semantics and pragmatics | both | Conform and analysis vs Confirm | verification / validation (Boehm; SEBoK) |
| **stage** | lifecycle stage (byoo) | a phase of a larger procedure containing loops | — | a journey (J1–J8) | — |
| **entry point** | — (glassbox) | where on the chain of transitions the loop starts | — | practitioner-first (expression; typical of C1, C2) or Lean-first (import of existing Lean, then analysis; typical of C8); C5 either | — |
| **domain module** (B8) | — (glassbox) | the per-domain link between Lean and the domain's Python (defined in §5) | — | adds to every transition; never adds authority | "the control-theory pack" |
| **DSG** | DynamicalSystemsGroup | the owner's organisation, whose house discipline this is | — | — | — |

### Building glassbox (the organisation)

Words for how glassbox is built (`MISSION.md`, `ORG.md`, `PROTOCOL.md`, `SCOPES.md`). They appear in the work records, never in user-facing
content.

| Term | Meaning |
|---|---|
| **chief engineer** | the accountable supervisor; final design authority; approves the mission and merges milestones |
| **ACE** | the assistant to the chief engineer: the main session, which drives the mission and holds the gates he delegates, exercised by its office |
| **PM** | a subsystem's project manager (scrum master): its own session, running that subsystem's work packages |
| **subsystem** | a part of the system with its own scope and tests, coupled to others only through interface contracts: S0 to S10, each with its own PM |
| **office of the ACE** | S0: the team directly supporting the ACE, run by its gate PM and its delivery PM; approves scopes and accepts work on the ACE's authority, keeps the shared files, convenes the PM sync, and does phase 0, 1 and 5 mission-wide work |
| **the PMs' channel** | see **channel**; always so qualified in work records, since the core's "channel" is the one channel every user shares |
| **records tool** | `work-packages/records.py`: the one way to read and write structured work records, each checked against its schema in `schemas/` (`PROTOCOL.md` §1) |
| **alarm** | a signal that bypasses the chain, on a few defined triggers; it blocks merges in its scope and reaches the ACE and the chief engineer at once (`PROTOCOL.md` §13) |
| **risk register** | `work-packages/risks.yaml`: open risks with owner, likelihood, impact, trigger and response (`PROTOCOL.md` §10) |
| **limits** | `work-packages/limits.yaml`: every tunable limit, retuned when a constraint binds (`PROTOCOL.md` §14) |
| **collective checkpoint** | every session wound down, records committed and parked work listed, approved by the chief engineer before the machine sleeps (`PROTOCOL.md` §10) |
| **merge queue** | merges into `dev` taken one at a time under a lock (`PROTOCOL.md` §12) |
| **walking skeleton** | the throwaway end-to-end run of the smoke claim through minimal real components, before M1 (D-13) |
| **reporting window** | the agent clock's window (one day to start) for step-backs, debriefs and the burnup; his report sums them weekly; not a sprint |
| **burnup** | a chart of accepted work against total scope over time, so scope growth shows |
| **team registry** | the union of each subsystem's `team.yaml` and the ACE's `ace-team.yaml`: PMs and standing roles and what each is assigned to, with unit agents derived from the board (`PROTOCOL.md` §15); not the register |
| **peer ask** | a targeted question from one agent to a specific other agent, for a stated reason such as its assigned scope; `peer_asks_per_unit` free (starting at 3), more with the PM's permission; not a request for work, and not the core **Ask** or the worklog's `ask` (`PROTOCOL.md` §15) |
| **postboard** | broadcast questions, for when the asker does not know who to ask; asynchronous questions and answers, one YAML file per question in `work-packages/postboard/` (`PROTOCOL.md` §15) |
| **watercooler** | a scheduled, time-boxed, ephemeral chat between PMs and long-lived agents sampled at random; at most 10% of an agent's tokens (`PROTOCOL.md` §15) |
| **debrief** | a PM's feedback session with its direct reports at each milestone, each returned work package, and once for one longer than a reporting window (`PROTOCOL.md` §16) |
| **learnings log** | `work-packages/learnings.jsonl`: abstract patterns to avoid and strategies to adopt, posted by PMs after debriefs (`PROTOCOL.md` §16) |
| **human task** | work only a person can do, posted as a `human-task` issue with a fallback; nothing waits on it (`PROTOCOL.md` §17) |
| **consultant** | an ephemeral outside expert agent the ACE commissions, one archetype per brief; reports once, non-binding (`PROTOCOL.md` §18) |
| **tradespace** | DSG's published package that learns which metrics trade, and how many contend, from a table of evaluated designs or observed cases; used by both trade analysts (DIR-14) |
| **limit cycle** | retuning that swings back and forth across a trade-off instead of settling on it; the org trade analyst watches for it (`PROTOCOL.md` §14) |
| **two clocks** | the agent clock, rescaled for a bot organisation's speed, and the human clock, never rescaled (`PROTOCOL.md` §14) |
| **register** | `work-packages/register.jsonl`: the append-only log of every gate decision made on the ACE's authority (by the office, the ACE or a PM under the risk tier), the ACE's calls and audit exceptions; audited by register auditors (`ORG.md`) |
| **register auditor** | a fresh agent that reruns the evidence behind register entries and reports exceptions only (`.claude/agents/register-auditor.md`) |
| **gate holder** | whoever holds a given approval or acceptance: the chief engineer, the office of the ACE, the ACE (for S0's work), or a PM under the risk tier (`ORG.md`, the protocols table; `PROTOCOL.md` §4) |
| **risk tier** | a PM's approval of its own low-risk work package, audited afterwards (`PROTOCOL.md` §4) |
| **specialist reviewer** | the reviewer a work package type pairs with at approval and acceptance (`work-package-types.yaml`) |
| **gate latency** | the wait at a gate, from `scoped` to `approved` or `delivered` to `accepted`, read from the worklog |
| **trace** | each scope requirement's link up to a mission requirement and goal, assembled by `records.py trace` |
| **drain** | finishing what is in flight, starting nothing new and bringing the handover or state file up to date |
| **ACE state file** | `work-packages/ace-state.md`: the ACE's open calls, watches, alarms, risks and next steps (`PROTOCOL.md` §10) |
| **outside watch** | S0's check each reporting window of upstream releases and user evidence against trade studies' reversal triggers (`PROTOCOL.md` §10) |
| **divergence tag** | `divergence/DV-nnn`, pushed by the ACE before a ruling that changes direction (`PROTOCOL.md` §9, §12) |
| **thrash signal** | a sign that teams are working against each other (`SCOPES.md` §2, rule 8); the same one twice raises an alarm |
| **channel** | the PMs' shared, append-only message log, `work-packages/channel.jsonl` (`ORG.md`) |
| **sync** | the PMs' recurring coordination: an asynchronous stand-up every few hours and a round each reporting window, convened by S0's gate PM |
| **level of scope** | mission, subsystem or work package (`SCOPES.md` §1) |
| **thrashing** | teams undoing or waiting on each other's work: duplicated capabilities, shared files, moving contracts (`SCOPES.md` §2) |
| **push-back** | a refusal with checkable items, by a reviewer or the PM at the merge gate, or a gate holder at acceptance; logged as a worklog `pushback` |
| **trunk** | `dev`, where every unit lands (`PROTOCOL.md` §12) |
| **capability map** | the record of which subsystem owns each capability, one owner each (`docs/design/capability-map.yaml`) |
| **work package** | a gated chunk of work with its own scope of work; always written in full, never "package" alone |
| **work package type** | one of T1 to T11 (`SCOPES.md` §3): sets what the scope must contain, how it is verified and validated, and its team template |
| **agent library** | the roles agents are provisioned from, one definition each in `.claude/agents/` (`ORG.md`, The workforce) |
| **team template** | the roles a work package type calls for; the PM provisions a team from it |
| **unit** | the smallest piece of a work package: one tight task, one blast zone, estimated points |
| **blast radius** | the files a work package owns, and nothing else |
| **blast zone** | the files one unit may write: part of its work package's blast radius |
| **merge gate** | the PM's checks before a unit is merged into `dev` (`PROTOCOL.md` §7) |
| **intent gap** | a question the mission, the **[owner]** statements and his recorded decisions don't settle, and that changes what is built (`MISSION.md`, Governance) |
| **rehearsal review** | the ACE's full review, as the chief engineer would do it, before any review he is asked for |
| **step-back** | the ACE's periodic look at the whole system, recorded in the driver log (`PROTOCOL.md` §10) |
| **spike** | a throwaway experiment that gets the evidence a call needs (type T1) |
| **trade study** | a recorded choice, by the decision rule, of something hard to undo (type T2) |
| **contract fake** | the stand-in a provider ships with its interface contract, which every consumer tests against |
| **custom-code ledger** | the record of every piece of glassbox's own code: what it buys, why no ecosystem option suffices, its size, what breaks on a bump |
| **board** | the union of every subsystem's `board.yaml`: work packages and units, states, blast zones and dependencies; each PM writes only its own and reads all (`PROTOCOL.md` §1) |
| **driver log** | the ACE's append-only log of calls and step-backs (`work-packages/driver-log.md`); unrelated to the internals' **driver** |
| **points** | estimated and realized effort per unit, on the scale 1, 2, 3, 5, 8 |
| **milestone** | M1 to M3: a PR from `dev` to `main` that the chief engineer merges |
| **worklog** | the append-only record of work package and unit events, with estimates, cost and asks, from which burnup charts, throughput, cycle time and forecasts are drawn (`PROTOCOL.md` §10) |

AICC's source: DSG house discipline (eBike-library design principles; byoo); term "AICC" (DSG); glassbox prose uses the plain step names; ask any source; ingest; conform via typed tool calls (verify); confirm with a designated responsible agent (validate); refusal returns to ask. Fidelity: exact (owner's framework); the asymmetry is glassbox's application of it.

---

# Part C. Literature namespaces

A concept and the word for it can have different histories. Each row keeps them apart:
the **concept** (whatever it is called), its **source**, the **term as the source writes
it**, and the **source's meaning**. **glassbox treatment** says whether the term is
**adopted** (a core term, by decision, with any drift noted), **mapped** to a core term,
or **cited only**. Fidelity: *exact* (as the source defines it), *applied* (carried into a
new medium unchanged), *synthesis* (several sources combined, with glassbox's own
addition stated). Full citations: `users.md` §9.

## 12. Foundations: logic, meaning and V&V

Which side verifies and which validates; why routes are a faithful reading of Lean.

| Concept | Source | Term, as the source writes it | Source's meaning | glassbox treatment → core term | Fidelity |
|---|---|---|---|---|---|
| **Assumption and discharge** | Gentzen 1935 | "natural deduction"; discharge of assumptions | an assumption may be introduced and later discharged by implication introduction | **adopted** → pin, scope, discharge | exact |
| **Deduction theorem** | Herbrand 1930 (also credited to Tarski) | "deduction theorem" | if B follows from Γ and A, then A → B follows from Γ | **mapped** → pin — a mid-proof pin is the premise of an inner claim | exact |
| **Propositions as types** | Curry 1934, Curry & Feys 1958; Howard 1980 (circulated 1969) | "formulae-as-types" (Howard). "Curry–Howard correspondence" is a later name | proofs are terms; a proof of A → B is a function | **mapped** → route — roads are functions; the blue line is a term | exact |
| **Lean 4** | de Moura & Ullrich 2021 | — | dependent type theory with a small trusted kernel | **cited** — Lean is the trust root | exact |
| **Signs: three relations** | Morris 1938 | Morris: "syntactics" / semantics / pragmatics. Now usually "syntax" | relations of signs to signs; to objects; to interpreters | **mapped** → verification (syntax, theoretical constraints) and validation (referent mapping, pragmatics); "semantics" stays attributed, §15 — Lean statements; their meaning about the system; fitness of directions for a user | applied |
| **Verification boundary inside semantics** | DSG account of models | DSG's terms | syntax verified; semantics = verified constraints + validated referent mapping; pragmatics validated | **adopted** → the V&V boundary (B4) — Lean verifies; glassbox supports validation | exact (owner's framework) |
| **Verification vs validation** | Boehm 1984; SEBoK | "verification" / "validation" | built right vs right thing built | **adopted** → verification, validation — the same split | exact |

## 13. Navigation: search, planning and routing

Finding, building and choosing routes in Lean's own representation: the analysis
transition. These words describe how routes are found; the core says **route**,
**leg**, **exploration**, **technique**, **schema**.

| Concept | Source | Term, as the source writes it | Source's meaning | glassbox treatment → core term | Fidelity |
|---|---|---|---|---|---|
| AND-OR search | Nilsson 1971 | "AND-OR graph"; "solved", "unsolvable" node | a problem decomposes into alternatives (OR) and conjunctions of subproblems (AND) | **mapped** → the atlas's structure; a claim with several premises is an AND junction | applied |
| Hypertree proof search | Lample et al. 2022 (HTPS) | "hypergraph", "hyperedge", "hypertree" | a proof as a tree of tactic applications, each with several subgoals | **mapped** → a route | applied |
| White-box best-first search | Limperg & From 2023 (Aesop) | "goal node", "rule-application node"; "proven", "unprovable", "irrelevant" | search tree nodes with overlapping status flags (a node can be proven and irrelevant) | **mapped** → node status in exploration | applied |
| Proof-number search | Allis et al. 1994 | "proof number", "disproof number" | how many leaves must still be proved or disproved | **mapped** → exploration (a "distance remaining" indicator in it) | applied |
| Proof planning | Bundy 1988; Melis & Siekmann 1999 | "method", "tactic", "proof plan", "critic", "expansion" | a method specifies a tactic by preconditions and effects; critics repair failed plans; plans expand to calculus steps | **mapped** → technique (≈ method); repairing a failed route ≈ critic. "Method" and "tactic" stay attributed (§15) | applied |
| Plans are proofs | Green 1969 | "plan" | plans extracted from constructive proofs | **cited**: precedent for the route reading | — |
| Proof schemas, skill libraries | Richardson & Bundy; LEGO-Prover 2024 | "proof schema"; "skill library" | reusable proof patterns; a growing library of proved lemmas | **adopted** → **schema** (not Rabardel's "scheme", §15); the saved library | applied |
| Sketches | DeepSeek-Prover-V2 2025 | "subgoal decomposition", "sketch" | outline a proof with open subgoals, then fill them | **mapped** → waypoints as `have … := sorry` | applied |
| Route engines | OSRM; Valhalla | "route", "leg", "step", "waypoint", "maneuver" | how routing engines structure a route | **adopted** → route, leg, with drift: OSRM's route is linear, the core's branches (a claim with several premises needs all of them); OSRM's leg runs between waypoints, the core's is a group of kernel steps collapsed for reading. **Mapped**: waypoint → waypoint (an intermediate `have`); step → a step within a leg (zoom); maneuver → the "by …" of a leg | applied |
| Route preferences | Valhalla costing | "preference" vs "exclusion" | soft costs vs hard constraints | **mapped** → route (constraints on it) | applied |
| Alternative routes | Abraham et al. 2013 | "alternative routes", "via paths" | several good, sufficiently different routes | **mapped** → route (alternatives offered in analysis) | applied |
| Planner benchmarking | Moll et al. 2015 | — | comparing path planners fairly | **cited** | — |
| Plan validation | Howey, Long & Fox 2004 (VAL) | "validator" | checking that a plan is executable and achieves its goal | **mapped** → Lean's role; VAL's "validation" is verification in Boehm's terms (§15) | applied |
| Heuristic and dynamic-programming search | A* (Hart, Nilsson & Raphael 1968); Bellman's dynamic programming | "heuristic", "admissible"; "optimal substructure" | search guided by an estimate of distance to the goal; reuse of solved subproblems | **cited** as a research direction: saved lemmas and routes already reuse solved sub-routes; an A*-style search needs a distance-to-goal heuristic for proofs | — |
| Building the map while exploring | SLAM (robotics) | "simultaneous localisation and mapping" | build a map while moving through it | **cited**: the reading of exploration growing the atlas (`users.md` P11–P13) | — |

Sources here not in `users.md` §9 (standard citations from the planning review, not
re-fetched): Nilsson, *Problem-Solving Methods in AI* (1971); Lample et al., HyperTree
Proof Search (NeurIPS 2022, arXiv:2205.11491); Allis, van der Meulen & van den Herik,
proof-number search (*AIJ* 66(1), 1994); Richardson & Bundy, proof schemas; Wang et al.,
LEGO-Prover (ICLR 2024, arXiv:2310.00656); DeepSeek-Prover-V2 (arXiv:2504.21801);
Howey, Long & Fox, VAL (ICTAI 2004); Hart, Nilsson & Raphael, A formal basis for the
heuristic determination of minimum cost paths (*IEEE Trans. SSC* 4(2), 1968); Bellman,
*Dynamic Programming* (Princeton, 1957); Durrant-Whyte & Bailey, Simultaneous
localization and mapping, Part I (*IEEE Robotics & Automation Magazine* 13(2), 2006).

## 14. Cognition: learning, understanding and interpreting mathematics

How people learn, understand and work with mathematics, so the user can build the
intuition and mental model needed to judge the formal object: the reflection,
experimentation and interpretation transitions, and Confirm.

| Concept | Source | Term, as the source writes it | Source's meaning | glassbox treatment → core term | Fidelity |
|---|---|---|---|---|---|
| **Three worlds** | Tall 2004; 2008; 2013 | Tall's names change: "embodied / proceptual / formal" (2004); "conceptual-embodied / proceptual-symbolic / axiomatic-formal" (2008); "embodiment / (operational) symbolism / (axiomatic) formalism" (2013). glassbox says "operational-symbolic" after 2013 | three interacting worlds of mathematical thinking | **mapped** → the Lean runtime (axiomatic-formal); the Python runtime's content (operational-symbolic); what the client presents (embodied). Not the three runtimes: the orchestration runtime is none of Tall's worlds | applied |
| **Process ↔ object duality** | Gray & Tall 1994; Sfard 1991 (independently) | "procept" (Gray & Tall); "operational / structural", "reification" (Sfard) | a symbol evoking a process or its product; a process coming to be seen as an object | **mapped** → technique, schema — a tactic (process) producing a lemma (object); saving routes and techniques | applied |
| **White box / black box, recursive** | Buchberger 1990 | "white box", "black box" (Buchberger). Sometimes described as a "spiral" (e.g. hc-marimo); not Buchberger's word, and unrelated to his 1993 "creativity spiral" | study the method, then let software do instances; mastered layers become building blocks | **mapped** → zoom; the word **black box** is used only in its ordinary sense, opaque (§2) [owner], not Buchberger's *mastered* sense — zoom; step in / out (`users.md` G11) | applied (the idea); the word is not adopted |
| **Transparent tool: does the work, workings inspectable** | Buchberger 1990; Beeson 1998; Drijvers 1995, 2000, 2003 (transparency, congruence); Artigue 1997, 2002 (pseudo-transparency; technical-conceptual dialectic) | "glass box": du Boulay et al. 1981 (visible notional machine; other sense), **Beeson 1998** (maths software; = Buchberger's white box), Hosein et al. 2008 (black / glass / open box). Drijvers: "transparency", "white / black box", "grey box" (after Macintyre & Forbes 2002), never "glass". Artigue: "transparency", "pseudo-transparency". Also: glass-box testing; InterpretML `glassbox` (other senses) | step-by-step solutions, each step justified, details visible on demand (Beeson); users must be able to look through the tool and relate it to their own techniques (Drijvers) | **adopted** as the product's name and principle — every object inspectable, every step justified, every step re-runnable with new inputs | **synthesis**: term from Beeson; transparency criteria from Drijvers and Artigue; "re-run with new inputs" is ours |
| **User steers, tool executes** | Beeson 1998 ("user is in control", a separate principle from glass box); Macintyre & Forbes 2002 via Drijvers 2003 ("grey box") | "user is in control" (Beeson); "grey box" (Macintyre & Forbes) | the user sets the strategy or chooses operations; the tool carries them out | **mapped** → route, technique — the user (any form) chooses routes and techniques; Lean and automation carry them out | applied |
| **Instrumental genesis** | Vérillon & Rabardel 1995; Artigue 2002 | "instrumentation / instrumentalisation", "schemes" | a tool becomes an instrument as users develop schemes | **mapped** → technique ("scheme" stays attributed, not the core's **schema**, §15) — users learn Lean *through* glassbox; saved techniques support the user's own ways of working (Rabardel's "schemes") | applied |
| **Proof presentation at the assertion level** | Huang & Fiedler 1997 | "assertion level" | proof steps at the level of applying named theorems, not calculus rules | **mapped** → zoom (`users.md` P2) — default zoom: one leg per named theorem | applied |
| **Overview and detail** | Shneiderman 1996; Cockburn et al. 2009 | "overview first, zoom and filter, details on demand"; "overview + detail", "focus + context" | linked views at different scales | **mapped** → overview, directions (`users.md` G11) — the overview and the directions, linked | applied |
| **Stepping** | debuggers | "step into", "step over", "step out" | expand a call; treat it as done; return to the caller | **mapped** → step in / out — expand a leg; treat it as done; collapse to the enclosing claim | applied |
| **Human route directions** | Denis 1997; Richter & Klippel 2005 | "route directions", "context-specific route directions" | how people describe routes so others can follow them | **mapped** → directions — legs rendered so a person can follow them | applied |
| **Simplest paths** | Duckham & Kulik 2003 | "simplest path" | routes ranked by ease of following, not length | **mapped** → route — rank routes by ease of following | applied |
| **Turn-by-turn guidance and mental maps** | Ishikawa et al. 2008; Münzer et al. 2006 | "survey knowledge", "route knowledge" | turn-by-turn navigation aids weaken people's mental maps compared with maps or direct experience | **mapped** → overview, experimentation (`users.md` G11) — directions alone do not build intuition: the overview, linked directions and experimentation are needed | applied |
| **Route maps** | Agrawala & Stolte 2001 | "route map generalisation" | maps simplified for following a route | **cited** — the overview's simplification | — |
| **Explaining plans** | Fox, Long & Magazzeni 2017; Chakraborti et al. 2017 (IJCAI) | "why / why not / why impossible / why replan"; "model reconciliation" | the questions people ask of plans; explaining relative to the person's own model | **mapped** → directions (answering why / why not) — the explanation question set; explaining relative to the user's understanding | applied |
| **Summaries along proof structure; explorable proofs** | Hattori et al. 2025; Kambhamettu et al. 2026 | "informalisation"; "explorable proofs" | natural-language summaries following proof structure; stepping through a proof linked to Lean | **cited** — prior art for directions and the overview | — |

Lineage sources cited only here (the rest are in `users.md` §9):
- du Boulay, B., O'Shea, T., & Monk, J. (1981). The black box inside the glass box:
  Presenting computing concepts to novices. *International Journal of Man-Machine
  Studies*, 14(3), 237–249. doi:10.1016/S0020-7373(81)80056-9
- Drijvers, P. (1995). White box / black box revisited. *International DERIVE
  Journal*, 2(1), 3–14. PARTIAL. Drijvers, P. (2000). Students encountering obstacles
  using a CAS. *IJCML*, 5, 189–209.
- Hosein, A., Aczel, J., Clow, D., & Richardson, J. T. E. (2008). Comparison of
  black-box, glass-box and open-box software for aiding conceptual understanding.
  *PME 32*, Vol. 3, 185–192. PARTIAL.
- Macintyre, T., & Forbes, I. (2002). Algebraic skills and CAS: Could assessment
  sabotage the potential? *IJCAME*, 9(1), 29–56. PARTIAL (as cited by Drijvers 2003).
- Nori, H., Jenkins, S., Koch, P., & Caruana, R. (2019). InterpretML. arXiv:1909.09223.

---

# Part D. Crosswalks

## 15. Conflict index

Every word used in two or more namespaces, with its meaning in each and the rule.
Namespaces: core (C), module (Mod), Lean (L), Python/W3C (Py), MCP/AI (AI), git (G),
internals (I), DSG (D), foundations (F), navigation (N), cognition (Cg), and the
practitioner's own everyday or disciplinary sense (P), which is not a glassbox namespace
but is what users bring.

| Word | Meanings by namespace | Rule |
|---|---|---|
| **commit** | P: to commit to a claim, to approve; G: a snapshot of files; C: saving | **save only**: a commit never says the work is what the user meant; approval is a Confirm |
| **remote** | P: somewhere far away; G: another repository you fetch from or push to | to the service the client-side repository is the remote; to the client, their upstream is |
| **model** | P: a mathematical description of a system; F: in logic, a structure satisfying axioms; AI: a language model; Py: a fitted scikit-learn estimator | uses the practitioner's meaning; represented as `def` / `structure` |
| **axiom** | P: a modelling assumption ("A1: Dubins kinematics"); L: a foundational assumption of the logic, global and unchecked | modelling assumptions become **hypotheses or structure fields**, never Lean `axiom`s: a wrong axiom makes everything provable |
| **hypothesis** | P: a scientific or statistical conjecture to test; L: an assumption in a proof | say **premise** or **pin** in user-facing content |
| **goal** | P: an objective, a cost to minimise; L: what remains to be proved; C: the core says **destination** | say **destination** |
| **state** | P: the state of a dynamical system; L: the proof state (core: **trip status**); I: working / durable / disposable state of a session | say **trip status** for proofs; keep "state" for the system |
| **kernel** | P/Py: an ML kernel; the null space of a matrix; L: Lean's trusted checker (core: **auditor**) | say **auditor** or "Lean's checker" |
| **induction** | P: electromagnetic or statistical induction; L: mathematical induction | always "proof by induction" |
| **instance** | P: an object of a class (OOP); a problem instance; L: typeclass evidence | say "Lean knows ℝⁿ is a normed space" |
| **term**, **constant** | P: a summand; a fixed number; L: any Lean expression; any named declaration | avoid in user-facing content |
| **simplify** | Py: sympy's `simplify` (heuristic, unproved; sympy also evaluates on parsing, under its own assumptions: `a / a` becomes `1`); L: `simp` produces a checked proof | flag that Lean's simplification is *proved* and sympy's is not; Ingest parses sympy unevaluated, or the claim is changed before Lean sees it (spike 2, E2) |
| **semantics** | F: meaning, in Morris's and DSG's sense; programming languages: the meaning of programs; Py: RDF and OWL formal semantics | glassbox docs use Morris's sense |
| **verification** | P: testing, checking requirements; L: formal verification = proof; F/C: Boehm's "built right" | follow Boehm and SEBoK: verification = built right; validation = built the right thing |
| **x / 0, √(−1), log 0** | P: undefined, an error; L: Mathlib **junk values**: `x / 0 = 0`, `Real.sqrt (-1) = 0`, `Real.log 0 = 0` | warn when a claim may depend on a junk value: a statement can be "true" only because of junk |
| **real number** | P/Py: effectively a float; L: Mathlib `ℝ` is exact and noncomputable | numeric reflections are approximations, labelled "cross-checked only" |
| **projection**, **reflection** | C: the two directed capabilities between the Lean and Python runtimes; P: also linear-algebra operators; L: "proof by reflection" is a Lean technique; structure projections (`.1`, `Prod.fst`); Mathlib's projection and reflection maps | say "projection onto Lean" / "reflection back" where the maths could be confused |
| **expression** | C: the transition from inside the user to the Python runtime; P: a formula; L: a Lean term (`Expr`); Py: a sympy expression | write "sympy expression" or "Lean term" for the objects |
| **analysis** | C: the tool's Lean → Lean transition; P: the field; L: Mathlib's `Analysis` namespace (real and functional analysis) | write "real analysis" etc. for the field |
| **validation** (SHACL) | F/C: Boehm's "right thing built", the user's judgement; Py: SHACL "validation", a deterministic check that an RDF graph conforms to shapes; N: VAL's plan "validation", which is verification in Boehm's terms | a deterministic interpretive-layer check of the interpretation's structure: not Lean verification (Conform, analysis), never a Confirm, never mathematical truth; if it disagrees with Lean, Lean wins |
| **import** | C: bringing existing Lean into the Lean runtime through the orchestration runtime; L: the `import` command; Py: Python's `import` | say "import a project" for glassbox's operation, "`import` line" for Lean's |
| **environment** | Py: the uv virtual environment; L: Lean's `Environment` (the declarations in scope) | the service's three components are *runtimes*; "environment" means uv's or Lean's |
| **approximately equal** | P: `≈`, within tolerance; L: `=` is exact; approximation needs explicit bounds | numeric pictures are "cross-checked only" unless promoted to proven bounds |
| **client** | C: whatever presents glassbox to the user; AI: an MCP client, the connector inside a host | in builder content say "MCP client" for the protocol sense |
| **session** | C: a stateful working context with a session branch, which outlives connections; AI: one MCP connection; DSG: a PM's or the ACE's app session | in builder content say "MCP session" for the protocol sense |
| **tool** | AI: an MCP tool; L: tactics and automation are not "tools"; I: entries in the tools inventory | say "MCP tool", "tactic", or "building block" |
| **context** | L: a goal's local context (hypotheses); AI: a model's context window; I: the context bundle | always qualify |
| **agent** | D/C: the responsible agent, designated by the user; AI: an LLM acting with tools; C: a user may be an agent | "responsible agent" only for the designated confirmer |
| **sampling**, **roots** | AI: MCP features; statistics: drawing samples; mathematics: roots of a polynomial | say "MCP sampling", "MCP roots" |
| **method** | C/I: Lean-native construction and analysis methods exposed through the API; N: Bundy's proof-planning "method"; Cg: Buchberger's "method" a learner studies | the core and internals use "method" only for API operations; the others are attributed |
| **tactic** | L: a Lean tactic; N: Bundy's LCF-style "tactic" | "tactic" alone means Lean's |
| **schema** / **scheme** | C: **schema**, a reusable claim (from proof schemas, N); Cg: Vérillon & Rabardel's "scheme", a user's way of using a tool; I: JSON Schema in interface contracts | "schema" alone is core; say "JSON Schema"; "scheme" appears only attributed |
| **black box** | C/P: opaque, packaged so you need not look inside (someone built it; it may be hard to open); Cg: Buchberger's method the learner has mastered and delegates to software | the core sense, always; Buchberger's appears only attributed (§2) [owner] |
| **transparency**, **glass box** | C: the product's principle and name (inspectable, justified, re-runnable); Cg: Drijvers's "transparency", Beeson's "glass box"; elsewhere: glass-box testing, InterpretML's `glassbox` | the core sense is defined in §2; others are attributed |
| **instrument** | Cg: Vérillon & Rabardel's "instrument", a tool plus the user's schemes; everyday: a measuring device | attributed only |
| **three** (worlds / runtimes) | Cg: Tall's three worlds; I: the service's three runtimes | never align them: the orchestration runtime is no world (§14) |
| **pin** / **version lock** | C: **pin**, a local assumption, scoped and later discharged; I: **version locks**, what makes a repository rebuildable (image digest, toolchain, `uv.lock`) | "pin" is only the assumption; say "version lock" for the persistence sense |
| **level** | C: **level**, element / neighbourhood / body of work; C: zoom, the detail shown; tools inventory: maturity L1–L4; Cg: Huang & Fiedler's "assertion level" | "level" alone is the core sense; say "zoom" for detail and "maturity" for the inventory |
| **map** | C: the atlas (every proved road); C: the overview of one body of work; L/Mathlib: functions called maps | the core says **atlas** and **overview**; "map" stands only in the phrase "the map and the trip" |
| **step** | C: step in / out / over (zoom); N: OSRM's step within a leg; L: a kernel step, a tactic step | "step" alone is a single action of the derivation; the zoom actions are always "step in / out / over" |
| **status** | C: **Lean status** and **validation status**; C: **trip status** (the proof state); N: Aesop node status | always qualify: Lean status, validation status, trip status |
| **template** | C: road template (`∀`); C: repository template; I: deterministic templates in the reflection engine; AI: MCP prompt templates; L: `lake new` templates | always qualify |
| **boundary** | I/D: boundaries B1–B13; C: the atlas's edge; P: a boundary condition; I: the namespace boundary | "boundary" alone in the docs means B1–B13 |
| **route**, **leg**, **waypoint** | C: the core words (§1, §2); N: OSRM's, linear, between waypoints | core senses; drift noted in §13 |
| **node**, **graph** | C: the atlas and routes as graphs; N: Nilsson's AND-OR graph, Aesop's search nodes; Py: RDF named graphs | in user-facing content say claim, route, atlas; "graph" alone in builder content means the RDF sense only when qualified |
| **server** | AI: the MCP server (glassbox); L: the Lean language server; tools: Kimina Lean Server | always qualify |
| **interpretation**, **interpreter** | C: the interpretation transition; the interpretation loop; the interactive theorem interpreter; I: the interpretive runtime; Py: the Python interpreter | "interpreter" alone means glassbox's product sense; say "Python interpreter" |
| **export** | C: exporting a project; I: a bundle; tools: `lean4export` | always qualify |
| **record** | C: the loop record; I: `record/`; L: a structure; P: a system of record | "the loop record" is the core sense; say "structure" for Lean's |
| **audit** | C: what a result rests on (§3); P: a financial or compliance audit | core sense in requirements |
| **exploration** | C: trying routes in the Lean runtime (§2); N: SLAM's mapping while exploring | core sense; SLAM is attributed |
| **scope** | C: a pin's scope; L: a namespace, a naming scope; DSG: a scope of work (`SCOPES.md`) | the core's **district** is the naming sense; in work records write "scope of work" |
| **resource**, **prompt**, **runtime** | AI: MCP resources and prompts; P: any resource, a prompt to a person; I: the three runtimes; P: a program's running time | qualify "MCP resource", "MCP prompt"; "runtime" alone means one of the three |
| **opaque** | C/P: what a black box is, packaged and openable on request (§2); L: the `opaque` keyword, a sealed constant, part of the floor | in user-facing text say "black box"; "opaque" appears only as Lean's `opaque` |
| **package** | C: to close a route or assembly into a component (§2); Py: a Python distribution package (uv); L: a Lake package; DSG: a work package (§11) | in builder content say "Python package", "Lake package" or "work package" for those |
| **component** | C: a packaged claim or definition (§2); I: a WebAssembly component (WIT) | in builder content say "WebAssembly component" |
| **module** | Mod: a domain module (§5); L: a Lean source file and its module system (`module`, `@[expose]`); Py: a Python module | never used for components; "module" alone means a domain module |
| **assembly** | C: combining components (§2); P: assembly language; SysML assembly | core sense |
| **expose**, **seal** | L: `@[expose]`, `unseal` (open to the reasoner); C: "open" means open to the reader | the core says "open", qualified as to the reader or to the reasoner |
| **plan** | N: a proof plan (Bundy), a plan (Green); everyday: an intention; DSG: a subsystem's `plan.yaml` of work packages | the core says **route**; "plan" appears only in work records |
| **driver** | I: the Rust code that speaks Lean's protocols (§10); DSG: the driver log, the ACE's log | "driver" alone means the internals' sense; say "driver log" for the other |
| **unit** | DSG: the smallest piece of a work package (§11); L: the type `Unit` | in work records only; Lean's is always `Unit` in code font |
| **type** | L: a Lean type; Py: a Python type; DSG: a work package type, T1 to T11 | say "work package type" in work records |

## 16. Practitioner vocabulary → Lean

| Practitioner says | In Lean | Note |
|---|---|---|
| assumption, given, modelling choice | a hypothesis in the statement, or a `structure` field | hc-marimo's POSITED A1–A7 |
| a standard result I'm citing | a Mathlib theorem (surveyed road), or an explicit hypothesis if Mathlib lacks it | hc-marimo's INHERITED I1–I3 (Pontryagin, HJI, verification); likely hypotheses, since Mathlib probably lacks them |
| regularity / smoothness condition | a hypothesis such as `ContDiff ℝ 1 V` | hc-marimo's R*; the claim holds only where it holds |
| region of validity, operating envelope | hypotheses restricting the domain, or a subtype | the map's **boundary** |
| boundary / initial condition | a hypothesis or structure field | — |
| constraint (`|u| ≤ 1`) | a hypothesis, or a subtype of the control set | hc-marimo's A3 |
| specification, requirement | the Lean statement of a claim | validated by the practitioner (`users.md` T5) |
| derivation | a route: usually a tactic proof or a `calc` chain | — |
| identity, "holds for all x" | `∀ x, lhs x = rhs x` | — |
| "it can be shown that" | a `have` with its own proof, or `sorry` while open | open roads are visible |
| "by symmetry", "WLOG" | `wlog` (Mathlib) | — |
| "for sufficiently small ε" | `∀ᶠ ε in nhds 0, …` (filters, Mathlib) | Mathlib idiom; needs translating for users |
| "this has the same structure as …" | the same typeclass, or a general theorem whose hypotheses match | **schema** recognition |
| "the usual trick" | a tactic or tactic macro | **technique** |
| sanity check, spot check | `#eval`, Plausible, a numeric reflection | evidence, not proof |
| "what does this rest on?" | `#print axioms` plus the statement's hypotheses | the audit |

## 17. Which namespace each part of the system speaks

| Part | Speaks | Translates to | Literature that informs it |
|---|---|---|---|
| expression (inside the user → Python runtime) | core, active modules, Python ecosystem | — | cognition |
| projection (Python → Lean) | core and modules in, Lean out | the projection interface; domain modules | — |
| analysis (Lean → Lean) | Lean | — | navigation |
| reflection (Lean → Python) | Lean in, core and modules out | the reflection engine; domain modules | cognition |
| experimentation (Python → Python) | core, modules, Python ecosystem | — | cognition |
| interpretation and Confirm (Python → inside the user) | core, modules | — | cognition; foundations (validation) |
| orchestration, persistence | internals, git, MCP | commit messages and the loop record in core, human-readable | — |
| the API (MCP tools) | core in content; MCP in protocol | — | — |
| work records (`MISSION.md`, `ORG.md`, `PROTOCOL.md`, `SCOPES.md`, `work-packages/`) | DSG's building words (§11), with the other namespaces qualified | — | — |

