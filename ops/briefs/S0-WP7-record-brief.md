# S0/WP7 delivery record brief: the draft record for the ACE's acceptance

A records unit with no points, role researcher, branch `S0-WP7-record` (worktree `S0-WP7-record`, from dev with U1 to U7 of
S0/WP7 all on it). Organisation content only: the delivery record `ops/records/S0/WP7.yaml`, this brief, and a companion
note `ops/briefs/S0-WP7-acceptance-inputs.md`. Touch nothing else.

## Deliver

1. `ops/records/S0/WP7.yaml` in the form of `org/schemas/delivery.schema.yaml`, modelled on `ops/records/S0/WP4a.yaml` (read it
   for the form, its comment header and how limits are stated). No verdict, no `decided_by`, no `decided_at`: the ACE decides.
   One item per scope requirement and deliverable of `ops/work-packages/S0/WP7-scope-of-work.md` as it stands on dev (read
   the AMENDED scope and the register lines on S0/WP7 for amendments: `ops/logs/register.jsonl`), plus blast-radius, team,
   worklog-closed, verification and validation. Each item: `met` with evidence (unit, commit sha that is an ancestor of
   origin/dev, the `run.sh` step and its exit, the log entry or row id), `unmet` with what is missing, or `n/a` with why. For
   each requirement, the definition of good is the scope's own verified_by text: say what was run to show it. Evidence you did
   not run yourself is marked READ; what you ran is marked RUN with its exit status read directly. Run only host-side
   commands you can run safely (records.py check, git commands, gh run list/view, `check_rows.py`, the cheap steps `rows`,
   `rows-planted`, `hygiene`, `findings-cite`); do NOT run the docker-heavy steps (the units and the reviewers ran them
   and their entries are in `spikes/walking-skeleton/LOG.md`; cite those). Say at the top what was RUN and what was READ.
   `commits`: the merge commits on origin/dev that delivered it (check each with `git merge-base --is-ancestor`); `ci_run`:
   the CI run ids on the dev tip, both arches, read with `gh run list --branch dev` and `gh run view`; `reviewers`: the roles
   that reviewed units (reviewer, trust-reviewer, and any other named in the unit review reports).
2. `ops/briefs/S0-WP7-acceptance-inputs.md`, short and plain, with exactly these four sections:
   a. Realised against the estimate: the scope's points per unit and total (note the 18-versus-20 discrepancy in the scope
      and which number the units table sums to), the points realised per unit from the worklog done lines (`ops/logs/worklog.jsonl`),
      review rounds per unit (from `ops/briefs/S0-WP7-U*-review.md` and the unit logs), and the cause of each overrun (U5 and
      U6 went four and three rounds, U7 four rounds and a widened blast zone, the image/Mathlib cache work of U1, the
      VM resize). Facts from the files, not guesses: where the files do not say, say "not recorded".
   b. The rows by verdict: read `docs/design/skeleton-checks/rows/walking-skeleton.rows.yaml` and list each row id under
      `holds`, `contradicted` or `not exercised`; for each `not exercised` the package that carries it (S0/WP7b, S0/WP7c, S0/WP4b
      or none) from the row's own reason text; count each group.
   c. The open findings that reopen a decision: read `docs/design/skeleton-findings.md` (F01 to F37) and `LOG.md`: LD1
      failed-versus-open (row LD1-failed-vs-open, entry E27) and EVERY other finding whose text says it contradicts, reopens
      or bears on a decision of S0/WP4a (LD1 to LD3, the module manifest, the external-interface list), on S0/WP4b's decisions
      (the REPL pool, the process forms), on S0/WP10 (the image has no Python) or on S2's trust core; for each: finding id, the
      decision it bears on, what it says in one sentence, whether it is a reopening or only an input.
   d. Known limits the ACE should read first: what no reviewer could check (the time box, mutation of Lean and shell units,
      the image's missing Python, B6, the MCP chain never run end to end), each in a line.
3. `records.py check; echo rc=$?` (read the exit status BEFORE any pipe) must show 0 findings before the commit; commit
   `S0/records: the draft delivery record of S0/WP7 and the acceptance inputs`. Do not push.

## Rules

Read `AGENTS.md`, `.claude/agents/researcher.md`, `org/PROTOCOL.md` section 8 and `org/schemas/delivery.schema.yaml` first. Use the
Edit and Write tools only (no sed -i, cat >>, heredocs, shell splices). Python only through
`UV_PYTHON_PREFERENCE=only-managed uv run`; no bare python. No fetch. The repository is public: no private paths (never write a
home, temp or scratchpad path), no host or personal names, no AI attribution; product documents name no model vendor. The records
checker has a `prose-missing-path` rule: do not mention a not-yet-existing path in backticks in prose. Scratch names prefixed
`rec-` under the session's scratchpad folder, checked absent before writing. Kill only by a pid you started; delete only files you
created by exact path. Never touch the real lock, queue, spool, `ops/logs` writers or `~/.glassbox`. End with a COMPLETE report:
sha, what was RUN and READ, every item's status with any `unmet` or limit, and anything you could not establish.
