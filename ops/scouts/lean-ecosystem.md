# Beat: the Lean 4 ecosystem

Kept by the standing scout on this beat (`.claude/agents/scout.md`, `org/PROTOCOL.md` §10). Brought up to date at the
`watch` cadence in `ops/limits.yaml`. Starts from `docs/tools-inventory.md` as of the mission merge.

## Where things stand

The full ecosystem survey (S0/WP5-R1) has not run yet. The one thing read so far is the DIR-37 brief (below): the
related public Lean work of the repository's published author. Its answer in one line: the named repository is a
small 2022 prototype with no theorems, not a dependency; a reference for one idea at most; a collaborator question
belongs to a later, different repository (the author's `doc-verification-bridge`), not to this one.

## DIR-37: the repository's published author's related public Lean work (read 2026-12-31)

Proposal to the chief engineer, not a decision. Everything below was read on public pages (`gh api` GET requests
and shallow clones into a scratch folder outside the repository); nothing was built, run, imported or executed, and
no Lake, Lean, elan or uv command was run on third-party code. No one was contacted. Each source below was read on
2026-12-31. The statements were read before any README.

Sources (all read 2026-12-31):
- Repository named in DIR-37: https://github.com/NicolasRouquette/dimensional-calculus.lean4 (master at
  `6c8cbdc97a7063fbe0cb5624b0307e128a327e82`; the files src/lean4/Arith.lean and src/lean4/Main.lean of that repository, `lakefile.lean`,
  `lean-toolchain`, `README.md`).
- The owner's repository list, read as a list of names, dates and licences:
  https://github.com/NicolasRouquette?tab=repositories (via `gh api users/NicolasRouquette/repos`).
- Read at statement level: https://github.com/NicolasRouquette/doc-verification-bridge (main at
  `2d1b6fe5b5a5dc0c091198092e0036b6dc86b49f`), https://github.com/NicolasRouquette/oml.lean4 (`a60689536837a52fe21595d79877063f28ec7cfc`),
  https://github.com/NicolasRouquette/wip-graph-theory (`5a64daba4d715d268e7d872d58b6ec6abc7e0da3`).
- Listed only: the other Lean repositories under the owner (see the coverage row).
- One outside pointer, read at file-list and header level only, not the owner's work:
  https://github.com/leanprover-community/physlib (`Physlib/Units/`).

### (1) What it states and proves

`dimensional-calculus.lean4` states and proves nothing. `grep` for `theorem`, `lemma`, `axiom` and `sorry` over its
two Lean files finds none (0 in `Arith.lean`, 0 in `Main.lean`). It is a program, not a development of theorems.
What the Lean files define (namespace `DimensionalAnalysis`, file src/lean4/Arith.lean of that repository, 243 lines):
- `inductive DCalc` with constructors `symbol : String -> DCalc`, `mul`, `div`, `power : DCalc -> Lean.Rat -> DCalc`:
  the syntax of dimensional expressions, with a `dcalc` syntax category and the term notation `` `[DCalc| length / time ] ``.
- `inductive DCalcExpr`, `abbrev DCalcFactors := HashMap String Lean.Rat` (a dimension as base symbols with rational
  exponents), and `DCalcExpr.applyMul`, `applyDiv`, `applyPow` (multiply, divide and raise factor maps; zero exponents
  are removed).
- `def convert : DCalc -> DCalcExpr` and `def simplify : DCalcExpr -> DCalcFactors`.
- `structure Context` (`base : HashSet String`, `derived : HashMap String DCalcFactors`), `inductive ContextOrError`,
  `Context.mkContext`, `addBase`, `addDerivation` (error on a duplicate symbol or an undefined symbol), and
  `Context.reduce`: a derived quantity reduced to base dimensions.
- `applyDiv` and `Context.substitute` are `partial def` (the source carries `-- TODO: remove partial using
  well-founded recursion`), so even termination is not established.
src/lean4/Main.lean of that repository builds an ISQ context (`isq`) from base quantities and derivations (`area`, `velocity`,
`force`, `pressure`, `power`, with comments citing ISO 80000-3 and -4 clauses) and prints results with `#eval`. The
expected outputs are comments (`-- force=(some [(length, 1), (mass, 1), (time, -2)])`), not theorems. Three `#eval`
lines exercise error cases. The only checking is evaluation: no `example`, no `#guard`, no proof that the
simplifier is correct, that the rational exponents form a group, or that reduction is well defined.
The README (4 lines) says only that the calculus is "intended to provide support for dimensional analysis of systems
of quantities modeled using this metrology vocabulary", pointing at https://github.com/NicolasRouquette/metrology-vocabularies
(a fork of an OML vocabulary set, not Lean).

### (2) How mature it is

- Age and activity: created 2022-01-24, last push 2022-07-27 (commit "lean4 updates"); 15 commits on `master`
  in that window, none since: about 4.5 years idle at the date read. One merged pull request (#1, 2022-01-29), 0
  open issues, 0 stars, 0 forks, no releases, no tags. Branches: `master`, `hash` (1 commit ahead, 4 behind),
  `use-binary-heap`.
- Tests: none beyond `#eval` in `Main.lean`.
- Toolchain: `lean-toolchain` holds `leanprover/lean4:nightly` (no date), stored as UTF-16 with a byte-order mark,
  which is not the plain-text form the toolchain tooling expects. There is no `lake-manifest.json`, no Mathlib
  dependency: the code uses `Lean.Rat`, `Std.Data.HashMap` with `find?` and the lakefile attribute
  `@[defaultTarget]`, all 2022-era interfaces. On paper against glassbox's pin (`build/pins.md`, `lean-toolchain`:
  `leanprover/lean4:v4.37.0`, with Mathlib moving with it): a gap of four and a half years of Lean; it would not build
  unchanged (these interfaces have likely moved or been removed since 2022), a reading from the code, not a build.
- CI: no `.github` directory, no workflows, 0 workflow runs (page: https://github.com/NicolasRouquette/dimensional-calculus.lean4/actions, read 2026-12-31; the API returns `total_count` 0). Its
  published CI results therefore say nothing about whether it builds. A build on the pinned toolchain would settle
  only this one question; the scout recommends none, since point (1) already settles that there is nothing to
  depend on. (A build is a separate step for the ACE's approval, not done.)
- Maturity verdict: an abandoned prototype.

### (3) Licence

None. The repository has no `LICENSE` file and the licence endpoint answers 404 (`license: null`); under the default
rules that is all rights reserved, so the code cannot be copied or depended on without the author's permission. It is
not compatible on its face with glassbox's Apache-2.0 home (`org/missions/1/MISSION.md`). Licences of the related work:
`doc-verification-bridge`: a `LICENSE` file headed "Copyright (c) 2026 California Institute of Technology", with a
BSD-style three-clause body and then the lines "APACHE LICENSE, VERSION 2.0 ... SPDX short identifier: Apache-2.0"; GitHub
reports `NOASSERTION`, so it is ambiguous, and a reader needs a clarification before relying on it. `wip-graph-theory`:
Apache-2.0. `oml.lean4`: none. The forks carry their upstream licences (Apache-2.0, MIT).

### (4) How it relates to glassbox

- Claims: glassbox's claims are Lean statements checked by Lean, and the model drafts, never asserts. This repository
  asserts no claim: it is an evaluator whose answers are trusted by running it, exactly the class of thing glassbox's
  rule ("Lean is the only source of mathematical truth") does not accept as evidence. It could inspire a user-facing
  dimension-check helper in a claim, but as it stands it proves nothing about dimensions.
- Units and dimensions: the idea (dimensions as a finitely supported map from base symbols to rational exponents, a
  context of derived quantities reduced to base ones) is sound and small, and is the structure a scientist's or
  engineer's units check needs. It is not in glassbox's module list: the module contract, the basic-maths test module
  (set theory, algebra, geometry) and the optimization, dynamical systems and topology modules name no units module.
  Units would arise as a cross-cutting need in optimization and dynamical-systems claims (an equation whose two sides
  must have the same dimension), which is a finding for the module contract's owners, not an action for this scout.
- Mathlib coverage: as read on 2026-12-31 from the Mathlib file tree (https://github.com/leanprover-community/mathlib4),
  no physical-dimension or unit-system library turns up (the `Units` files are ring-theoretic units; the `Dimension`
  files are algebraic dimensions). The physics-facing library in the community is Physlib
  (https://github.com/leanprover-community/physlib, Apache-2.0, pushed 2026-12-31), whose file list has a `Physlib/Units/`
  folder (`Dimension.lean`, `UnitSystem.lean`, `ISQBridge.lean`, `WithDim/`, `Basic.lean` with lemmas such as
  `dimScale_transitive` over `LTMCTUnitChoices`). Read at file-name and header level only; it is not in
  `docs/tools-inventory.md`, and it is far more relevant to "units for scientists and engineers" than the repository named
  in DIR-37. The owner has a fork of it, 0 commits ahead of upstream: a fork only, none of the owner's work.
- The owner's other Lean work, read at statement level:
  - `doc-verification-bridge` (created 2026-01-12, active: last push 2026-12-24, 200 commits,
    5 stars, 1 fork, version branches `v4.28.0` to `v4.30.0`, toolchain `v4.37.1` in its package, its lakefile names
    `v4.37.0`, depends on doc-gen4 and Cli, neither the owner's). It classifies the declarations of a Lean project:
    `inductive TheoremKind` (`computationalProperty`, `mathematicalProperty`, `bridgingProperty`, `soundnessProperty`,
    `completenessProperty`), `inductive BridgingDirection` (`sound`, `complete`, `iff`), `inductive CoverageStatus`
    (`complete`, `axiomDependent`, `partialCoverage`, `unverified`, `specOnly`, `notApplicable`), and `structure
    TheoremData` with fields `assumes`, `proves`, `validates`, `dependsOn`, `axiomDeps`, `hasSorry`; attributes
    `@[api_type]`, `@[api_def]`, `@[api_theorem]`, `@[api_lemma]`; two executables (`unified-doc`, `unified-dep-table`)
    that combine doc-gen4 output with a verification-coverage report. This is a tool for the question "what does this
    theorem assume, prove, validate and depend on", which is near glassbox's axiom audit and its "both statuses at every
    level" reading of a claim. It is a wrapper around Lean's own environment, not a proof engine, and its
    classification is partly heuristic ("auto mode" infers `assumes`, `proves`, `validates`), so it would be a reader's
    aid, never evidence. Its only Lean tests are smoke tests of the auxiliary-name filter (`DependencyAnalysisTests`).
    CI (https://github.com/NicolasRouquette/doc-verification-bridge/actions, read 2026-12-31; e.g. CodeQL run https://github.com/NicolasRouquette/doc-verification-bridge/actions/runs/51667151574): the published runs are daily scheduled "Update Documentation" runs that are cancelled or pending on a self-hosted
    runner, and CodeQL analysis of the workflow files (success, 2026-12-24 and 2026-12-29); no workflow builds the Lean
    code on push. So the CI pages do not show that it builds, either.
  - `wip-graph-theory` (created 2025-12-05, last push 2026-01-19, Lean `v4.26.0-rc2`, 2 open dependency-bump issues, no
    workflow runs, https://github.com/NicolasRouquette/wip-graph-theory/actions read 2026-12-31): Quiver-path lemmas with the results assumed as three `axiom` declarations
    (`quiver_simple_path_bound`, `quiver_exists_simple_subpath`, `quiver_shortest_path_bound`). It says it was written with an AI
    assistant. Relevant to glassbox only as an example of a proof resting on declared axioms, exactly what an axiom audit
    must show.
  - `oml.lean4` (2022-12 to 2023-01, Lean nightly 2022-12, depends on std4): experiments specifying the Ontological
    Modeling Language as Lean `structure` and `class` hierarchies (`Ontology`, `Vocabulary`, `Description`, `Member`, ...),
    with a few small `theorem`s on `supertype` transitivity in scratch files. Experiments on object-oriented encoding;
    nothing for glassbox.
  - `PL1580` (2026-08, 8 KB, Lean `v4.33.0`) and the older `digraphs` (2020) and `YatimaGraphLib` (2022): not related.
  - Forks of `verso`, `doc-gen4`, `MCMC`, `TorchLean`, `lean4-parser`: listed only; `MCMC` is 2 commits ahead
    of its parent and 112 behind, the rest have no commits of the owner's.

### (5) Dependency, reference or possible collaborator

A proposal, for the chief engineer to accept or not.
- `dimensional-calculus.lean4`: neither a dependency nor a collaborator. Reason: no theorems, no licence, no
  maintenance since 2022, the wrong toolchain, and the units question has a live, Apache-2.0, Mathlib-based home in
  Physlib. At most a reference for the small idea (dimension as a rational-exponent map with a derived-quantity context).
  What would change the answer: the author adds a licence and ports it to current Lean with proved laws (the exponent map
  forms an abelian group; `reduce` is total and well defined); or the author, or anyone, confirms an intent to build the
  units calculus on top of Physlib.
- `doc-verification-bridge`: a reference now, and a candidate to evaluate as a reader's aid (not a dependency of the
  kernel of trust) for the axiom and coverage audit. Reasons: same toolchain line as glassbox (`v4.37.x`), active, its
  categories match what glassbox shows a scientist; but a licence text that is ambiguous, a heuristic classifier, and no
  build in its CI. A possible collaborator only in the sense that its author works on the same question in public, from a
  different side: no contact is proposed by this scout, and a contact is the chief engineer's act. What would change the
  answer: a licence clarification; a trial by the ACE-approved build (clone at the pinned toolchain, build, run the
  classifier on a glassbox module) showing its output is stable and matches Lean's `#print axioms`; or glassbox choosing
  to use doc-gen4 for its own documentation (an open trade-study question).
- Physlib: not the owner's, but the answer to the units question; proposed to the ACE as an addition to
  `docs/tools-inventory.md`, which the ACE alone edits by a logged call. A `Physlib.Units` trial build is recommended,
  not done.

Read by: (left for its reader; see the `Read by` cell in `## What changed`)

## Coverage

What each pass looked at and what it did not, so a beat that found nothing differs from one that did not look
(OD-27).

| Date | Pass | Looked at, by what means | Not looked at | Next pass starts from |
|---|---|---|---|---|
| 2026-12-31 | DIR-37 brief (S0/WP5-U2), the first Lean brief: the survey (R1) has not run | Read only (GitHub REST GET requests and shallow clones into a scratch folder outside the repository; nothing built or run). Read fully: the Lean files, README, lakefile, `lean-toolchain`, repository metadata, commits, issues, pulls, branches, tags, releases, workflow runs of `dimensional-calculus.lean4`. Read at statement level (declaration names and doc comments, `README`, licence, manifest, workflows, run list): `doc-verification-bridge`, `wip-graph-theory`, `oml.lean4`. Read as a list of names, dates and licences: the owner's 40-odd public repositories. Read at file-list and header level: `Physlib/Units/` of the community Physlib, and the Mathlib file tree, for unit or dimension files | The bodies of the proofs and the tactic code of the three repositories read at statement level; the `doc-verification-bridge` paper folder, `Experiments` package and its `pages` branch; the `hash` and `use-binary-heap` branches of the named repository; `PL1580`, `digraphs`, `YatimaGraphLib` (listed, 8 to 17 KB, not opened beyond the file list and toolchain); the forks `verso`, `doc-gen4`, `MCMC`, `TorchLean`, `lean4-parser`, `physlib`, `ClassFieldTheory` (listed and compared with upstream, not read); `metrology-vocabularies` (not Lean); the owner's non-Lean repositories; the Lean Zulip threads cited in the READMEs; issue and pull threads of the forks; no build, run or Lake or Lean command on any of it; no contact | The R1 survey; a `Physlib.Units` read of its statements (`Dimension`, `UnitSystem`, `ISQBridge`) and a trial in a scout folder, on the ACE's approval; the licence question on `doc-verification-bridge`; the ACE's decision on the Physlib inventory row |

## What changed

| Date | What | Matters to | Tried? | Read by |
|---|---|---|---|---|
| 2026-12-31 | DIR-37 finding read (section above): `dimensional-calculus.lean4` is a 2022 prototype, no theorems, no licence, not a dependency; a `doc-verification-bridge` reference; Physlib `Units/` found as the community units library, not yet in `docs/tools-inventory.md`. Trigger check (R6): the studies checked are every file under the folder docs/design/trades (the folder does not exist at this date) and `ops/trades/` (one file: `limits-2026-12-31-window-1.md`, whose reversal conditions concern the window's limits, counts and time boxes, not any Lean tool). No trigger touched. | the chief engineer's DIR-37 question; a possible addition to `docs/tools-inventory.md` (ACE, logged call); the module contract's owners (units as a cross-cutting need, a note, not a finding against any requirement) | no: read only, by the brief's bounds; a trial build of Physlib or `doc-verification-bridge` is recommended for the ACE's approval, not done | |

## Next to look at

- The R1 survey of the ecosystem.
- Physlib `Units` (statements, and whether it builds on the pinned toolchain) and the `doc-verification-bridge`
  licence, both for the ACE to decide.
