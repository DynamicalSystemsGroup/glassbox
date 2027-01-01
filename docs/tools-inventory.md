# glassbox — Lean ecosystem tools inventory

**Purpose.** The source of truth for which building blocks exist, how mature they
are, and who maintains them, so each can be judged as a dependency: its utility
against its custom-code and maintenance cost. This is the optimization in
`users.md` §6. Which transition of the interpretation loop each block serves:
`interpretation-loop.md` §7. Terms are defined in `glossary.md`.

**As of:** 2026-12-30. Lean v4.37.1 is the latest release; v4.38.0-rc2 is a
pre-release. Repository data comes from the GitHub API on this date. Re-check before
every toolchain bump.

## 0. Summary: proposed v1 building blocks

| Role | Building block | Level | Stance |
|---|---|---|---|
| Trust root, build, checking | Lean toolchain (`lean`, `lake`, `leanchecker`, `nanoda_bin`, `#print axioms`: an input, not a confirming step (LD1)) + Mathlib | L0–L2 | depend |
| Raw material for directions and route graphs | InfoTrees (language server / REPL), `leanexport`, `simp?` / `aesop?` / traces / `show_term` | L0–L2 | depend |
| Driving Lean: batch checks, saved states, InfoTrees | the REPL (L2), driven directly from Rust over stdio JSON (upstream tag per toolchain; v4.37.0 exists) | L2 | depend; driver written in Rust (spike 4) |
| Driving Lean: interactive proof states, speculative tactic runs, goals | **Lean Beam**, bundled in the toolchain (its LSP plugin or `lean-beam-mcp`), and the language server (`lake serve`), driven directly from Rust (`async-lsp`, `rmcp` as MCP client) | L0 (beta) / L0 | **depend behind a thin adapter**, maturing alongside it (spike 4) |
| Exploration engine with an inspectable tree | Aesop | L2 | depend |
| Counterexamples (analysis; reflected for Confirm) | Plausible | L2 | depend |
| Library search | Loogle, run directly (its own CLI, `--json --interactive`, built on our toolchain); LeanExplore (local mode) behind one search interface | L3 / L4 | depend / wrap |
| Orchestration runtime (message passing, interface contracts, enforcement; holds no meaning) | Rust (WebAssembly where it helps); MCP's official Rust SDK (rmcp, 🔎); optionally a WebAssembly host such as wasmtime; WIT for contracts; a Rust git library (gitoxide or libgit2; 🔎 check bundle and receive-pack support) for the service's clones, serving fetches and accepting pushes | — (glassbox's own code; not assessed on the Lean ladder) | build: glassbox's largest own component (`interpretation-loop.md` §1, B11) |
| Importing existing Lean | Lake (`lake` dependencies, `lake-manifest.json`), the project brought in by the client in its push (or over MCP); the service clones only public sources, if at all; a toolchain check against `lean-toolchain` | L0 | depend (`users.md` §8 item 16) |
| Python environments on both sides, aligned (`interpretation-loop.md` §1) | uv (lockfiles, inline script metadata) | — (Python side; not assessed on the Lean ladder) | depend; the only way Python is managed |
| Relational meaning in the Python runtime (levels, collections, ontologies; interpretive only, Lean wins on disagreement) | knowledgecomplex (DSG; OWL/SHACL/SPARQL behind a Python API) over rdflib, pyshacl, owlrl | — (Python side; not assessed on the Lean ladder) | candidate (`users.md` §8) |
| Numeric claims (certificates supplied at projection, checked in analysis; numeric reflections promoted to theorems) | LeanCert | L3 (young: an exception to L3's age criterion, given its health) | depend behind an interface |
| Proof-structure rendering (client side: glassbox has no UI) | Paperproof (embed); Verso / ProofWidgets for Lean-side views | L3 / L1–L2 | recommend to clients; glassbox returns the structure they render |
| Watch | Pantograph (v4.35; goal trees with coupled metavariables), verso-blueprint | L1–L3 | revisit at each toolchain bump |
| Reference implementations (blueprints, not dependencies) | LeanInteract, leanclient, PyPantograph, Kimina Lean Server; lean-lsp-mcp is the exception (below) | L3–L4 | **read, don't depend** (except lean-lsp-mcp: parity required, adopt first, `org/missions/1/mission.yaml` R-37): a checklist of what driving Lean needs and of issues to pre-empt (§13) |
| Drafting candidate Lean (projection) | the user's own assistant, any model, through the MCP server | — | **not a dependency**: brought by the user; glassbox stays model-agnostic (`interpretation-loop.md` §8) |

By runtime (`interpretation-loop.md` §1): the toolchain, Mathlib, REPL, Aesop,
Plausible, LeanCert's Lean side, Lean Beam and Loogle run in the **Lean runtime**;
the **drivers** are glassbox's own Rust code in the orchestration runtime, speaking
the REPL's, the language server's and Beam's protocols directly (they carry
projection and reflection traffic but implement neither, B9, and never run inside the
Python sandbox); the scientific
stack sits in **both Python runtimes** (the service's and the user's, aligned by uv);
the user's scripts and notebooks are on the user's side. UIs (chat tools,
IDEs, notebook front ends, Paperproof's viewer) are clients of glassbox's API, not part
of it.

glassbox's own code goes where the ecosystem is thin; the authoritative list is
`interpretation-loop.md` §3 (orchestration runtime, MCP server, Ingest loaders, projection
interface, analysis-side extraction, reflection engine, domain modules); gaps in §11. Rationale per tool: §12.

## 1. How to read this

### Maturity levels

| Level | Meaning | Default stance |
|---|---|---|
| **L0 Core** | Ships inside the Lean toolchain. Version-matched by construction. | Prefer |
| **L1 Official** | `leanprover` org (Lean FRO). Releases track Lean. | Prefer |
| **L2 Community** | `leanprover-community` org. Shared maintainership; tracks Mathlib. | Prefer |
| **L3 Established** | Third-party, older than a year, active in the last 6 months, tracks Lean releases. | Use behind an interface |
| **L4 Experimental** | Young, single-maintainer, stale, lagging, or beta by its own account. | Reference, prototype, or wrap; not load-bearing |

### Columns

- **Contrib**: number of contributors; 100 means 100 or more.
- **6-mo commits**: commits since 2026-06-30; 100 means 100 or more.
- **Lean tracking**: latest Lean version supported or tagged.
- **Verified**:
  - ✅ = run in a spike container (Lean v4.37.0, linux/arm64): spike 1 (`spikes/spike1/`, the
    toolchain components, checkers and REPL), spike 2 (`spikes/spike2/LOG.md`: Plausible,
    Aesop, Mathlib cache) or spike 4 (`spikes/spike4/LOG.md`: REPL driven from Rust, Lean Beam);
  - 🔎 = confirmed from the repository;
  - ❓ = reported, not confirmed.

### Dependency cost factors to weigh

Six things to weigh:
- version lag behind our pinned Lean;
- bus factor (how few people maintain it);
- licence: weighed as a cost, not an automatic exclusion. No licence means all rights
  reserved; the cost can sometimes be removed by asking the authors;
- whether it sits on the trust path;
- trajectory: who backs it and whether its capability is heading into core;
- backfill: what it would take to replace it if we had to move off it.

**Stance for v1** (owner, 2026-12-30): get the architecture right, don't future-proof.
Existing tools, even immature ones, are signal about what can and will be around later.

**Bet on the Lean FRO [owner, 2026-12-30]:** where the FRO ships something, glassbox
builds on it even when it is new (Lean Beam), and engineers its own code to mature
alongside it: **complement, don't compete**. Thin adapters absorb the FRO's changes;
glassbox does not build a rival to an FRO tool. Third-party tools that solved the same
problems first are **reference implementations**: read to see what glassbox needs
and to pre-empt issues, not depended on, and not copied feature for feature (§13).

## 2. Inside the Lean toolchain (L0); ✅ in v4.37.0 unless marked

Everything here is maintained by the Lean FRO and released with Lean (Apache-2.0).

| Component | What it gives glassbox | Notes |
|---|---|---|
| `lean`, `lake`, language server (`lake serve`) | elaboration, builds, goals and hovers over LSP | the base |
| InfoTrees (via the language server or REPL) | every tactic with goals before and after | raw material for directions |
| `#print axioms`, `collectAxioms` | which axioms a route rests on | an input to the audit, not a confirming step (LD1); misses trusted code (`implemented_by`, `extern`) and `partial def` (spike 5) |
| Lean's metaprogramming API: `getReducibilityStatus`, constant kinds in the environment, `implementedByAttr`, `isExtern` | each component's kind, reducibility and trusted code, for its label | ✅ spike 5, through the REPL; neither the REPL nor Lean Beam reports these natively |
| module system (`module`, `public`, `@[expose]`, `import all`) | packaging at the library boundary: unexposed bodies cannot be unfolded by module importers | ✅ spike 5; new in this toolchain; affects import (`users.md` §8 item 16) |
| `simp?`, `exact?`, `apply?`, `rw?`, `show_term` | autopilot turned into explicit, replayable steps | opening black boxes |
| `trace.*` options (e.g. `trace.Meta.Tactic.simp.rewrite`) | step-by-step logs of automation | turn-by-turn for autopilot |
| `omega`, `decide`, `simp`, `grind` | automation (black boxes unless traced) | `omega` produced opaque auxiliary lemmas in spike 1 (`spikes/spike1/`) |
| `leanexport` (lean4export 3.1.0) | NDJSON export of full kernel terms | input for route graphs; merged into core in v4.35 (the separate repo is archived) |
| `leanchecker`, `leanchecker-paranoid` | replay compiled environments through the kernel | trust ladder rung 3; formerly `lean4checker` (repo archived). Its `.olean` replay modes are never a confirming step (Lean issue 16730); `leanchecker-paranoid` crashes on 64 KiB-page arm64 hosts (Lean issue 17675: reported on 4.36.0 and 4.37.1, 4.37.0 not listed; reported fixed in 4.38.0-rc2), so paranoid checks run on 4 KiB-page hosts until a pinned toolchain is shown to have the fix |
| `nanoda_bin` 0.4.31 | an independent type checker written in Rust | trust ladder rung 4; upstream `ammkrn/nanoda_lib`. **Degraded:** 0.4.31 does not type-check recursor rules (fixed upstream in `nanoda_lib` 0.4.32, 2026-11-07; primary source: the comment of Lean issue 16730), so it is not counted as an independent check until a fixed build is pinned. Lean PR 16903 (merged 2026-11-30, in v4.38.0-rc1 and rc2) temporarily disables the bundled `lean4lean` and `nanoda` checkers |
| `lake check`, `lake comparator` | check a project or a solution against external checkers | formerly `leanprover/comparator` (repo archived) |
| `lean4lean` | the Lean kernel re-implemented in Lean | ❓ failed on some toolchain `.olean` files in a quick probe |
| `leantar` | Mathlib cache unpacker | ✅ unpacked the arm64 cache in spike 2 (§10) |
| **Lean Beam** (`lean-beam`, `lean-beam-mcp`, `beam-daemon`, LSP plugin `libbeam_Beam_LSP.so`) | speculative tactic runs at a position without editing the file (`$/lean/runAt`, `runWith`), branching handles ("failure is data"), structured goals (hypotheses and target), todo | ✅ in v4.37.0 (spike 4: `run-at` on a Mathlib file returned structured goals and failures as data). **Beta by its own account**; handles pre-stable; needs a running session owner (`lean-beam serve`). **v1: depend behind a thin adapter**, the FRO's direction for interactive work |

## 3. Foundations (L1/L2)

| Tool | Maintainer | Level | Licence | Contrib | 6-mo commits | Lean tracking | Role |
|---|---|---|---|---|---|---|---|
| Lean 4 (`leanprover/lean4`) | Lean FRO | L1 | Apache-2.0 | 100 | 100 | v4.37.1 | the trust root |
| Mathlib (`leanprover-community/mathlib4`) | community | L2 | Apache-2.0 | 100 | 100 | v4.37.1 | the base map |
| Batteries | community | L2 | Apache-2.0 | 95 | 100 | v4.37.0 | standard-library extensions |
| elan | Lean FRO | L1 | Apache-2.0 | 34 | 19 | v4.5.0 | toolchain manager |
| lean-action | Lean FRO | L1 | Apache-2.0 | 17 | 31 | v1.8.0 | GitHub Actions CI |
| Reservoir | Lean FRO | L1 | — | — | — | — | Lake package registry 🔎 |

## 4. Controllers (driving Lean from programs)

| Tool | Maintainer | Level | Licence | Contrib | 6-mo commits | Lean tracking | Verified | Notes |
|---|---|---|---|---|---|---|---|---|
| REPL (`leanprover-community/repl`) | community | L2 | Apache-2.0 | 14 | 21 | tags up to v4.38.0-rc2 | ✅ | JSON over stdio; env and proof-state ids (branch and backtrack); pickling; `allTactics`; InfoTree JSON |
| LeanInteract | individual (`augustepoiroux`) | L3 | MIT | 3 | 5 | **≤ v4.36.0-rc1** | 🔎 | Python over the REPL; crash recovery; bus factor ~1; lags Lean; **reference implementation** (§13) |
| PyPantograph | Stanford Centaur | L3 | Apache-2.0 | 12 | 11 | v4.35 | 🔎 | goal trees with metavariable coupling; its Lean core now lives at **`leanprover/Pantograph`** 🔎 (v0.3.17, Lean v4.35); **reference implementation** (§13) |
| Kimina Lean Server | Project Numina | L4 | MIT | 8 | **0** | v4.26 default | 🔎 | REPL pool for many agents; no merges since 2026-01; **reference implementation** (§13) |
| LeanDojo-v2 | LeanDojo team | L3 | MIT | 2 | 6 | — | 🔎 | repo tracing into datasets; ML-oriented |
| Lean Beam | Lean FRO | L0 (beta) | Apache-2.0 | 2 | 100 | in toolchain | ✅ | see §2 |

## 5. MCP servers

| Tool | Maintainer | Level | Licence | Contrib | 6-mo commits | Verified | Notes |
|---|---|---|---|---|---|---|---|
| lean-lsp-mcp | individual (`oOo0oOo`) | L3 | MIT | 28 | 100 | 🔎 | most mature community MCP server: goals, multi-attempt, verify, search; HTTP + auth; single-project HTTP; **reference implementation** (§13) |
| leanclient | individual (`oOo0oOo`) | L3 | MIT | 10 | 24 | 🔎 | Python LSP client under lean-lsp-mcp; **reference implementation** (§13) |
| LeanExplore | `lean-explore` org | L4 | Apache-2.0 | 3 | 100 | 🔎 | search MCP; young |
| Lean Beam MCP | Lean FRO | L0 (beta) | Apache-2.0 | — | — | ✅ | see §2 |

## 6. Structure, rendering and directions

| Tool | Maintainer | Level | Licence | Contrib | 6-mo commits | Lean tracking | Notes |
|---|---|---|---|---|---|---|---|
| ProofWidgets4 | community | L2 | Apache-2.0 | 23 | 26 | v0.0.125 | interactive panels in the Lean editor |
| Verso | Lean FRO | L1 | Apache-2.0 | 36 | 100 | v4.38.0-rc2 | literate docs checked against Lean |
| doc-gen4 | Lean FRO | L1 | Apache-2.0 | 54 | 30 | — | API docs + declaration data |
| import-graph | community | L2 | Apache-2.0 | 20 | 65 | — | module import graph (top zoom level) |
| Paperproof | `Paper-Proof` org | L3 | MIT | 6 | 61 | v3.0.0 (2026-11) | best existing visual of tactic proofs; reference for InfoTree → tree |
| jixia | `frenzymath` org | L4 | Apache-2.0 | 8 | **1** | tags **v4.28** | rich JSON extraction; version lag |
| Lean Atlas | NyxFoundation | L4 | MIT | 1 | **0** | v0.1.2 | dependency graph JSON + viewer; single contributor |
| leanblueprint | individual (Patrick Massot) | L4 | Apache-2.0 | 13 | **0** | — | human-readable blueprint precedent; no commits in a year; being superseded by verso-blueprint |
| **verso-blueprint** | Lean FRO (`leanprover`) | L1 (young) | **none yet** | — | 100+ | — | 🔎 created 2026-02; official successor to leanblueprint: informal ↔ formal linking, `sorry`/progress tracking, dependency graphs |
| LeanArchitect | individual (Thomas Zhu) | L3 | Apache-2.0 | — | active | — | 🔎 extracts a blueprint from annotations in Lean source |
| Verbose Lean 4 | individual (Patrick Massot) | L3 | Apache-2.0 | 9 | 2 | — | natural-language tactics for teaching |

## 7. Search, automation and counterexamples

| Tool | Maintainer | Level | Licence | Contrib | 6-mo commits | Lean tracking | Notes |
|---|---|---|---|---|---|---|---|
| aesop ✅ | community | L2 | Apache-2.0 | 31 | 24 | v4.37.0 | white-box best-first search (Limperg & From 2023): goal and rule-application nodes marked proven / unprovable / irrelevant; `aesop?` and traces. The natural engine for an inspectable exploration tree. Spike 2 (E7): the tree comes out as pretty-printed trace text; a structured export is custom code against internals that are not a stable API; states are overlapping flags (a node can be proven *and* irrelevant) |
| **Plausible** ✅ | community | L2 | Apache-2.0 | 13 | 23 | v4.37.0 | property-based testing: searches for **counterexamples** to a claim. Key analysis evidence, reflected for Confirm ("did I state what I meant?"). Spike 2 (E3): found n = 0 and a = 0 instantly on `Nat` / `Int` misstatements; builds with Aesop and Batteries in ~40 s, 183 MB |
| duper | community | L2 | Apache-2.0 | 11 | 35 | v4.37.0 | superposition prover |
| lean-auto | community | L2 | Apache-2.0 | 10 | 57 | v4.37.0 | bridge to external automated provers |
| LeanHammer | individual (`JOSHCLUNE`) | L3 | Apache-2.0 | 4 | 53 | v4.37.0 | premise selection + duper/lean-auto |
| LeanCopilot | LeanDojo team | L3 | MIT | 10 | 34 | v4.37.1 | LLM tactic suggestions; native binaries (arm64 ❓) |
| Loogle | Joachim Breitner (Lean FRO staff) + others | L3 | Apache-2.0 | 14 | 1 | — | search by type shape; hosted JSON API |
| LeanSearch | `frenzymath` org | L4 | Apache-2.0 | 3 | 0 | — | natural-language search; hosted service up, repo quiet |
| Lean Finder | `delta-lab-ai` org | L4 | **none** | 1 | 0 | ≤ v4.28 | no licence (all rights reserved); see §12 |

## 8. Moving between the runtimes: projection and reflection

| Tool | Maintainer | Level | Licence | Contrib | 6-mo commits | Notes |
|---|---|---|---|---|---|---|
| LeanCert | individual (`alerad`) + ~8 contributors | L3 (young, very active) | Apache-2.0 | 10 | 100 | verified interval arithmetic for `Real`; **Python SDK**; tags v4.37.1. Proposed v1 dependency (§12) |
| SciLean | individual (`lecopivo`) | L3 | Apache-2.0 | 10 | 1 | scientific computing in Lean on `Float` |
| LeanSage | individual (`oOo0oOo`) | L4 | MIT | 1 | 2 | Lean `Expr` ↔ Sage, both directions in one tool; WIP |
| DSLean | individual (`taterowney`) | L4 | **CC-BY-4.0** (not a software licence) | 1 | 3 | declarative Lean ↔ external-language translation (Avigad, Welleck et al., 2026); see §12 |
| Mathlib `polyrith` | community | retired | Apache-2.0 | — | — | Sage server shut down; open slot for a new backend; pattern reference |

**No Lean 4 ↔ SymPy tool exists** 🔎, and glassbox does not want one: projection and
reflection are distinct, directed capabilities with distinct requirements
(`interpretation-loop.md` §3, B9). Tools above that work in both directions (LeanSage,
DSLean) are references for one direction or the other, not a design to copy.
The choices are left to the mission (`users.md` §8).

**Projection (Python runtime → Lean runtime).** Interpretive: an LLM drafts candidate
Lean from the practitioner's inputs and narration (or the user builds it through
construction methods), and the Lean runtime checks it. The
Python inputs do not map onto Lean mechanically (spike 2, E2). Aids:
- *the projection interface*: typed tools, wrapping Lean-native construction methods, through which the drafter (or the user) reads the bundle
  (the live inputs, structure read off them, the narration, the active domain modules'
  vocabulary and worked projections) and submits Lean to the Lean runtime;
- *certificates from the inputs*: where a Python input computes something (a
  factorisation, a bound, a witness), Lean checks it. A proof aid, not a mapping of
  meaning; LeanCert does this for numeric bounds.

**Reflection (Lean runtime → Python runtime).** Deterministic, derived from the Lean
artefact, LLM-free (`interpretation-loop.md` B3). Candidate architectures for making
it faithful:
1. *a declared dictionary* of Lean → Python-object correspondences (sympy, numpy, graph and ontology terms) (operator by operator,
   with Lean's semantics such as truncated `Nat` subtraction and `x / 0 = 0`): the
   specification the reflection engine implements; a core dictionary for Lean's logic
   and arithmetic, extended by each domain module (`interpretation-loop.md` §4);
2. *reflection with a check*: compare the reflection with Lean's own evaluation
   (`#eval` / `decide`) on sample points, promoted to a Lean-proved round trip where
   automation closes it. This tests the reflection's faithfulness to Lean, not the
   projection. (Comparing the reflection with the practitioner's *inputs* is a
   different check: of intent, in experimentation.) Spike 2 evidence is thin: one
   grid comparison (E5), and three hand-projected Lean proofs on `Nat`/`Int` arithmetic
   without Mathlib (E5b): one `omega` round trip, one proved gap between the Lean claim
   and the intended one, one case proof;
3. *numeric reflections* labelled "cross-checked only"; promoting one to a theorem
   (via LeanCert) is a new projection, followed by analysis.

## 9. Trust ladder (what "verified" can mean)

1. Interactive check (language server / REPL / Beam).
2. `lake build` + `#print axioms`: no `sorry`, only standard axioms; a cheap pre-filter, not the audit and not a confirming
   step (LD1).
3. `leanchecker` / `leanchecker-paranoid`: kernel replay of compiled files; not a confirming step (issue 16730).
4. `lake check` with `nanoda_bin`: meant as an independent kernel re-check. **Degraded** (§2): `nanoda_bin` 0.4.31
   does not type-check recursor rules, so it does not count as an independent check until a fixed build is pinned.

**Audit floor.** No status and no audit result rests on `#print axioms` output, on `collectAxioms` or on an exit status,
alone or together. The confirming step is the export route, recorded by the library as `export_check`; `accepted` needs
the route to end without rejecting and every declaration of the level to be present in the checked export (LD1). The
route is `lake check --paranoid` or the comparator (Lean issues 17691, 17623, 17089). Issues 17691 and 17089 are reported
not to affect that route (in 17089 the export route stops it through the non-standard-axiom policy, while the kernels
themselves accept it). In 17623 the reporter did not run `lake check --paranoid`, and Lean exits 1. `leanchecker`'s
`.olean` replay modes are never a confirming step (issue 16730). Issue 17675 (`leanchecker-paranoid` on arm64 with
64 KiB pages) was reported on 4.36.0 and 4.37.1 (4.37.0 not listed) and is reported fixed in 4.38.0-rc2; paranoid
checks run on 4 KiB-page hosts until a pinned toolchain is shown to have the fix.

All four rungs are L0. A hosted service can re-check every agent's output on rung 4 without trusting its author or
drafter; rung 4 (`nanoda_bin` 0.4.31) is degraded and not independent until a fixed build is pinned (it does not
type-check recursor rules; fixed upstream in 0.4.32).

## 10. Packaging

| Item | Status |
|---|---|
| Official linux/aarch64 toolchains | ✅ v4.37.0; 🔎 v4.37.1, v4.38.0-rc2 |
| Mathlib cache on linux/arm64 | ✅ verified (spike 2, E1): `lake update` fetches it, nothing rebuilt; ~8 GB disk, 2–4 GB RAM to import |
| Official Docker image | none found 🔎. Build our own (elan + toolchain + cache, uv), as in the spike, and publish it to a container registry so repositories pin it by digest (spike 3: a local image has no registry digest). Until a release, the image travels without a registry, as an OCI archive or a reproducible build with a recorded digest |

## 11. Reading the inventory: building blocks vs gaps

**Strong building blocks (L0–L2, aligned with Lean releases):** the toolchain (export,
checkers, InfoTrees, black-box openers), Mathlib, the REPL, aesop, Plausible, Verso,
ProofWidgets, import-graph, and the trust ladder.

**Useful but costly (L3–L4):**
- Lag Lean: LeanInteract, PyPantograph, jixia.
- Depend largely on one maintainer: LeanInteract, LeanExplore, Lean Atlas, LeanSage; lean-lsp-mcp to a lesser degree (bus factor ≈ 1.5).
- Have gone quiet: Kimina, leanblueprint, LeanSearch.
- Licence costs: Lean Finder (none), DSLean (CC-BY-4.0).

Each is assessed in §12: maintainers, trajectory, backfill cost, and a v1 verdict.

**Gaps glassbox fills**, as glassbox code over L0–L2 outputs (Rust in the orchestration layer; Lean metaprogramming only
where the value clearly covers its maintenance cost; see `users.md` §6):

| Gap | Lean side (ecosystem) | glassbox side |
|---|---|---|
| Driving Lean | the REPL, the language server, Lean Beam (all Lean-implemented, language-agnostic protocols) | Rust drivers in the orchestration runtime, guided by the reference implementations (§13) |
| Route graph with scoped pins | `leanexport` + InfoTrees | parse, build, track scope, zoom |
| Projection (Python → Lean) | the Lean runtime checks drafts and certificates; LeanCert | the projection interface: typed tools, wrapping construction and import, giving the drafter or the user the bundle and taking back candidate Lean |
| Reflection (Lean → Python) | InfoTrees, `#print axioms` (an input, not a confirming step, LD1), Plausible; Lean-checked round trips | the **reflection engine** (Lean → sympy/numpy objects and typed graph content with Lean's semantics, plus what a statement attached to): a Lean metaprogram, ~130 lines for an arithmetic fragment in spike 2, growing with each operator and type (spike 2's implementation; v1's is open) |
| Domain modules (one per domain, as needed) | Mathlib definitions; domain libraries (LeanCert, SciLean) | readers for the domain's Python objects, reflection entries, drafter context, checks (`interpretation-loop.md` §4, B8) |
| Directions | `simp?`, `aesop?`, traces, `show_term` (the "by …" of a leg) | grouping steps into legs, in the user's notation |
| Schemas and techniques | theorems, tactic macros, search | catalogue and suggest in the user's terms |
| Components and labels | theorems, reducibility, module exposure; `collectAxioms` (an input, not a confirming step, LD1); the metaprogramming queries above | compute each component's label, aggregate labels up an assembly, check trusted code separately (`interpretation-loop.md` B13) |
| Counterexamples (analysis; reflected for Confirm) | Plausible | present them in the user's notation |
| Overview ↔ directions, step in / out | InfoTrees, `leanexport`, import-graph | ids linking overview and directions in API content, so clients can present linked views (`users.md` G11, P9) |
| Exploration record | REPL proof states; Lean Beam handles; Aesop trees (as trace text) | keep failed routes, replay; a structured Aesop-tree export (`users.md` P11–P13) |
| The API | — | the MCP server's tools returning the journeys' content; no UI (clients present it) |

## 12. L3–L4 assessments: maintainers, trajectory, backfill

Researched 2026-12-30 (GitHub API, papers, live HTTP checks). Backfill is the effort
to replace the capability from L0–L2 tools plus Python, if we had to move off it.

| Tool | Maintainers | Trajectory | Licence | Backfill | v1 verdict |
|---|---|---|---|---|---|
| **lean-lsp-mcp + leanclient** | Oliver Dressler (most commits) + ~10 community contributors; no institution | de facto Lean MCP server (595★, 94 forks); few dependencies; local Loogle, remote LeanSearch / Lean Finder / LeanHammer | MIT | medium (LSP client lifecycle; MCP layer) | **Parity required** (R-37): glassbox offers at least what it offers, by adopting it where mature, otherwise by its own implementation; also the checklist for driving the language server and for the axiom audit |
| **LeanCert** | Alejandro Radisic + ~8 contributors, incl. Kim Morrison (Lean FRO) | tracks Lean within the week (v4.37.1 on 2026-12-25); daily commits; Zenodo DOI; docs; `pip install leancert`; explicit trust modes | Apache-2.0 | **large** (verified interval arithmetic for transcendentals) | **Depend** for numeric claims, behind an interface. Untrusted search, trusted check: matches glassbox |
| **Loogle** | Joachim Breitner (Lean FRO) + others | hosted at loogle.lean-lang.org (effectively official); a standalone Lean binary that builds locally on any toolchain | Apache-2.0 | medium | **Depend**, run directly (CLI `--json --interactive`, built against our toolchain; index with `--index-file` in a read-only image) |
| **LeanInteract** | Auguste Poiroux (119 of 125 commits) | steady releases (v0.11.6, 2026-10); 1–2 Lean versions behind via its own REPL fork | MIT | small–medium (talk to the REPL JSON directly; we pin one toolchain, so multi-version support isn't needed) | **Reference implementation** (§13): the checklist for driving the REPL (pooling, memory recycling, crash replay); not a dependency |
| **LeanExplore** | Justin Asher (127 of 133 commits) | most active semantic search; indexes Mathlib, PhysLean and others; hosted MCP + local mode; **website returned 530 today** | Apache-2.0 | medium | **Wrap** behind glassbox's search interface, using local mode in the container |
| **Paperproof** | Evgenia Karunus (+ Anton Kovsharov historically) | v3.0.0 (2026-11) "zero install"; separate `embed` package and `getProof` API; Lean v4.25–v4.36 (one version behind our pin) | MIT | medium (InfoTree → tree is feasible; rendering and tactic semantics are the work) | **Recommend to clients** (not a glassbox dependency): glassbox returns the proof structure it renders; test outside VS Code first |
| **PyPantograph / Pantograph** | Leni Aniva (Stanford Centaur, Clark Barrett) | Lean core moved to `leanprover/Pantograph` (hosted or maintained by the FRO: unverified) | Apache-2.0 | medium (coupled metavariables) | **Watch** Pantograph (v4.35); PyPantograph is a **reference implementation** (§13). Adopt Pantograph only if v1 needs coupled-metavariable goal trees that Beam does not give |
| **verso-blueprint** | Emilio Gallego Arias (Lean FRO) | created 2026-02, very active; official replacement for leanblueprint; downstream projects porting | **none yet** | small–medium with Verso | **Watch closely** as the official informal ↔ formal linking layer; ask about the licence |
| **LeanSage** | Oliver Dressler | WIP; Lean v4.34.1; oracle mode inserts `sorry`, witness mode gives checked proofs | MIT | small–medium | **Watch**; borrow the oracle-vs-witness labelling of what was trusted |
| **Lean Atlas** | Banri Yanahama (Nyx Foundation), Akiyoshi Sannai (Kyoto) | AIPV 2026 workshop paper; v0.1.2 on Lean v4.28; dormant since May | MIT | small–medium (viewer is the bulk) | **Reference**: borrow the "Lean Compass" idea, showing users only the statements whose meaning they must review |
| **DSLean** | Tate Rowney (with Avigad, Welleck) | research artefact; Lean v4.27; no roadmap | CC-BY-4.0 (attribution OK; no patent grant; awkward with Apache/MIT) | medium | **Reference**: the design pattern for translating notation ↔ Lean |
| **jixia** | tonyxty (PKU BICMR) | LeanSearch's indexer; locked to its exact build version; ~8 versions behind | Apache-2.0 | **small** (REPL + InfoTrees + `leanexport` + LSP already cover it) | **Reference only**: lock-step cost; core overlaps |
| **LeanSearch** | PKU BICMR (Bin Dong's group) | repo quiet since January; hosted service up; used by lean-lsp-mcp | Apache-2.0 | medium | **Call remotely** from glassbox's search interface if needed; don't self-host |
| **Lean Finder** | Jialin (Mike) Lu, single committer; ICLR 2026 paper | one-time code drop; hosted service up; indexes ≤ v4.28; self-hosting needs a ≥16 GB GPU | **no LICENSE file**; README badge and model card say Apache-2.0 (ask authors) | medium (the fine-tuned model is the hard part) | **Reference** / optional remote search behind glassbox's search interface |
| **Kimina Lean Server** | Project Numina (non-profit) | no merges since 2026-01; 8 open PRs | MIT | small–medium (REPL pool; robustness is the hard part) | **Reference implementation** (§13): pooling by import header, recycling, line-number remapping |
| **leanblueprint** | Patrick Massot | no commits in 2026 | Apache-2.0 | — | **Don't use**; see verso-blueprint |

### What the ecosystem is signalling

Infrastructure is consolidating under `leanprover`:
- `lean4export` and comparator moved into core (v4.35);
- Lean Beam ships in the toolchain;
- Pantograph's core moved to `leanprover/Pantograph`;
- verso-blueprint replaces leanblueprint;
- Loogle runs on lean-lang.org under FRO staff.

**Within about a year, expect official or core-adjacent:** elaboration and process
interfaces, declaration export, type-pattern search, and informal ↔ formal linking.
So glassbox should avoid version-locked extractors and home-made server farms, and
keep adapters thin where official replacements are coming.

**Likely to stay third-party:**
- **Semantic search** (needs models and hosting; several competing, uneven health):
  put it behind one search interface glassbox owns.
- **Python-based Lean drivers and MCP servers** (lean-lsp-mcp, leanclient, LeanInteract;
  active, but each rests largely on one person): glassbox's reference implementations,
  not dependencies; glassbox drives Lean from Rust and builds on Lean Beam (§13). The exception is
  lean-lsp-mcp: glassbox reaches parity with it, adopting it first (R-37).
- **Domain libraries** (LeanCert is the healthiest): candidates for the Lean side of
  glassbox's domain modules, alongside Mathlib.
- **UX and visualisation.**

**The interpretive layer (directions, overview, reflection content in the API) is where
the ecosystem is thinnest and prototypes go dormant fastest.** That is where glassbox's
custom code is justified; rendering stays with clients. Reuse the *ideas* from Lean Atlas
(review cone) and from LeanSage and LeanCert (labelling what was trusted), not their
code.

## 13. Reference implementations: what driving Lean needs

glassbox drives Lean from Rust (owner, 2026-12-30). The Python drivers are kept as
**blueprints**: read them to see what glassbox needs and to pre-empt issues, without
covering all their features. lean-lsp-mcp is the exception: its features are covered, by
adoption or by glassbox's own implementation (R-37). Source: spike 4 (`spikes/spike4/LOG.md`), which read their code
and issue trackers and ran a Rust REPL driver and Lean Beam on Mathlib.

| Need | Where to look | Issue to pre-empt |
|---|---|---|
| Starting Lean with a heavy import once, reusing it | Kimina (`manager.py`, one REPL per import header), lean-lsp-mcp (`repl.py` header split) | Mathlib import takes seconds to a minute; remap line numbers after splitting the header off (Kimina #55) |
| Memory | LeanInteract (`server.py`: soft limit, restart with backoff), Kimina (RSS monitor) | a long-lived REPL never frees states (repl #77): recycle processes; `.olean` pages are shared, so a pool is cheap (spike 4: ~160 MB PSS per REPL) |
| Timeouts and runaways | LeanInteract, Kimina (`setsid` + `killpg`) | `#eval` loops ignore heartbeats; kill the whole process group (Kimina #22); an empty reply can mean out-of-memory (Kimina #66) |
| Bad input | spike 4 | malformed JSON wedges the REPL without exiting: send only typed, serialized commands |
| Crash recovery | LeanInteract (`sessioncache.py`, replay instead of unpickling) | pickled state can be corrupt after a crash (LeanInteract #36); failed imports can be cached as a broken header (LeanInteract #43) |
| Language-server freshness | leanclient (`aio/client.py`) | wait on `textDocument/waitForDiagnostics` with the version after each change, or goals come back empty; UTF-16 columns; crashed workers revive only on `didChange`; RPC sessions expire (~30 s) |
| Soundness of interactive checks | lean-lsp-mcp (`verify.py`) | REPL and Pantograph tactic modes have accepted wrong proofs (repl #44, Pantograph #1): every result is re-checked as a whole file (trust ladder, §9; `#print axioms` is never the audit or the re-check, LD1); classify `sorryAx`, `ofReduceBool`, `native_decide` axioms; scan for `unsafe`, `implemented_by`, `extern` |
| Concurrency | Kimina (pool), LeanInteract (file locks around builds) | pool starvation at scale (Kimina #58); lock concurrent project setup (LeanInteract #37) |
| Search | lean-lsp-mcp (Loogle local build, remote rate limits) | local Loogle indexing peaks near 13 GiB RSS; remote Loogle allows 3 requests per 30 s |

Estimated size of glassbox's Rust drivers, guided by these: REPL process manager
1.5–2k lines; language-server and Beam client 2–3k; verification ~300; protocol types
~500 (transcribed from the REPL's `JSON.lean`). Rust building blocks: `tokio::process`,
`serde`, `async-lsp`, `rmcp` (as an MCP client of `lean-beam-mcp` where useful), and
the `git` CLI (Rust git libraries lack bundles and serving).
