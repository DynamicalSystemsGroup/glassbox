# S0/WP26-U6 brief: the product image and the Mathlib cache procedure (build/)

Package S0/WP26 (approved at baaa66c), unit U6, builder role build-engineer, 3 points, own worktree `S0-WP26-U6` from dev. Read
first: the scope (`git show S0-WP26-scope:ops/work-packages/S0/WP26-scope-of-work.md`: the U6 row, R6 and the input requirements
F15, F16, F27), `build/README.md` and `build/pins.md` with `build/ci/pin_check.py`, and what the skeleton's image proved:
`spikes/walking-skeleton/image/` (Dockerfile, steps, its log) and the findings about it. Copy and re-author; never import from `spikes/`.

## What to build (all under `build/` and the CI workflow)

1. A product image definition in `build/`: base pinned by digest (both architectures, linux/arm64 first-class), Lean 4.37.0 from
   the pinned installer with its checksum, Mathlib read from a cache volume mounted read-only at run time, no Python, no bwrap, a
   non-root user, `git` only if the status path needs it (it does not: leave it out). Every pin recorded in `build/pins.md` in its
   existing format so `pin_check.py` passes; add tests to its suite if you add a pin kind.
2. The cache procedure documented in `build/README.md`: how the Mathlib cache volume is filled (the repository's pinned revision),
   what it costs, and that it is read-only at run time. Writing the procedure is yours; RUNNING a download is not: a binary or
   cache download is the chief engineer's call through the ACE. Do not run it. Put in your report the exact source, version, hash
   and size the procedure would fetch, so the PM can send them on. If a populated cache volume from the skeleton already exists
   on the host, you may reuse it read-only for your checks (`glassbox-` prefixed volumes only); you never build Mathlib.
3. An image-build check in CI on both architectures IF the pins allow it (build from the definition and assert the run-time
   properties: no network, read-only root, non-root user, the toolchain version, no Python). If building in CI would need a
   fetch the pins do not cover, say so and ship the local check only.
4. Tag the image name the relay (U2) and the tests (U1, U4) will use; state it in `build/README.md`.

## Test first

Each property check is shown failing against a deliberately wrong image or definition first (for example a definition that
leaves Python installed, or a root user), then passing. One heavy container at a time, time-bounded, with a trap that kills
children, pids recorded. Run on linux/arm64 locally; CI adds amd64.

## Review

One fresh reviewer. Boundary B7 is touched only through the pin discipline.

## Rules for every builder

Kill only by a pid you started; never pkill, killall or `-f` patterns. Delete only files you created, by exact path; never a
glob in a shared directory. Use Edit and Write, never shell redirects, heredocs, `cat >>`, `sed -i` or `mv` into repository files.
Python only through `UV_PYTHON_PREFERENCE=only-managed uv run`. Docker: only `glassbox-` prefixed objects, no prune, no
`--privileged`; pulling a base image is a fetch: ask first, naming image and digest. Scratch names prefixed `u6-`, checked absent
before writing, only under the session's scratchpad folder. Never touch the real lock, queue, spool, `ops/logs` or `~/.glassbox`;
never run the real gate. Public repository: no secrets, no private or absolute paths, no host or personal names, no AI
attribution; product documents name no model vendor. Commit messages start `S0/WP26-U6:`; commit only when `records.py check;
echo rc=$?` (no pipe) shows 0 findings; add exact paths, never `git add -A`; do not push. End with a COMPLETE report as the
plain text of your final reply via SendMessage to the delivery PM: shas, for every check the sentence a pass certifies, outputs
pasted, each check shown failing first, the exact environment, the fetch facts above, questions, and the points actually spent.
