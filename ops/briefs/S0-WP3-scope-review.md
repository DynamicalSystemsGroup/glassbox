# S0/WP3 scope review (the agent library and the rules that bind it)

A fresh vocabulary re-check of `ops/work-packages/S0/WP3-scope-of-work.md` at facae8b, against `origin/dev` at 89d8e44 and the
limits as loosened by OD-33. The reviewer had no write tool; its reply is summarised here by the delivery PM.

## Pass 1 (facae8b): push back, seven blocking items and five notes

Sound: `uv run org/tools/records.py check` exits 0, every backticked path resolves, the count of 24 agent files, the counts of
pushbacks against the worklog (four builder breaches, five by the delivery PM), the quoted register lines and commits, the
T10 team template, the estimate of 8 under the cap and the unit points matching the team points, and no vendor name, private
path, attribution or personal name. Blocking: the Queue and pacing paragraph named a step-back package with no id, OD-31 on a
branch and an in-flight limit of 2 (now S0/WP20, on `dev`, and 4 by OD-33); the claim that a word search finds no record of
work by `systems-architect` was false (WP4a-U3 onward); the capability map exists and has no row for the agent library (the
library is a shared file kept by S0); "the phase-0 reviews all state exit codes read" held for four reviews only; the
glossary's exact rules for "work package" (never "package" alone) and "scope of work" (in work records, never "this scope").
Notes: the guard-hook sentences contradicted each other; "tool" used in the agent runtime's sense; the branch was behind `dev`.

## Fixes (3c65cae)

All applied by a scope writer; `origin/dev` merged first (the only overlap is the plan's est line, kept at 8); requirements,
units and points unchanged. On the guard hook the ACE ruled the other way from the review's suggestion: desktop worktree
sessions read hooks and settings from the main checkout, which is on `dev`, so the guard hook is live now; it depends on the
main checkout staying on `dev` (or on `dev` reaching `main`), and P5 records whether it was live. The scope says so in its
open decisions, its risks, R1(g) and the uv-only paragraph (the phase-0 report is cited as written before the switch).
Checked by the delivery PM: `records.py check` exits 0 with 0 findings; a grep finds no bare "package" naming a work
package (one line break, "package's", continues "work"), no "this scope" without "of work".

## Carried

- The ordering "queued after S0/WP7 and S0/WP20" may no longer bind at four work packages in flight; the PM rechecks it
  against the limit when the work package starts.
- The wording fixes had no second read.
