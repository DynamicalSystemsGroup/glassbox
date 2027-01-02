---
id: S0/WP26
title: "the first runnable slice: `glassbox status <file>` and one MCP tool `status` over Lean's own verdict"
type: T4
subsystem: S0
status: draft
approval: the ACE (S0's own work package; the gate holder for S0), on the layout and ownership calls of register lines 209 and 210; in the register
acceptance: the ACE, in ops/records/S0/WP26.yaml and the register
goals:
  - id: S0/WP26-G1
    text: >-
      a user points glassbox at a Lean file and gets the typed status of each claim (LD1: proved, open, failed, no_result),
      its floor items and Lean's messages, through a CLI `glassbox status <file>` and one standard MCP tool `status` over
      stdio, in the pinned container on linux/arm64 and linux/amd64, with one code path for the status
  - id: S0/WP26-G2
    text: >-
      the acceptance test of the package: the smoke claim `n - 1 + 1 = n` runs end to end over MCP as one chain in product
      code, carrying S0/WP7's R2 and its validation (row EXT-MCP)
non_goals:
  - "the REPL pool and any in-process form (S2 later; S0/WP4b's pool decision)"
  - "reflection, projection, routes, directions, labels beyond LD1's status, the module loader and modules, git persistence and Confirm, the worker and the Python runtime; so no back-flow path exists in this slice to test (B6 is not claimed here)"
  - "`verify` and its trust ladder: S8 owns verify-cli; this command is the status of one file, named `status`"
  - "Loogle and the client matrix (S0/WP7b, a separate package running in parallel); sessions, benchmarks and LD3 (S0/WP7c, likewise); hosted use"
  - "binding a status to the statement by type rather than by text (F14): the slice only discloses the binding (R5)"
  - "any change to LD1's text: the slice records the F12 resolution it implements and the ACE routes the change control"
  - "deferred to a later trust package: the injected-name and mktemp copy-out (F29) and mode checks; the floor kinds not on R4's closed list, and F19's blind spot for Init, Std and Lean declarations (both stated as a known hole, R4)"
deliverables:
  - {id: S0/WP26-D1, path: "docs/design/contracts/lean-status.* (v0, with its fake and fixtures) and docs/design/capability-map.yaml (the ownership notes)", serves: [S0/WP26-G1]}
  - {id: S0/WP26-D2, path: "src/lean/GlassboxStatus/ (S2's)", serves: [S0/WP26-G1]}
  - {id: S0/WP26-D3, path: "src/glassbox-lean-relay/ (S2's: the relay and the container policy)", serves: [S0/WP26-G1]}
  - {id: S0/WP26-D4, path: "src/glassbox-mcp/ (S1's: the `glassbox` binary, the CLI and the MCP tool)", serves: [S0/WP26-G1, S0/WP26-G2]}
  - {id: S0/WP26-D5, path: "tests/slice/ (the integration test and the planted-claims table)", serves: [S0/WP26-G1, S0/WP26-G2]}
  - {id: S0/WP26-D6, path: "build/ (the product image definition and the Mathlib cache procedure)", serves: [S0/WP26-G1]}
  - {id: S0/WP26-D7, path: "docs/quickstart.md", serves: [S0/WP26-G1]}
  - {id: S0/WP26-D8, path: "ops/briefs/S0/ (the unit briefs and review reports) and the record's list of each kept file's owner for handover (A6)", serves: [S0/WP26-G1]}
requirements:
  - id: S0/WP26-R1
    text: >-
      `glassbox status <file>` reports, per claim, the status, floor items and Lean's messages. The library emits the
      file-level disposition, floor items included; Rust maps only that field to an exit code and aggregates nothing.
      A `proved` claim with floor items does not give the disposition "all proved" (a distinct exit code is allowed).
      The status is a function of Lean's verdict alone (F12, F13): a Lean error on a claim reads `failed` with Lean's
      messages quoted; a missing or mismatched artefact reads `no_result` (F10)
    traces_to: [R-1, R-7, MG1, MG3]
    verified_by: "`tests/slice` over every row of the planted-claims table (R4): status, floor items, messages and exit code equal the row"
    validated_by: a reader sees what each claim rests on
  - id: S0/WP26-R2
    text: >-
      `lean-status` v0 is fixed first, as a slice of the lean-status contract (not a second status contract): a version on
      every reply; per claim the status, floor items with their LD1 kinds, Lean's messages verbatim, export_check and F09
      provenance; the F14 caption; the file-level disposition; the closed list of `no_result` causes; the request shape; a
      fake with a fixture for every plant. Units consume it through the fake. The capability map records that S1 owns the
      `glassbox` binary and its renderer, and that S1 is not a listed consumer of lean-status
    traces_to: [R-1, R-17, MG1, MG3]
    verified_by: "the library's replies validate against the schema; Rust passes a fake verdict through byte-identical"
    validated_by: the two sides build in parallel without reading each other's files
  - id: S0/WP26-R3
    text: >-
      The verdict is a leanchecker replay of the export in a fresh process the claim code never ran in (the route S0/WP25
      proved; reuse it). The status comes only from the library's own separate step, never from a stream the claim process
      holds. Generated-name detection fails loudly on a Lean version change, and the pin is recorded
    traces_to: [R-1, R-7, R-20, MG3]
    verified_by: "plants, each failing first: a forged .olean written by `elab` or `run_cmd` reads `no_result` or is rejected, never `proved`; a forged typed reply on stdout or fd 1 is ignored; the interrupt case (Lean issue 17691) reads `no_result` from the declaration-presence guard; a changed Lean version turns the name check red"
    validated_by: the trust reviewer cannot make the claim's own code produce a status
  - id: S0/WP26-R4
    text: >-
      A committed planted-claims table has one row per plant with the expected status, floor items and message text. The
      floor kinds are a closed list, one plant each: sorry, axiom, native_decide, decide +native, partial, implemented_by,
      extern, unsafe, opaque, debug.skipKernelTC, Lean.ofReduceBool, a macro-introduced axiom; plus the skeleton's plants
      (macro_rules rewrite, abbrev alias, initialize block). No floor item reads plain `proved`. The unlisted kinds and F19's
      blind spot are stated as a known hole. U1's trust review covers B13 beyond the table (row B13-beyond-planted)
    traces_to: [R-7, MG3]
    verified_by: "`tests/slice` runs every row, and a test that no floor item reads plain `proved`"
    validated_by: the table reads as the list of what the product refuses
  - id: S0/WP26-R5
    text: >-
      Every `proved` carries the machine field `binding: "as_written"` and the elaborated statement beside it, in both
      doors and in the MCP tool description, with the caption `the status is of the file's declaration as written` (F14)
    traces_to: [R-34, R-1, MG3]
    verified_by: "plants: a `macro_rules` rewrite to `True` and a prelude redefinition each show the elaborated statement beside `proved`"
    validated_by: a reader sees what was proved even when the text misleads
  - id: S0/WP26-R6
    text: >-
      The claim file is code, so the container is built by one policy that emits the only command form (F17, P2, F28),
      reused from S0/WP25's: the exact mount list (claim and cache read-only, one writable output), no home, no socket, no
      privileged mode, no-new-privileges, a non-root user, pids, memory and CPU limits, and a wall-clock timeout with a
      process-group kill before copy-out. The host asserts the exact argv before the start. Copy-out refuses symlinks,
      special files and hard links. The image has no bwrap and no Python (F15, F16, F27); the slice needs neither
    traces_to: [R-14, R-18, R-20, MG1, MG3]
    verified_by: "plants: a network attempt and a write to the root fail; an unbounded loop and an unbounded allocation read `no_result` with a fixed cause; a symlink, a special file and a hard link in the output are refused; a changed argv fails the assertion; CI on both architectures"
    validated_by: a user can run an untrusted file without risk to the host
  - id: S0/WP26-R7
    text: >-
      Faults read `no_result`, never another status. The S2 relay emits the reply-level `no_result` with a fixed cause; the
      CLI only relays it and Rust never defaults to any other status (F08). A cancel is a kill of the process group and a
      cancelled call gets no reply (F04). Each closed cause has a plant: spawn failure, timeout, cancel, malformed output,
      unknown status word, missing or mismatched artefact, declaration absent. The no-status-parse scan of F08 runs over
      `src/` in CI
    traces_to: [R-1, R-17, MG1, MG3]
    verified_by: "one plant per cause; the scan fails on a planted file that compares a status"
    validated_by: a fault never looks like a verdict
  - id: S0/WP26-R8
    text: >-
      The MCP tool `status` and the CLI share one Rust function that holds the library's JSON verbatim: the MCP payload
      bytes, the CLI's `--json` bytes and the library's bytes are equal. The path input resolves against an allowed root,
      refuses symlinks (or mounts a copied regular file), and no leading `-` can reach argv. MCP conformance runs in CI
    traces_to: [R-1, R-17, R-36, MG1]
    verified_by: "the test asserts the three byte strings equal for every row; plants: a symlink path, a path outside the root and a path starting with `-` are each refused; the conformance check"
    validated_by: a client that speaks only standard MCP gets the CLI's answer
  - id: S0/WP26-R9
    text: >-
      The smoke claim and a real Mathlib claim run end to end over MCP as one chain in product code, on both architectures
      in CI: the first run of the chain as one (closes F35)
    traces_to: [R-14, R-34, MG1, MG2]
    verified_by: "the integration test, green on both architectures on the exact commit"
    validated_by: the transcript shows which component produced each field, and that only Lean produced the status
  - id: S0/WP26-R10
    text: "Quickstart and tool words follow the glossary; the README's status line says what runs now"
    traces_to: [R-16, MG9]
    verified_by: "the vocabulary review of `docs/quickstart.md` and the tool description"
    validated_by: a reader who never saw the design reaches a verdict from the page alone
blast_zone:
  - "docs/design/contracts/lean-status.*"
  - "docs/design/capability-map.yaml (the two notes of R2)"
  - "src/lean/GlassboxStatus/**"
  - "src/glassbox-lean-relay/**"
  - "src/glassbox-mcp/**"
  - "tests/slice/**"
  - "docs/quickstart.md"
  - "README.md"
  - "build/ (the product image definition, the cache procedure, the image tag and the pins the slice needs)"
  - ".github/workflows/ (the steps for the integration test and the image build)"
  - "ops/briefs/S0/WP26-*"
factoring:
  boundaries: [B1, B7, B11, B13]
  capabilities_touched:
    - {capability: status and audit of floor items, owner: S2}
    - {capability: MCP server adapter and tool surface, owner: S1}
    - {capability: the container boundary on the host side, owner: S1}
    - {capability: the MCP conformance check in CI, owner: S1}
  contracts_consumed: [{id: lean-status, version: "0", via: fake}]
  contracts_provided: [{id: lean-status, version: "0", consumers: [S1, S7, S8]}]
  shared_file_requests:
    - "the Cargo workspace manifest and lockfile, and the MCP SDK dependency: a source crate, pre-approved, pinned exactly in Cargo.lock"
    - "the product image definition, the cache procedure and the pins in build/ (U6 produces them), and the integration-test and image-build steps in .github/workflows/"
team:
  - {role: systems-architect, units: 1, points: 5}
  - {role: lean-engineer, units: 1, points: 8}
  - {role: rust-developer, units: 2, points: 10}
  - {role: test-engineer, units: 1, points: 3}
  - {role: build-engineer, units: 1, points: 3}
  - {role: technical-writer, units: 1, points: 1}
  - {role: reviewer}
  - {role: trust-reviewer}
depends_on: [S0/WP7, S0/WP25]
---

# S0/WP26: the first runnable slice

## Purpose

The smallest slice a user can run that puts real product code in `src/` on the trust path, from the skeleton's findings
(`docs/design/skeleton-findings.md`) and the 0.1.0 plan. One file in, the typed status of each claim out, by the CLI and
by one MCP tool, from one code path. S0 builds it as the delivery vehicle under S1's and S2's ownership (R2, A6).

## Constraint, not a decision of this package

F12 (a falsified claim read `failed` in the separate process and `open` in the REPL's process) is held for the chief
engineer's M1 batch. Until then the product uses the separate process as the only status source (F13).

## Input requirements (each with its finding; what the slice takes)

- F10: the emitter carries what LD1's fields did not list; a missing or tampered artefact is `no_result` (R1).
- F11: `proved` with an axiom, `native_decide` or `partial def` reads `proved` plus the floor item (R4).
- F09: the typed reply carries provenance of Lean's part (R2).
- F14: binding by type is out; the binding is disclosed (R5).
- F17 (with F28): claim code runs at elaboration, so the container policy; copy-out refuses special files (R6).
- F15, F16, F27: no bwrap and no Python in the image; the status path runs without Lean's own sandbox, recorded.
- F04: a cancel is a kill of the process group, and a cancelled call gets no reply, as MCP says (R7).
- F03: pool keys and a REPL's cost: deferred to S0/WP4b and S2's pool.
- F05: the reflection representation: deferred to S5's reflection package.
- F24: the size of the export the reflection reads: deferred to S5's reflection package.
- F21, F22, F23: casts, blind spots and the `trivial-conclusion` flag of reflection: deferred to S5's reflection package.

## Units (points on 1, 2, 3, 5, 8; 30 in all; `unit_target` 4 h a unit)

| Unit | Role | Pts | Blast zone | What | B |
|---|---|---|---|---|---|
| U0 | systems-architect | 5 | `docs/design/contracts/lean-status.*`, the capability map notes | R2: `lean-status` v0, its schema, the fake with a fixture per plant, the tests on both sides, the two map notes | B1, B11 |
| U1 | lean-engineer | 8 | `src/lean/GlassboxStatus/`, `tests/slice/` (the table) | R3, R4, R5: the library, the leanchecker replay, the disposition, the floor kinds, the binding field, the planted-claims table; trust-reviewed | B1, B7, B13 |
| U2 | rust-developer | 5 | `src/glassbox-lean-relay/` | R6, R7: the relay, the container policy, copy-out, the fixed `no_result` causes; trust-reviewed | B1, B11, B13 |
| U3 | rust-developer | 5 | `src/glassbox-mcp/` | R1, R8: the `glassbox` binary, the CLI, the MCP tool, the path input rules, the one function; the SDK is a pre-approved source crate | B11 |
| U4 | test-engineer | 3 | `tests/slice/`, workflow step | R9: the chain on the smoke claim and a Mathlib claim, both architectures, the byte equality and the scan in CI | B1, B11 |
| U6 | build-engineer | 3 | `build/`, workflow step | the product image and Mathlib cache procedure, re-authored from what the skeleton's image proved (nothing imported from `spikes/`): base pinned by digest, Lean 4.37.0 from the pinned installer with its checksum, the cache volume read-only at run time, no Python, no bwrap, both architectures; an image-build check in CI if the pins allow it. Every binary or cache download needs the chief engineer's approval before it runs: send the exact source, version and hash to the ACE, who puts it to the chief engineer | B7 |
| U5 | technical-writer | 1 | `docs/quickstart.md`, README line | R10: the one-page quickstart, the status line, the vocabulary review | none |

Critical path: U0; then U1, U2, U3 and U6 in parallel (U1 to U3 against U0's fake); then U4, which needs them all; then
U5. Until U6 lands, U1's unit tests run on the existing spike image: a temporary, recorded dependency, not an import.
Review layers: one fresh reviewer per unit; a trust reviewer on U1 and on U2, plus one chain review at acceptance;
architecture review at package scope; no separate spikes.

## Definition of good

Every requirement met, the chain green on both architectures, every unit reviewed, and the risks below recorded.

## Definition of good enough

R1 to R5, R7 and R9 met (the planted table through both doors, the verdict and status paths, the faults, CI green on both
architectures); R6, R8 and R10 follow before acceptance.

## Definition of done

Good enough is met, no open item remains, and the ACE has accepted it by the record above. Each is one command: (1) every
row of the planted-claims table reads its status, floor items and messages through `glassbox status`; (2) the MCP
payload, the `--json` output and the library's bytes are equal; (3) a falsified claim reads `failed` with the
counterexample quoted through both doors; (4) each plant of R3 to R8 is refused or reported as the table says, shown
failing first; (5) CI is green on both architectures including the integration test; (6) `records.py check` rc 0, the
review reports are committed and the record lists each kept file's owner.

## Risks

The total (30 points) is over the 21-point default of `org/SCOPES.md` §2 rule 4, by the ACE's ruling. Every binary or
cache download waits on the chief engineer's approval. No bwrap in the image, so the status path runs without Lean's own
sandbox (F16, recorded). The integration test's build time on arm64 (the skeleton's status path cost 45 s to 8 min,
F15: budget it), the Mathlib cache volume in CI, the image's build time. Leanchecker's cost on a Mathlib claim.

## Agent's defaults

- *(default)* the crate names are `glassbox-lean-relay` and `glassbox-mcp`; the image tag and pins are those U6 produces in `build/`.

## Open decisions

None open. Ruled by the ACE (register lines 209 and 210): S2 owns the status capability and S1 the MCP adapter and the
binary; S0 builds this slice as the delivery vehicle, in the paths their modules use, and ownership passes to the S1 and
S2 PMs when they start, with no rewrite.
