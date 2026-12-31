# glassbox: the interpretation loop and its boundaries

**Purpose.** The source of truth for *how glassbox works as a procedure*: the three
runtimes in the service (Lean, Python, orchestration), the loop every interaction runs through them, and the architectural
boundaries that keep Lean canonical while the practitioner works in their own media.
`users.md` says who glassbox is for and what the experience must achieve;
`tools-inventory.md` says which building blocks exist; `glossary.md` defines the terms
(crosswalk in its §9).

**Marking.** **[owner]** = the owner's stated intent (2026-12-30). **[proposal]** =
a proposal, open to correction.

**Source.** The loop and its principles are DSG house discipline: the
Ask–Ingest–Conform–Confirm (AICC) loop, as stated in DSG's eBike-library design
principles (cited here as DSG-P1, DSG-P1b, DSG-P2–P4, DSG-P9, DSG-P10, to keep
them apart from `users.md` P1–P15) and used as a building block in byoo (AICC loops
inside lifecycle stages). Internal DSG documents; this file restates what glassbox
needs.

## 1. What glassbox is **[owner]**

An **interactive theorem interpreter**, not an interactive theorem prover. Provers
exist; glassbox hosts them and builds the environment around them that abstracts the
heavy formal-methods detail away while keeping it as the canonical representation.
**All mathematical claims are canonical in Lean and merely interpreted in Python.**

### What success is **[owner]**

Success is a mathematical object that is both **correct according to Lean** and **what
the user meant according to the user**. There are two authorities, each final in its
own domain: **Lean** for the formal object (valid, and proved where it is a claim), and
**the user** for what they meant. Neither can stand in for the other. The Python
runtime between them is not a third authority: it exists to streamline the user's work
of aligning the formal object with their intent.

**At every level.** Success, and both authorities' verdicts, apply at any granularity:
- **an element**: one definition or theorem statement;
- **a neighbourhood**: a collection of related elements, such as a chain of reasoning,
  a route, a section, or everything a result depends on;
- **the body of work**: what the user is curating (a project, a paper's results), not
  all of Lean or Mathlib.

Confirm loops run at several levels at the same time, and making each level
interpretable is part of glassbox's job (§2, two statuses).

**Assembly and unrolling [owner].** Users build upward: they combine **components**
(packaged claims and definitions, black boxes until opened) into higher-level claims
and definitions, **package** the result, and assemble again. glassbox supports
**unrolling** any component level by level but never forces it. Unrolling stops at the
**floor**: axioms, `sorry`, Lean's `opaque` constants (every `partial def` is one),
trusted code (`native_decide`, `implemented_by`, `extern`) and the kernel. Lean's own
hiding mechanisms (theorems, reducibility, unexposed module definitions, `private`) are
not in the way: they are Lean's packaging levels, components already, and they decide
only what Lean will unfold while checking (**open to the reasoner**). glassbox always
offers **open to the reader**, and never changes what Lean may unfold (spike 5;
`glossary.md` §2). Under assembly, Lean status and floor items carry up; validation
status does not: confirming the parts never confirms the whole, so each component's
**label** shows both (B13).

### Three runtimes in the service **[owner]**

Inside the service there are three runtimes, each with one job:
- **the Lean runtime**: the source of truth about formal validity: construction,
  import, checking, analysis;
- **the Python runtime**: a sandbox for thinking: experimentation and
  interpretation, holding the user's code and data next to Lean's reflected results;
- **the orchestration runtime**: a Rust service layer (fast and tight; WebAssembly
  where it helps, not required), that
  encodes and enforces processes and rules through interface contracts and passes
  messages and data between the other two. It holds no meaning and asserts nothing
  (B11).

Outside the service, the user brings their own Python runtime (aligned with the
service's: below). **[owner]** glassbox's form factor is an **MCP server**, served by
the Rust layer: the tools it exposes are its API, and other systems talk to it as MCP
clients (from Python, the official MCP SDK is enough, so no glassbox-specific Python
library is planned). The `verify` CLI sits beside it. The service's Python runtime stays
a sandbox. For example, bringing a pre-existing Lean project is an MCP tool call that
the Rust layer handles by passing the files to the Lean runtime; Python never touches
them.

**[proposal] Native Rust, with WebAssembly where it helps.** WebAssembly is a
direction for keeping the layer fast and tight, not a requirement, and is deferred
until a trade study finds a concrete case for it. The default is
native Rust: it starts and supervises the Lean and Python workers, reaches git and
serves the API. Rule logic that benefits from isolation can run as WebAssembly
components inside it (for example on wasmtime), granted only the capabilities they
need. Whatever runs where, the interface contracts stay language-neutral (WIT or JSON
Schema) and are checked at every boundary.

The layers of meaning divide between Lean and Python; orchestration owns none:

| Layer (Morris; DSG) | Owned by | Status |
|---|---|---|
| **Syntax** | the Lean runtime | verified |
| **Semantics** | *theoretical* (Mathlib's and the project's definitions): the Lean runtime. *Interpretive* (whether a Lean statement means what the practitioner has in mind): the Python runtime | theoretical verified; interpretive validated |
| **Pragmatics** | the Python runtime: fitness for this person, purpose and context, which Lean cannot provide | validated |

In plain terms: Lean can check that a statement is well-formed and proved; only the
user can check that it says what they meant and is useful. glassbox keeps the first
check Lean's and makes the second one as easy as possible.

- **The Lean runtime owns conformance and correctness**: elaboration, type checking,
  the kernel, proof search, the trust ladder. It is the only trust root. It never runs
  the practitioner's Python.
- **The Python runtime owns interpretation.** It is the **interpretive runtime**: the
  user's code and data are loaded into the service's runtime at Ingest, and Lean's
  results are carried by the orchestration runtime into it as live objects, side by
  side with the user's own, and delivered to the user's runtime. It never
  asserts a mathematical claim, and nothing in it is on the trust path.
- **Between them** run two distinct, directed capabilities (§3): **projection**
  (Python → Lean, drafted by an LLM or built by the user through the projection interface) and **reflection** (Lean →
  Python, deterministic).
- **State**: the service is stateful within a session; work is durable only once it
  is committed on its session branch and that branch has been fetched into the
  client-side repository (B12). Details: §1, sessions and persistence.

### Two Python runtimes, aligned **[owner]**

There are two Python runtimes: the **service's interpretive runtime**, inside
glassbox, and the **user's own Python runtime**, on the user's side. The user is
expected to have one; glassbox has one. What flows across the API boundary between
them includes Python executables as well as data and objects: the user's code and data
go in at Ingest, and reflections (code, data, objects) come back out to the user's side.

So the two environments must be **aligned**, which is why Python is managed only by
uv and glassbox must be precise about its virtual environment:
- the service's environment is pinned (a uv lockfile) and published through the API,
  so the user can reproduce it exactly;
- what the user sends carries its environment specification (a lockfile, or inline
  script metadata as in spike 2's `loop.py`), and Ingest reports any mismatch;
- what reflection sends back declares its dependencies, so it runs the same on the
  user's side;
- **[proposal]** every reflection carries the fingerprint of the environment that
  produced it, so a difference between running it on the two sides is traceable to
  the environments rather than mistaken for a difference in meaning.

**Reproducibility rests on two version locks [owner]**: the **Docker image** the service runs
(Lean toolchain, Lake, uv, system libraries), pinned by digest, never by tag; and
**uv** for every Python environment, with a committed `uv.lock`. The Lean side adds
`lean-toolchain` and `lake-manifest.json`. All of these are committed to the user's
repository, so any copy of the image can rebuild the work (spike 3).

Domain modules add pinned packages to both sides (§4). Alignment concerns
interpretation only: whatever the environments do, Lean wins (B1).

### The user's repository **[owner]**

**Persistence is the client's responsibility [owner].** The Lean and Python work is
saved in a git repository the user can read and write (B12). **Access [owner]**: the
*user* holds read and write access; the service may need none. glassbox's job is to
make exercising that access easy. A client that provides no repository still gets a
working session: glassbox **warns but never refuses**. Such a session starts from the
template inside the service's clone, works normally, and is **ephemeral**: nothing
outlives the session. The warning is repeated in every response that changes work,
alongside what is not yet fetched, and the client can attach a repository at any point
in the session and fetch the session branch to keep what was done.

**Git is the communication protocol [owner].** The user's repository can be
client-side, so three clones are involved:

| Repository | Where | Role |
|---|---|---|
| the user's **upstream** | wherever the user keeps it (a forge, a server) | the user's own remote; the service never writes to it |
| the **client-side repository** | the user's machine: their working clone | **the hub**: the user's current work, including commits not yet pushed upstream |
| the **service's clone** | inside the service, one per session | a remote of the client-side repository (for example named `glassbox`) |

From the service's side the client is the remote; from the client's side their
upstream is the remote. The client-side repository is the hub because the upstream
is not the user's current work: a service that started from the upstream would miss
unpushed commits and work from stale code without anyone noticing (spike 3, git
experiment). **Five rules [owner]** keep three clones safe:

1. **One writer per branch.** The service writes only `glassbox/<session>` branches
   in its own clone and never touches the user's branches; no two parties ever write
   the same branch. (Pushing into the branch a user has checked out is refused by git
   anyway.)
2. **The client starts every exchange.** The client pushes the session's starting
   point to the service and fetches session branches back, with ordinary git (or a
   bundle carried through MCP where there is no direct git connection). This works
   whether the service is local or hosted and whether or not it can reach the client.
3. **Each session records its starting commit.** The service reports the exact commit
   it began from, so a stale start is visible.
4. **Merging is always the user's.** Taking a session branch into the user's own
   branches is a client-side git operation; the user then pushes upstream with their
   own access, as they always do.
5. **The upstream is optional and read-only.** The service may be told the upstream
   URL, as provenance or to fetch large history faster, but the session still starts
   from the commit the client names, and the service never writes upstream. A scoped
   token for anything more is a user opt-in that nothing depends on.

So the service needs no access to the user's repositories: every write it makes is to
its own branches in its own clone. **[proposal]** The orchestration runtime makes the
commits; the client moves work each way with one git command (push the starting
point, fetch the session branch), or takes and gives bundles through MCP tools where
there is no direct git connection; work is durable once the session branch is in the
client-side repository. Every response says what is not yet fetched, because a client
that never fetches keeps nothing.

A user starting from
scratch gets a new repository made from the **glassbox repository template**
**[owner]**. **[proposal, tested in spike 3]** Layout:

| Path | Holds |
|---|---|
| `glassbox.toml` | layout version; the service image, pinned by digest |
| `lean/` | the Lean project: `lean-toolchain`, `lakefile.toml`, `lake-manifest.json`; the user's claims; imported libraries, one `lean_lib` each, vendored unmodified with provenance |
| `python/` | `pyproject.toml` + `uv.lock` (also the environment-alignment artefact); inputs; reflections (generated, never hand-edited); checks |
| `links/` | **how the two relate**: one file per element or collection naming its Lean declaration and Python files, its level, members, import provenance, Lean status, validation status, who confirmed and in which pass |
| `record/` | the loop record: one human-readable file per pass |
| `scripts/rebuild.sh` | rebuilds from a clean clone inside the pinned image and re-checks every link against Lean |

Commits are made by the orchestration runtime, on `glassbox/<session>` in the
service's clone (never on the user's branches), with human-readable messages, at least
one per pass. **A commit is not a Confirm [owner]**: committing is how work is saved,
not a statement that it is what the user meant. Work that is unconfirmed, refused or
not even valid Lean can be committed, and a commit carries no validation status. A
Confirm is recorded in `links/` and `record/` and saved by whatever commit follows;
nothing infers a Confirm from a commit, a push, a merge or a signature. On
rebuild, Lean status in `links/` is re-checked by Lean (a `proved` link resting on
`sorry` fails; collection status is recomputed from members); validation status is
never computed, only recorded.

### Sessions and persistence **[owner]**

The service supports **stateful sessions**, and commits on the session branch, once
fetched into the client-side repository, are what make the work safe. **What is persisted**: the Python-layer work, the
Lean-layer work, and the information about how they relate (which Lean declarations
project which inputs, which reflections came from which Lean, levels and collections,
statuses and Confirms). The relations are work too; without them the repository holds
two halves that no longer explain each other. State comes in three kinds:

| Kind | Where | Lifetime | Holds work? |
|---|---|---|---|
| **working state** | the session in the service: live Lean runtime state (elaborated declarations, proof states), live Python objects, files not yet committed, and commits still only in the service's clone | the session; can be lost if the session ends or the service restarts | yes, but not safely |
| **durable state** | the user's repository (the client-side repository, and the upstream once the user pushes): commits made by the orchestration runtime, once they have reached the client-side repository | permanent, under the user's control | yes: the only safe place |
| **disposable state** | service caches: Mathlib build outputs, uv caches, built environments | rebuildable from the version locks | never |

**[proposal]** Rules that follow:
- every loop pass that changes the work ends in a commit, whatever its validation
  status: at least each new projection (valid or not), each import, and each recorded
  Confirm or refusal; the user can also commit on demand. Committing saves; it never
  confirms (above);
- anything that cannot be rebuilt from a commit is not work: resuming a session, here
  or on another server, starts from a commit the client pushes (normally the session
  branch tip), recorded as the new starting commit, and rebuilds working state from it
  by re-elaborating the Lean and re-running the Python from code, data and lockfile;
- API responses say what is uncommitted and what is committed but still only in the
  service's clone, so no user mistakes working state for saved work;
- inputs arrive either already committed in the starting commit the client pushes
  (durable already) or as MCP payloads, which the service commits on the session
  branch (durable once fetched). The user's notebooks and own files stay on the
  user's side; the copy in the client's working tree is canonical, and a copy sent over
  MCP is a snapshot recorded with its commit.

### Inputs are interpretive, like natural language

sympy expressions, numpy arrays, scikit-learn models, pandas or polars frames,
ontologies and RDF graphs, datasets, images and executables all have structure and interpretive semantics, which
is why glassbox wants them. None of them maps mechanically onto Lean: the same input
can be stated in Lean in several ways that mean different things (spike 2,
`spikes/spike2/LOG.md` E2). So the practitioner supplies **narration** (their intuition, in
words) alongside the inputs, and projection is an interpretive act.

**Not only sympy** **[owner]**. sympy carries one kind of interpretive meaning:
expressions and equations. Much of what a user means is relational ("this definition
is our notion of stability", "this chain supports requirement R", "these results make
up the paper"), and the W3C stack (RDF, OWL, SHACL, SPARQL, named graphs) represents it
as typed graphs from Python. Those standards have formal semantics of their own, but in
glassbox they sit in the interpretive layer: there are no competing sources of truth,
and **if a Python-side check (a SHACL shape, a sympy simplification) and Lean disagree,
Lean wins** (B1).

## 2. The loop

### Functional view: closing the loop with the user **[owner]**

glassbox is a service with an API; it has no UI of its own. The user reaches it
through whatever client they bring (a chat tool, an IDE, JupyterLab, others, or a
combination), so "the user" below means the user acting through their client.

**The user** is modelled on a human but not assumed to be one: a human, a human's AI
assistant, or an autonomous agent, any of which produces and consumes text, code,
data, images and the like. The purpose of the communication, the channel and what
flows over it are the same in all three cases, so no requirement differs by kind of
user (`users.md` §2). Because the user is modelled on a human, what flows across the
boundary stays **interpretable by a human** even when the user is an agent.

Three spaces: what is internal to the user (in a person's head, or an agent's own
state), the Python runtime, and the Lean runtime. Six **transitions** move
between them. "The Python runtime" here is the aligned pair from §1: expression starts
in the user's runtime and crosses into the service's at Ingest; reflection is carried by the
orchestration runtime into the service's and delivered to the user's; experimentation can happen on either side.

| # | Transition | Performed by | From | To | Determinism |
|---|---|---|---|---|---|
| 1 | **expression** | user | internal to the user | Python runtime | — (the user's own act) |
| 2 | **projection** | tool | Python runtime | Lean runtime | not deterministic when an LLM drafts; the user may also build Lean directly through construction methods (§3) |
| 3 | **analysis** | tool: Lean-native methods, invoked through glassbox's API | Lean runtime | Lean runtime | reproducible: elaboration, checking, proof search, audit, counterexample search (seeded, seed recorded), extraction of routes and legs. Proofs, elaboration and checker results are authoritative because Lean checks them, whatever plug-in produced them; counterexamples and extracted routes and legs are deterministic evidence derived from Lean's outputs |
| 4 | **reflection** | tool | Lean runtime | Python runtime | deterministic, LLM-free (B3) |
| 5 | **experimentation** | user | Python runtime | Python runtime | — (running, plotting, comparing, deriving, with the user's own tools) |
| 6 | **interpretation** | user | Python runtime | internal to the user | — (the user's own act) |

(Naming: the owner's word for transition 5 was "exploration"; it is called
experimentation, with the owner's agreement, because "exploration" already names the
tree of proof attempts produced in analysis.)

**Closing the loop.** interpretation ∘ experimentation ∘ reflection ∘ analysis ∘
projection ∘ expression starts and ends inside the user. Validation is the user
comparing where they end up with what they meant; no tool can do that step. If they
are not satisfied, they express again, now with the gap in hand.

What the view makes plain **[proposal]**:
- **The tool owns three transitions; the user owns three.** Only expression and
  interpretation cross into or out of the user. Expression is the user's act;
  glassbox's Ingest code is what lands it in the Python runtime.
- **The Python runtime is the user's workspace at both ends.** Expression lands there,
  reflection lands there, experimentation happens there. Reflected objects can be used
  freely there (B6).
- **Analysis is where provers live, and Conform is what makes it possible.** Once
  projection has produced valid Lean, the Lean runtime's own methods apply to it: proof
  search, automation, Aesop, Plausible, the trust ladder, the extraction of routes and
  legs. glassbox's API exposes them as methods the user calls (or that run on the
  user's behalf); they take Lean objects to Lean objects. Exploring routes (`users.md`
  G5, J2) is analysis the user asks for; a new statement is a new expression and
  projection. Among the tool's transitions, only projection is interpretive.
- **Entry points are places on the chain** (§6). Practitioner-first starts at
  expression; Lean-first enters through an import method that sends Lean someone else
  wrote straight to the Lean runtime (bypassing Ingest and Python), where Conform
  reduces to an elaboration check and the work is analysis and reflection.

### The AICC reading

The same loop in DSG's terms: four steps, repeated until the responsible agent
confirms. **[owner]** Conform is projection alone: getting the user's inputs onto valid
Lean. That is what makes analysis possible; analysis is not a step of AICC but the
Lean-native work the user invokes through the API between Conform and Confirm, whose
results reach Confirm by reflection. Every interaction in glassbox, by any form of user, is an instance.

| Step | DSG definition | Transitions | In glassbox | Produces | Trust |
|---|---|---|---|---|---|
| **Ask** | acquire information from a source; source-agnostic | expression | narration with any inputs, from the user (any form), a library search or someone else's Lean | a request with its media | none yet |
| **Ingest** | take the input in so the system can work with it | the end of expression (glassbox's code) | code and data reach the service's Python runtime, which can run them, whether sent over MCP or present in the session's starting commit; narration recorded (existing Lean takes the import path instead, straight to the Lean runtime) | a **context bundle** | none yet |
| **Conform** | coerce into the formal structure via typed tool calls; verify | projection | an LLM drafts candidate Lean, or the user builds it through construction methods; the Lean runtime checks that it is valid (elaborates, type-checks) | valid Lean: a statement and definitions the Lean runtime accepts | **verification** (well-formed) |
| *(analysis)* | — (not an AICC step) | analysis | Lean-native methods, called through the API: proof search, checking, audit, counterexamples, routes and legs | a Lean artefact with its **Lean status** and what it rests on | **verification** (proved, and on which rung) |
| **Confirm** | render back to a designated responsible agent to validate; if refused, return to Ask | reflection, then experimentation and interpretation | Lean's result lands as live objects next to the practitioner's inputs; the responsible agent judges "is this what I meant, and is it useful?" | a **validation status** | **validation** |

- **Ingest in detail.** Scripts and functions become callable, datasets and frames
  loaded, models evaluable; sympy expressions exist as objects, parsed unevaluated so
  nothing is simplified away (spike 2: default parsing turned three of four claims into
  `True`); images are on hand. Structure that tools read off the live objects (shapes,
  dtypes, schemas, signatures, symbol assumptions) comes free. Nothing claims what the
  inputs mean in Lean.
- **Conform in detail.** Conform verifies that the draft is valid Lean (syntax,
  theoretical semantics: it elaborates and type-checks). Whether it is *proved* is for
  analysis. The drafter's *interpretive* choices (types, definitions, how premises were
  read) are verified by neither; Confirm judges them.
- **Confirm in detail.** The reflection contains the statement in the practitioner's
  notation with Lean's real semantics; what it attached to (types chosen, coercions,
  junk-prone operations); what it rests on; counterexamples. Validation status is
  confirmed, refused (with the gap), or not yet confirmed.
- **Lean-first passes** (§6): an import method sends existing Lean (files or a whole
  project, sent over MCP or already vendored in the commit the client pushed) through
  the orchestration runtime straight to the Lean runtime,
  bypassing Python; there is nothing to project, so Conform reduces to checking they elaborate,
  and the work is analysis and reflection.
- **A refused Confirm returns to Ask with the gap explicit** ("the claim assumes
  `x ≠ 0` and you said nothing about zero"; "this used a junk value"), so the next pass
  asks a sharper question.

**The asymmetry** **[owner]**. An LLM is needed on the way in and kept out of the way
back. Projection needs an LLM's help, because getting from interpretive inputs to
syntactically valid Lean is itself interpretive; Lean then checks what the LLM wrote.
Reflection stays deterministic, so that Confirm tests the Lean against the
practitioner's intent and not against an LLM's reading of it. If the only account of
the Lean came from the model that drafted it, its misreading would pass Confirm unseen.

**Assistant support is not reflection** **[owner]**. An LLM assistant working with the
user may read the Lean and Python runtimes' content through the API (the user's inputs and narration, the Lean artefact, the
reflections) and paraphrase, explain, suggest experiments or answer questions. That is
support tooling for the assistant helping the user, not one of the six transitions and
not part of reflection: it has none of reflection's requirements, and it never replaces
the reflection the user judges at Confirm. It sits on the user's side, inside
experimentation and interpretation. When the assistant writes Lean, that is a new
projection.

**Inputs return as checks** **[proposal]**. The practitioner's inputs could not be
mapped onto Lean, but Ingest left them runnable, so in experimentation they can test
the reflected claim: evaluate it on their data, run their function at Plausible's
counterexamples, compare it with their sympy expression on sample points. Spike 2 did
the last of these (a grid comparison) and located the gap in the practitioner's terms
("at n = 0"); the other two are untested.

**Two statuses, never merged, at every level** **[owner]**. They are the two
authorities' verdicts (§1, what success is): success is *proved and confirmed*. A claim
can be *proved but not confirmed* (Lean accepted a statement that does not mean what was
intended) or *confirmed but open* (the statement is right; the route is not found yet).
Both statuses attach to an element, a neighbourhood or the body of work, and Confirm
loops at different levels coexist. The API returns both, at whatever level is asked.

The levels must be interpretable because the two statuses compose differently:
- **Lean status composes.** A result is proved once everything it depends on is; Lean
  settles every level by itself.
- **Validation status does not.** Every lemma can be confirmed while the theorem they
  compose to is refused (the meanings did not add up as intended); or the overall
  result can be confirmed while a helper lemma is accepted as a black box, never
  confirmed on its own. So each level is judged in its own right, and the overview
  carries what is confirmed, at which level, by whom (`users.md` G11).

## 3. Projection and reflection: two directed capabilities **[owner]**

Projection and reflection are the capabilities for moving between the Lean and Python runtimes (carried by the orchestration runtime, B11).
They are directed and have distinct requirements, so they stay distinct concepts and
distinct components; there is no single two-way "seam".

| | **Projection** | **Reflection** |
|---|---|---|
| Direction | Python runtime → Lean runtime | Lean runtime → Python runtime |
| Place in the loop | is Conform; makes analysis possible | opens Confirm; experimentation and interpretation follow |
| Takes | the context bundle: the practitioner's inputs and narration | a Lean artefact: statement, definitions, proof, Lean status, extracted routes and legs |
| Gives | candidate Lean: definitions, a statement, proof attempts | live objects in the Python runtime: the statement as sympy/numpy with Lean's semantics; typed graph content (for example the dependency structure of the body of work, with both statuses at each level); what it attached to, what it rests on, counterexamples, directions rendered in the user's notation |
| Nature | interpretive and one-to-many: many Lean statements fit one input | a function of the Lean artefact: same artefact, same reflection |
| Performed by | an LLM (the **drafter**) or the user, through the projection interface; proof search itself is analysis | deterministic code: the **reflection engine** and domain modules' entries. Plain-language text (directions, labels) comes from deterministic templates (`users.md` P1) |
| What "correct" means | well-formed, type-correct Lean | faithful to Lean's semantics (junk values, truncation, coercions), complete about what was attached and assumed, explicit when lossy |
| Checked by | the Lean runtime (valid Lean: syntax, theoretical semantics); meaning at Confirm | its own tests against Lean's evaluation, and Lean-checked round trips where automation closes them |
| When it goes wrong | a well-formed claim that means something else: caught at Confirm, costing one more pass | the practitioner confirms what Lean did not say: the loop cannot catch this |
| Failure handling | frequent and expected; failures are data (`users.md` P13) | never silent: if a construct has no reflection, say so |
| Depends on the model | yes when an LLM drafts; no when the user builds it | no |
| glassbox's code | the **projection interface**: typed tools giving the drafter (or the user) the bundle and taking back Lean; they wrap and expose Lean-native construction methods | the reflection engine and domain-module entries |

**The stakes are asymmetric** **[proposal]**. A projection error is caught by the
loop: Confirm shows the gap and the practitioner asks again. A reflection error
defeats the loop, because Confirm judges the reflection. So reflection carries the
stricter requirements: deterministic, tested, and Lean-checked where possible.

**Not inverses** **[proposal]**. Reflecting a projection does not give back the
input, and is not meant to: the difference between what the practitioner gave and
what comes back is what Confirm examines. Neither capability is built as the inverse
of the other. Round-trip checks (`tools-inventory.md` §8) test whether a reflection is
faithful to the Lean artefact, not whether projection was right.

**Where glassbox's own code sits.** glassbox wraps and exposes Lean-native
construction, import and analysis methods; it does not build them (B7). Provers and
drafting agents are plug-ins whose output the Lean runtime checks; glassbox does not
build one. glassbox's own code, the authoritative list:
- **the orchestration runtime** (Rust): interface contracts and their enforcement,
  routing, Ingest bookkeeping (recording narration, checking environment alignment),
  sandbox supervision, the loop record and commits on session branches in the service's clone (serving fetches and bundles to the client), the MCP
  server;
- **the MCP server** (its tools are the API) and the `verify` CLI;
- **Ingest loaders** (in the Python sandbox): loading inputs, reading off structure;
- **the projection interface**, wrapping construction and import;
- **analysis-side extraction**: routes, legs, search trees, attachments;
- **the reflection engine**;
- **the domain modules** (§4). Candidate architectures for each capability are in
`tools-inventory.md` §8, by direction.

## 4. Domain modules

**Why** **[owner]**. Connecting formal semantics in Lean to interpretive semantics in
Python cannot be done universally in advance, so glassbox expects **domain modules**.
What a Lean object means to a practitioner is a domain convention: whether a `Matrix`
is a state-space model, a covariance or a graph; what "stable" or "converges" is taken
to mean; which numeric types stand in for `ℝ`; what units a column carries. A core
that tried to know all of this would be unbounded. Even spike 2's arithmetic fragment
needed choices specific to Lean's semantics (`Nat` subtraction, `x / 0 = 0`).

**What a module contributes** **[proposal]**:

| Where | A domain module adds | Kind |
|---|---|---|
| expression | the domain's narration vocabulary, possibly as an ontology: practitioner terms mapped to Lean definitions | guidance |
| Ingest | the domain's Python packages in both Python runtimes, pinned in the published lock, and readers for its objects (a scipy `StateSpace`, a scikit-learn estimator's parameters, a frame's units) | deterministic |
| projection | drafter context: worked projections, known pitfalls | guidance |
| analysis | Lean definitions and structures for the domain's objects (Mathlib's first), the usual schemas and techniques | Lean-checked |
| reflection | entries for the domain's objects (Lean → numpy/scipy with Lean's semantics, and graph content: ontology terms, named-graph structure) | deterministic |
| experimentation | checks that let the domain's inputs test a claim (simulate the ODE, evaluate the cost on the data) | deterministic |

The core stays domain-agnostic: the loop, the boundaries, Ingest, the reflection
engine for Lean's own logic and arithmetic, routes, directions, audit. Each module is
a unit of the custom-code ledger and of the toolchain-bump review (`users.md` §6), so
custom code grows with the domains actually used, not in advance.

## 5. Architectural boundaries

| # | Boundary | Rule | Source |
|---|---|---|---|
| **B1** | **Canonical boundary** | Lean is the only source of mathematical truth: the Lean runtime verifies; the Python runtime interprets and never asserts. No runtime does another's job. Modelling assumptions become hypotheses or structure fields, never Lean `axiom`s. **[owner]** Formal semantics used in the interpretive layer (RDF, OWL, SHACL) stay interpretive: no competing source of truth; where any Python-side check and Lean disagree, Lean wins. | DSG-P2 (semiotic layering) |
| **B2** | **Determinism boundary** | Lean and other deterministic tools make authoritative claims. LLMs may *draft* (projection) and mediate, through named, typed tool calls (MCP); a draft is never authoritative until Lean checks it, and never means what was intended until the user confirms it. | DSG-P4, DSG-P9 |
| **B3** | **View integrity** | Every reflection is derived deterministically from the Lean artefact, LLM-free, human-interpretable whatever the form of user, and reaches the responsible agent unaltered, as structured content with an id, which any client presents without altering it. Its plain-language text comes from deterministic templates. An assistant's explanations are not reflections (§2, assistant support) and never stand in for one. | DSG-P10 |
| **B4** | **V&V boundary through semantics** | Conform and analysis verify (syntax, theoretical semantics: valid, then proved); Confirm validates (interpretive semantics, pragmatics); DSG's terms, after Morris (`glossary.md` §12). Neither can be skipped; unconfirmed claims do not advance as "meaning what was intended". | DSG-P1, DSG-P3 |
| **B5** | **Responsible agent** | Every Confirm names its responsible agent, designated by the user through the API and recorded in the loop record, never inferred by an LLM: the user whose intent is being validated, or whoever they designate. **[owner]** The user may be a human, a human's assistant or an autonomous agent; the channel, the reflection it receives and the requirements on recording a Confirm are the same for all three. The responsible agent receives the reflection unaltered (B3) and issues the Confirm itself, through the API; the orchestration runtime records it unaltered in `links/` and `record/`, and the next commit saves it (a commit is never the Confirm); no other party issues it on their behalf. **[owner]** Whether a person confirms for themselves or delegates the Confirm to their assistant or agent is their choice; glassbox has no opinion about which, and adds no step either way. | DSG-P1b |
| **B6** | **No back-flow** | Reflected objects can be used freely in the Python runtime, but never feed into proofs. Anything built from them reaches Lean only as a new expression, through projection. | glassbox; from B1, B3 |
| **B7** | **Wrap and expose; never build Lean tools** **[owner]** | glassbox does not build Lean-native construction, import or analysis tools: it wraps and exposes them through its API. Lean metaprograms that extract or format Lean's outputs (for reflection and directions) are glassbox's own code and allowed; provers, elaborators, checkers, search and construction tactics are not built. Lean-native construction methods serve projection (whoever performs it: the drafter or the user); proof search, automation and checking implement analysis. Provers and drafting agents are plug-ins behind typed interfaces. glassbox's own code is as listed in §3. | glassbox; from B2 |
| **B8** | **Modules extend, never add authority** **[proposal]** | A domain module adds readers, Lean definitions, reflection entries, drafter context and checks. Its Lean is checked like any other; its reflection entries are deterministic (B3); its drafter context is guidance only (B2). It never adds a Lean `axiom` (B1) and never bypasses Confirm. | glassbox; from B1–B3 |
| **B9** | **Directed capabilities** **[owner]** | Projection and reflection are separate components with separate requirements (§3). No component does both, and neither is implemented as the inverse of the other. Reflection uses no LLM (B3). | glassbox; from B2, B3 |
| **B10** | **Segregated namespaces** **[owner]** | glassbox keeps eleven namespaces (`glossary.md` §0). User-facing content speaks the glassbox core and the active domain modules' vocabulary; Lean, the Python ecosystem and W3C, MCP and AI engineering, git, DSG and the three literature namespaces keep their own names, which appear in user-facing content only qualified. No universal namespace is attempted; known conflicts are settled in the conflict index (`glossary.md` §15). **[proposal]** The namespace boundary follows the runtime boundary, and projection and reflection translate across it. | glassbox; same reason as domain modules (§4) |
| **B11** | **Orchestration carries no meaning** **[owner]** | The orchestration runtime passes messages and data and enforces processes, rules and boundaries through interface contracts. It holds no mathematical or interpretive authority: it never asserts, rewrites or interprets content. Every other boundary is enforced at its interfaces (for example B6: the only path from the service's Python runtime into the Lean runtime is projection, and imports come from the user or their repository, never from the Python runtime; B3: reflections pass with their ids, unaltered). | glassbox |
| **B12** | **The user's repository is the system of record** **[owner]** | Persistence is the client's responsibility. The user's git repository, which they can read and write and which may be client-side, is the only place work outlives a session; without one, glassbox warns but still works, and the session is ephemeral; the user holds that access, and the service may need none. Git is the protocol: the service keeps a clone whose remote is the client-side repository, and makes the exchange easy. Lean and Python work, the links between them, and the loop record are saved there, so nothing exists only on the server or is lost with it. The service may hold working state during a session, but only work committed and fetched into the client-side repository is durable, and working state must be rebuildable from the repository (§1, sessions and persistence). | glassbox |
| **B13** | **Labels are computed, never authored** **[owner]** | A component's label (statement, Lean status, audit including every floor item beneath it, validation status) is computed from Lean and the record, never written by hand or by an LLM. Packaging may hide detail from view; it never hides what a result rests on. The label includes trusted code that `#print axioms` misses (`implemented_by`, `extern`, `partial def`). | glassbox; spike 5 |

## 6. Loops inside journeys **[proposal]**

As in byoo, loops sit inside the stages of a larger procedure. Each `users.md` journey
is a stage with its own request, Lean-side work, Confirm question and responsible
agent. Mission 1's acceptance test runs the worked example through all eight journeys
(**[owner]**, OD-6); the table's details stay proposals until the design settles them.

| Journey (`users.md` §4) | Ask (typical source) | Conform and analysis | Confirm question | Responsible agent (any kind of user, B5) |
|---|---|---|---|---|
| **J1 Chart a claim** | narration with words, equations, sympy, data, images | a drafted statement elaborates; types chosen, coercions, instances and junk-prone operations surfaced | "Is this the claim I meant?" (the statement in my notation, what it attached to, counterexamples, checks against my inputs) | the user |
| **J2 Explore routes** | the practitioner, assistant or swarm | attempts kernel-checked; failures kept with Lean's reason | "Which of these routes is worth following?" | the user ("does it check" is an analysis check) |
| **J3 Follow directions** | a proved route | legs extracted from the proof | "Can I follow this leg? Do I need to step in?" | the user |
| **J4 Pin and propagate** | premises to assume | what becomes reachable under the pins | "Are these the assumptions I'm willing to make?" | the user |
| **J5 Save and reuse** | a route or move sequence | saved as lemma, schema or technique; re-checks on reuse | "Is this the reusable idea, named the way I think of it?" | the user |
| **J6 Audit** | a result | axioms, pins, imports, black boxes, `sorry` | "Do I accept what this rests on?" | the user, or a reviewer they designate |
| **J7 Reflect into Python** | a Lean claim or route | analysis re-checks the existing Lean; reflection follows, with its round-trip check where available | "Does this picture match my intuition, and if not, which is wrong?" | the user |
| **J8 Share** | a confirmed result | self-contained Lean project builds; trust ladder | "Is this fit for the reader I'm sending it to?" | sender; reader on receipt |

### Entry points

- **Practitioner-first** (typical of C1, C2): the loop starts at expression, from the
  practitioner's narration and media; Confirm asks "did the Lean say what I meant?".
- **Lean-first** (typical of C8, and of reviewing an agent's result): the loop enters
  through an import method that sends existing Lean straight to the Lean runtime,
  bypassing Python; Conform reduces to checking they elaborate, and
  analysis re-checks them on the trust ladder rather
  than trusting their author; reflection does most of the work; Confirm asks "do I
  understand what this says and rests on?". A refused Confirm asks for a different
  reflection (another zoom, a definition in familiar terms, an example), not a
  different proof.
- **C5 can start at either**, depending on whether the result under review began as
  the practitioner's own expression or as someone else's Lean. C5 and C8 differ in
  familiarity (starting zoom), not entry point (`users.md` §3).

## 7. Where the transitions meet the building blocks

Each row is core plus whatever the active domain modules add (§4).

| Transition | Runtime | Building blocks (`tools-inventory.md` §0) | glassbox's own code |
|---|---|---|---|
| expression / Ingest | Python (user's → service's) | the MCP server's tools; uv-managed, aligned environments on both sides | Ingest loaders: loading inputs, reading off structure |
| projection | Python → Lean | the user's assistant as drafter, or the user through construction methods; import for existing Lean; Rust drivers for the REPL, the language server and Lean Beam | the projection interface; no model of our own |
| analysis | Lean | toolchain, Mathlib, Aesop, Plausible, search (Loogle, LeanExplore), automation, `#print axioms`, InfoTrees, `leanexport`, `simp?` / traces, LeanCert, the trust ladder | extraction of routes, legs and search trees |
| reflection | Lean → Python | Rust drivers (REPL InfoTrees, Lean Beam goals) | the reflection engine (Lean → sympy/numpy objects and typed graph content with Lean's semantics; attachments); ids linking overview and directions; domain-module entries |
| experimentation | Python (either side) | the scientific stack, used from the user's own client (notebook, IDE, chat, script) | checks against the user's inputs |
| interpretation | (the user) | — | — (the Confirm is issued by the responsible agent through the API) |
| *(orchestration, every transition)* | Rust (WebAssembly where it helps) | MCP's official Rust SDK; a git library; optionally a WebAssembly host (wasmtime) | the orchestration layer (§3 list): contracts, routing, enforcement of B1–B13, Ingest bookkeeping, sandbox supervision (user code never touches Lean's checking), receiving Confirms and recording them unaltered in the loop record (a commit then saves them) |

## 8. Implications for requirements

- G2 (glass box), G8 (audit), G9 (validation) and G11 (overview and steps) are
  properties of reflection and Confirm; G10 (one user, whatever its form) spans every
  transition. P1 (structure apart from wording) is the split between analysis
  (structured legs) and reflection (rendering); P10 (show what the input attached to)
  is what analysis surfaces and reflection renders into API content.
- Every kind of user runs the whole loop, including Confirm, through the same
  channel with the same requirements (B5). Swarms (U3) change the scale, not the
  requirements. Verification-only gates are checks in Conform or analysis, not Confirms (B4).
- The **loop record** keeps every pass of the loop, committed by the orchestration
  runtime under `record/` on the session branch, and in the user's repository once
  fetched and merged (B12), in human-readable form:
  what was expressed (with the narration), how it was projected and by which drafter,
  what analysis found (including the exploration of routes), the reflection shown, and
  each Confirm decision with its validation status and the level it applies to
  (element, neighbourhood, body of work).
- Projection quality depends on the drafter (whichever drafter the user brings);
  glassbox does not have to be good at drafting, only at making a bad draft visible at
  Confirm. That keeps glassbox model-agnostic.

Decisions this document leaves to the mission: `users.md` §8.
