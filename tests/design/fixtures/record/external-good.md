# External interfaces (test fixture: a good document)

## Interface: MCP

- provider: the MCP specification and its client libraries
- adapter owner: S1
- adapter capability: adapter-mcp
- pinned version: the protocol revision in the build pins
- contract form: a language-neutral message schema
- fake kind: a scripted client
- adapter test: runs against the real server in the image; a change of protocol revision from the pin makes it fail (drift)
- status-bearing: no

## Interface: the REPL

- provider: the Lean REPL
- adapter owner: S2
- adapter capability: adapter-repl
- pinned version: the REPL tag in the build pins
- contract form: a language-neutral request and reply schema
- fake kind: a recorded-reply replayer
- adapter test: runs against the real tool in the image with a planted `sorry` declaration and a planted user `axiom` declaration; a message format change from the pin that reads either as clean makes it fail (drift)
- status-bearing: yes

## Interface: Lean Beam

- provider: Lean Beam, bundled in the toolchain
- adapter owner: S2
- adapter capability: adapter-lean-beam
- pinned version: the toolchain pin
- contract form: a language-neutral request and reply schema
- fake kind: a recorded-reply replayer
- adapter test: runs against the real tool in the image with a planted `sorry` declaration and a planted user `axiom` declaration; a message format change from the pin that reads either as clean makes it fail (drift)
- status-bearing: yes

## Interface: the language server

- provider: the Lean language server
- adapter owner: S2
- adapter capability: adapter-language-server
- pinned version: the toolchain pin
- contract form: a language-neutral request and reply schema
- fake kind: a recorded-reply replayer
- adapter test: runs against the real tool in the image with a planted `sorry` declaration and a planted user `axiom` declaration; a message format change from the pin that reads either as clean makes it fail (drift)
- status-bearing: yes

## Interface: Loogle

- provider: Loogle
- adapter owner: S2
- adapter capability: adapter-loogle
- pinned version: the Loogle revision in the build pins
- contract form: a language-neutral query and result schema
- fake kind: a canned result set
- adapter test: runs against the real tool in the image; a change of result shape from the pin makes it fail (drift)
- status-bearing: no

## Interface: git

- provider: git
- adapter owner: S7
- adapter capability: adapter-git
- pinned version: the git version in the image
- contract form: a language-neutral description of the operations and the refs they touch
- fake kind: a scratch repository built in the test
- adapter test: runs against the real git in the image; a change of behaviour from the pin makes it fail (drift)
- status-bearing: no

## Interface: the container boundary

- provider: the container runtime
- adapter owner: S1
- adapter capability: adapter-container
- pinned version: the image digest
- contract form: a language-neutral list of mounts, ports and environment
- fake kind: a stub launcher
- adapter test: runs against the real container in the image; a change of the runtime's defaults from the pin makes it fail (drift)
- status-bearing: no

## Interface: the client matrix

- provider: the clients named in the client matrix
- adapter owner: S10
- adapter capability: adapter-client-matrix
- pinned version: the client versions listed in the matrix
- contract form: a language-neutral table of client, version and rendering row
- fake kind: a recorded transcript
- adapter test: runs against the real clients in the matrix; a change of rendering from the pinned version makes it fail (drift)
- status-bearing: no

## WebAssembly

Deferred until a trade study finds a concrete case.

## Contract language

The contract language question (`docs/users.md` section 8, item 15) is open for the trade studies; the form of each contract stays language-neutral.
