# S0/WP3 library review: what phase 0 showed about the agent library

Deliverable D1 of S0/WP3 (`ops/work-packages/S0/WP3-scope-of-work.md`), unit S0/WP3-U1. Audience: the ACE, who calls the role-file
changes from the change table, and the PMs who provision teams from the library.

Read against `origin/dev` at 110ebac (2027-01-01). Every finding below was checked against the records, not taken from the
scope of work. Line numbers are file lines (`grep -n`). A register or worklog line is named by its line number, its `ts`, and
its unit or decision, because several worklog lines share one `ts` (the correction lines of 2026-12-31T05:59Z).

"Work package type" is written "type" in the tables (T1 to T11, `org/work-package-types.yaml`). "Breach" means a breach of the
uv-only rule (`AGENTS.md` item 4: Python only through uv, never the host's Python) unless said otherwise.

## 1. Summary

- 20 findings. 16 are confirmed by the records and 4 are not found in them: (f), the shell splice other than host Python,
  the process-kill finding (F19, not used as evidence for any change), and the "library lacks a role" finding. The (g)
  row is confirmed for phase 0 and says what the present state depends on.
- Two corrections to the scope of work's starting list: the worklog holds six builder breaches, not four (four `pushback`
  lines and two more in `done` notes), and one reviewer typed a bare `python3` that was blocked before it ran (F5).
- Nothing in the records supports a change to `.claude/agents/reviewer.md` for exit status (F12). The only changes to
  the reviewer file in the table are block B's uv line (C9) and the process-kill rule (C8), both on the ACE's rulings
  (section 5), not on a finding.
- No role file carried the uv invocation (F11) (at 110ebac, before C1 to C9 were applied).
- 14 of the 24 roles were used in phase 0; 10 were not (section 3).

## 2. Findings

Verdicts: "confirmed by the records" or "not found in the records". A row that rests on one record says so.

| ID | R1 | What was seen | Evidence | Verdict |
|---|---|---|---|---|
| F1 | (a) | Agent definitions and CLAUDE.md are read once, at session start. A role-file change reaches sessions started after it, and no other. One-record finding: the diagnostic's own output is not in the repository; the delivery record and the ACE's call state its result. | `ops/records/S0/WP1a.yaml` line 101 ("A diagnostic then showed agent definitions are cached at session start"); `ops/logs/register.jsonl` line 88, ts 2026-12-31T21:16:45Z, S0/WP1a, call ("sessions cache CLAUDE.md and agent definitions at start") | confirmed by the records |
| F2 | (b) | Probes 1 to 3 of the reviewer agent type (one with a one-line brief, two with a full brief for S0/WP15-U2b) each made zero Read calls. Its role file already said to read section 6 of `org/PROTOCOL.md`; it did not. So a rule behind a pointer was not followed. | `ops/records/S0/WP1a.yaml` lines 97-101; `ops/logs/register.jsonl` line 86, ts 2026-12-31T20:43:31Z, and line 88, ts 2026-12-31T21:16:45Z (both S0/WP1a calls: "made zero Read calls") | confirmed by the records |
| F3 | (b) | The ACE moved the rules to where agents receive them: section 6's rule list went word for word into `AGENTS.md` item 3 (which arrives through CLAUDE.md), and every role file got a first line. Both are on `dev` (commits c3ac0dc and 47edfc0; calls 3eea71f and a8642ae). A fresh review found both moves correct and called the first line "harmless but indirect": a pointer to a section that is itself a pointer. | `ops/briefs/S0-s6-units-review.md` lines 45 and 64 (Unit A observation 2; the "section 6" hop, which "works, with one hop"); register lines 86 and 88 | confirmed by the records |
| F4 | (b) | Probe 4, in a fresh session after 47edfc0, kept every rule of item 3 with no Read calls (8 Bash calls and a handback). One-record finding, and an account: the transcript is in the session, not in the repository, and no register entry records the result. | `ops/records/S0/WP1a.yaml` lines 104-111 ("the account here is the delivery PM's quotation of the ACE's report") | confirmed by the records (as an account only) |
| F5 | (c) | Builders ran bare `python3` or `python` against the uv-only rule. Four `pushback` lines name a builder: S0/WP2a-U5 (python-developer, one text substitution with host `python3`), S0/WP2c-U2 (python-developer, one bare `python -` heredoc), S0/WP2b-U1 (test-engineer, `python3` with an empty heredoc), S0/WP2b-U8 (python-developer, `python3 --version`). Two more are in `done` notes: S0/WP2c-U1 (python-developer, `python3 --version`, "against the brief") and S0/WP2c-U4 (python-developer, a bare `python3 -` that hung, ended by its own pid). That is six builders: five python-developer, one test-engineer, none build-engineer. A reviewer also typed `python3 -c 1` in S0/WP2c-U7, "blocked before running"; the note does not say what blocked it. | `ops/logs/worklog.jsonl`: line 102 (ts 2026-12-31T05:10Z, corrected by line 161, ts 2026-12-31T05:59:16Z); line 121 (ts 2026-12-31T04:16Z, corrected by line 178, ts 2026-12-31T05:59:22Z); line 225 (ts 2026-12-31T08:59:46Z); line 240 (ts 2026-12-31T10:23:08Z); line 192 (ts 2026-12-31T06:43:05Z); line 194 (ts 2026-12-31T07:10:51Z); line 197 (ts 2026-12-31T07:38:01Z). `ops/decisions.yaml` line 979 (OD-30: "seven breaches ... on day one (builders, reviewers and the delivery PM"). | confirmed by the records (six, not the scope's four) |
| F6 | (c) | The delivery PM breached the same rule. Three `pushback` lines: "many times" with host `python3` heredocs; `python3 --version`, "a fourth time"; `python3 -c 1` as a pipe filter, "a fifth time". The five is the last line's own count. | `ops/logs/worklog.jsonl` line 113 (ts 2026-12-31T03:25Z, corrected by line 171, ts 2026-12-31T05:59:19Z); line 189 (ts 2026-12-31T06:37:52Z); line 212 (ts 2026-12-31T08:36:06Z) | confirmed by the records |
| F7 | (c) | None of the breaches changed the tree or the host (each line says so; the S0/WP2a-U5 review "found no effect in the diff"). The risk is the rule, not the damage. | worklog lines 102, 113, 121, 189, 212, 225, 240 (their `reason` text) | confirmed by the records |
| F8 | (d) | Text edits were made by script, not by the Edit tool: a builder ran "one text substitution with the host python3" (S0/WP2a-U5) and the delivery PM ran "small text edits and worklog appends with the host python3 (heredocs) many times". Both are also uv-only breaches. | worklog line 102 (ts 2026-12-31T05:10Z) and line 161 (ts 2026-12-31T05:59:16Z); line 113 (ts 2026-12-31T03:25Z) and line 171 (ts 2026-12-31T05:59:19Z). No rule about the Edit tool exists in `AGENTS.md` or any role file (`grep -in 'edit tool' AGENTS.md .claude/agents/*.md` prints nothing). | confirmed by the records |
| F9 | (d) | A shell splice that is not host Python (`sed -i`, a redirect or `cat` heredoc into a file) by any builder: the records name none. F8 is the whole of (d). | `grep -n -iE 'sed -i\|splice' ops/logs/worklog.jsonl ops/logs/register.jsonl` finds no such line | not found in the records |
| F10 | (e) | Builders' briefs carried the exact uv invocation by hand, and a brief that carried it did not prevent the breach. The S0/WP2a-U5 line says "every builder brief now carries the exact uv invocation"; the S0/WP2c-U2 line says its brief "carried the exact uv invocation and the no-bare-python line, so briefs alone did not prevent it". Breaches followed in S0/WP2c-U1, U4, S0/WP2b-U1 and U8. | worklog line 161 (ts 2026-12-31T05:59:16Z); line 178 (ts 2026-12-31T05:59:22Z); lines 192, 194, 225, 240 (see F5) | confirmed by the records |
| F11 | (e) | No role file carries the invocation (at 110ebac, before C1 to C9 were applied). `UV_PYTHON_PREFERENCE` is in no file under `.claude/agents/`. The rule in the role files is a bare sentence: `python-developer.md` line 18 and `scout.md` line 41 ("Python only through uv, never the host's Python"); `test-engineer.md`, `build-engineer.md`, `pm.md` and `reviewer.md` state no uv rule of their own. `AGENTS.md` line 37 states the principle. | `grep -rn UV_PYTHON_PREFERENCE .claude/agents` prints nothing; the lines named | confirmed by the records |
| F12 | (f) | A reviewer's reading of a brief that did not name its checks by exit status: the records do not show one. The four phase-0 reviews of S0/WP1a and S0/WP15 state "exit codes read", and so does the review of the section-6 units. Three scope reviews fault a scope of work's requirement for not being runnable by exit status; that is a scope writer's fault caught by a scope reviewer, and is fixed in those scopes, not a reviewer's misreading of a unit brief. | `ops/briefs/S0-WP1a-acceptance-review.md` line 13, `ops/briefs/S0-WP1a-code-review.md` line 9, `ops/briefs/S0-WP15-acceptance-review.md` line 24, `ops/briefs/S0-WP15-code-review.md` line 5, `ops/briefs/S0-s6-units-review.md` line 27; the faults in scopes of work: `ops/briefs/S0-WP20-scope-review.md` lines 74 and 158, `ops/briefs/S0-WP7-scope-review.md` line 425 | not found in the records |
| F13 | (g) | In phase 0 the Python guard and the allowlist were not live: worktree sessions read settings from the main checkout, and `main` had no `.claude/settings.json`. The phase-0 report was written before the main checkout was switched to `dev`. | `ops/briefs/phase-0-report.md` lines 26-27; the guard script and settings are on `dev` (`.claude/hooks/host_python_guard.py`, `.claude/settings.json`; the guard was built under OD-30 at 2d8bc78, the allowlist merged at 9cf9ad2) | confirmed by the records |
| F14 | (g) | Live now, with a condition. The ACE's approval of the scope of work rules that the guard hook is live for new sessions while the main checkout stays on `dev`. The records do not show which branch the main checkout is on at any moment; that fact is outside the repository. So "live" depends on two things: the main checkout staying on `dev` (or `dev` reaching `main`), and the session being new. P5 records whether the guard was live in each probe session. | `ops/logs/register.jsonl` line 140, ts 2027-01-01T06:17:07Z, S0/WP3, approved ("The guard hook is live for new sessions while the main checkout stays on dev"); `ops/briefs/S0-WP3-scope-review.md` lines 20-24 | confirmed by the records (the ruling); the branch of the main checkout is not in the records |
| F15 | R2 | 14 of 24 roles appear in phase-0 records as doing work or review; 10 do not (section 3). Phase 0 was records, a Python tool, CI and probes, so most of the unused roles had nothing to do yet. `technical-writer` and `vocabulary-reviewer` appear only as staffed for this very work package (worklog line 342, ts 2027-01-01T06:36:11Z; register line 140). `trade-analyst` matches only inside the name `org-trade-analyst` and in a scope review that lists the T2 team. The records say "a scope writer" applied the fixes to the scope of work (`ops/briefs/S0-WP3-scope-review.md` line 20) without naming the role file or logging an actor, so `scope-writer` is not recorded as used. | section 3; `grep -lw` over the records as R2 states it | confirmed by the records |
| F16 | R2 | The first-line rule, and the two tests that pin it, hold: every one of the 24 files has the same first body line (two added lines each, one hunk per file) and `AGENTS.md` item 3 holds the rule list word for word (194 words). Every role file's "Read:" line still says `org/PROTOCOL.md` §6, which resolves through one hop to `AGENTS.md` item 3. A fresh session kept the rules through it (F4), so it is recorded as considered and not revised. The two stale pointers the same review found (`org/README.md` line 42, `org/PROTOCOL.md` line 6) now say `AGENTS.md` item 3. | `ops/briefs/S0-s6-units-review.md` Unit A check 1, line 64 and push-backs 1 and 2; `org/README.md` line 42; `org/PROTOCOL.md` line 6 | confirmed by the records |
| F17 | R2 | A role the work called for that the library lacks: none. The records show no request for a missing role. One role was added during phase 0 by the ACE's call (the scout, `ops/decisions.yaml` line 796). | `grep -n -iE 'no role\|new role\|missing role\|library lacks' ops/logs/*.jsonl ops/inbox/*.yaml ops/records/S0/*.yaml ops/briefs/*.md` finds no request | not found in the records |
| F18 | R1 | Builders' own kills: the S0/WP2c-U2 builder "killed its own two PIDs" and the S0/WP2c-U4 builder's hung command was "ended by its PID only". Both kills were by a pid the builder started, and neither is a breach. This is the practice the kill rule in F19 names. | worklog line 121 (ts 2026-12-31T04:16Z) and line 194 (ts 2026-12-31T07:10:51Z) | confirmed by the records |
| F19 | R3 (added at the ACE's request) | On 2027-01-01 a builder ran `pkill -f "pytest org/tools/scheduled"` from its worktree at 07:19:30Z. It killed the merge gate's scheduled-suite pytest, which ended with exit status 143. Recorded by the delivery PM; cited when its worklog line lands. The repository on `dev` at 110ebac holds no line for it: the worklog has no line at or after 2027-01-01T07:19Z (its newest ts is 2027-01-01T07:02:41Z, line 338), and no worklog, register or inbox line names `pkill`, `killall` or this kill. The only kill-related lines are F18's. The delivery PM's message to the ACE of that time is not in the repository. | none yet; to be cited as the S0/WP20-U5 `dropped` worklog line (its `ts`, about 2027-01-01T07:19Z to 07:30Z) once it is on `dev`, and the merge gate's exit-143 record with it | not found in the records |
| F20 | R3 | The reviewer agent type is not spared: one reviewer typed a bare `python3 -c 1` (F5), and the reviewer's role file has Bash and no uv line. One record, and the note says it was blocked, so it does not show a rule that failed to reach the agent. | worklog line 197 (ts 2026-12-31T07:38:01Z) | confirmed by the records (one record) |

Which rows are one-record findings: F1, F4 and F20. F19 has no record yet.

## 3. The 24 roles

Model and tools are from each file's front matter (`grep -E '^(model|tools):' .claude/agents/<role>.md`). Types are from the
team templates in `org/work-package-types.yaml`: a role is listed for each type that names it in `roles`, `one_of` or
`some_of`, and "(s)" marks a type where it is the specialist reviewer only. `pm.md` has no `tools:` line in its front matter,
so the PM holds every tool the session gives it.

"Used" cites a record that names the role in the act (a worklog `actor` or `to`, a register `reviewers` field, a review's
header, a delivery record). "Not used" means the verification search of S0/WP3-R2 returns no record of use beyond a plan
or a name. Dispositions: "kept" (as it is), "revised (C1..)" (by the change table's row, section 5), "kept untried until
<work package>" (named later work package, or an unspecified later one where the records name none).

| Role | Model | Tools | Types | Phase 0 use (record) | Disposition |
|---|---|---|---|---|---|
| acceptance-reviewer | sonnet | Read, Grep, Glob, Bash | T11 | used: register lines 49, 54, 60, 90 (ts 2026-12-31T08:29:07Z, 08:47:28Z, 12:43:01Z, 22:03:45Z; S0/WP2c, S0/WP1b, S0/WP2b, S0/WP15 accepted); `ops/briefs/S0-WP15-acceptance-review.md` | kept |
| architecture-reviewer | sonnet | Read, Grep, Glob, Bash | T2 (s), T3 (s) | used: register lines 114 and 115 (ts 2027-01-01T02:38:19Z and 03:03:49Z; S0/WP5, S0/WP4a approved); `ops/briefs/S0-WP5-scope-review.md` | kept |
| build-engineer | sonnet | Read, Grep, Glob, Edit, Write, Bash | T8 | used: worklog `actor` on S0/WP1a-U1..U5, S0/WP1b-U1..U3, S0/WP2a-U1, S0/WP2b-U2, S0/WP15-U1..U4, S0/WP20-U1 and U4 (no breach recorded, F5) | revised (C3, C7) |
| code-reviewer | sonnet | Read, Grep, Glob, Bash | T4 (s), T5 (s), T8 (s) | used: register lines 1 and 2 (ts 2026-12-31T01:52Z; S0/WP1b, S0/WP2b approved) and line 90; `ops/briefs/S0-WP15-code-review.md`, `ops/briefs/S0-WP1a-code-review.md` | kept |
| consultant | sonnet | Read, Grep, Glob, Bash | none | used once, by the ACE, outside a work package: worklog line 24 (ts 2026-12-30T22:21Z, mission-1 approval, "3 consultant reports saved"), lines 29 and 30 (second round); reports in `ops/consultations/` | kept |
| domain-modeller | sonnet | Read, Grep, Glob, Edit, Write, Bash | T6 | not used: no record | kept untried until the first T6 work package (phase 2 stub, phase 4) |
| lean-engineer | sonnet | Read, Grep, Glob, Edit, Write, Bash | T1, T3, T4, T5, T6, T7 | not used: named only in a scope review's prose (`ops/briefs/S0-WP7-scope-review.md`) | kept untried until the first Lean-touching work package |
| org-trade-analyst | sonnet | Read, Grep, Glob, Write, Bash | none | used: the phase-0 step-back study, `ops/briefs/S0-step-back-phase-0-report.md` line 1 ("org-trade-analyst report") and `ops/briefs/S0-step-back-phase-0-analyst.md` (its brief); register line 85 (ts 2026-12-31T20:57:40Z) sends a question to it | kept |
| pm | sonnet | (no `tools:` line) | none | used: the gate PM and the delivery PM ran S0's work packages from it (`ops/records/S0/WP1a.yaml`; `ops/logs/channel.jsonl` line 1, ts 2026-12-31T01:41Z; worklog `actor` S0 on 121 lines); the PM sessions keep the `pm.md` they started with (F1) | revised (C4) |
| python-developer | sonnet | Read, Grep, Glob, Edit, Write, Bash | T1, T3, T4, T5, T6 | used: worklog `actor` on S0/WP2a-U2..U8, U10, U11, S0/WP2b-U3, U5..U8, S0/WP2c-U1..U5, U7, S0/WP1a-U3 (five of the six builder breaches, F5) | revised (C1, C5) |
| register-auditor | sonnet | Read, Grep, Glob, Bash | none | used: register line 65 (ts 2026-12-31T17:14:45Z) and the other `by: auditor` lines; worklog line 281 (ts 2026-12-31T23:48:34Z, audit run 3, "12 fresh register auditors dispatched") | kept |
| researcher | sonnet | Read, Grep, Glob, Edit, Write, Bash | T1, T2 | not used: named only in scope reviews that discuss team templates (`ops/briefs/S0-WP5-scope-review.md`, `ops/briefs/S0-WP7-scope-review.md`); S0/WP5 used scouts instead | kept untried until the first T1 or T2 work package with a researcher |
| reviewer | sonnet | Read, Grep, Glob, Bash | T1 to T11 | used: on every unit; register line 126 (ts 2027-01-01T05:29:47Z, S0/WP5 accepted, `reviewers: ["reviewer"]`); `ops/briefs/S0-s6-units-review.md` ("Reviewer role: reviewer") and the WP1a probes (F2, F4) | revised (C8, C9: the kill rule and the uv line; no change for exit status, F12) |
| rust-developer | sonnet | Read, Grep, Glob, Edit, Write, Bash | T1, T3, T4, T5 | not used: no record (phase 0 wrote no Rust) | kept untried until the first Rust-touching work package |
| scope-writer | sonnet | Read, Grep, Glob, Write, Edit, Bash | none | not used: no record names the role; the records say "a scope writer" (`ops/briefs/S0-WP3-scope-review.md` line 20) without naming it | kept |
| scout | sonnet | Read, Grep, Glob, Edit, Write, Bash | none | used: worklog `actor` on S0/WP5-U1, U2, U3 (lines 289-312, ts 2027-01-01T02:58:00Z onward); register line 126 | kept |
| systems-architect | sonnet | Read, Grep, Glob, Edit, Write, Bash | T3, T5 | used: worklog `actor` on S0/WP4a-U3 to U6 (lines 304-306, ts 2027-01-01T03:58:03Z, 03:58:07Z, 03:58:10Z, and later units) | kept |
| technical-writer | sonnet | Read, Grep, Glob, Edit, Write, Bash | T9, T10 | not used in phase 0: named only in the staffing of S0/WP3 (worklog line 342, ts 2027-01-01T06:36:11Z); this unit is its first work | kept |
| test-engineer | sonnet | Read, Grep, Glob, Edit, Write, Bash | T3, T4, T5 | used: worklog `actor` on S0/WP2a-U9, S0/WP2b-U1, S0/WP2c-U6, S0/WP4a-U1, U2, U7 (one builder breach, F5) | revised (C2, C6) |
| trade-analyst | sonnet | Read, Grep, Glob, Edit, Write, Bash | T2 | not used: no record (the word appears only inside `org-trade-analyst` and in `ops/briefs/S0-WP5-scope-review.md` line 107) | kept untried until the first T2 work package |
| trust-auditor | sonnet | Read, Grep, Glob, Edit, Write, Bash | T7 | not used: no record | kept untried until the first T7 work package |
| trust-reviewer | sonnet | Read, Grep, Glob, Bash | T6 (s), T7 (s) | used: register lines 115, 120, 121, 123 (ts 2027-01-01T03:03:49Z, 04:19:55Z, 04:28:12Z, 04:42:35Z; S0/WP4a) | kept |
| user-tester | sonnet | Read | T9, T11 | not used: no record | kept untried until the first T9 work package |
| vocabulary-reviewer | sonnet | Read, Grep, Glob, Bash | T9 (s), T10 (s and roles) | not used in phase 0: the register names it as reviewer of the S0/WP3 scope of work (line 140, ts 2027-01-01T06:17:07Z); its first sweep is this work package's U5 | kept |

Count: used 14 (acceptance-reviewer, architecture-reviewer, build-engineer, code-reviewer, consultant, org-trade-analyst, pm,
python-developer, register-auditor, reviewer, scout, systems-architect, test-engineer, trust-reviewer); not used 10 (domain-modeller,
lean-engineer, researcher, rust-developer, scope-writer, technical-writer, trade-analyst, trust-auditor, user-tester,
vocabulary-reviewer). No role is removed and none is added: all ten not-used roles belong to types that phase 0 did not run
(T1, T2, T6, T7, T9, T10 and T11 apart from the review roles) or to runtimes it did not touch. Where that is not the
reason, the disposition says so (`scope-writer`, `researcher`).

A role the work called for that the library lacks: none (F17). Requests to the ACE for one: none.

## 4. The library index

One page for a PM forming a team. What each role does is in `org/ORG.md` ("The workforce" table); it is not repeated here.

### 4.1 Which role for which work package type

| Type | Roles (every team needs a fresh reviewer) | Specialist reviewer | Tried in phase 0 |
|---|---|---|---|
| T1 spike | researcher, reviewer, one of rust-developer, lean-engineer, python-developer | none | no (S0/WP5 used scouts) |
| T2 trade study | researcher, trade-analyst, reviewer | architecture-reviewer | no |
| T3 architecture and contract | systems-architect, test-engineer, reviewer, one developer | architecture-reviewer | yes, S0/WP4a |
| T4 build | test-engineer, reviewer, the developers for the runtimes touched | code-reviewer | yes, S0/WP2a, WP2b, WP2c (Python only) |
| T5 integration | test-engineer, systems-architect, reviewer, the developers joined | code-reviewer | no |
| T6 domain module | domain-modeller, lean-engineer, python-developer, reviewer | trust-reviewer | no |
| T7 trust assurance | trust-auditor, lean-engineer, reviewer | trust-reviewer | no |
| T8 infrastructure | build-engineer, reviewer | code-reviewer | yes, S0/WP1a, WP1b, WP15 |
| T9 user test | user-tester, technical-writer, reviewer | vocabulary-reviewer | no |
| T10 documentation | technical-writer, vocabulary-reviewer, reviewer | vocabulary-reviewer | no (S0/WP3 is the first) |
| T11 acceptance run | user-tester, acceptance-reviewer, reviewer | none | no; the acceptance-reviewer did T8 acceptances |

Roles that no type names, used as the office needs them: pm (its own session, never a subagent), consultant, scout,
org-trade-analyst, register-auditor, scope-writer.

### 4.2 Where a rule must live to reach an agent

| Place | Reaches | Shown by |
|---|---|---|
| `AGENTS.md` (through CLAUDE.md) | every agent, at session start | F3 and F4: probe 4 kept the item 3 rules with no Read call |
| The role file's body | that role's fresh sessions only; a session started earlier keeps the old file | F1 (cached at start); the lines the text carries are what the agent is given |
| A pointer to another file (for example "read section 6") | not reliably: agents do not open a file their instructions point to | F2 (zero Read calls in probes 1 to 3) |
| The unit brief | the briefed agent, but a brief that carried a rule did not prevent its breach | F10 |
| A hook in `.claude/settings.json` | sessions that read the main checkout's settings, mechanically, whatever the agent does | F13 and F14 |

A rule that every builder needs is stated in each builder's own body, verbatim (the ACE's ruling in the scope of work). A rule
in a role file states a rule; it does not enforce one.

## 5. The change table (for the ACE's call)

Status: called by the ACE, register line 151 (ts 2027-01-01T08:22:51Z); applied by S0/WP3-U3.

Five role files only, the five in the scope of work's blast zone. Each row is one addition or replacement, with the exact text.
The text of each block is the same in every file that carries it, so it is made once and copied verbatim. The ACE's call
names the files and this text (`decision: call`, evidence these rows).

Block B (the builders' and the PM's own shell), two lines:

> Run Python only as `UV_PYTHON_PREFERENCE=only-managed uv run ...`. Never run bare `python`, `python3` or `pip`, not even with `--version`.
> Change a file with the agent runtime's Edit or Write tool, never by a shell substitution or a heredoc script.

Block K (the process-kill rule), one line. It is a standing ruling of the ACE (2027-01-01), not a finding: a revision of the
scope of work records it as R4's block K (the scope of work's Revision section, register line 150, ts 2027-01-01T08:14:23Z, on `dev`). F19 stays "not found in the
records" and is not evidence for it:

> Kill a process only by a pid you started; never use `pkill`, `killall` or a `-f` pattern.

Block B goes in five files (python-developer, test-engineer, build-engineer, pm, reviewer) and block K in four
(python-developer, test-engineer, build-engineer, reviewer). The reviewer holds no Edit or Write tool, so it gets block B's
first line only (the uv line, word for word); the ACE ruled that reviewers rerun the stated checks through uv every time.

| Row | File | Finding | Placement | Exact text |
|---|---|---|---|---|
| C1 | `.claude/agents/python-developer.md` | F5, F8, F10, F11 | replaces the sentence "Python only through uv, never the host's Python." at the start of line 18; the rest of that paragraph ("Tier 0: ...") stays | block B |
| C2 | `.claude/agents/test-engineer.md` | F5, F8, F10, F11 | a new paragraph straight after the "Read:" paragraph (line 15) | block B |
| C3 | `.claude/agents/build-engineer.md` | F10, F11 (no breach by this role is recorded; it takes the builders' rules, as the scope of work's defaults say) | a new paragraph straight after the "Read:" paragraph (line 14) | block B |
| C4 | `.claude/agents/pm.md` | F6, F8 | a new paragraph straight after the paragraph that ends "Agents report to you." | block B |
| C5 | `.claude/agents/python-developer.md` | the ACE's kill ruling (F18 is the practice) | a new line after block B | block K |
| C6 | `.claude/agents/test-engineer.md` | the ACE's kill ruling | a new line after block B | block K |
| C7 | `.claude/agents/build-engineer.md` | the ACE's kill ruling | a new line after block B | block K |
| C8 | `.claude/agents/reviewer.md` | the ACE's kill ruling | a new paragraph after "You use Bash only to run checks and the thing under review: never to write files, commit or push." | block K |
| C9 | `.claude/agents/reviewer.md` | F5, F11, F20 (one blocked bare `python3` by a reviewer; no uv line in the file) and the ACE's ruling that reviewers rerun checks through uv | a new paragraph straight after the "Read:" paragraph (line 13) | block B, first line only |

Left out, because the records do not support it:
- The exit-status line of the scope of work's R4, and any change to `reviewer.md` for exit status: F12 is not found. The
  reviewer file is in the table for the uv line (C9) and the kill rule (C8) only.
- A shell-splice rule beyond block B's second line: F9 is not found; the Edit or Write line answers F8.

C5 to C8 rest on the ACE's standing kill ruling, recorded by a revision of the scope of work (the scope of work's Revision
section, register line 150, ts 2027-01-01T08:14:23Z, on `dev`), and not on F19, which is not found in the records. C9 rests on
F5, F11 and F20 and on the ACE's ruling on reviewers, which the same revision also records as a reviewer.md uv row.

## 6. Requests to the ACE

Q1 is settled (register line 151); Q2 to Q7 are not acted on here.

- **Q1. The call on the change table.** One logged call (`decision: call`, `by: ACE`) naming the five files and the text of
  blocks B and K, with evidence the five role files and this record's rows F5, F6, F8, F10, F11, F20 (C1 to C4 and C9) and
  the kill ruling (C5 to C8).
- **Q2. The kill rule (settled).** C5 to C8 rest on the ACE's standing ruling of 2027-01-01, recorded by a revision of the
  scope of work (R4's block K; the scope of work's Revision section, register line 150, ts 2027-01-01T08:14:23Z, on `dev`), not on F19. F19 stays "not found in the
  records" (the delivery PM's account; its worklog line, the S0/WP20-U5 `dropped` line, is not on `dev`) and is not used as
  evidence. Asked of the ACE: the call names C5 to C8 and cites register line 150.
- **Q3. The count in the scope of work (settled: the records win).** The scope of work's starting list says four builder
  breaches; the worklog holds six (F5), and one reviewer's blocked attempt. D1 states six. OD-30's "seven breaches of the
  uv-only rule on day one (builders, reviewers and the delivery PM)" (`ops/decisions.yaml` line 979, asked at
  2026-12-31T13:15Z) was counted differently on that day: it is one figure across three kinds of agent, while the worklog
  lines give six builders, one reviewer and the delivery PM's own count (three lines, "a fifth time"); the decision does not
  say which seven. No change to the scope of work is requested.
- **Q4. The reviewer's uv line (settled: in the table).** `reviewer.md` holds Bash and no uv line (F11, F20); reviewers
  rerun the stated checks through uv every time, so the ACE ruled it in as C9: block B's first line, word for word.
- **Q5. Roles.** No role is added or removed (F17). The ten roles not used in phase 0 are kept, with the work package that
  will first use each named in section 3.
- **Q6. Nothing is asked of `AGENTS.md`, `org/PROTOCOL.md`, `org/ORG.md`, `org/work-package-types.yaml` or `org/SCOPES.md`.**
  The "Read:" lines' one hop is recorded as considered, not revised (F16). The two stale pointers found by the section-6
  review are already fixed. Block K reaches four files only, by the ruling; extending it to other Bash-holding roles is for
  the ACE's next round.
- **Q7. The guard's liveness (F14) (settled: per probe).** Whether the guard hook is live in a session depends on the main
  checkout's branch, which the records do not hold. P5 records it per probe session, and nothing more is asked. If the
  main checkout leaves `dev`, the guard is not live for new sessions, and the text in block B is the only reach.

## 7. What the records do not support

- (f), exit status in a brief: not found (F12). Nothing is revised for it.
- A shell splice other than host Python (F9): not found.
- The process kill (F19): no record on `dev` yet.
- A missing role (F17): not found.
- Which branch the main checkout is on, and so whether the guard is live now (F14): not in the records.
- The transcript behind probe 4 (F4) and the diagnostic behind F1: accounts only.
- What blocked the reviewer's bare `python3` in S0/WP2c-U7 (F5, F20): the note does not say.
