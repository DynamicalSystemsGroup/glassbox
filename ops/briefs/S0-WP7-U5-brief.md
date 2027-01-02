# S0/WP7-U5 brief: the worker, the throwaway reflection from the artefact, and B9

Package S0/WP7 (T1, a spike under the spike rules), unit U5, builder role python-developer, branch `S0-WP7-U5` (worktree
`/Users/z/Documents/GitHub/glassbox-wt/S0-WP7-U5`). The branch is STACKED on `S0-WP7-U6` (head 6c6761e, plus whatever fix
commits U6 gains: you will be told to merge them): U5 reads U6's claims and plant table by path. U6 gates before U5. Its
requirement is R4 in `ops/work-packages/S0/WP7-scope-of-work.md` (the text of `S0/WP7-R4`: verified_by and validated_by), the
row for U5 in the units table (blast zone `spikes/walking-skeleton/worker/**` with its own `pyproject.toml` and `uv.lock`;
steps `real-claim`, `no-model`, `unconfirmed-walk`, `b9-separation`; depends on U2, U3, U4, U6), and the sections
"Definition of good", "Definition of good enough" and "Risks". Read them and read the finished sibling units on the branch
(`spikes/walking-skeleton/lean-status/` U4, `lean-real/` U6 with its `log.md` and plant table, `server/` U2, `pool/` U3)
before writing anything. This unit is PRODUCT content (spikes): built and reviewed now, gated in a product stretch after U6.

## Deliver (a spike: findings, not polish)

1. The supervised Python worker (its own uv project: `pyproject.toml`, a locked `uv.lock`) that U2's server talks to, and the
   throwaway reflection: deterministic and LLM-free, derived from the Lean artefact (U4's export, the built artefact of U6's
   claims) and never from the source text; it lists everything the drafter chose that a reader might not see: the types, every
   N to R cast whether written or implicit, the quantifier order, and the junk-prone operations (division, real powers). It
   carries an id and the hash of the artefact it came from. The form is throwaway, not S0/WP4b's representation.
2. Projection input and reflection are separate modules (B9). `run.sh b9-separation` fails when the reflection module imports
   anything from projection (planted: a reflection module that does).
3. Every tool reply carries the meaning as unconfirmed (R-42; no Confirm exists in this package).
4. The four steps, each a file in `spikes/walking-skeleton/worker/steps/` found by `run.sh`'s glob (no edit to `run.sh` or
   to any other unit's file): `real-claim`, `no-model`, `unconfirmed-walk`, `b9-separation`; each shown failing on its planted
   input (the R4 verified_by text is the spec): `real-claim` exits 0 with the reflection listing the derivative's/sum's
   types and every cast; planted claims (U6's: two casts one implicit, swapped quantifiers, a real power, `x / 0`) each have
   every such item listed or flagged; the explicit-cast twin and the implicit coercion (same artefact) give BYTE-IDENTICAL
   reflections; the reflection is byte-identical across two runs, a fresh process and after another claim; it runs with the
   container's network disabled; `no-model` (a search for a model client in the worker's dependencies and imports) exits 0
   and non-zero on a planted worker that imports one; `unconfirmed-walk` reads every tool reply and exits non-zero on a
   planted reply that omits the unconfirmed field.
5. `spikes/walking-skeleton/worker/log.md`: each decision, each measurement with its command and environment, each plant, and
   the findings for U7's rows: what the reflection needed from Lean that the logical decisions did not list; B6 (a reflected
   object feeding back into a proof) is recorded `not exercised`. The validated_by check: a reviewer who is not a Lean
   expert reads the reflection of the derivative claim and can say what was chosen for them: write the derivative claim's
   reflection readably in the log.

## Constraints

- Blast zone: `spikes/walking-skeleton/worker/**` only (and this brief). Lean is the only source of mathematical truth; the
  reflection is a reading of the Lean artefact, never an assertion. Language models draft, never assert: no model client anywhere.
- Python only through `UV_PYTHON_PREFERENCE=only-managed uv run ...` (the worker's own project: `uv run --project
  spikes/walking-skeleton/worker ...`), never the host's Python; `uv.lock` is committed and `uv lock --check` must pass for it.
  Every dependency of the worker: NONE beyond the standard library unless you stop and ask the delivery PM first (any
  PyPI fetch is a fetch: the approved fetches are only image-build, cache-get, beam-name, env-check and their reruns).
- Docker: only `glassbox-`-prefixed objects; no prune; no `--privileged`; container network disabled for the steps (as U6's
  step does); never build Mathlib or Lean on the host; linux/arm64 first-class. Every load is time-bounded with a trap
  that kills its children (record the pids).
- Test first where you build: each step's planted input is written and shown failing BEFORE the code that passes it.
- The smallest change that meets the requirement. Findings that bear on S0/WP4a and S0/WP4b are written to your log for
  U7's rows: you write no rows file (U7 owns `docs/design/`).

## Rules for every builder

Kill only by a pid you started; never pkill, killall or a `-f` pattern; remove only containers you created, by name or id.
Delete only files you created, by exact path; never a glob in a shared directory. Use the Edit and Write tools, not `sed -i`,
`cat >>`, heredocs or shell splices (the shell-write guard refuses them). No bare python, python3 or pip. Scratch names are
prefixed `u5-` and checked absent before writing, only under `/private/tmp/claude-501/s/803360708716/scratchpad/`. Never touch
the real lock, queue, spool, `ops/logs` or `~/.glassbox`; never run the real gate, watchdog, audit or scheduled tasks.
`-n 2` for pytest. The repository is public: no secrets, no private paths, no personal names, no AI attribution; product
documents name no model vendor. Commit messages start `S0/WP7-U5:`. Commit only when `records.py check; echo rc=$?` (no pipe)
shows 0 findings. Do not push. End with a COMPLETE report message (the turn end is not a report channel): shas, for every
check the sentence a pass certifies, the outputs pasted, each planted input shown failing, and the exact environment of each
run (image digest, toolchain, Mathlib rev, arch, the VM's CPUs and memory from `docker info`). The trust reviewer reads U5
(and the reflection round-trip row) and a fresh reviewer mutating only through `org/tools/mutate.py` follows; you may not
self-approve.
