# S0/WP7-U7 brief: the log, the findings, the rows, and the checkers

Package S0/WP7 (T1, a spike under the spike rules), unit U7, builder role researcher, branch `S0-WP7-U7` (worktree
`/Users/z/Documents/GitHub/glassbox-wt/S0-WP7-U7`, from dev at d01803c, with U1 to U6 all on dev). Its requirements are
R5, R6 and R7 in `ops/work-packages/S0/WP7-scope-of-work.md` (the texts of `S0/WP7-R5`, `S0/WP7-R6` and `S0/WP7-R7`:
verified_by and validated_by) and the U7 row of the units table (blast zone below), plus the sections "Definition of good",
"Definition of good enough" and "Risks". Read them first. This unit is PRODUCT content (docs and spikes). It is the last
unit of the package.

## Blast zone (write nowhere else)

`spikes/walking-skeleton/LOG.md`, `spikes/walking-skeleton/hygiene/**`, `docs/design/skeleton-findings.md`,
`docs/design/skeleton-checks/rows/walking-skeleton.rows.yaml`, `docs/design/skeleton-checks/landed.yaml`,
`docs/design/skeleton-checks/skeleton-checks.schema.yaml`, `docs/design/skeleton-checks/check_rows.py`, and this brief and
your review report under `ops/briefs/`. Anything else you need changed: stop and say so.

## Deliver

1. `spikes/walking-skeleton/LOG.md`: the T1 record (R7): the question, the calls it informs (S0/WP4b's decisions, the
   contracts of S0/WPn+1a and WPn+1b, LD2's residual check), the time box, and for each experiment what was run, the exact
   command and what was seen, including failures and dead ends. Assemble it from the unit logs (each unit keeps its own in its
   directory: `image`, `server`, `pool`, `lean-status`, `lean-real`, `worker`), without rewriting their evidence; a line says
   which unit log holds the detail. Record the size of each piece of glue in lines (input to the custom-code ledger, R-21),
   and what would break on a Lean or Mathlib bump (R6). Every Python command begins `UV_PYTHON_PREFERENCE=only-managed uv run`.
2. `docs/design/skeleton-findings.md`: for each call, what the skeleton shows and how sure it is, with the numbers and a
   pointer to a log entry. Start from `spikes/walking-skeleton/findings-draft.md` (19 to 20 numbered findings kept in git for
   you, not reviewed: verify each against the unit log it cites before you use it; drop or correct what the logs do not
   support). Measurements after the VM change (6 CPUs, 20 GiB) are not comparable with U1 to U4 (4 CPUs, 8 GiB): say so.
   Keep the ACE's framing: the rows and findings inform the design and are never evidence that a trust property holds in the
   product (a throwaway skeleton result is never acceptance evidence).
3. The rows (R5): `docs/design/skeleton-checks/skeleton-checks.schema.yaml`, `check_rows.py` (with `--landed-form` and
   `--landed`), `rows/walking-skeleton.rows.yaml` and `landed.yaml`, exactly as the R5 text reads. This package claims only LD1
   and the reflection half of LD2's view; LD2's Confirm half, LD3 and the module manifest read `not exercised (moved to
   S0/WP7c)`; view-integrity cannot read `holds` unless `docs/design/client-matrix-findings.md` exists with the header line
   `accepted by S0/WP7b` (default deny); rows for B3, B5, B8 and B13 read `holds` only for planted cases. A `holds` row names
   the `run.sh` step and the log entry and cites the command, the date and exit status 0 (and the log entry has the same
   command and status). `landed.yaml`: the decisions of S0/WP4b from its delivery record or, until there is one, its plan
   state: find it (the work package files for WP4b under `ops/`); if nothing usable exists, stop and tell the delivery PM
   rather than invent decisions. Each planted file fails with its named message (the list in R5's verified_by: a missing LD, a
   verdict outside the list, a 1.0 version, a row without the scope field, a `holds` row with no command, a `holds` row for the
   view-integrity half without the accepted header, a `holds` row whose log entry has a different command or a non-zero exit, a
   `holds` LD3 row, a malformed `landed.yaml`, a B13 row reading `holds` for an unplanted case): shown failing BEFORE the
   checker passes it.
4. `spikes/walking-skeleton/hygiene/steps/`: `hygiene` (R6: the diff inside the blast zone; every source file begins with the
   throwaway notice; nothing under the spike is referenced from outside it, `docs/design/skeleton-checks/` cites only `LOG.md`;
   no vendor name, absolute home path or personal name; every Python command in the log begins
   `UV_PYTHON_PREFERENCE=only-managed uv run`; `records.py check` exits 0; planted inputs: a file without the notice, a home path,
   a vendor name, a personal name, a file outside the zone), `findings-cite` (every finding cites an existing log entry; exits
   non-zero on a planted finding that cites none; and the finding for LD1 carries the sentences R8 requires: `blocked` holds
   only for the pinned v4.37.0, is not a proof, and the separate process is the default) and `all` (runs every unit's steps;
   at most one hour warm; check the time against R3's tolerance). Steps are files found by `run.sh`'s glob: edit no other
   unit's file and not `run.sh`. The vendor-name list for the search must not be committed as vendor names in the tree
   (build it from something the repository already keeps out, read how `org/` and the existing hygiene tests do it, or hold the
   list where the checker reads it without the words appearing in a product document: ask the delivery PM if unsure).
5. Your review report goes to `ops/briefs/S0-WP7-U7-review.md` only after the reviewers have reported: the delivery PM
   writes it. You may not self-approve.

## Findings the reviewers and the ACE have already carried to you

`findings-draft.md` holds them; in particular: the emitter reads `proved` for a macro_rules-rewritten statement (binding by type
against a harness-built Expr, constants from allowed module roots only); the prelude bypass; symlink/fifo/special-file
copy-out refusals and the mktemp write; "container launches are built, never parsed"; claim code runs at elaboration;
aliases (an abbrev alias gets no status) and axioms (the floor item, not the status, carries them); the containment watches
are tripwires; the reflection's blind spots (local instance, user-defined Real, alias carriers, axiom claims reading as
ordinary statements, decoy names, names carried through as drafter text); `mutate.py` cannot mutate Lean and shell units; the
image has no Python (an image requirement for S0/WP10); the pid-guessing plant. Findings that bear on S0/WP4a and S0/WP4b
decisions become rows; findings for S2 and the B boundaries stay findings. B6 is `not exercised`.

## Constraints and rules for every builder

Lean is the only source of mathematical truth; the rows are findings, never assertions. Product documents name no model vendor
(the client matrix is named only as such). The repository is public: no secrets, no private paths, no personal names beyond
published authorship, no AI attribution. The smallest change that meets the requirement. Test first where you build: each
planted input is written and shown failing BEFORE the code that passes it. Kill only by a pid you started; never pkill,
killall or `-f` patterns. Delete only files you created, by exact path; never a glob in a shared directory. Use the Edit and
Write tools, not `sed -i`, `cat >>`, heredocs or shell splices (the shell-write guard refuses them). No bare python, python3 or
pip; Python only through `UV_PYTHON_PREFERENCE=only-managed uv run`. No fetch of any kind without the delivery PM's approval
(PyPI counts): the checker is standard library plus what the repository's own uv project already locks (PyYAML and jsonschema
are in the root workspace; if `check_rows.py` needs something else, stop and ask). Docker: only `glassbox-` prefixed objects,
no prune, no `--privileged`, one heavy container at a time, every load time-bounded with a trap that kills its children (record
the pids). Scratch names are prefixed `u7-` and checked absent before writing, only under
`/private/tmp/claude-501/s/803360708716/scratchpad/`. Never touch the real lock, queue, spool, `ops/logs` or `~/.glassbox`; never run
the real gate, watchdog, audit or scheduled tasks. `-n 2` for pytest. Commit messages start `S0/WP7-U7:`; commit only when
`records.py check; echo rc=$?` (no pipe) shows 0 findings (its `prose-missing-path` rule: do not mention a not-yet-existing path in
backticks in prose). Do not push. End with a COMPLETE report message (the turn end is not a report channel): shas, for every
check the sentence a pass certifies, the outputs pasted, each planted input shown failing, and the exact environment of each
run (image digest, toolchain, Mathlib rev, arch, the VM's CPUs and memory from `docker info`).
