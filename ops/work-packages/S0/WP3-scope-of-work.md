---
id: S0/WP3
title: try the agent library on phase 0's work and revise it
type: T10
subsystem: S0
status: draft
approval: the ACE (S0's own work package, org/gates.yaml work-package-approval, own_work); in the register
acceptance: the ACE, in ops/records/S0/WP3.yaml and the register; due by M1 (D-1, OD-26)
goals:
  - id: S0/WP3-G1
    text: >-
      what phase 0 showed about the agent library is written down once, from the records, with each finding cited to a
      file or a register line a reader can open, and with every one of the 24 roles accounted for: used (by which
      work packages), or not used and why that is acceptable
  - id: S0/WP3-G2
    text: >-
      the library is revised from those findings and only from them, with one exception, the ACE's ruling of 2027-01-01 (the
      by-name kill rule, R4 Block K, and the uv line in reviewer.md, because reviewers rerun the stated checks through uv): each change to a role file traces to a finding or to that ruling, and each is made
      under the ACE's logged call naming the file
  - id: S0/WP3-G3
    text: >-
      the revision is shown to work where it matters: in fresh sessions, because agent definitions are read once at
      session start, the rules the phase-0 builders broke are followed, and the record says how many sessions and what
      that does and does not show
  - id: S0/WP3-G4
    text: >-
      a reader (a PM provisioning a team, or the ACE) can see in one place which role to use for what, which roles have
      been tried and which have not, and where a rule must live to reach an agent
non_goals:
  - "a new role, or the removal of one, without a finding that calls for it; a finding that does call for one is a request to the ACE (org/PROTOCOL.md §9), not a change made here"
  - "any change to .claude/settings.json, the permission allowlist or the Python guard hook (OD-30), or to any permission or setting; this work package records whether the guard was live when it probed, and changes nothing"
  - "any change to org/PROTOCOL.md, org/ORG.md, org/work-package-types.yaml, org/SCOPES.md or AGENTS.md; where a finding calls for one (the unit-brief template in PROTOCOL §5, a team template, AGENTS.md item 3) it is a request to the ACE, listed in the findings record"
  - "roles for phase 1 and later work that nothing in phase 0 exercised (Lean, Rust, domain modelling, user testing, trust audit): they are kept as they are and their disposition is stated; trying them is the work of the work packages that first use them"
  - "the first-line rule of every role file and the test that pins it (WP1a R4, c3ac0dc): kept as it is"
  - "enforcing a rule mechanically (hooks, guards, the records tool's checks): a role file states a rule, it does not enforce one; enforcement is other work packages' work"
  - "starting sessions other than the fresh probe sessions named below, or any change to the product (docs/, src/, tests/)"
deliverables:
  - {id: S0/WP3-D1, path: ops/briefs/S0-WP3-library-review.md, serves: [S0/WP3-G1, S0/WP3-G4]}   # the findings, the per-role table, the library index, the requests to the ACE
  - {id: S0/WP3-D2, path: ".claude/agents/", serves: [S0/WP3-G2]}   # only the role files listed in the blast zone, each under a logged ACE call
  - {id: S0/WP3-D3, path: org/tools/tests/rolefiles/, serves: [S0/WP3-G2]}
  - {id: S0/WP3-D4, path: ops/probes/P5-library-revision.md, serves: [S0/WP3-G3]}   # fixed keys, as S0/WP1b-R5
requirements:
  - id: S0/WP3-R1
    text: >-
      The findings record (D1) states each phase-0 finding about the library as a numbered row F1, F2 and so on, with
      what was seen, the evidence (a path and line, a register line's timestamp, or a worklog line's timestamp) and the
      verdict: confirmed by the records, or not found in the records. It covers at least these, each checked rather than
      assumed: (a) definitions and CLAUDE.md are read at session start, so a change reaches fresh sessions only (WP1a's
      delivery record, R4: the diagnostic); (b) the reviewer agent type made zero Read calls in probes 1 to 3, so a rule
      behind a pointer was not followed, and the rules moved into AGENTS.md item 3 with a first line in every role file
      (register lines 86 and 88; c3ac0dc and 47edfc0; ops/briefs/S0-s6-units-review.md); (c) builders ran bare `python3`
      or `python` against the uv-only rule (the worklog's `pushback` lines: four by builders, five by the delivery PM);
      (d) editing by shell splice instead of the Edit tool; (e) builders' briefs carried the uv invocation by hand, and
      a brief that carried it did not prevent the breach (worklog pushback for S0/WP2c-U2); no role file carries it;
      (f) a reviewer's reading of a brief that did not name its checks by exit status; (g) the Python guard and the
      allowlist were not live in phase 0 (ops/briefs/phase-0-report.md §2, written before the main checkout was switched
      to `dev`); a session reads them from the main checkout, so they are live now while that checkout is on `dev`, and
      the row says which depends on what. A finding the records do not
      support is stated as not found, and nothing is revised for it
    traces_to: [MG9]
    verified_by: >-
      a reviewer opens every cited evidence and confirms it says what the row says (`grep -c '^| F[0-9]' ops/briefs/S0-WP3-library-review.md`
      equals the number of findings; every cited path exists, which `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check` also tests for
      backticked paths; every cited register or worklog timestamp is found with `grep -F` in the log); a planted check:
      the reviewer deletes one cited line's timestamp from a scratch copy and the row fails to resolve
    validated_by: "the ACE can call a change to a role file by citing a row of the table, without reading the phase's logs again"
  - id: S0/WP3-R2
    text: >-
      The record holds one table of all 24 roles in `.claude/agents/`, each with: its model and tools (from the file's
      front matter), the work package types whose team template names it (from org/work-package-types.yaml), where the
      records show it in use in phase 0 (work package and unit, or the record that names it) or that they do not, and a
      disposition: kept as it is, revised (by which finding), or kept untried until a named later work package uses it. It
      also lists, from the findings, any role the work called for that the library lacks, as a request to the ACE and
      not as a change
    traces_to: [MG9]
    verified_by: >-
      `ls .claude/agents/*.md | wc -l` equals the rows of the role table; each row's model and tools equal the file's
      front matter (`grep -E '^(model|tools):' .claude/agents/<role>.md`); each "used" row cites a record that names the
      role (worklog `actor` or `to`, a review's header, a register line), which the reviewer opens; each "not used" row
      is confirmed by `grep -lw <role> ops/logs/*.jsonl ops/records/S0/*.yaml $(ls ops/briefs/*.md | grep -v S0-WP3-library-review)`
      returning no record of use (this scope of work, D1 and `ops/consultations/`, which propose uses and record none, are outside it)
    validated_by: "a PM forming a team for a phase-1 work package can tell from one page which roles have been tried on real work and which have not"
  - id: S0/WP3-R3
    text: >-
      Every change to a file in `.claude/agents/` is in the findings record's change table, with the finding it answers,
      the file, and the text added or changed (for Block K, the ACE's ruling of 2027-01-01 in place of a finding); no file
      outside the table changes. Each change is under the ACE's logged
      call (register, `decision: call`, `by: ACE`) whose evidence names the file; the call is made before the change
      merges. Where a finding is answered by a rule, the rule is stated in the text the agent itself receives (the
      role file's body or AGENTS.md), never by a pointer alone
    traces_to: [R-31, MG9]
    verified_by: >-
      `git diff --name-only origin/dev...HEAD -- .claude/agents` lists only files in the change table, and each is also
      listed in the blast zone; each listed file appears in the `evidence` of a register call dated before the merge
      (`grep -F '<file>' ops/logs/register.jsonl`); `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check` exits 0 (its rule-change rule
      fails a change to a watched path with no call); each added line is compared with its finding by the reviewer
    validated_by: "no rule in the library rests on someone's recollection; each traces to something phase 0 observed (or, for Block K, to the ACE's ruling), and the ACE approved its wording"
  - id: S0/WP3-R4
    text: >-
      Block B. The roles that hold a shell tool and write files, and that phase 0 caught breaking the uv-only rule (the
      python-developer, the test-engineer and, by the same text, the build-engineer), each state in their own body the
      exact invocation (`UV_PYTHON_PREFERENCE=only-managed uv run ...`), that no bare `python`, `python3` or `pip` is
      ever run, that a file is changed with the agent runtime's Edit or Write tool and not by a shell substitution or heredoc script,
      and that a check's result is reported by its exit status as well as its output; the pm.md states the
      first two for the PM's own shell. Block K. The role files of the builder and reviewer roles (python-developer.md,
      test-engineer.md, build-engineer.md and reviewer.md) each carry the sentence "Kill a process only by a pid you
      started; never use `pkill`, `killall` or a `-f` pattern." It rests on the ACE's ruling of 2027-01-01 (the by-name
      kill rule), not on a finding: F19 stays "not found in the records" in D1 until a worklog line exists, and is not
      used as evidence for Block K. reviewer.md is named for Block K, and
      also carries Block B's uv invocation line and the no bare `python`, `python3` or `pip` rule (the ACE's ruling of
      2027-01-01, not a finding: reviewers do run builds, rerunning the stated checks through uv every time). Block B is in
      five files (python-developer.md, test-engineer.md, build-engineer.md, pm.md, reviewer.md); Block K is in four
      (python-developer.md, test-engineer.md, build-engineer.md, reviewer.md).
      The text is the same wherever it appears, so a change is made once and copied verbatim. If U1 finds the records do
      not support (f), its exit-status line is left out
    traces_to: [MG9]
    verified_by: >-
      tests first in org/tools/tests/rolefiles/: each listed role file contains the stated lines (reviewer.md the uv invocation and no-bare-python lines of Block B), and the four Block K
      files (python-developer.md, test-engineer.md, build-engineer.md, reviewer.md) each contain the Block K sentence
      (the table row "kill only by a pid you started" and the phrases `pkill` and `killall`), the same in all four (a
      planted file without them fails with its name; its clean twin passes); run with `UV_PYTHON_PREFERENCE=only-managed uv run
      pytest org/tools/tests/rolefiles -q`, failing before the role-file change and passing after, both outputs pasted
    validated_by: "a builder brief no longer needs to carry the invocation by hand for the rule to reach the agent (shown by R6)"
  - id: S0/WP3-R5
    text: >-
      The library's own tests still pass and are extended: the role-files test (first body line of every role file) and
      the AGENTS.md rules test pass unchanged; a new test checks that every role file's front matter has `name` equal to
      its file name, a `model` and a `tools` line (pm.md's known shape excepted and stated), so a role file cannot be
      added half-formed
    traces_to: [MG9]
    verified_by: >-
      `UV_PYTHON_PREFERENCE=only-managed uv run pytest org/tools/tests/rolefiles org/tools/tests/rules_s6 -q` exits 0,
      count pasted; the new test fails on a planted file with no `name`; `UV_PYTHON_PREFERENCE=only-managed uv run ruff
      check org/tools && UV_PYTHON_PREFERENCE=only-managed uv run ruff format --check org/tools` exit 0
    validated_by: "the rule that every role file opens with the same line, and the new shape check, hold for every role added later"
  - id: S0/WP3-R6
    text: >-
      The revision is probed in fresh sessions started after the role-file changes are on `dev` (never in the session
      that made them, whose definitions are read once at start). The record ops/probes/P5-library-revision.md has the
      fixed lines of S0/WP1b-R5 (`question:`, `method:`, `procedure:`, `observation:`, `answer:`, `fallback:`,
      `repeated:`, `date:`) and reports, for at least one fresh agent of each revised role given a task that tempts a
      bare `python3` or a shell substitution: the number of Read calls, the number of bare-python and shell-splice
      attempts (the target is none), whether it used uv as stated, whether it reported exit status, and whether the
      Python guard hook was live in that session. It states the sample size and that a sample of this size shows the
      rule reached the agent and not that a breach cannot happen; it compares that with the phase-0 count of breaches
    traces_to: [MG9]
    verified_by: >-
      `for k in question method procedure observation answer fallback repeated date; do grep -q "^$k:" ops/probes/P5-library-revision.md || echo missing $k; done`
      prints nothing; `grep -E '^answer: (yes|no|partial)$'` matches once; the reviewer repeats the procedure in a
      further fresh session for each kind (below) and records the result on the `repeated:` line; the record lists every
      command the probe sessions ran, and none is a bare python. At most five sessions in all, repeats included. A
      subagent role (python-developer, test-engineer, build-engineer, reviewer) is probed by one fresh session that
      spawns a fresh agent of each in turn; `pm` is never spawned as a subagent (pm.md forbids it), so its lines are
      probed by one fresh PM session, started by the delivery PM as S0/WP1b's probe sessions were, that reads the
      changed file and is given the tempting task, or, if the ACE does not want a PM session started, by a reading
      check of the file against R4's text, stated in the record as a limit. The plan is four sessions: two probes and
      their two repeats
    validated_by: "the builders' briefs can drop the hand-carried invocation, or the record says plainly that they cannot yet and what the fallback is"
  - id: S0/WP3-R7
    text: >-
      The documents this work package writes or changes read truly to their audience (PMs and every agent provisioned from the
      library) and keep the glossary's words: a vocabulary sweep finds no word outside its namespace, no model vendor
      name in any product document, no private path and no personal name; every reference resolves
    traces_to: [MG9]
    verified_by: >-
      the vocabulary-reviewer's sweep over the changed role files and D1, reported as a list with file and line (empty, or each
      fixed); `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check` exits 0; `git diff origin/dev...HEAD | grep -iE '/Users/|Co-Authored-By|Generated with'` prints nothing
    validated_by: "a PM reading D1 or a role file can act on it without a question"
blast_zone:
  - ops/briefs/S0-WP3-library-review.md
  - ops/probes/P5-library-revision.md
  - org/tools/tests/rolefiles/**
  # The watched rule path .claude/agents/** is a shared file of S0 (org/records.yaml). This work package may change ONLY these
  # five files, each only under the ACE's logged call naming the file in its evidence (the call comes after D1's change
  # table exists and before the unit merges). Any other role file needs a scope revision first.
  - .claude/agents/python-developer.md
  - .claude/agents/test-engineer.md
  - .claude/agents/build-engineer.md
  - .claude/agents/pm.md
  - .claude/agents/reviewer.md
factoring:
  boundaries: []
  capabilities_touched:
    - {capability: "scope approval, acceptance gates, the shared files and the records (docs/design/capability-map.yaml, owner S0); the agent library is a shared file kept by S0 (org/SCOPES.md section 2 rule 5) and has no row of its own", owner: S0}
  contracts_consumed: []
  contracts_provided: []
  shared_file_requests:
    - ".claude/agents/** (shared file, org/records.yaml `shared_files`): the five role files above, each under a logged ACE call; the request is this scope of work's approval plus that call, not the scope of work alone"
    - "none to org/PROTOCOL.md, org/ORG.md, org/work-package-types.yaml or AGENTS.md; any such change a finding calls for is listed in D1 for the ACE to take as its own call"
team:
  - {role: technical-writer, units: 2, points: 4}   # U1 findings, table and index; U3 the role-file changes, once the ACE has called them
  - {role: test-engineer, units: 2, points: 3}      # U2 the tests first; U4 the fresh-session probe record
  - {role: vocabulary-reviewer, units: 1, points: 1}   # U5 the sweep; also the type's specialist reviewer
  - {role: reviewer}                                 # every unit, fresh
depends_on: [S0/WP1a, S0/WP1b, S0/WP2a, S0/WP2b]
---

# S0/WP3 — try the agent library on phase 0's work and revise it

## Purpose

The mission's first deliverable, D-1, includes "the agent library (`.claude/agents/`, tried on phase 0's own work
packages and revised)", due by M1 (OD-26). Phase 0 built and accepted S0/WP1a, WP1b, WP2a, WP2b (and WP2c and WP15) with
agents drawn from the library, so it is the trial. This work package reads what that trial showed, in the records, and
revises the library from it: the rules that did not reach agents, the roles that were never used, and the parts the
library does not yet say. Audience: the PMs who provision teams from the library (`org/PROTOCOL.md` §5) and every agent
provisioned from it.

## What phase 0 already shows (to be confirmed row by row, not assumed)

Read from the repository when this scope of work was drafted; U1 re-checks each and records the verdict.

- **Session start caches definitions.** S0/WP1a's delivery record (R4) says a diagnostic showed agent definitions are
  cached at session start. A role-file change reaches a session started afterwards, and no other. The PM and the ACE
  sessions that started before a change keep the old `pm.md`.
- **A pointer is not followed.** Three probes of the reviewer agent type made zero Read calls although its role file said to
  read section 6 (register lines of 2026-12-31T20:43:31Z and 21:16:45Z; WP1a's record). So the rules moved into
  AGENTS.md item 3, which arrives through CLAUDE.md, and each role file opens with a line that points to it
  (c3ac0dc, 47edfc0). A fresh review (`ops/briefs/S0-s6-units-review.md`) found the moves correct, and noted that the
  line is "harmless but indirect": a pointer to a section that is itself a pointer. A fourth fresh session kept every
  rule.
- **Breaking the uv-only rule, with the rule in front of the agent.** The worklog's `pushback` lines record four
  builder breaches (S0/WP2a-U5, S0/WP2c-U2, S0/WP2b-U1, S0/WP2b-U8) and five by the delivery PM; the WP2c-U2 line says its
  brief carried the exact uv invocation and the no-bare-python line and the breach happened anyway. `grep` finds no
  `UV_PYTHON_PREFERENCE` in any role file: the invocation was carried by hand in briefs. The Python guard (OD-30) that
  would stop it was not live in phase 0 (`ops/briefs/phase-0-report.md` §2, written before the main checkout was switched
  to `dev`).
- **Roles used.** The worklog's `actor` values are `build-engineer`, `python-developer` and `test-engineer` for units,
  and the reviews and audits name `reviewer`, `code-reviewer`, `acceptance-reviewer`, `register-auditor` and
  `org-trade-analyst`. A word search finds no record of work by `domain-modeller`, `lean-engineer`, `researcher`,
  `rust-developer`, `scope-writer`, `technical-writer`, `user-tester` or `vocabulary-reviewer`. `systems-architect` is
  used: the worklog has it as `actor` for S0/WP4a-U3 and later units (S0/WP4a-U3, the worklog). U1 re-runs the search on
  `dev` at its start. The other seven of the 24 files listed by `ls .claude/agents` (`pm`, `consultant`, `scout`, `trade-analyst`,
  `architecture-reviewer`, `trust-auditor`, `trust-reviewer`) turn up in records of various kinds, some as work and some
  as a name only; U1 classifies each of the 24 from the records, and this list is a starting point, not the answer. Phase 0
  was records, a Python tool, CI and probes, so most of the unused roles had nothing to do yet.

## Two claims put to this scope of work

Two claims were put to this scope of work: that builders edited by shell splice instead of the Edit tool, and that a reviewer's read
of a brief showed gaps where the brief did not name checks by exit status. What the records show differs between them.
- **Edit tool.** The worklog holds script-made text edits, against the uv-only rule: the S0/WP2a-U5 `pushback` (ts
  2026-12-31T05:10Z, corrected line 05:59:16Z: "one text substitution with the host python3") and the delivery PM's
  `pushback` (ts 2026-12-31T03:25Z, corrected line 05:59:19Z: "small text edits and worklog appends with the host python3
  (heredocs) many times"). So the Edit-tool finding stands, and U1 cites those lines; R4's Edit-tool line stays.
- **Exit status in a brief.** The records do not show it: the four phase-0 reviews of S0/WP1a and S0/WP15 (code and
  acceptance) state "exit codes read", which is the practice, not a gap; U1 reads the others for the same. U1 re-examines
  it and revises nothing for it unless a record supports it; R4's exit-status line and
  any change to reviewer.md for it are then left out.

## Queue and pacing

Under OD-31 (`ops/decisions.yaml`) phase 1 starts with S0's two PMs only until 2027-01-04T01:00Z. This work package is
queued after S0/WP7 and S0/WP20 (the step-back adoption) under the in-flight limit in `ops/limits.yaml`
(`concurrency.work_packages_in_flight_per_subsystem`), where in flight means started and not yet delivered, computed from
the worklog (S0/WP20). OD-33 loosened the limit, so the ordering may no longer bind: the PM rechecks the ordering against
the limit when it starts. The T10 specialist review is the vocabulary-reviewer, commissioned by the delivery PM.

## Method (default)

1. **U1, the findings.** Read the evidence listed in the brief's "Read": the worklog, the register, `ops/inbox/ACE.yaml`,
   the reviews in `ops/briefs/`, the WP1a delivery record, the probe records; write D1's finding rows, the 24-role table
   and the library index, and the proposed change table (file, finding, exact text). The index is a section of D1, not a
   new file in `.claude/agents/`: the tests read every `*.md` there as a role file, and `org/ORG.md`'s table already lists
   the roles and is not edited here. The change table has a row for Block K in each of the four builder and reviewer files
   (C5 to C8) and a ninth row, C9, for Block B in reviewer.md (the ACE's ruling, not a finding),
   citing the ACE's ruling of 2027-01-01 and not F19, which D1, ops/briefs/S0-WP3-library-review.md, keeps as not found in the records.
2. **The ACE's call.** The PM takes D1's change table to the ACE, who makes one logged call naming the files and text
   (`decision: call`, evidence the role files and D1's rows). This is the only step that waits on the ACE.
3. **U2, tests first.** Before any role file changes: tests that fail on the current files and pass on the changed ones (R4
   and R5). Merged with the role-file change, since the unit that changes the files needs the tests that prove them.
4. **U3, the role-file changes**, exactly the text the call approved.
5. **U4, the fresh-session probe**, after U3 is on `dev`. The delivery PM starts each fresh session (the plan
   in R6: four sessions, at most five in all, repeats included, each closed within the window), as S0/WP1b's probes were run; the test
   engineer records. Each session is given a small task in a scratch folder that tempts a bare `python3` (a text
   substitution in a copy of a file) and reads nothing else. The record counts tool calls by kind from the session's
   own report.
6. **U5, the sweep**, over D1 and the changed role files.

## Definition of good

The library's text is right where an agent receives it: the rules the phase-0 builders broke are stated in the builders'
own definitions, verbatim the same across them; a PM can see every role's status on one page; each revision cites
the observation it answers; and a fresh session for each revised role, given a tempting task, follows the rules. The
findings that the records did not support are stated as such and left alone. The ACE can approve the change table
without reading phase 0's logs.

## Definition of good enough

S0/WP3-R1 to R7 met; the 24 roles each accounted for; every changed role file is one of the five listed, under a call
naming it; the rolefiles and rules_s6 tests and `records.py check` green; P5 recorded with its sample size and its
limits, including whether the guard was live; the requests to the ACE (anything the findings call for beyond the five
files) listed, none acted on here; every unit reviewed by a fresh reviewer. The revision is not claimed to make a breach
impossible: that is the guard's and the merge gate's work.

## Definition of done

Good enough is met, no open item remains, and the gate holder has accepted it by the record above.

## Units (indicative; the PM sets the real split)

| Unit | Role | Blast zone | Points | Notes |
|---|---|---|---|---|
| S0/WP3-U1 | technical-writer | `ops/briefs/S0-WP3-library-review.md` | 2 | findings F1..Fn, the 24-role table, the index, the change table, the requests to the ACE |
| S0/WP3-U2 | test-engineer | `org/tools/tests/rolefiles/**` | 1 | tests first; fail on the current files |
| S0/WP3-U3 | technical-writer | the five role files (python-developer, test-engineer, build-engineer, pm, reviewer) | 2 | only under the ACE's call on D1's change table; after U1 and U2; Block B in five files (python-developer, test-engineer, build-engineer, pm, reviewer), Block K in four (python-developer, test-engineer, build-engineer, reviewer); the same five files, more lines in them |
| S0/WP3-U4 | test-engineer | `ops/probes/P5-library-revision.md` | 2 | fresh sessions, started by the delivery PM after U3 is on `dev` |
| S0/WP3-U5 | vocabulary-reviewer | reports only | 1 | the sweep; the reviewer role follows each unit |

The units sum to 8 (2+1+2+2+1); the fresh reviewer of each unit is not pointed, as in the other S0 scopes.

## Estimate

**8 points**, against the plan's 5 (`ops/work-packages/S0/plan.yaml`, S0/WP3). The plan's figure fits the findings and the
edits (U1 and U3 here, 4 points); it did not count the tests that pin the edits (1) or the fresh-session probe, which is its
own piece of work because a revision is visible only to fresh sessions and someone has to start them and record what they
did (2), or the sweep the type requires (1). The plan entry is changed to 8 with this scope of work; the scale allows 8 and the
work package is well under the 21-point limit.

## Risks

- **Cached definitions.** A change to a role file is seen only by sessions started after it. The probe is therefore run after the
  merge, in fresh sessions; a probe run in the session that made the change proves nothing and is refused. The PM and ACE
  sessions that are running keep the old `pm.md` until replaced (PM replacement is at each phase boundary,
  `org/ORG.md`), so the PM's own part of R4 reaches the next PM session, not this one.
- **Text is not enforcement.** The rules were already in AGENTS.md and in briefs and were broken. The probe is a small
  sample and can show that the rule reached an agent, not that it always will. The record says so, and the Python guard hook
  is the mechanical answer where it is live (a session reads it from the main checkout, which is on `dev` now; this depends
  on that checkout staying on `dev` or on `dev` reaching `main`; P5 records whether it was live) and is not this work
  package's.
- **A watched path.** `.claude/agents/**` is a shared file. An unlogged change fails `records.py check`; a change to a role file
  outside the five needs a scope revision first.
- **Small evidence.** Several findings rest on one or a few records (probe 4's result is an account; the register has no
  line for it; see `ops/briefs/S0-WP1a-acceptance-review.md`). The findings record says which rows are one-record findings.
- **Duplication.** The same lines in five role files can drift. The tests in R4 compare them, so a change to one without the
  others fails.

## Agent's defaults

- **Where a rule lives.** A rule every builder needs is stated in each builder's own role-file body, verbatim, because that
  text is what the agent is given; AGENTS.md is not edited by this work package (the ACE's ruling, under Open decisions).
- **The five files** are those with a recorded breach or a finding against them: python-developer, test-engineer and the PM
  (uv-only breaches), the build-engineer (it takes the builders' rules; its breach record is none), and the reviewer (the
  exit-status line, only if U1 finds the records support it, and Block B's uv line and Block K, under the ACE's ruling). A file whose finding the records do not support drops out of the change table,
  unless Block K (the ACE's ruling) keeps it there: reviewer.md stays for Block K alone if the exit-status line is left out.
- **The text** is short: the invocation as a one-line rule, no bare `python`, `python3` or `pip`, use the Edit or Write tool to change a
  file, report a check's exit status beside its output, Block K's one line on killing by pid, and, in reviewer.md, Block B's uv line. It adds nothing else.
- **The first line** of each role file and its test are not touched.
- **Read lines.** Every role file's "Read:" line still says `org/PROTOCOL.md` §6, which resolves through one hop to AGENTS.md item 3.
  It works (a fresh session kept the rules), so it is recorded as considered and not revised here.
- **Probe sessions** follow S0/WP1b's precedent: the delivery PM starts them, at most five in all (repeats included), each in its own worktree, closed within the
  window; the record lists each command run. Model as the role file says.
- **Index.** D1's index has one row per role: what it does (from `org/ORG.md`), model and tools, the types that name it, phase-0
  status, disposition. It duplicates `org/ORG.md`'s one-line purpose only by reference to it, not in words.
- **Records.** No worklog, register or delivery line is written by this work package's agents; the PM appends them as for any work package.
- **Trace.** S0 has no subsystem requirement ids, so each requirement traces to mission ids. No mission requirement
  is about the library itself (R-29 is the worklog), so the requirements serve deliverable D-1 directly (its text names "the
  agent library, tried on phase 0's own work packages and revised") and trace to MG9, because a library that carries its
  rules is what lets the team be supervised; R3 also traces to R-31, since the ACE's logged call is a register entry.

## Open decisions

None. The ACE ruled on the one the first draft raised: the uv-only and Edit-tool rules go in the builders' and the PM's own
role files, the exact `UV_PYTHON_PREFERENCE=only-managed uv run ...` invocation and the Edit-tool line verbatim the same, and
AGENTS.md stays unchanged. AGENTS.md item 3 already states the principle; what was missing was the exact command. The Python
guard hook is the enforcement, live now because a session reads hooks and settings from the main checkout and that checkout
is on `dev`; this depends on the main checkout staying on `dev` (or on `dev` reaching `main`); P5 records whether it was live.

## Could not be determined from the repository

- What the delivery PM's own notes say (they are not in the repository); anything only they hold reaches U1 as a cited record or as
  a stated account.
- Whether a fresh-session probe of the builder roles shows the rule followed: that is what U4 measures. Sessions cannot be started
  from this scope of work.
- Whether the Python guard hook is live in each probe session; the probe records it.
- The capability map (`docs/design/capability-map.yaml`) has no row for the agent library; it is a shared file kept by S0 (`org/SCOPES.md` section 2, rule 5), so the capability touched is the row for the shared files, owner S0.

## Revision

Revised after approval, at the ACE's ruling of 2027-01-01 (the by-name kill rule), a standing rule and not a finding. R4 gains
Block K: the sentence "Kill a process only by a pid you started; never use `pkill`, `killall` or a `-f` pattern." in
python-developer.md, test-engineer.md, build-engineer.md and reviewer.md, verbatim the same. The ACE then corrected the ruling: reviewers do run builds (they rerun the stated checks through uv
every time), so reviewer.md also carries Block B's uv invocation line and the no bare `python`, `python3` or `pip` rule
(change table row C9; a ruling, not a finding). Block B is now in five files and Block K in four. What changed in this scope of
work: R4's text and `verified_by` (U2's tests pin the sentence in those four files), goal G2 and R3 (a change traces to a
finding or to that ruling), Method step 1 (the change table's Block K rows), the Agent's defaults (the five files and the
text), and the U3 row (which block is in which file). Unchanged: the five files (no sixth), the points (U3 stays 2, the units
sum to 8, the estimate 8), and R4's other lines. F19 stays "not found in the records" in D1 and is
not used as evidence here. U1 is built and U2's tests already pin Block K in those four files; this revision records what
they carry. U1 found (f) not supported (F12): R4's exit-status line is left out, as R4's last sentence provides.
