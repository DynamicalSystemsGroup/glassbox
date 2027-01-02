---
id: S0/WP26
title: "the first runnable slice: `glassbox verify` and one MCP tool `status` over Lean's own verdict"
type: T4
subsystem: S0
status: draft
approval: the ACE (S0's own work package; the gate holder for S0); in the register
acceptance: the ACE, in ops/records/S0/WP26.yaml and the register
goals:
  - id: S0/WP26-G1
    text: >-
      a user points glassbox at a Lean file and gets the typed status of each claim (LD1: proved, open, failed, no_result),
      its floor items and Lean's messages, through a CLI `glassbox verify <file>` and one standard MCP tool `status` over
      stdio, in the pinned container on linux/arm64 and linux/amd64, with one code path for the status
  - id: S0/WP26-G2
    text: >-
      the acceptance test of the package: the smoke claim `n - 1 + 1 = n` runs end to end over MCP as one chain in product
      code, carrying S0/WP7's R2 and its validation (row EXT-MCP), and B6's round trip where the slice reaches it
non_goals:
  - "the REPL pool and any in-process form (S2 later; S0/WP4b's pool decision)"
  - "reflection, projection, routes, directions, labels beyond LD1's status, the module loader and modules, git persistence and Confirm, the worker and the Python runtime: so B6's round trip (reflection out, a new expression back through projection) is NOT reached; the slice shows only that the status path takes nothing from a reflected object"
  - "`verify`'s full trust ladder: this `verify` is the status of one file"
  - "Loogle and the client matrix (S0/WP7b, a separate package running in parallel); sessions, benchmarks and LD3 (S0/WP7c, likewise); hosted use"
  - "binding a status to the statement by type rather than by text (F14): the output says `the status is of the file's declaration as written`"
  - "any change to LD1's text: the slice records the F12 resolution it implements and the ACE routes the change control"
deliverables:
  - {id: S0/WP26-D1, path: src/lean/, serves: [S0/WP26-G1]}
  - {id: S0/WP26-D2, path: src/glassbox-cli/, serves: [S0/WP26-G1, S0/WP26-G2]}
  - {id: S0/WP26-D3, path: tests/slice/, serves: [S0/WP26-G1, S0/WP26-G2]}
  - {id: S0/WP26-D4, path: docs/quickstart.md, serves: [S0/WP26-G1]}
  - {id: S0/WP26-D6, path: build/ (the product image definition and the Mathlib cache procedure), serves: [S0/WP26-G1]}
  - {id: S0/WP26-D5, path: ops/briefs/S0/ (the unit briefs and review reports), serves: [S0/WP26-G1]}
requirements:
  - id: S0/WP26-R1
    text: >-
      `glassbox verify` reports, for each claim of a file, the status, the floor items and Lean's messages, and exits
      non-zero unless every claim is `proved`. The status is a function of Lean's verdict on the claim alone (F12, F13): a
      Lean error on a claim reads `failed` with Lean's messages quoted; a missing or tampered artefact reads `no_result` (F10)
    traces_to: [R-1, R-7, MG1, MG3]
    verified_by: "`tests/slice` run over each planted claim: its status, floor items and messages equal the table's and the exit code is right"
    validated_by: a reader sees what each claim rests on
  - id: S0/WP26-R2
    text: >-
      The MCP tool `status` returns the same typed status and floor items as the CLI, byte for byte, for the same file
      (one code path); a falsified claim reads `failed` with Lean's counterexample quoted through both doors; Rust holds
      no meaning and maps no status (F08)
    traces_to: [R-1, R-17, R-36, MG1, MG3]
    verified_by: "the integration test compares both doors' JSON on every planted claim; the MCP conformance check runs in CI"
    validated_by: a client that speaks only standard MCP gets the same answer as the CLI
  - id: S0/WP26-R3
    text: >-
      Each planted attack is refused or reported as the table says, shown failing first: a `macro_rules` rewrite, an
      `abbrev` alias, an `initialize` block, an `axiom` claim, a symlink or special file in the output (F28). Beyond these,
      U1's trust review covers B13 beyond the planted kinds (row B13-beyond-planted)
    traces_to: [R-7, R-20, MG3]
    verified_by: "each plant run before and after the change, both outputs pasted"
    validated_by: the trust reviewer finds no floor kind that reads plain `proved`
  - id: S0/WP26-R4
    text: >-
      The claim file is code: it runs in the pinned container with no network, a read-only root and dropped capabilities,
      the container built by a policy that emits the only command form and never from caller flags (F17, P2 of the
      register, F28). The image has no bwrap and no Python (F15, F16, F27); the slice needs neither
    traces_to: [R-14, R-18, R-20, MG1, MG3]
    verified_by: "a planted network attempt and a planted write to the root both fail inside the run; CI on both architectures"
    validated_by: a user can run an untrusted file without risk to the host
  - id: S0/WP26-R5
    text: >-
      The smoke claim runs end to end over MCP as one chain in product code, on both architectures in CI, with a real
      Mathlib claim beside it; this is the first run of the chain as one (closes F35)
    traces_to: [R-14, R-34, MG1, MG2]
    verified_by: "the integration test in CI, green on both architectures on the exact commit"
    validated_by: the run's transcript shows which component produced each field, and that only Lean produced the status
  - id: S0/WP26-R6
    text: >-
      Quickstart and output words follow the glossary; the README's status line says what runs now
    traces_to: [R-16, MG9]
    verified_by: "the vocabulary review of `docs/quickstart.md` and the tool description"
    validated_by: a reader who never saw the design reaches a verdict from the page alone
blast_zone:
  - "src/lean/**"
  - "src/glassbox-cli/**"
  - "tests/slice/**"
  - "docs/quickstart.md"
  - "README.md"
  - "build/ (the product image definition, the cache procedure, the image tag and the pins the slice needs)"
  - ".github/workflows/ (the steps for the integration test and the image build)"
  - "ops/briefs/S0/WP26-*"
factoring:
  boundaries: [B1, B3, B6, B7, B11, B13]
  capabilities_touched:
    - {capability: status and audit of floor items, owner: S2}
    - {capability: MCP server adapter and tool surface, owner: S1}
    - {capability: the container boundary on the host side, owner: S1}
    - {capability: the MCP conformance check in CI, owner: S1}
  contracts_consumed: []
  contracts_provided: []
  shared_file_requests:
    - "the Cargo workspace manifest and lockfile, and the MCP SDK crate dependency (needs the PM's fetch approval before use)"
    - "the product image definition, the cache procedure and the pins in build/ (U6 produces them), and the integration-test and image-build steps in .github/workflows/"
team:
  - {role: lean-engineer, units: 1, points: 5}
  - {role: rust-developer, units: 2, points: 6}
  - {role: test-engineer, units: 1, points: 3}
  - {role: technical-writer, units: 1, points: 1}
  - {role: build-engineer, units: 1, points: 3}
  - {role: reviewer}
  - {role: trust-reviewer}
depends_on: [S0/WP7]
---

# S0/WP26: the first runnable slice

## Purpose

The smallest slice a user can run that puts real product code in `src/` on the trust path, taken from the skeleton's
findings (`docs/design/skeleton-findings.md`) and the 0.1.0 plan. One file in, the typed status of each claim out, by
the CLI and by one MCP tool, from one code path.

## Constraint, not a decision of this package

F12 (a falsified claim read `failed` in the separate process and `open` in the REPL's process) is held for the chief
engineer's M1 batch. Until then the product uses the separate process as the only status source (F13).

## Input requirements (each with its finding; what the slice takes)

- F10: the emitter carries what LD1's fields did not list; a missing or tampered artefact is `no_result`.
- F11: `proved` with an axiom, `native_decide` or `partial def` reads `proved` plus the floor item.
- F09: the typed reply carries provenance of Lean's part.
- F14: statement binding is out; the output says the status is of the declaration as written.
- F17 (with F28): claim code runs at elaboration, so the container policy; copy-out refuses special files.
- F15, F16, F27: no bwrap and no Python in the image; the status path runs without Lean's own sandbox, recorded.
- F04: a cancel is a kill of the process group, and a cancelled call gets no reply, as MCP says.
- F03: pool keys and a REPL's cost: deferred to S0/WP4b and S2's pool.
- F05: the reflection representation: deferred to S5's reflection package.
- F24: the size of the export the reflection reads: deferred to S5's reflection package.
- F21, F22, F23: casts, blind spots and the `trivial-conclusion` flag of reflection: deferred to S5's reflection package.

## Units (points on 1, 2, 3, 5, 8; 18 in all; `unit_target` 4 h a unit)

| Unit | Role | Pts | Blast zone | What | B |
|---|---|---|---|---|---|
| U1 | lean-engineer | 5 | `src/lean/` | the status library from the skeleton's emitter: typed status, floor items, Lean's messages, `no_result` causes; the planted claims as tests; a trust review | B1, B7, B13 |
| U2 | rust-developer | 3 | `src/glassbox-cli/` | spawns the container through the mount policy, reads the library's JSON only, renders it; exit codes; fails closed; no status logic | B1, B11 |
| U3 | rust-developer | 3 | same crate | the MCP tool `status` over stdio; an MCP SDK crate needs the PM's fetch approval before use | B3, B11 |
| U4 | test-engineer | 3 | `tests/slice/`, workflow step | the integration test over U1 to U3: the planted claims and a real Mathlib claim, both architectures, CI | B1, B6 (as far as the slice reaches) |
| U6 | build-engineer | 3 | `build/`, workflow step | the product image and the Mathlib cache procedure, re-authored from what the skeleton's image proved (nothing imported from `spikes/`): base pinned by digest, Lean 4.37.0 from the pinned installer with its checksum, the cache volume read-only at run time, no Python, no bwrap, linux/arm64 and amd64; a documented cache-fetch step (a binary download: it needs the ACE's or the PM's approval before it runs); an image-build check in CI on both architectures if the pins allow it | B7 |
| U5 | technical-writer | 1 | `docs/quickstart.md`, README line | the one-page quickstart and the status line; vocabulary review | none |

Critical path: U1 and U6 in parallel, then U2, then U3 and U4 (U2 and U3 may overlap once U1's JSON shape is fixed), then U5. U2 and U4 depend on U6. Until U6 lands, U1's unit tests run on the existing spike image: a temporary, recorded dependency, not an import.
Review layers (the ACE's ruling): one fresh reviewer per unit; a trust reviewer only on U1; architecture review only
at package scope; no separate spikes.

## Definition of good

Every requirement met, the chain green on both architectures, every unit reviewed, and the risks below recorded.

## Definition of good enough

R1 to R3 and R5 met (the status of the planted claims through both doors, the five attacks, and CI green on both
architectures); R4 and R6 follow before acceptance.

## Definition of done

Good enough is met, no open item remains, and the ACE has accepted it by the record above. Each of these is one command:
(1) `glassbox verify` on each planted claim reads the table's status, floor items and messages and exits non-zero
unless proved; (2) the MCP tool returns byte-identical typed status and floor items; (3) a falsified claim reads `failed`
with the counterexample quoted through both doors; (4) each of the five plants is refused or reported as the table says,
shown failing first; (5) a planted network attempt and a planted write to the root fail inside the run; (6) CI green on
both architectures including the integration test; (7) `records.py check` rc 0 and the review reports committed.

## Risks

The MCP SDK fetch approval; no bwrap in the image, so the status path runs without Lean's own sandbox (F16, recorded);
the integration test's build time on arm64 (the skeleton's status path cost 45 s to 8 min, F15: budget it); the Mathlib
cache volume in CI; the image's build time and the cache download (a binary fetch, needing approval).

## Agent's defaults

- *(default)* the crate is `glassbox-cli`, with the MCP tool in the same crate.
- *(default)* the image tag and pins are those U6 produces in `build/`.

## Open decisions

None open. Ruled by the ACE: S2 owns the status capability and S1 owns the MCP adapter; S0 builds this slice as the delivery
vehicle, under their ownership, in the paths their modules use, and ownership passes to the S1 and S2 PMs when they start,
with no rewrite. The date of the first kept code before the M1 merge is covered by register line 209 (the chief engineer's
approval of product code in `src/`). The architecture review may require the status record to be frozen as a v0 contract
between the two sides.
