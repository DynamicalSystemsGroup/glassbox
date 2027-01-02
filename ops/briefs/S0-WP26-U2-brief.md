# S0/WP26-U2 brief: the relay and the container policy (src/glassbox-lean-relay)

Package S0/WP26 (approved at baaa66c), unit U2, builder role rust-developer, 5 points, own worktree `S0-WP26-U2` from dev after
U0's commit has landed (else from the branch `S0-WP26-U0`). Read first: the scope (`git show
S0-WP26-scope:ops/work-packages/S0/WP26-scope-of-work.md`: R6, R7 and the input requirements F04, F08, F15, F16, F17, F27, F28),
the contract `docs/design/contracts/lean-status.md` with its schema and fake (your interface: the reply-level `no_result` fixtures
per cause are what you emit), WP25's built container policy under `spikes/demo-knowledge-complex/hygiene/` (reuse what it proved:
"container launches are built, never parsed"; copy and re-author, never import from `spikes/`). The relay is S2's crate, built
here under their ownership.

## What to build

A Rust crate `src/glassbox-lean-relay/` (a workspace member: the workspace manifest and lockfile are S0 shared-file changes you
may make; no dependency beyond std and crates already in the lock unless the PM approves: ask first) that:

1. Builds the container command from ONE policy function that emits the only command form: exact mount list (claim and cache
   read-only, exactly one writable output directory), no home, no socket, no privileged mode, no-new-privileges, a non-root user,
   network none, read-only root, pids, memory and CPU limits from the request's `limits`, and a wall-clock timeout with a
   process-group kill before copy-out. The host asserts the exact argv against the expected list BEFORE the start; a changed argv
   fails the assertion (plant).
2. Runs the library (`lake exe glassbox-status <claim> <declaration>`, U1) in that container and copies the output out,
   REFUSING symlinks, special files and hard links (T6; plants for each).
3. Returns the library's reply bytes verbatim when it produced one and validated as v0; otherwise emits the reply-level
   `no_result` with a fixed cause from the closed list. One plant per cause: spawn failure, timeout, cancel (a kill of the process
   group; a cancelled call gets no reply, F04; the fixture is the relay's own record), malformed output, unknown status word,
   missing or mismatched artefact, declaration absent, unbounded loop, unbounded allocation. Rust NEVER maps, defaults or
   compares a status word (F08): the no-status-parse scan must pass over this crate, and a planted file comparing a status
   must fail it.
4. Until U1 and U6 exist, test against the fake and a stub container runner behind a trait; the real-container tests are
   U4's. Tests on throwaway directories; a real container only if the image exists and one at a time, `glassbox-` prefixed.

## Test first

Every plant is shown failing before the code and passing after (both outputs pasted); the byte-identity rule: the bytes you
return equal the library's bytes (fixtures stand in). Run on linux/arm64; CI adds amd64.

## Review

One fresh reviewer and one trust reviewer (B1, B11, B13): can a claim file escape the container, write outside the one output,
forge the verdict through the copy-out, or make a fault read as a status. A check that can pass vacuously or with wrong polarity
is a blocker. Reviewers mutate through `org/tools/mutate.py` only (it runs pytest; for Rust record its refusal text).

## Rules for every builder

Kill only by a pid you started; never pkill, killall or `-f` patterns. Delete only files you created, by exact path; never a
glob in a shared directory. Use Edit and Write, never shell redirects, heredocs, `cat >>`, `sed -i` or `mv` into repository files.
Python only through `UV_PYTHON_PREFERENCE=only-managed uv run`. Docker: only `glassbox-` prefixed objects, no prune, no
`--privileged`, one heavy container at a time, every load time-bounded with a trap that kills its children, pids recorded.
Cargo: offline (`--offline`/vendored as the repository does); any fetch, including a crate, needs asking first. Scratch names
prefixed `u2-`, checked absent before writing, only under the session's scratchpad folder. Never touch the real lock, queue,
spool, `ops/logs` or `~/.glassbox`; never run the real gate. Public repository: no secrets, no private or absolute paths, no
host or personal names, no AI attribution; product documents name no model vendor. Commit messages start `S0/WP26-U2:`; commit
only when `records.py check; echo rc=$?` (no pipe) shows 0 findings; add exact paths, never `git add -A`; do not push. End with
a COMPLETE report as the plain text of your final reply via SendMessage to the delivery PM: shas, for every check the sentence a
pass certifies, outputs pasted, each plant shown failing, the exact environment, questions, and the points actually spent.
