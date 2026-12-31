# Software architecture review: glassbox, mission/1

**Reviewer's stance and limits.** Independent software architect; first review in this role. I read the interpretation loop, the users document (§6 and §8), mission.yaml, the S0 plan, the tools inventory (parts), and the spike logs for spikes 1–5. I skimmed MISSION.md and SCOPES.md only. I ran nothing. Findings are ranked, and each can be shown wrong by the evidence cited.

## Verdict

The trust architecture is unusually clear. B1–B13 are testable rules, and the two-status model survived spike 3's file-level test. The weaknesses are not in the principles. There are four of them:
- **Semantics sit on the wrong side of the Rust boundary.** The label and status logic has no assigned home, and Rust will end up doing it.
- **Two contracts are missing.** Nothing specifies the Rust–Python interface or the reflection IR (intermediate representation).
- **Several settled decisions contradict each other.**
- **The spikes retired the cheap risks.** The expensive ones (reflection at Mathlib scale, concurrency, module loading, the sandbox) are untouched.

## Findings, ranked

### 1. Meaning will leak into Rust through status and label computation (High)

- **Evidence.**
  - B13 and R-7 say a label is "computed from Lean and the record." That covers kind, reducibility, exposure, axioms, `implemented_by`/`extern`/`partial` classification, and aggregation up an assembly (interpretation-loop §5 B13; users.md §8 item 23, "Open: whether those lines are glassbox's sparing metaprogramming").
  - Spike 3's checker recomputes collection status in Python (about 70 lines in `glassbox_links/check.py`).
  - Spike 4 lists "`#print axioms` classification" as Rust-driver policy (4–6k lines).
  - Item 17 ("where analysis-side and reflection code runs") is still open. Only the drivers are settled as Rust.
  - R-18 requires `verify` to run "in an image with no Python", yet the only existing link checker is Python and `rebuild.sh` uses `uv`.
- **Why it matters.** The three owners of this logic would be S2 (Rust drivers), S3/S5 and S8, so a status rule could exist in three places. If Rust classifies REPL output, B11 ("never interprets content") is violated in effect. A bug in a label has the same stakes as a reflection error, because Confirm judges it (§3, "stakes are asymmetric").
- **Recommendation.** Decide before phase 1:
  - All status, label and aggregation logic lives in one Lean library (a "glassbox core" Lake package) that both S2 and S8 call. Rust relays its typed output and does not parse prose.
  - The status vocabulary is a closed enum emitted by Lean.
  - Add a contract test: planted `sorry`, `implemented_by` and `partial def` cases, with Rust unable to change the verdict.
  - Rule on collection-status recomputation and link-file parsing: if `verify` must stay Lean-and-Lake-only, move them into the same Lean library, or relax R-18 explicitly.
- **Cost.** One week of design, no extra code. It reuses Lean code the spikes already wrote.

### 2. Two central interfaces are unspecified (High)

- **Rust–Python transport.**
  - The documents say Lean results "land as live objects" in the Python runtime (§1, §2). Item 20 then says "code plus data plus lockfile, rather than pickles."
  - A live object cannot cross a process boundary, so the two statements conflict.
  - No document names the IPC mechanism, how the sandbox is supervised, or how streaming and cancellation work.
- **Reflection IR.**
  - The reflection engine is a Lean metaprogram that emits sympy text (spike 2, `Reflect.lean`).
  - The module table (§4) has Python-side "reflection entries".
  - No neutral representation is defined. Python would `eval` generated code, which sits badly with B3's "unaltered".
- **Recommendation.**
  - Define a versioned, language-neutral reflection IR (typed JSON with ids).
  - Render it to sympy and numpy objects Python-side by deterministic code.
  - Rust treats the IR as opaque.
  - Specify the Python worker as a supervised child process speaking JSON-RPC over stdio.
  - Generate the Rust and Python types from one JSON Schema source.
- **Cost.** About two weeks in phase 1 (S0/WP4 plus one trade study). This is the contract everything else depends on, so it is the best use of that time.

### 3. Settled decisions contradict each other on build versus adopt (High)

- **Evidence.**
  - users.md §6 says "do not roll our own Lean tools" and puts "maintained ecosystem tool" second in the decision rule.
  - §8 items 1 and 17 settle "Rust drives Lean directly; no Python drivers", at about 4–6k lines of Rust (spike 4).
  - R-37 says "adopt lean-lsp-mcp first". It is a Python MCP server, so adopting it means a Python Lean driver, which item 17 excludes.
  - Spike 4 noted that the toolchain already bundles `lean-beam-mcp`. No document considers wrapping it as a child.
  - Nobody tried composing lean-lsp-mcp in any spike.
- **Why it matters.** The largest custom component is the one the decision rule says to avoid. The trade study can only decide R-37, not item 1, so the tension will surface late, in the PM's scope.
- **Recommendation.** Make S0/WP11 state explicitly which question it answers. It should compare:
  - (a) Rust drivers for the REPL and Beam, with lean-lsp-mcp's tool list as a parity checklist only;
  - (b) a supervised lean-lsp-mcp or `lean-beam-mcp` child behind an adapter.
  - The comparison should include the Python process's place in the trust path (it is not on it) and its lag behind the toolchain pin (spike 4).
  - If (a) stands, record it in the custom-code ledger as the single largest entry, with the size estimate.
- **Cost.** A trade-study day and a half, plus a half-day wrapping spike to test (b).

### 4. User code and imported Lean both run arbitrary code; only the Python side is sandboxed (High)

- **Evidence.** R-20 sandboxes "user code" (Python). Lean import (J8, C8, "Lean-first") elaborates someone else's project, and `elab`, `run_cmd`, `initialize` and `#eval` execute code at import. Item 16 asks about foreign toolchains but not foreign metaprograms. Spike 4 showed that a non-terminating `#eval` hangs the REPL, malformed input wedges it, and the kill, respawn and re-import cycle takes 2–3 s.
- **Recommendation.** The Lean worker is also an untrusted-code sandbox: no network, a memory limit, a process-group kill, and an explicit statement that foreign Lean is untrusted code. Add a planted test (a malicious `initialize` that reads the filesystem or opens a socket). Because B1 and the trust ladder govern what the proofs prove, not what the host runs, this gap lies outside them.
- **Cost.** Small. It is the same mechanism as Python's (container namespace and cgroups), applied twice.

### 5. B5 and B3 are not enforceable over plain MCP (Medium–High)

- **Evidence.** B3 requires that "any client presents [reflection] without altering it." B5 requires that the Confirm is "issued by the responsible agent itself" and that "no other party" issues it. R-36 restricts glassbox to spec-only MCP across Claude, ChatGPT, Codex and an open harness. Identity is open (item 18).
- **Why it matters.** The server sees only a tool call. An assistant that drafted the claim can also call `record_confirm`, and a client may summarise a result before the user sees it. The claim "no code path differs by kind of user" (R-15) also means the server cannot distinguish them.
- **Recommendation.** State honestly what the server can guarantee, namely that each Confirm:
  - names a reflection id and artefact hash (a stale Confirm is rejected);
  - records the declared responsible agent and the client identity, both attested rather than verified;
  - is refused unless the Confirm text carries the reflection id.
  - Treat B3 as "server never alters", not "client never alters". Test how each client in the matrix renders structured content (one afternoon per client), since those results shape the content format (item 10).
  - Item 22's "Confirm pins what it judged (hash)" should move from open to decided: the links schema depends on it.
- **Cost.** About one week.

### 6. The domain-module contract spans three runtimes and no one owns the join (Medium–High)

- **Evidence.**
  - §4's table lists six hooks across expression, Ingest, projection, analysis, reflection and experimentation.
  - Item 12 is open.
  - Spike 4: REPL pools are keyed by import header, 2–4 GB each. A module's Lean library changes the header, so every module combination needs its own pool.
  - R-24 requires "adding each after the first changes nothing in the core".
- **Missing decisions.**
  - A single manifest: Python package, Lake package, drafter-context files, version, and Mathlib compatibility range.
  - Registration. In Lean, an attribute or environment extension at import is the natural choice. In Python, entry points (`importlib.metadata`). Rust should know only the manifest, not the semantics.
  - Whether a module's Python dependencies enter the published lock (R-19) without breaking alignment for users who do not use that module.
- **Recommendation.** Before phase 1's contract work, write the manifest schema and a lifecycle (discovery, version check, load into REPL header, unload). Put pool-key strategy (lazy per-module headers versus one all-modules header) in the trade study. R-40's on-paper fits will then test the real contract.
- **Cost.** About 3–4 days.

### 7. The walking skeleton does not retire the contracts' risk (Medium–High)

- **Evidence.** D-13 uses `n - 1 + 1 = n` over Nat with "minimal real components". R-22 forbids kept service code until the contracts are accepted at M1, and the contracts are "each checked against the skeleton".
- **Why it matters.** That claim never touches Mathlib, ℝ, a module hook, a git commit per pass, a Confirm, multiple sessions, or the Python worker's supervision. Contracts frozen against it will be exercised for the first time in phase 2, in the most expensive way.
- **Recommendation.** Widen the skeleton by one vertical slice: a Mathlib import with a real-number claim, one stub module hook, a session commit and fetch, a Confirm record, two sessions. Version contracts as 0.x with the existing register process, rather than freezing at M1.
- **Cost.** About a week in phase 1.

### 8. Persistence and reproducibility rest on facts spike 3 did not test (Medium)

- **Evidence.**
  - Spike 3 used small projects (about 10 s rebuild). It records "Open: Mathlib-sized dependencies", "concurrent sessions from one starting commit", bundles, authentication, and merging `links/` and `record/`.
  - It also found the image had no repository digest: "pinning by `name@sha256` needs a registry". Yet R-13 requires rebuild "in the image pinned by digest", and D-2 says publishing the image is the chief engineer's act and not needed for the release.
- **Consequences.**
  - A second machine cannot obtain a local-only image. Offer an OCI archive, or accept that the first rebuild is on the producing machine.
  - Each session clone would need its own Mathlib `.lake` (about 8 GB) unless sessions share a read-only package directory or use worktrees. This is item 8's "shared Mathlib caches", still open.
  - YAML front matter in Markdown (spike 3's format) is better done as plain YAML files for `links/` and `record/`. Both are database-like records, with derived fields regenerated rather than merged (item 22). The chief engineer already favoured YAML for inboxes, and the same reasoning applies to these two directories, since merges happen on them.
  - Foreign-toolchain behaviour (item 16) must be decided: refuse with a clear message. Supporting per-project toolchains is open-ended.
- **Recommendation.** Decide now: the shared-cache scheme, one-session-one-branch lease semantics, the Confirm hash pin, and "refuse a mismatched toolchain". Defer bundles, authentication and LFS.
- **Cost.** Mostly decision effort (about 3 days), plus one spike (Mathlib rebuild, two sessions sharing `.lake`).

### 9. Performance claims rest on narrow measurements (Medium)

- **Evidence.**
  - Spike 4's latencies come from tiny proofs on one REPL (`ring` in 0.2 s, imports 4.5–13 s).
  - Beam was probed once. The REPL and Beam together were never measured under R-14's 8 GB budget.
  - Inventory §13 notes local Loogle indexing "peaks near 13 GiB RSS", which does not fit an 8 GB machine.
  - Spike 2's `import Mathlib` was 4.1 GB.
- **Recommendation.**
  - Use a prebuilt or remote Loogle on small machines.
  - Pool strategy: one warm REPL per header, with Beam sharing the `.olean` pages (PSS was about 160 MB per REPL).
  - Add a phase-1 benchmark: a realistic optimization claim (Mathlib real analysis, with `nlinarith` and `aesop`), cold and warm, with REPL and Beam concurrent and peak RSS recorded.
- **Cost.** One day.

### 10. Decomposition follows the PM structure, not the deployables (Medium)

- **Evidence.**
  - The S1–S10 list (mission.yaml `subsystems`) splits "reflection engine" (S5), "labels" (S2) and "routes and legs" (S3), yet the spikes show these as one Lean metaprogram library, one toolchain-bump unit.
  - Build units are really Rust crates, a Python package, a Lean package, and the image.
- **Recommendation.** Keep S1–S10 for the PMs. Add to the capability map (S0/WP4) a build-unit column, so each Lean, Rust and Python package has exactly one owner. Without it, R-27's "one owning subsystem per capability" can still produce three owners of one Lake package.
- **Cost.** Under a day.

### 11. Smaller items

- **WebAssembly.** The orchestration runtime "WebAssembly where it helps" (§1) adds a fourth execution model with no concrete case. Remove it from phase 1 and revisit only if a trade study finds a concrete case.
- **MCP surface.** About 20 tools are proposed (item 6). Tool descriptions consume client context and clients choose among tools. Group them behind fewer verbs, or measure assistants' tool selection (TC-4 could cover this). Bundles over MCP as base64 need a size cap.
- **Contract formats.** MCP already uses JSON Schema; settle on it. WIT is only needed if WebAssembly is adopted.
- **Concurrency and U3.** R-23 says local single-user, while U3 (swarms) needs many sessions. Item 8 should be answered with a stated maximum, not left open.
- **Pin discipline.** Spike 4 noted the Python drivers lag the toolchain pin. The same lag will affect `rmcp`, `async-lsp` and Beam, so the maintenance roles (D-14) need that watch.

## What the spikes did not retire

- Reflection beyond a toy fragment. Spike 2 covered +, −, ×, ^, ÷ over ℕ and ℤ in about 130 lines. ℝ, sums, matrices, derivatives and module types are untested, and this is the largest custom item.
- Leg grouping. Spike 1 handled a few tiny proofs. Spike 2 found no tool that yields legs.
- Concurrent sessions and Beam under load.
- Foreign Lean (the module system, malicious metaprograms, toolchain mismatch).
- Any adoption of lean-lsp-mcp.
- How the target clients render structured MCP content.
- Rust–Python IPC and the Python sandbox.

## Decide before phase 1 versus later

**Before the contracts (S0/WP4 and WP11..n):**
- the Lean-core library owning status and labels (finding 1);
- the reflection IR and the Rust–Python transport (2);
- the build versus adopt question (3);
- the sandbox scope (4);
- what B3 and B5 can guarantee, and the Confirm hash pin (5);
- the module manifest and loading lifecycle (6);
- the walking skeleton's width (7);
- the shared-cache scheme, session lease and toolchain policy (8).

**Later:** bundles, git authentication, LFS, hosting, WebAssembly, RDF representation (item 13), per-module Lean namespace naming (item 14), and session-branch cleanup.

## Files

- `docs/interpretation-loop.md` (§1, §3–§5)
- `docs/users.md` (§6, §8 items 1, 12, 16, 17, 20, 22, 23)
- `org/missions/1/mission.yaml` (R-13, R-18, R-20, R-22, R-24, R-36, R-37; D-13)
- `spikes/spike2/LOG.md`, `spike3/LOG.md`, `spike4/LOG.md`, `spike5/LOG.md`
- `ops/work-packages/S0/plan.yaml` (WP4, WP7, WP11..n)
