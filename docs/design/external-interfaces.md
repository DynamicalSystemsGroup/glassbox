# The external interfaces

Written by S0/WP4a (requirement R9). Eight interfaces cross the boundary between glassbox and a tool or standard it
does not build (B7: wrap, never build). Each has one adapter, owned by one subsystem (the owner of the adapter
capability in `docs/design/capability-map.yaml`), one contract that names a pinned version, one fake that consumers
build against, and one adapter test that is kept apart from the fake. Read with `docs/design/contract-matrix.yaml`
(the contracts between subsystems) and `docs/design/logical-decisions.md` (LD1, the audit floor).

## Rules for every adapter

- **The fake and the adapter test are two things.** The fake stands in for the tool so that a consumer can build and
  test without it. The adapter test runs the adapter against the real tool in the image and is never run against the
  fake; a test that runs against the fake proves nothing about the tool, and no test that runs against a fake is evidence that a status came from Lean. Each adapter test carries a drift check: what
  fails it when the tool moves from its pin.
- **The pin.** Each contract names the version it was written against. The toolchain pin is `lean-toolchain`
  (`leanprover/lean4:v4.37.0`); the pins page is `build/pins.md`. Where that page does not yet record a tool's pin
  (the REPL tag, the Loogle revision, the MCP protocol revision, the git version, the runtime), the contract names
  the pin; its version is recorded in `Cargo.lock`, `lake-manifest.json` or the image digest (existing rows of
  `build/pins.md`), and a new row is added only for a pin with no such home (the MCP protocol revision, the runtime
  version, the client versions). A bump is one reviewed change.
- **A tool's clean message is never a status.** An adapter relays what the tool said as data. Status, label and
  aggregation are computed by the Lean library alone (LD1, B1, B13). A tool that reports no error for a declaration
  is not evidence that the declaration is clean: the declarations of a level are audited through the export route
  (`lake check --paranoid` or the comparator), which the Lean library runs under LD1. That route is not a ninth
  external interface; it is part of S2's library, and it is named here because it is why no adapter's clean message
  can stand in for a status. The library records the route's verdict as `export_check` (`accepted`, `rejected` or
  `no_result` with a cause). By the audit floor of LD1, no status and no audit result rests on `#print axioms` output
  or on an exit status, alone or together. On the interactive path, before the route has run, `export_check` is
  `no_result` (not run).
- **Status-bearing interfaces.** The REPL, Lean Beam and the language server carry Lean's messages about declarations.
  Each adapter test plants a `sorry` declaration and a user `axiom` declaration in the Lean it sends, and a change in
  the pinned tool's message format that turns either into a clean result fails that test.
- **Language-neutral form.** Each contract is a message schema, a table or a description of operations, never a type of
  one programming language; see Contract language below.

## Interface: MCP

- provider: the MCP specification and its official Rust SDK
- adapter owner: S1
- adapter capability: MCP server adapter over the official MCP Rust SDK, standard MCP only, with the transport seam (stdio locally; streamable HTTP is a Hosting addition)
- pinned version: the MCP protocol revision and the SDK version; the contract names the pin; its version is recorded in `Cargo.lock`, `lake-manifest.json` or the image digest (existing rows of `build/pins.md`), and a new row is added only for a pin with no such home (the MCP protocol revision, the runtime version, the client versions)
- contract form: a language-neutral message schema (tools, their input and output schemas and the content envelope), standard MCP only
- fake kind: a scripted client that sends the recorded requests and checks the replies against the schema
- adapter test: runs against the real server in the image, driven by a real MCP client library; a change of protocol revision or SDK behaviour from the pin makes it fail (drift)
- status-bearing: no

## Interface: the REPL

- provider: the Lean REPL, run as a child process over its stdio JSON protocol
- adapter owner: S2
- adapter capability: the REPL driver adapter (batch checks, saved states, InfoTrees) over its stdio JSON protocol
- pinned version: the upstream REPL tag that matches `lean-toolchain` (v4.37.0); the contract names the pin; its version is recorded in `Cargo.lock`, `lake-manifest.json` or the image digest (existing rows of `build/pins.md`), and a new row is added only for a pin with no such home (the MCP protocol revision, the runtime version, the client versions)
- contract form: a language-neutral request and reply schema, one request and one reply per command
- fake kind: a recorded-reply replayer
- adapter test: runs against the real tool in the image with a planted `sorry` declaration and a planted user `axiom` declaration; a change in the pinned tool's message format that turns either into a clean result makes it fail (drift)
- status-bearing: yes

## Interface: Lean Beam

- provider: Lean Beam, bundled in the toolchain
- adapter owner: S2
- adapter capability: the Lean Beam driver adapter (interactive proof states, speculative tactic runs, goals)
- pinned version: the toolchain pin, `lean-toolchain` (v4.37.0)
- contract form: a language-neutral request and reply schema for proof states, speculative tactic runs and goals
- fake kind: a recorded-reply replayer
- adapter test: runs against the real tool in the image with a planted `sorry` declaration and a planted user `axiom` declaration; a change in the pinned tool's message format that turns either into a clean result makes it fail (drift)
- status-bearing: yes

## Interface: the language server

- provider: the Lean language server, bundled in the toolchain
- adapter owner: S2
- adapter capability: the language-server driver adapter (diagnostics, goals, InfoTrees)
- pinned version: the toolchain pin, `lean-toolchain` (v4.37.0)
- contract form: a language-neutral request and reply schema for diagnostics, goals and InfoTrees
- fake kind: a recorded-reply replayer
- adapter test: runs against the real tool in the image with a planted `sorry` declaration and a planted user `axiom` declaration; a change in the pinned tool's message format that turns either into a clean result makes it fail (drift)
- status-bearing: yes

## Interface: Loogle

- provider: Loogle, run directly (LeanExplore stands behind the same interface)
- adapter owner: S2
- adapter capability: the Loogle driver adapter and the library search interface (Loogle run directly; LeanExplore behind the same interface)
- pinned version: the Loogle revision, built for the toolchain pin; the contract names the pin; its version is recorded in `Cargo.lock`, `lake-manifest.json` or the image digest (existing rows of `build/pins.md`), and a new row is added only for a pin with no such home (the MCP protocol revision, the runtime version, the client versions)
- contract form: a language-neutral query and result schema
- fake kind: a canned result set
- adapter test: runs against the real tool in the image; a change of result shape or ordering from the pin makes it fail (drift)
- status-bearing: no

## Interface: git

- provider: git, through a Rust git library that the trade study of docs/users.md section 8 item 15 picks
- adapter owner: S7
- adapter capability: the git adapter (the service's clone, push and fetch served, bundles through MCP) over a Rust git library
- pinned version: the git version in the image and the library version in `Cargo.lock` (existing rows of `build/pins.md`)
- contract form: a language-neutral description of the operations (clone, fetch, push, bundle) and the refs each touches
- fake kind: a scratch repository built inside the test
- adapter test: runs against the real git in the image, on a scratch repository; a change of behaviour from the pin, in an operation or a ref it touches, makes it fail (drift)
- status-bearing: no

## Interface: the container boundary

- provider: the container runtime that runs the service image
- adapter owner: S1
- adapter capability: the container boundary on the host side (entrypoint, stdio bridge, mounts and ports)
- pinned version: the service image digest per architecture (S0/WP10), with the runtime's version recorded beside it
- contract form: a language-neutral list of the entrypoint, the stdio bridge, the mounts, the ports and the environment
- fake kind: a stub launcher that records the arguments it was given
- adapter test: runs against the real container runtime with the real image; a change of the runtime's defaults for mounts, ports or the bridge from the pin makes it fail (drift)
- status-bearing: no

## Interface: the client matrix

- provider: the clients that the client matrix names, each at a pinned version
- adapter owner: S10
- adapter capability: the client matrix run each phase from 3 on, and the test-only bridge for a client that reaches only remote servers
- pinned version: the client versions listed in the matrix, recorded with each run
- contract form: a language-neutral table of client, version, transport and the rendering row that was checked
- fake kind: a recorded transcript of a client session
- adapter test: runs against the real clients in the matrix, each phase from 3 on; a change of transport or rendering from the pinned version makes it fail (drift)
- status-bearing: no

## WebAssembly

Deferred. Which parts of the orchestration runtime, if any, run as WebAssembly is left until a trade study finds a
concrete case (docs/users.md section 8, item 15). The trigger is that study's finding; until then nothing is built
against it and no contract names it.

## Contract language

The contract language question (`docs/users.md` section 8, item 15) is open for the trade studies. Whatever they
choose, the form of each contract stays language-neutral, so that a consumer written in Rust, Lean or Python reads the
same contract and a hosted deployment can carry it over a network without a change.
