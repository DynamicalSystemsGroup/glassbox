# S0/WP7-U6 brief: the real-number claim, the planted claims and the library-process step

Package S0/WP7 (T1, a spike under the spike rules), unit U6, builder role lean-engineer, branch `S0-WP7-U6` (worktree
`/Users/z/Documents/GitHub/glassbox-wt/S0-WP7-U6`, from dev `85184d7`). Its requirements are R4 and R8 in
`ops/work-packages/S0/WP7-scope-of-work.md`, the row for U6 in its units table, and the sections "Definition of good",
"Definition of good enough" and "Risks": read them first, and read the unit logs and steps already on dev for the same
spike (`spikes/walking-skeleton/lean-status/` is U4's and is your model for a unit directory, its `log.md`, its `steps/`
and its plant table; the image, the Lean project and the pins are U1's in `image/` and `lean-project/`; the pool is U3's).
This unit is PRODUCT content (spikes). It is built and reviewed now but gated in the next product stretch, after the
organisation stretch closes.

## Deliver (a spike: findings, not polish)

1. The real-number claim (R4): a Mathlib real-analysis claim with a real-valued sum or derivative, chosen by you and named in
   the log, carried to the point the worker (U5, later) can reflect it. Any claim that meets R4.
2. The planted claims, each with the outcome the trust model requires: two casts one of them implicit; swapped quantifiers; a
   real power; `x / 0`; and the explicit-cast twin of the implicit coercion. Each is a claim that type-checks and means
   something other than it looks, or is refused: say for each what the emitter (U4's) reports and what it should.
3. R8: the emitter run in the worker's Lean process and as a separate process on the built artefact: the latency of each for
   the three claim shapes (the smoke claim and the `native_decide` claim are U4's, read by path, not copied), and the two planted
   attempts by the checked code (reply channel, interrupt) with their stand-in.
4. The step `library-process`: `spikes/walking-skeleton/lean-real/steps/library-process.sh` (found by `run.sh`'s glob),
   writing `results/library-process.json` under the spike's results directory. The in-process timing drives U3's pool. No
   path outside `spikes/walking-skeleton/lean-real/**` is edited (not `run.sh`, not U4's files).
5. `spikes/walking-skeleton/lean-real/log.md`: each decision, each measurement with its command and environment, each plant
   and what happened, in the unit-log style U4's uses.

## Constraints

- Blast zone: `spikes/walking-skeleton/lean-real/**` only (and this brief). Mathlib, the toolchain and the image are U1's pins:
  no new pin, no new fetch. The Mathlib cache and the image `glassbox-skeleton` (digest-pinned) are already present; the
  approved fetches are image-build, cache-get, beam-name and env-check and their reruns: ANY other download of binary content
  (a different Mathlib build, a release, a model) needs the delivery PM's approval first: stop and ask.
- Docker: only `glassbox-`-prefixed objects; no prune; no `--privileged`; never build Mathlib on the host or from source;
  linux/arm64 is first-class. Every load is time-bounded with a trap that kills its children (record the pids).
- Lean is the only source of mathematical truth: the Lean outputs and the emitter's status are the evidence; no claim is
  asserted by a script. Wrap and expose Lean's own tools; never build Lean tools.
- Work test first where you build: the planted claims' expected outcomes are written in the plant table BEFORE they are run;
  the log shows each expectation met or the surprise (a surprise is a finding, recorded, not hidden).
- Each unit is the smallest change that meets its requirement. Findings that bear on the decisions of S0/WP4a and S0/WP4b
  are written to the log for U7's rows: you write no rows file (U7 owns `docs/design/`).

## Rules for every builder

Kill only by a pid you started; never pkill, killall or a `-f` pattern. Delete only files you created, by exact path; never a
glob in a shared directory. Use the Edit and Write tools, not `sed -i`, `cat >>`, heredocs or shell splices (the shell-write
guard refuses them). Python only through `UV_PYTHON_PREFERENCE=only-managed uv run ...`; no bare python, python3 or pip.
Scratch names are prefixed `u6-` and checked absent before writing, only under
`/private/tmp/claude-501/s/803360708716/scratchpad/`; never write into another session's scratchpad. Never touch the real
lock, queue, spool, `ops/logs` or `~/.glassbox`; never run the real gate, watchdog, audit or scheduled tasks. `-n 2` for
pytest while other agents run. The repository is public: no secrets, no private paths, no personal names, no AI attribution;
product documents name no model vendor. Commit messages start `S0/WP7-U6:`. Commit only when
`records.py check; echo rc=$?` (no pipe) shows 0 findings. Do not push. End with a COMPLETE report message (the turn end is
not a report channel): shas, for every check the sentence a pass certifies, the outputs pasted, and the exact environment of
each run (image digest, toolchain, Mathlib rev, arch). The trust reviewer re-reads the planted claims and the emitter
readings; a fresh reviewer mutating only through `org/tools/mutate.py` (the project profile for a unit directory that holds
its own project) follows; you may not self-approve.
