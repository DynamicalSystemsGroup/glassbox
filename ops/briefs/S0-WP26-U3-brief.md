# S0/WP26-U3 brief: the `glassbox` binary, `glassbox status` and the MCP tool (src/glassbox-mcp)

Package S0/WP26 (approved at baaa66c), unit U3, builder role rust-developer, 5 points, own worktree `S0-WP26-U3` from dev after
U0's commit has landed (else from the branch `S0-WP26-U0`). Read first: the scope (`git show
S0-WP26-scope:ops/work-packages/S0/WP26-scope-of-work.md`: R1, R5, R8 and the input requirements F08, F13, F14, F21 to F23 as
marked), the contract `docs/design/contracts/lean-status.md` with its schema and fake. The binary, CLI and MCP adapter are S1's
path, built here under their ownership; you consume the relay (U2) only through its interface and the fake: until U2 lands, a
trait with the fake behind it.

## What to build

A Rust crate `src/glassbox-mcp/` (workspace member; the workspace manifest, lockfile and the MCP SDK dependency are S0 shared-file
changes you may make) holding:

1. The `glassbox` binary with one command, `glassbox status <file>` (NOT `verify`: S8 owns verify-cli), with `--json` printing
   the library's reply bytes verbatim. Human rendering for a reader: per claim the status, floor items, Lean's messages, the
   binding caption and the elaborated statement beside every `proved`. The exit code maps ONLY the reply's `disposition`
   field (a distinct code for proved_with_floor_items; never "all proved" when floor items exist; faults exit non-zero).
2. One MCP tool `status` over stdio using the official Rust MCP SDK crate, pinned to an EXACT version in Cargo.lock (a source
   dependency, pre-approved by the ACE; any other crate or any binary needs asking first). The tool description states the
   binding caption (T4). CLI and MCP share ONE Rust function that holds the reply verbatim: the test asserts the MCP payload
   bytes = the CLI `--json` bytes = the library's bytes for every fixture (T8).
3. Path input: resolve against an allowed root, refuse symlinks (or mount a copied regular file), a path outside the root and a
   path starting with `-` never reaches argv; each with a plant (T7).
4. Rust holds no meaning: it never parses, compares or maps a status word (F08); the no-status-parse scan must pass over
   this crate and fail on a planted file that compares a status. An unknown shape from the relay is a fault exit, never a status.
5. MCP conformance runs as a CI check (the workflow step is yours to add, minimal).

## Test first

Every rule above has a plant shown failing first and passing after (outputs pasted), against U0's fixtures through the fake
relay. Run on linux/arm64; CI adds amd64.

## Review

One fresh reviewer (boundary B11 touched; the trust reviewer reads the chain at acceptance, not this unit).

## Rules for every builder

Kill only by a pid you started; never pkill, killall or `-f` patterns. Delete only files you created, by exact path; never a
glob in a shared directory. Use Edit and Write, never shell redirects, heredocs, `cat >>`, `sed -i` or `mv` into repository files.
Python only through `UV_PYTHON_PREFERENCE=only-managed uv run`. Docker only `glassbox-` prefixed objects, none needed here. Cargo
offline as the repository does; the SDK crate fetch is the one pre-approved source fetch (record its version and hash in the report);
any other fetch needs asking first. Scratch names prefixed `u3-`, checked absent before writing, only under the session's scratchpad
folder. Never touch the real lock, queue, spool, `ops/logs` or `~/.glassbox`; never run the real gate. Public repository: no
secrets, no private or absolute paths, no host or personal names, no AI attribution; product documents name no model vendor.
Commit messages start `S0/WP26-U3:`; commit only when `records.py check; echo rc=$?` (no pipe) shows 0 findings; add exact paths,
never `git add -A`; do not push. End with a COMPLETE report as the plain text of your final reply via SendMessage to the delivery
PM: shas, for every check the sentence a pass certifies, outputs pasted, each plant shown failing, the exact environment,
questions, and the points actually spent.
