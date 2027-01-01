# Beat: the Lean 4 ecosystem

Kept by the standing scout on this beat (`.claude/agents/scout.md`, `org/PROTOCOL.md` §10). Brought up to date at the
`watch` cadence in `ops/limits.yaml`. Starts from `docs/tools-inventory.md` as of the mission merge.

## Where things stand

The first survey ran on 2026-12-31 (S0/WP5-U1, tables below, every row with its public source read that day). The
ecosystem today: Lean v4.37.1 is the newest stable release (2026-12-17) and v4.38.0-rc2 the newest pre-release
(2026-12-19), with Mathlib, the REPL, doc-gen4, verso and LeanArchitect already on the rc2 line; glassbox's pin
(`lean-toolchain`, v4.37.0) is one patch behind and stays valid, because the REPL has a v4.37.0 tag and none for
v4.37.1. Nothing was released between the inventory's date (2026-12-30) and this survey, so the inventory's figures
hold. Four things the inventory does not yet say matter to decisions: (1) the MCP specification has a new stable
revision, 2026-07-28, which drops the initialise handshake and sessions, and two of the four clients in the matrix below and the
MCP Rust SDK already speak it; (2) the v4.38.0-rc2 notes *temporarily* stop bundling the two independent checkers
(`nanoda_bin`, `lean4lean`) with release toolchains, which is rung 4 of the trust ladder; they are disabled until they
have caught up with the kernel renovation (Lean issue 14977), so rung 4 is paused, not gone. The same notes make
`collectAxioms` throw by default for imported declarations whose bodies are not loaded under the module system (PR
17137; a parameter `onUnresolved` takes `.interactive` or `.ignore`), while `#print axioms` runs `lake collect-axioms`; (3) Loogle's repository pins Lean v4.30.0-rc1 and has had no push since 2026-07-09; (4)
Lean Beam's own release v0.2.0 validates only Lean 4.34 to 4.36, while the toolchain bundles it (the bundled build
is what the pin uses). No recorded reversal trigger has fired (trigger check below); three findings are marked to
the register. The DIR-37 brief (below) answers in one line: the named repository is a small 2022 prototype with no
theorems, not a dependency; a reference for one idea at most; a collaborator question belongs to a later, different
repository (the author's `doc-verification-bridge`), not to this one.

## First survey (S0/WP5-R1), read 2026-12-31

Method: read-only GET requests to public pages (the GitHub REST API for releases, tags, licences, lean-toolchain
files and READMEs; project documentation pages); nothing built, installed or run. "Since the inventory" means since
`docs/tools-inventory.md` (as of 2026-12-30); where the inventory already held the fact, the cell says "as inventory".
Repository handles are the public owner names. The API reported pushes up to 2027-01-01 (UTC) on busy repositories.

| Item | Current version or date | Maintainer; licence | Changed since the inventory | Touches | Source (read 2026-12-31) |
|---|---|---|---|---|---|
| Lean | stable v4.37.1 (2026-12-17); pre-release v4.38.0-rc2 (2026-12-19); no v4.38.0 yet | Lean FRO (`leanprover/lean4`); Apache-2.0 | no release since 2026-12-30. Not in the inventory: the v4.38.0-rc2 notes unbundle `lean4lean` and `nanoda` checkers from release toolchains (`lake check --paranoid` no longer runs them), make `collectAxioms` throw by default for imported declarations whose bodies are not loaded under the module system, drop axiom data from `.olean` files (`#print axioms` in a `module` then runs `lake collect-axioms`), and make theorems opaque to the kernel | the toolchain pin and its bump; trust ladder rung 4 and the axiom audit (inventory §2, §9; spike 5); R-21 | https://github.com/leanprover/lean4/releases ; https://lean-lang.org/doc/reference/latest/releases/v4.38.0/ |
| Mathlib | `master` on `leanprover/lean4:v4.38.0-rc2`; tags v4.37.1 (release 2026-12-18), v4.38.0-rc2 (release 2026-12-19) | `leanprover-community`; Apache-2.0 | as inventory (tracks Lean within days); not looked at: its changelog or deprecations | the pin (Mathlib moves with Lean); module contract and domain modules | https://github.com/leanprover-community/mathlib4/tags ; its `lean-toolchain` on `master` |
| the REPL | tags up to v4.38.0-rc2; newest 4.37 tag is v4.37.0 (no v4.37.1 tag); no GitHub releases, tags only; last push 2026-12-19 | `leanprover-community/repl`; Apache-2.0 | as inventory | the pin rule ("newest patch with an upstream REPL tag", `build/pins.md`): still v4.37.0; the Rust REPL driver | https://github.com/leanprover-community/repl/tags |
| Lean Beam | repo `leanprover/lean-beam`: v0.2.0 (pre-release, 2026-10-27), last push 2026-12-29; bundled in the toolchain (the v4.37.0 notes list two bundled-Beam updates); `main` on `lean4:v4.38.0-rc1`; its STATUS page says "experimental beta" | Lean FRO org; Apache-2.0; two contributors, one with 527 commits | as inventory on beta status. Not in the inventory: the v0.2.0 notes name supported Lean lines 4.34 to 4.36 (validated 4.34.1, 4.35.0, 4.36.0-rc1) for the standalone release; the bundled build in v4.37.x is a different artefact and was not tested here. Its MCP server speaks MCP 2026-07-28 and 2025-11-25 (its MCP reference page) | R-37 driver study (latency, restart, version lag on the pinned toolchain); the thin adapter; spike 4 | https://github.com/leanprover/lean-beam ; its STATUS and MCP pages (in the repository's docs folder); release v0.2.0 |
| the language server | part of `lean4` (v4.37.1 stable, v4.38.0-rc2): the rc2 notes fix a crash on a truncated worker message, cancel kernel checking after an unchanged body, and reuse failed-tactic results | Lean FRO; Apache-2.0 | as inventory; the rc2 changes are improvements, none breaking a protocol (from the notes, not tried) | language-server driver; R-37 | https://lean-lang.org/doc/reference/latest/releases/v4.38.0/ |
| Lake | part of `lean4`, same version; v4.38.0-rc2 adds `--sandbox` (`LAKE_SANDBOX=1`), a macOS sandbox for `lake check`, external comparer support in `lake comparator`, and no longer bundles `nanoda`/`lean4lean` | Lean FRO; Apache-2.0 | see the Lean row | import of existing Lean (inventory §0); trust ladder rung 4 | same release notes |
| Loogle | no tags; last commit 2026-07-09; `lean-toolchain` of `master` is `lean4:v4.30.0-rc1` (last bumped 2026-04-06); 21 open issues; the hosted service answered HTTP 200 | `nomeata/loogle` (a personal account; the inventory names a Lean FRO staff author); Apache-2.0 | not in the inventory: the repository has not followed Lean since April (seven minor versions behind the pin). Whether it builds on v4.37.0 is **not tried** (it would need a build, not done here) | inventory §12 verdict "depend, run directly, built against our toolchain"; library search | https://github.com/nomeata/loogle ; https://loogle.lean-lang.org/ |
| doc-gen4 | tags v4.38.0-rc2, v4.38.0-rc1, v4.37.1, v4.37.0; last push 2026-12-19; `master` on rc2 | Lean FRO org (`leanprover/doc-gen4`); Apache-2.0 | as inventory (now has a tag for every Lean release) | open trade-study question on documentation; `doc-verification-bridge` (DIR-37) | https://github.com/leanprover/doc-gen4/tags |
| Verso | tags v4.38.0-rc2 (release 2026-12-19), v4.38.0-rc1, v4.37.0; last push 2026-12-31 | Lean FRO org (`leanprover/verso`); Apache-2.0 | as inventory | proof-structure rendering (inventory §0) | https://github.com/leanprover/verso/releases |
| verso-blueprint | no tags; created 2026-02-22; last push 2027-01-01 UTC (active); `lean-toolchain` v4.37.1; the file list has no LICENSE and the API reports none | Lean FRO org (`leanprover/verso-blueprint`); **no licence file** | as inventory (still "none yet") | the inventory's "ask about the licence" item; blueprint and progress views | https://github.com/leanprover/verso-blueprint |
| lean-lsp-mcp | v0.33.0 (2026-11-03), also the last push; releases roughly monthly since 2026-07; 598 stars, 15 open issues; depends on `leanclient>=0.13.2` and the Python MCP SDK pinned at `mcp[cli]==2.2.0`; README names stdio, streamable-http and sse transports and does not say which MCP revision it speaks | `oOo0oOo`; MIT | as inventory; quiet for two months since 2026-11-03 (not a trigger; noted) | R-37 parity measured against a pinned version; the driver study | https://github.com/oOo0oOo/lean-lsp-mcp/releases ; its `pyproject.toml` and README |
| leanclient | v0.13.2 (2026-08-19), last push the same day | `oOo0oOo`; MIT | as inventory | language-server freshness checklist (inventory §13) | https://github.com/oOo0oOo/leanclient/releases |
| LeanInteract | v0.11.6 (2026-10-18), last push the same day | `augustepoiroux`; MIT | as inventory | reference for the REPL driver (§13) | https://github.com/augustepoiroux/LeanInteract/releases |
| Pantograph and PyPantograph | Pantograph (`leanprover/Pantograph`): tag v0.3.17, last push 2026-11-15, `lean-toolchain` v4.35.0, no GitHub releases; PyPantograph: v0.3.15 (2026-04-26), last push 2026-10-30 | Pantograph under `leanprover` (its maintainer is not stated on the pages read); PyPantograph under `stanford-centaur`; Apache-2.0 both | as inventory (two minor versions behind the pin) | the inventory's "watch" line and the "adopt only if coupled metavariables are needed" condition | https://github.com/leanprover/Pantograph ; https://github.com/stanford-centaur/PyPantograph |
| Kimina Lean Server | no release or tag; last push 2026-01-11 | `project-numina`; MIT | as inventory (quiet) | reference for REPL pooling (§13) | https://github.com/project-numina/kimina-lean-server |
| LeanExplore | tag v1.2.1; last push 2026-12-28; now under the `lean-explore` organisation | `lean-explore`; Apache-2.0 | the repository moved from a personal to an organisation path (the old path redirects); the hosted site's status (530 on 2026-12-30 per the inventory) **not looked at** | search behind glassbox's interface | https://github.com/lean-explore/lean-explore |
| LeanDojo-v2 | v1.0.10 (2026-12-17) | `lean-dojo`; MIT | inventory listed it without a version | none (ML-oriented; reference only) | https://github.com/lean-dojo/LeanDojo-v2 |
| LeanCert and Paperproof (tags read, nothing else) | LeanCert: tag and release 4.37.1 (2026-12-25), last push 2026-12-25; Paperproof: v3.0.0 (2026-11-23), last push 2026-11-24 | `alerad` (Apache-2.0); `Paper-Proof` org (MIT) | as inventory | numeric claims (LeanCert on the pinned line); rendering for clients | https://github.com/alerad/leancert ; https://github.com/Paper-Proof/paperproof |
| lean4-skills | v4.12.0 (2026-11-08), last push the same day; created 2025-10-17; 535 stars; a skill and workflow pack for coding agents (prove, review, golf, axiom checking), for several hosts | `cameronfreer`; MIT | not in the inventory | the drafter's side (a user's own assistant brings its own skills; glassbox stays model-agnostic); a reference for an axiom-check workflow | https://github.com/cameronfreer/lean4-skills |
| LeanArchitect | tags v4.38.0-rc2 (2026-12-19), v4.38.0-rc1, v4.37.0; `master` on rc2; 101 stars | `hanwenzhu`; Apache-2.0 | as inventory; tracks Lean within a day | blueprint extraction; verso-blueprint overlap | https://github.com/hanwenzhu/LeanArchitect |
| Astrolabe | `Xinze-Li-Moqian/Astrolabe` v0.1.9 (2026-01-19), last push 2026-03-30; its README says it is an unmaintained early prototype and points to a successor at `factorin-dev/Astrolabe` (the API answers 404 for that path: private, moved or not yet public); 3D dependency-graph visualiser, Lean 4 `.ilean` parsing | `Xinze-Li-Moqian`; Apache-2.0 | not in the inventory. The scope names "Astrolabe" without a repository: this is the only Lean-related one a name search found, **to be confirmed** | module import and dependency views (a client-side concern; same class as Lean Atlas) | https://github.com/Xinze-Li-Moqian/Astrolabe |
| rmcp (the MCP Rust SDK) | rmcp v3.17.1 (2026-12-28), v3.17.0 (2026-12-22); `rust-version` 1.88; the README says it implements MCP 2026-07-28 and stays compatible with 2025-11-25 and earlier | the `modelcontextprotocol` organisation; `Cargo.toml` says Apache-2.0, but GitHub reports no single licence because the `LICENSE` text describes a transition from MIT to Apache-2.0 (older contributions may still be MIT) | the inventory names rmcp without a version or licence; major version 3 and the licence wording are new to it | Rust MCP server and client (R-36, inventory §0, §13); R-21 (every new dependency from a trade study) | https://github.com/modelcontextprotocol/rust-sdk ; its `Cargo.toml`, `CHANGELOG.md`, `LICENSE` |
| the MCP specification | stable 2026-07-28 (released 2026-07-28); previous 2025-11-25; the repository's `draft` also exists | the `modelcontextprotocol` organisation; the repository licence reads as a transition to Apache-2.0 for new specification text, CC-BY-4.0 for documentation, MIT for older contributions not yet relicensed | not in the inventory. 2026-07-28 is a breaking revision: no `initialize` handshake and no sessions (each request carries its version and client capabilities in `_meta`), a required `server/discover`, `subscriptions/listen` replacing GET and subscribe, tasks moved to an extension, a multi round-trip pattern instead of server-initiated requests, SSE resumability removed | R-36 ("the version pinned with the toolchain"; no client- or vendor-specific extension); the conformance check in CI; every client row below | https://github.com/modelcontextprotocol/modelcontextprotocol/releases ; the changelog page of the 2026-07-28 revision in that repository |

Rows: 23, one per item the scope lists (Lean, Lake and the language server each have their own row; the other
drivers and MCP servers one row each, LeanCert with Paperproof and Pantograph with PyPantograph sharing a row).
Not looked at, of the inventory's other tools: see the coverage row.

### MCP support of the clients in R-36's matrix (read 2026-12-31)

The only rows of this file that name a model vendor, as R-36 names them. Each row is from the client's own public
documentation, not from a run.

| Client | Transports it supports | MCP revision | What a glassbox server needs from it; caveats | Source (read 2026-12-31) |
|---|---|---|---|---|
| Claude (Claude Code) | remote HTTP (`streamable-http` accepted as an alias), SSE (deprecated), local stdio, WebSocket; OAuth; claude.ai connectors can be used from it | from v2.1.323 it connects only through a client runtime built on the TypeScript MCP SDK 2.x that supports revision 2026-07-28: it asks each server whether it supports it, uses it when it does, and otherwise connects with the earlier handshake; an environment variable forces the earlier handshake | a local stdio server works directly; `MCP_PROTOCOL_NEGOTIATION` and `MCP_SDK_GENERATION` change the behaviour, so setup guides must pin what they tested. Claude Desktop and claude.ai as clients: **not looked at** | https://code.claude.com/docs/en/mcp |
| ChatGPT | remote servers: streamable HTTP at a public HTTPS endpoint (custom MCP server added under Plugins, subject to workspace permissions), or a private server through **Secure MCP Tunnel** (an outbound-only `tunnel-client` run near the server, which forwards to a stdio or HTTP server; needs a Platform API key and a tunnel id). The ChatGPT desktop app also takes stdio and streamable HTTP through the same host configuration as Codex | not stated on the pages read: **cannot tell** whether 2026-07-28 is spoken | the client reaches only remote servers on the web: the R-36 "test-only bridge" clause applies, and a vendor tunnel now exists as an alternative to a self-made bridge (it is an outward path tied to an account and a key, so it stays a decision for the chief engineer, as R-36 already says). Local-MCP plugin submission is limited to approved partners (not needed for own use; stated on the desktop-only submission page) | https://developers.openai.com/plugins/deploy/connect-chatgpt.md ; https://developers.openai.com/plugins/deploy/desktop-only.md ; https://developers.openai.com/api/docs/guides/secure-mcp-tunnels.md ; https://developers.openai.com/codex/mcp |
| Codex (CLI, IDE extension, desktop app) | local stdio and streamable HTTP, configured in `config.toml` (`mcp_servers`, global or project-scoped for trusted projects) or by `codex mcp add`; bearer token and OAuth (client metadata documents, dynamic registration) | not stated: the page says Codex reads the `instructions` field returned at initialisation, so it uses the initialise handshake; whether it speaks 2026-07-28 is **cannot tell** | a local stdio server works; glassbox's server must keep answering the handshake for it | https://developers.openai.com/codex/mcp |
| a third-party model in an open harness: OpenCode (MIT, `anomalyco/opencode`, v2.7.0 of 2026-12-29), with any provider's model, including local ones through its provider list (Ollama, a custom endpoint) | local stdio (`type: local`) and remote streamable HTTP (`type: remote`); OAuth on by default for remote | probes each server for 2026-07-28 by default and falls back to the classic handshake; a per-server `protocol` field takes `auto`, `legacy` or `2026-07-28` | the model is the user's choice, so the row tests the harness, not one model; the model used in a matrix run would be named in that run. Other open harnesses: **not looked at** | https://opencode.ai/docs/mcp-servers/ ; https://opencode.ai/docs/providers/ ; https://github.com/anomalyco/opencode |

Rows: 4.

What the two tables say together for R-36: the three vendor clients named by the mission all reach a local stdio
server (rows 1 and 3, and row 2 through its desktop app), and the web client of row 2 does not except through a tunnel or
bridge. The two clients that document revision 2026-07-28 both fall back to the initialise handshake, and the Rust SDK
implements both, so a server built on `rmcp` 3.x can stay compatible with all four rows today; which revision the
toolchain-matching pin should name is a question for the conformance study, not decided here.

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
| 2026-12-31 | first survey (S0/WP5-U1), started by the brief (R1), not by the cadence or an event: the survey tables above and the trigger check below | Read only (GitHub REST GET requests and public documentation pages, one request at a time, each source in its row). Read at release, tag, licence, toolchain-file and README or STATUS level: Lean, Mathlib, the REPL, Lean Beam, Loogle, doc-gen4, Verso, verso-blueprint, lean-lsp-mcp, leanclient, LeanInteract, Pantograph, PyPantograph, Kimina, LeanExplore, LeanDojo-v2, LeanCert, Paperproof, lean4-skills, LeanArchitect, Astrolabe, rmcp, the MCP specification. Read at changelog level: the v4.38.0 release notes (Lean, Lake, language server), the MCP 2026-07-28 changelog, Lean Beam's v0.2.0 notes and MCP and STATUS pages. Read at the client documentation level: the four clients of the matrix (each one's MCP, connect and tunnel pages, as listed in its row) | Not looked at: the issue and pull lists of every repository; CI results of any repository; Mathlib's changelog and deprecations; the v4.37.1 and older release notes; the contents of the MCP specification beyond its changelog (authorization, tasks extension); Reservoir, elan, lean-action, Batteries, Aesop, Plausible, ProofWidgets, import-graph, duper, lean-auto, LeanHammer, LeanCopilot, LeanSearch, Lean Finder, SciLean, LeanSage, DSLean, jixia, Lean Atlas, leanblueprint, Verbose Lean 4 (the inventory's other rows, not in R1's list); the hosted LeanExplore site; other products of the matrix rows' vendors as clients (desktop and web variants not named in the rows); other open harnesses; the client matrix rows' supported MCP revision (not stated on the pages); whether Loogle builds on the pinned toolchain; any build or run of anything; no contact | The first cadence pass (the next daily interval): first the v4.38.0 stable release if it appears (Lean, Mathlib, REPL tag v4.37.1 or v4.38.0, Lean Beam's bundled build), then the inventory's other rows not read today, the issue trackers of the drivers and Lean Beam, and the MCP revisions of the client matrix rows 2 and 3; plus the items in "Next to look at" |

## Events that start a pass

The watch runs on the `watch` cadence in `ops/limits.yaml` and on events as well (DIR-39; S0/WP5-R9). The route:
whoever sees or needs an event posts a line to the office's inbox or to the channel (`ops/logs/channel.jsonl`) naming
the beat and the event, and S0's delivery PM dispatches the scout of that beat at once, not at the next interval. The
cadence is the backstop. Events:

1. A new upstream release of a tool the beat names, seen by anyone. Upstream releases cannot be detected without
   polling, so the cadence is their detection and this event is the shortcut when someone else notices first.
2. A scope, contract, requirement or trade study is about to rest on an untried assumption about a tool, and its PM or
   the office asks a scout to try it (`.claude/agents/scout.md`). The standing scout of the beat it concerns runs the
   try under the `LOG.md` rule, so it never needs a third place; that scout's cadence pass yields to it and is taken
   after it, and the coverage row says so.
3. A trade study records a new reversal trigger (a change to a file under the design-trades folder or `ops/trades/`,
   which the delivery PM sees in the merge and dispatches on); it is checked against the beat file at once.
4. A finding in a pass touches a trigger, which starts a narrower try of what the reading could not settle.
5. A new competing or adjacent tool, a public incident or an issue form appears (the user and market evidence beat).
6. Named by the ACE's logged call on the toolchain pin (register line 120): Lean v4.38 stable ships. It starts a pass
   on the Lean beat at once, a new-release event (1) with the pin decision attached (the pin stays on v4.37.0 until
   the bundled independent checkers are back and a bump is decided).
7. Named by the same call and the reviewer's read of the shipped archive: a fixed nanoda build is pinned. Check the
   archive and the binary then (an event on the Lean beat, a fired trigger for rung 4 of the trust ladder).

Order the scout takes them in: a fired trigger first (events 3 and 4), then an asked try (event 2), then a new release
or, on the user-evidence beat, a new tool, incident or issue form (events 1 and 5), then the cadence pass. A PM or the
office may name another event by a line in the beat file.

## What changed

| Date | What | Matters to | Tried? | Read by |
|---|---|---|---|---|
| 2026-12-31 | DIR-37 finding read (section above): `dimensional-calculus.lean4` is a 2022 prototype, no theorems, no licence, not a dependency; a `doc-verification-bridge` reference; Physlib `Units/` found as the community units library, not yet in `docs/tools-inventory.md`. Trigger check (R6): the studies checked are every file under the folder docs/design/trades (the folder does not exist at this date) and `ops/trades/` (one file: `limits-2026-12-31-window-1.md`, whose reversal conditions concern the window's limits, counts and time boxes, not any Lean tool). No trigger touched. | the chief engineer's DIR-37 question; a possible addition to `docs/tools-inventory.md` (ACE, logged call); the module contract's owners (units as a cross-cutting need, a note, not a finding against any requirement) | no: read only, by the brief's bounds; a trial build of Physlib or `doc-verification-bridge` is recommended for the ACE's approval, not done | |
| 2026-12-31 | **F1, to the register.** The v4.38.0-rc2 notes *temporarily* stop bundling the `nanoda` and `lean4lean` checkers with release toolchains (Lean PR 16903, merged 2026-11-30); `lake check --paranoid` and `lake comparator --paranoid` no longer run them, and they stay disabled until they have caught up with the kernel renovation (issue 14977, the open meta issue on the kernel logic renovation). Other checkers (`leanchecker-paranoid`, con-leche, con-ron) stay. The pin is v4.37.0, so nothing breaks today; a bump to v4.38.x would pause trust-ladder rung 4 as the inventory describes it, until the checkers return (paused, not gone) | the toolchain bump; inventory §2 (`nanoda_bin` row) and §9 rung 4; the trust model | no: read from the release notes; not tried (the pinned toolchain is unaffected, a v4.38 try is a later step). Trigger check below: no recorded trigger names it | |
| 2026-12-31 | **F2, to the register.** MCP 2026-07-28 is a breaking revision of the protocol (no `initialize`, no sessions, `server/discover`, tasks as an extension). Matrix rows 1 and 4 and `rmcp` 3.x speak it with a fallback to the earlier handshake; Lean Beam's MCP server speaks both; matrix rows 2 and 3: not stated | R-36 (which revision "the version pinned with the toolchain" names; no client-specific extension); the MCP conformance check in CI (S1); the server's design | no: read from specification and documentation; a conformance try of a glassbox-owned server against both revisions is the thin try to offer (not done: no glassbox MCP server exists yet) | |
| 2026-12-31 | **F3, to the register.** In v4.38.0-rc2, `collectAxioms` throws by default when a constant depends on imported declarations whose bodies are not loaded under the module system (PR 17137; its `onUnresolved` parameter takes `.interactive`, to collect them through Lake, or `.ignore`), while `#print axioms` is unchanged in form but runs `lake collect-axioms` under the module system; axiom data leaves the `.olean` files; `#eval` no longer detects `sorry` in imported proofs | the axiom audit (inventory §2, §9 rung 2; spike 5 found `#print axioms` misses trusted code); the audit's cost per claim on a bump | no: read only | |
| 2026-12-31 | F4. Loogle's repository pins Lean v4.30.0-rc1 (last bump 2026-04-06, last commit 2026-07-09); the hosted service answers. The inventory's "built against our toolchain" verdict is unverified on v4.37.0 | inventory §12 Loogle verdict; the search interface | no: a build is a separate step; recommended as a glassbox-container try (pinned linux/arm64, Loogle on v4.37.0, Mathlib cache only) for the ACE to approve | |
| 2026-12-31 | F5. Lean Beam's release v0.2.0 (experimental beta) validates Lean 4.34 to 4.36 only, and the repository's `main` is on v4.38.0-rc1; the toolchain bundles a Beam build (v4.37.0 notes). Which build a pinned v4.37.0 toolchain carries, and its protocol surface, is what spike 4 exercised | R-37 wrapping spike (version lag on the pinned toolchain); the adapter | no: read only; spike 4 (`spikes/spike4/LOG.md`) already ran the bundled build | |
| 2026-12-31 | F6. The matrix's row 2 vendor offers a tunnel (Secure MCP Tunnel) that lets its web client reach a private stdio or HTTP server from an outbound `tunnel-client`; it needs an API key | R-36's test-only bridge for remote-only clients (an outward act, the chief engineer's yes); the client matrix setup guides | no: read only | |
| 2026-12-31 | **Proposed to the ACE (a logged call would make any of them; the scout edits no inventory):** add rows for the MCP specification (stable 2026-07-28, previous 2025-11-25) and `rmcp` (v3.17.1, Apache-2.0 in its `Cargo.toml`, licence wording to be read by someone who can judge it); a note on F1 in §2 and §9; a note on F4 under Loogle; Physlib (already proposed under DIR-37); lean4-skills and Astrolabe (prototype, unmaintained, successor not found) as reference rows | `docs/tools-inventory.md` | no | |
| 2026-12-31 | **ACE decisions recorded (register line 120; logged call on branch `ace/pin-audit-floor`, commit f1df5dc), done in the second U1 commit.** (a) Pin: stay on v4.37.0 (`lean-toolchain`, line 1), because v4.38 is a pre-release and disables the bundled checkers; "v4.38 stable ships" is added as an event in the events section of both beat files. (b) `docs/tools-inventory.md` edited by that call and nothing else: `nanoda_bin` 0.4.31 marked degraded (no recursor-rule type-check, fixed in `nanoda_lib` 0.4.32 of 2026-11-07, source: the comment of Lean issue 16730; not counted as an independent check until a fixed build is pinned), PR 16903 noted, the audit floor (issues 17691, 17623, 17089; the export route is the confirming step; `leanchecker`'s `.olean` modes never are, issue 16730) and the arm64 note (issue 17675, open) added in §2 and §9. The scout took these from the PM's message and did not re-read the issues (not looked at), except PR 16903, whose title and merge date were read on 2026-12-31 | the pin; trust ladder rungs 3 and 4; the audit | no | |
| 2026-12-31 | **Verified by reading (ACE item c): the pinned v4.37.0 toolchain does bundle `nanoda` and `lean4lean`.** Read on 2026-12-31 from the v4.37.0 tag's sources: Lake's check command lists its bundled kernels as `lean4lean` (executable `lean4lean`, `--import`) and `nanoda` (executable `nanoda_bin`) in Lake's check command source (the `CLI` folder of Lake in the `lean4` repository), and the tag's CI build workflow builds both; at v4.38.0-rc1 the same file carries a comment that they are disabled until caught up with the kernel renovation; PR 16903 merged 2026-11-30, after the v4.37 release candidate of 2026-11-18. This scout did not read the archives. The tag's source lists both; the shipped linux/arm64 archive's file list contains both binaries (read by a reviewer from the zip's central directory of `lean-4.37.0-linux_aarch64.zip` by a ranged GET, no download, no unpack, nothing run, on 2027-01-01): `bin/` holds `nanoda_bin`, `lean4lean`, `leanchecker`, `leanchecker-paranoid`, `con-leche`, `con-ron`, `leanexport` and `lean-beam-mcp`. The v4.37.0 CMake pin of `nanoda_lib` is commit 8de7e0c (2026-10-29), `Cargo.toml` version 0.4.31, behind the upstream fix (0.4.32). Not run, so the shipped binary's version and behaviour are not checked; the ACE did not approve a try. The inventory's earlier "run in a spike container" mark for `nanoda_bin` (spike 1) is the run evidence for linux/arm64. Trigger: a fixed nanoda build is pinned, then check the archive and the binary (see the events section) | the pin; trust ladder rung 4 | no | |
| 2026-12-31 | A note on numbers: PR numbers in the v4.38.0 release notes are at the end of the previous line in the page's text, which is how the scout's first reading mis-attributed some; PRs 16903 and 17137 were checked against their GitHub pull pages; 14977 is an issue, not a pull request, cited as the release notes and the PM's message give it (not opened) | none | no | |

An empty `Read by` cell means no reader has recorded a read in its own record yet (`org/PROTOCOL.md`: the reader
records the read; the scout copies the line here at the next pass or on the event).

## Trigger check, 2026-12-31 (S0/WP5-R6)

Studies checked: every file under `ops/trades/` at this date, which is one (`limits-2026-12-31-window-1.md`), and every
file under the design-trades folder, which does not exist at this date (no trade study under the decision rule is
recorded yet). `ls` agrees. The scout keeps no copy of a trigger: each row names the clause by its item number in the
study. The limits study's clauses are about the organisation's own measurements (the worklog, the register, gate
times), not about any Lean tool, so an outside finding cannot fire them. One phrasing for the beats: result "cannot
tell", evidence "reason: internal measurement, held by the delivery PM; no outside finding touches it"; a clause no
finding concerns is "not touched".

| Study, clause | Result | Evidence |
|---|---|---|
| limits study, item 1 (hours-per-point guess reverses above 0.55 or if late-written units understate the cycle) | cannot tell | reason: internal measurement, held by the delivery PM; no outside finding touches it |
| limits study, item 2 (step-back unit count: reverse if a window closes under 20 units while the daily trigger fires) | cannot tell | reason: internal measurement, held by the delivery PM; no outside finding touches it |
| limits study, item 3 (gate latency: reverse if window 2's median is above 1 h) | cannot tell | reason: internal measurement, held by the delivery PM; no outside finding touches it |
| limits study, item 4 (unit target: reverse if the long units prove to be 3 to 5 point units) | cannot tell | reason: internal measurement, held by the delivery PM; no outside finding touches it |
| limits study, item 5 (work-package cap: reverse if two more packages hit 21 with costly splits) | cannot tell | reason: internal measurement, held by the delivery PM; no outside finding touches it |
| limits study, item 6 (merge-lock TTL: reverse if a lock is reclaimed while its holder is live) | cannot tell | reason: internal measurement, held by the delivery PM; no outside finding touches it |
| limits study, item 7 (token guide stays null) | not touched | no finding concerns spend |
| limits study, item 8 (the chief engineer's attention is the nearest constraint) | not touched | no finding concerns it |

The inventory records conditions as well, and the scope's default is to check those where it records one:

| Where recorded | Condition | Result | Evidence |
|---|---|---|---|
| inventory §0 and §12, Pantograph | "adopt Pantograph only if v1 needs coupled-metavariable goal trees that Beam does not give"; "revisit at each toolchain bump" | not fired | no such need is recorded; Pantograph's `lean-toolchain` is v4.35.0, two minor versions behind the pin; no toolchain bump has happened (pin v4.37.0, unchanged) |
| inventory §12, verso-blueprint | "ask about the licence"; "watch closely" | not fired (unchanged) | repository has no licence file and the API reports none, read 2026-12-31; created 2026-02-22; no tags |
| inventory §12 and R-37, lean-lsp-mcp | "glassbox's own implementation is allowed if the tool proves too immature" | not fired | v0.33.0 of 2026-11-03, MIT, 598 stars, dependencies pinned; two quiet months are noted, not a trigger |
| inventory §2, Lean Beam | "beta by its own account; depend behind a thin adapter" | not fired | STATUS page still says experimental beta; v0.2.0 is a pre-release; pre-stable compatibility policy exists |
| inventory §12, Loogle | "depend, run directly, built against our toolchain" | cannot tell | repository pinned to v4.30.0-rc1 since April; whether it builds on v4.37.0 needs a build (F4) |
| inventory §9, trust ladder rung 4 (`nanoda_bin`) | rung 4 rests on the bundled independent checker | cannot tell (touched on a future bump) | v4.38.0-rc2 notes temporarily unbundle it (until it catches up with the kernel renovation); the pinned v4.37.0 still carries it (F1: in the tag's source, and in the shipped linux/arm64 archive's file list as read by a reviewer; never run by the scout); no recorded trigger names the bump, so the delivery PM should decide whether the risk register carries one |
| rung 4, recorded by the ACE's pin call (register line 120) and the reviewer's read | a fixed nanoda build is pinned: check the archive and the binary then | not fired | the v4.37.0 CMake pin of `nanoda_lib` is commit 8de7e0c (2026-10-29), version 0.4.31, behind the upstream fix 0.4.32; no fixed build is pinned |
| inventory §12, LeanExplore | "wrap behind the search interface, local mode" (website returned 530 on 2026-12-30) | cannot tell | the site was not looked at today; the repository is active (push 2026-12-28) |
| `build/pins.md`, Lean toolchain | "the newest patch with an upstream REPL tag" | not fired | REPL tags: v4.37.0 yes, v4.37.1 no, so the pin v4.37.0 is still the newest patch with a tag |

F1, F2 and F3 are marked to the register (S0's delivery PM writes `ops/risks.yaml`); none touches a recorded
trigger, so none needs the ACE's inbox as a fired trigger, but F1 and F2 matter to decisions (the toolchain bump;
R-36's pinned revision) and go to the gate PM as changes that matter, with this note that no trigger is named.

## Next to look at

- The v4.38.0 stable release when it lands (F1 to F3 against the final notes); the REPL tag for it.
- The inventory's rows not read on 2026-12-31 (see the coverage row), the issue trackers of Lean Beam, lean-lsp-mcp and
  the REPL, and the MCP revision of matrix rows 2 and 3.
- Two thin tries that reading cannot settle, for the ACE to approve or decline: Loogle on v4.37.0 (F4), and a
  conformance probe of a glassbox-owned MCP server against both revisions once one exists (F2).
- Physlib `Units` (statements, and whether it builds on the pinned toolchain) and the `doc-verification-bridge`
  licence, both for the ACE to decide.
