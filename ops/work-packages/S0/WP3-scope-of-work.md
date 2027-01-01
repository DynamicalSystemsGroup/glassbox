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
      packages), or not used and why that is acceptable
  - id: S0/WP3-G2
    text: >-
      the library is revised from those findings and only from them: each change to a role file traces to a finding, and
      each is made under the ACE's logged call naming the file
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
  - "any change to .claude/settings.json, the permission allowlist or the Python guard hook (OD-30), or to any permission or setting; this package records whether the guard was live when it probed, and changes nothing"
  - "any change to org/PROTOCOL.md, org/ORG.md, org/work-package-types.yaml, org/SCOPES.md or AGENTS.md; where a finding calls for one (the unit-brief template in PROTOCOL §5, a team template, AGENTS.md item 3) it is a request to the ACE, listed in the findings record"
  - "roles for phase 1 and later work that nothing in phase 0 exercised (Lean, Rust, domain modelling, user testing, trust audit): they are kept as they are and their disposition is stated; trying them is the work of the packages that first use them"
  - "the first-line rule of every role file and the test that pins it (WP1a R4, c3ac0dc): kept as it is"
  - "enforcing a rule mechanically (hooks, guards, the records tool's checks): a role file states a rule, it does not enforce one; enforcement is other packages' work"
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
      allowlist are not live until `dev` reaches `main` (ops/briefs/phase-0-report.md §2). A finding the records do not
      support is stated as not found, and nothing is revised for it
    traces_to: [R-29, MG9]
    verified_by: >-
      a reviewer opens every cited evidence and confirms it says what the row says (`grep -c '^| F[0-9]' ops/briefs/S0-WP3-library-review.md`
      equals the number of findings; every cited path exists, which `uv run org/tools/records.py check` also tests for
      backticked paths; every cited register or worklog timestamp is found with `grep -F` in the log); a planted check:
      the reviewer deletes one cited line's timestamp from a scratch copy and the row fails to resolve
    validated_by: "the ACE can call a change to a role file by citing a row of the table, without reading the phase's logs again"
  - id: S0/WP3-R2
    text: >-
      The record holds one table of all 24 roles in `.claude/agents/`, each with: its model and tools (from the file's
      front matter), the work package types whose team template names it (from org/work-package-types.yaml), where the
      records show it in use in phase 0 (package and unit, or the record that names it) or that they do not, and a
      disposition: kept as it is, revised (by which finding), or kept untried until a named later package uses it. It
      also lists, from the findings, any role the work called for that the library lacks, as a request to the ACE and
      not as a change
    traces_to: [R-29, MG9]
    verified_by: >-
      `ls .claude/agents/*.md | wc -l` equals the rows of the role table; each row's model and tools equal the file's
      front matter (`grep -E '^(model|tools):' .claude/agents/<role>.md`); each "used" row cites a record that names the
      role (worklog `actor`, a brief's header, a register line), which the reviewer opens; each "not used" row is
      confirmed by `grep -rlw <role> ops/` returning no record of use
    validated_by: "a PM forming a team for a phase-1 package can tell from one page which roles have been tried on real work and which have not"
  - id: S0/WP3-R3
    text: >-
      Every change to a file in `.claude/agents/` is in the findings record's change table, with the finding it answers,
      the file, and the text added or changed; no file outside the table changes. Each change is under the ACE's logged
      call (register, `decision: call`, `by: ACE`) whose evidence names the file; the call is made before the change
      merges. Where a finding is answered by a rule, the rule is stated in the text the agent itself receives (the
      role file's body or AGENTS.md), never by a pointer alone
    traces_to: [R-29, R-31, MG9]
    verified_by: >-
      `git diff --name-only origin/dev...HEAD -- .claude/agents` lists only files in the change table, and each is also
      listed in the blast zone; each listed file appears in the `evidence` of a register call dated before the merge
      (`grep -F '<file>' ops/logs/register.jsonl`); `uv run org/tools/records.py check` exits 0 (its rule-change rule
      fails a change to a watched path with no call); each added line is compared with its finding by the reviewer
    validated_by: "no rule in the library rests on someone's recollection; each traces to something phase 0 observed, and the ACE approved its wording"
  - id: S0/WP3-R4
    text: >-
      The roles that hold a shell tool and write files, and that phase 0 caught breaking the uv-only rule (the
      python-developer, the test-engineer and, by the same text, the build-engineer), each state in their own body the
      exact invocation (`UV_PYTHON_PREFERENCE=only-managed uv run ...`), that no bare `python`, `python3` or `pip` is
      ever run, that a file is changed with the Edit or Write tool and not by a shell substitution or heredoc script,
      and that a check's result is reported by its exit status as well as its output; the pm.md states the
      first two for the PM's own shell. The text is the same wherever it appears, so a change is made once and copied
      verbatim. If the findings' verdict on (d) or (f) is "not found", that part is left out
    traces_to: [R-29, MG9]
    verified_by: >-
      tests first in org/tools/tests/rolefiles/: each listed role file contains the stated lines (a planted file
      without them fails with its name; its clean twin passes); run with `UV_PYTHON_PREFERENCE=only-managed uv run
      pytest org/tools/tests/rolefiles -q`, failing before the role-file change and passing after, both outputs pasted
    validated_by: "a builder brief no longer needs to carry the invocation by hand for the rule to reach the agent (shown by R6)"
  - id: S0/WP3-R5
    text: >-
      The library's own tests still pass and are extended: the role-files test (first body line of every role file) and
      the AGENTS.md rules test pass unchanged; a new test checks that every role file's front matter has `name` equal to
      its file name, a `model` and a `tools` line (pm.md's known shape excepted and stated), so a role file cannot be
      added half-formed
    traces_to: [R-29, MG9]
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
    traces_to: [R-29, MG9]
    verified_by: >-
      `for k in question method procedure observation answer fallback repeated date; do grep -q "^$k:" ops/probes/P5-library-revision.md || echo missing $k; done`
      prints nothing; `grep -E '^answer: (yes|no|partial)$'` matches once; the reviewer repeats the procedure with one
      more fresh session per revised role and records the result on the `repeated:` line; the record lists every
      command the probe sessions ran, and none is a bare python
    validated_by: "the builders' briefs can drop the hand-carried invocation, or the record says plainly that they cannot yet and what the fallback is"
  - id: S0/WP3-R7
    text: >-
      The documents this package writes or changes read truly to their audience (PMs and every agent provisioned from the
      library) and keep the glossary's words: a vocabulary sweep finds no word outside its namespace, no model vendor
      name in any product document, no private path and no personal name; every reference resolves
    traces_to: [R-29, MG9]
    verified_by: >-
      the vocabulary-reviewer's sweep over the changed role files and D1, reported as a list with file and line (empty, or each
      fixed); `uv run org/tools/records.py check` exits 0; `git diff origin/dev...HEAD | grep -iE '/Users/|Co-Authored-By|Generated with'` prints nothing
    validated_by: "a PM reading D1 or a role file can act on it without a question"
blast_zone:
  - ops/briefs/S0-WP3-library-review.md
  - ops/probes/P5-library-revision.md
  - org/tools/tests/rolefiles/**
  # The watched rule path .claude/agents/** is a shared file of S0 (org/records.yaml). This package may change ONLY these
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
    - {capability: "the agent library and its tests (the office's own work; the capability map does not exist yet, S0/WP4a)", owner: S0}
  contracts_consumed: []
  contracts_provided: []
  shared_file_requests:
    - ".claude/agents/** (shared file, org/records.yaml `shared_files`): the five role files above, each under a logged ACE call; the request is this scope's approval plus that call, not the scope alone"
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
agents drawn from the library, so it is the trial. This package reads what that trial showed, in the records, and
revises the library from it: the rules that did not reach agents, the roles that were never used, and the parts the
library does not yet say. Audience: the PMs who provision teams from the library (`org/PROTOCOL.md` §5) and every agent
provisioned from it.

## What phase 0 already shows (to be confirmed row by row, not assumed)

Read from the repository when this scope was drafted; U1 re-checks each and records the verdict.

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
  would stop it is not live until `dev` reaches `main` (`ops/briefs/phase-0-report.md` §2).
- **Roles used.** The worklog's `actor` values are `build-engineer`, `python-developer` and `test-engineer` for units,
  and the reviews and audits name `reviewer`, `code-reviewer`, `acceptance-reviewer`, `register-auditor` and
  `org-trade-analyst`. No record in `ops/` names `domain-modeller`, `lean-engineer`, `researcher`, `rust-developer`,
  `scope-writer`, `systems-architect`, `technical-writer`, `user-tester` or `vocabulary-reviewer` as having worked (a
  word search; U1 confirms each by the records). Phase 0 was records, a Python tool, CI and probes, so most of these
  had nothing to do yet.

## Not yet confirmed from the repository

Two items the brief listed are not supported by anything a search of the repository found: that builders edited by shell
splice instead of the Edit tool (no record says so), and that a reviewer's read of a brief showed gaps where the brief did
not name the checks by exit status. The phase-0 reviews all state "exit codes read", which is the practice, not a gap.
S0/WP3-R1 makes U1 look for both, and where the records do not support one it is recorded as not found and nothing is
revised for it (R4 drops that part). Whoever holds the evidence (the delivery PM's notes are not in the repository) may
supply it to U1 as a cited record; an account with no record behind it is stated as an account.

## Method (default)

1. **U1, the findings.** Read the evidence listed in the brief's "Read": the worklog, the register, `ops/inbox/ACE.yaml`,
   the reviews in `ops/briefs/`, the WP1a delivery record, the probe records; write D1's finding rows, the 24-role table
   and the library index, and the proposed change table (file, finding, exact text). The index is a section of D1, not a
   new file in `.claude/agents/`: the tests read every `*.md` there as a role file, and `org/ORG.md`'s table already lists
   the roles and is not edited here.
2. **The ACE's call.** The PM takes D1's change table to the ACE, who makes one logged call naming the files and text
   (`decision: call`, evidence the role files and D1's rows). This is the only step that waits on the ACE.
3. **U2, tests first.** Before any role file changes: tests that fail on the current files and pass on the changed ones (R4
   and R5). Merged with the role-file change, since the unit that changes the files needs the tests that prove them.
4. **U3, the role-file changes**, exactly the text the call approved.
5. **U4, the fresh-session probe**, after U3 is on `dev`. The delivery PM starts each fresh session (at most one per
   revised role, three to five sessions, each closed within the window), as S0/WP1b's probes were run; the test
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
| S0/WP3-U3 | technical-writer | the five role files | 2 | only under the ACE's call on D1's change table; after U1 and U2 |
| S0/WP3-U4 | test-engineer | `ops/probes/P5-library-revision.md` | 2 | fresh sessions, started by the delivery PM after U3 is on `dev` |
| S0/WP3-U5 | vocabulary-reviewer | reports only | 1 | the sweep; the reviewer role follows each unit |

The units sum to 8 (2+1+2+2+1); the fresh reviewer of each unit is not pointed, as in the other S0 scopes.

## Estimate

**8 points**, against the plan's 5 (`ops/work-packages/S0/plan.yaml`, S0/WP3). The plan's figure fits the findings and the
edits (U1 and U3 here, 4 points); it did not count the tests that pin the edits (1) or the fresh-session probe, which is its
own piece of work because a revision is visible only to fresh sessions and someone has to start them and record what they
did (2), or the sweep the type requires (1). The plan entry is changed to 8 with this scope; the scale allows 8 and the
package is well under the 21-point limit.

## Risks

- **Cached definitions.** A change to a role file is seen only by sessions started after it. The probe is therefore run after the
  merge, in fresh sessions; a probe run in the session that made the change proves nothing and is refused. The PM and ACE
  sessions that are running keep the old `pm.md` until replaced (PM replacement is at each phase boundary,
  `org/ORG.md`), so the PM's own part of R4 reaches the next PM session, not this one.
- **Text is not enforcement.** The rules were already in AGENTS.md and in briefs and were broken. The probe is a small
  sample and can show that the rule reached an agent, not that it always will. The record says so, and the guard hook
  (live only after `dev` reaches `main`) is the mechanical answer and is not this package's.
- **A watched path.** `.claude/agents/**` is a shared file. An unlogged change fails `records.py check`; a change to a role file
  outside the five needs a scope revision first.
- **Small evidence.** Several findings rest on one or a few records (probe 4's result is an account; the register has no
  line for it; see `ops/briefs/S0-WP1a-acceptance-review.md`). The findings record says which rows are one-record findings.
- **Duplication.** The same lines in five role files can drift. The tests in R4 compare them, so a change to one without the
  others fails.

## Agent's defaults

- **Where a rule lives.** A rule every builder needs is stated in each builder's own role-file body, verbatim, because that
  text is what the agent is given; AGENTS.md is not edited by this package. (Open decision 1 asks whether it should be.)
- **The five files** are those with a recorded breach or a finding against them: python-developer, test-engineer and the PM
  (uv-only breaches), the build-engineer (it takes the builders' rules; its breach record is none), and the reviewer (the
  exit-status line, only if the finding is confirmed). A file whose finding is "not found" drops out of the change table.
- **The text** is short: the invocation as a one-line rule, no bare `python`, `python3` or `pip`, use the Edit or Write tool to change a
  file, report a check's exit status beside its output. It adds nothing else.
- **The first line** of each role file and its test are not touched.
- **Read lines.** Every role file's "Read:" line still says `org/PROTOCOL.md` §6, which resolves through one hop to AGENTS.md item 3.
  It works (a fresh session kept the rules), so it is recorded as considered and not revised here.
- **Probe sessions** follow S0/WP1b's precedent: the delivery PM starts them, at most five, each in its own worktree, closed within the
  window; the record lists each command run. Model as the role file says.
- **Index.** D1's index has one row per role: what it does (from `org/ORG.md`), model and tools, the types that name it, phase-0
  status, disposition. It duplicates `org/ORG.md`'s one-line purpose only by reference to it, not in words.
- **Records.** No worklog, register or delivery line is written by this package's agents; the PM appends them as for any package.
- **Trace.** S0 has no subsystem requirement ids, so each requirement traces to mission ids (R-29, R-31, MG9), as S0/WP1b and
  S0/WP2a do. MG9 is chosen because a library that carries its rules is what lets the team be supervised.

## Open decisions

1. **Where the uv-only and Edit-tool rules live.** Default: in the builders' and the PM's own role files (five files, verbatim
   the same), with AGENTS.md unchanged. The alternative is one more bullet in AGENTS.md item 3, which every agent receives
   through CLAUDE.md and which would cover every role with no duplication, but which the ACE decides alone (AGENTS.md is the
   rules that bind everything) and which grows a list the agents are told is binding. Phase 0's breaches happened with the rule
   already in AGENTS.md item 4 and in briefs, so the default puts it also where the builder reads its definition. The ACE may
   choose either, or both; the scope's R3 to R6 hold for either, with the listed files changed accordingly.

## Could not be determined from the repository

- Whether builders edited by shell splice instead of the Edit tool, and whether a reviewer's read of a brief showed gaps where the
  brief did not name checks by exit status: no record found; U1 looks again and records the verdict.
- What the delivery PM's own notes say (they are not in the repository); anything only they hold reaches U1 as a cited record or as
  a stated account.
- Whether a fresh-session probe of the builder roles shows the rule followed: that is what U4 measures. Sessions cannot be started
  from this scope.
- Whether the Python guard will be live when the probe runs (it is active only after `dev` reaches `main`); the probe records it.
- `docs/design/capability-map.yaml` does not exist yet, so the capability touched is stated as the office's own work with owner S0.
