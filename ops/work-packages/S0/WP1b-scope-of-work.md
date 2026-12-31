---
id: S0/WP1b
title: phase 0 probes (sessions, token counts, extra usage, watercooler)
type: T8
subsystem: S0
status: draft
approval: the ACE (S0's work is its own gate), recorded in the register by hand until S0/WP2a lands (org/PROTOCOL.md §1, §4)
acceptance: the ACE, in ops/records/S0/WP1b.yaml and the register; accepted only once each probe has a recorded answer (OD-24, OD-26)
goals:
  - {id: S0/WP1b-G1, text: "each of four probes has a recorded answer of yes, no or partial, with the raw observation behind it and the fallback it triggers"}
  - {id: S0/WP1b-G2, text: "each probe can be repeated by someone else from its recorded procedure and gives an answer of the same shape"}
  - {id: S0/WP1b-G3, text: "the ACE has what it needs to write the effect on ops/state.md, ops/limits.yaml and the lateral rules, as requests, without reading raw probe output"}
non_goals:
  - "building any monitoring, metering or alerting tool: the probes read what Claude Code already exposes (org: wrap, never build)"
  - "the watercooler itself, `records.py watercooler` or its scheduled task (S0/WP2b onward and the gate PM run them); this package only shows whether one can be convened"
  - "setting `spend.tokens_per_window_guide` or any other limit (the ACE's, from a measured window)"
  - "writing or editing ops/state.md, ops/limits.yaml, org/records.yaml or any shared file (requests only, see shared_file_requests)"
  - "exceeding the chief engineer's plan allocation on purpose, sending any message outside the app and this repository, or spending money deliberately"
  - "any change to a permission setting or guard to make a probe succeed (a refusal is a recorded answer, never worked around)"
  - "the scheduled tasks, `dev`, the front doors and the kill test (S0/WP1a), the records tool (S0/WP2a, WP2b), CI and pins (S0/WP15)"
deliverables:
  - {id: S0/WP1b-D1, path: ops/probes/README.md, serves: [S0/WP1b-G1, S0/WP1b-G3]}
  - {id: S0/WP1b-D2, path: ops/probes/P1-session-reach.md, serves: [S0/WP1b-G1, S0/WP1b-G2]}
  - {id: S0/WP1b-D3, path: ops/probes/P2-token-counts.md, serves: [S0/WP1b-G1, S0/WP1b-G2]}
  - {id: S0/WP1b-D4, path: ops/probes/P3-extra-usage.md, serves: [S0/WP1b-G1, S0/WP1b-G2]}
  - {id: S0/WP1b-D5, path: ops/probes/P4-watercooler.md, serves: [S0/WP1b-G1, S0/WP1b-G2]}
  - {id: S0/WP1b-D6, path: "spikes/wp1b-probes/", serves: [S0/WP1b-G2]}
requirements:
  - id: S0/WP1b-R1
    text: >-
      Probe 1 records whether an agent in one session can send a message to an agent in a different session and get a
      reply, directly, through what the app exposes; if yes, between which kinds of session (same worktree, different
      worktrees; started by the same session or separately); if no, the fallback is peer asks relayed through the
      asker's PM, which is already the default (org/PROTOCOL.md §15)
    traces_to: [R-31, MG9]
    verified_by: >-
      `grep -E '^answer: (yes|no|partial)$' ops/probes/P1-session-reach.md` matches once, the file has the five record
      lines (question, method, procedure, observation, fallback), and the reviewer repeats the procedure and records
      its own observation under `repeated:` in the file
    validated_by: >-
      the gate PM can read the answer and decide whether a PM may let its agents be asked directly (org/PROTOCOL.md
      §15), without running anything
  - id: S0/WP1b-R2
    text: >-
      Probe 2 records whether a token count can be read for each agent (per agent, per session, or only per account),
      when (live, at the end of a turn, or only after the session), and by what route the app or command line exposes
      it; if not per agent, the fallback is that the watercooler limit is enforced by the number and length of sessions
      and the worklog `tokens` field stays null for those agents (org/PROTOCOL.md §15, §10)
    traces_to: [R-29, MG9]
    verified_by: >-
      `grep -E '^answer: (yes|no|partial)$' ops/probes/P2-token-counts.md` matches once; the observation states the
      granularity and timing as words and shapes (for example "a per-turn usage record exists in the session's own
      transcript"), never a figure that identifies the user; the reviewer repeats the procedure on a fresh session
    validated_by: >-
      the worklog's `tokens` field (R-29) and the watercooler share (org/PROTOCOL.md §15) can each be filled or
      enforced the way the answer says
  - id: S0/WP1b-R3
    text: >-
      Probe 3 records whether paid extra usage beyond the chief engineer's plan allocation can be detected from what
      the app or command line exposes locally; if not, which proxy stands in (for example session count and hours, or
      per-session token counts from probe 2, against the plan's stated allocation) and how good a stand-in it is; if
      neither exists, the answer is `no` with the fallback "the spend alarm is not live" and the exact line the ACE is
      asked to write in ops/state.md (gate:phase-0-accepted, DIR-35)
    traces_to: [R-31, MG9]
    verified_by: >-
      `grep -E '^answer: (yes|no|partial)$' ops/probes/P3-extra-usage.md` matches once; `grep -E '^proxy: .+'` matches
      (a named proxy, or `none`); the procedure reads local output only, which the reviewer confirms by listing every
      command run; the reviewer repeats it
    validated_by: >-
      the ACE can say, for the spend alarm in org/signals.yaml, "live", "live by proxy X" or "not live", and the
      watchdog and the weekly report can be written to match
  - id: S0/WP1b-R4
    text: >-
      Probe 4 records whether a watercooler can be convened: whether a scheduled task, or a session started by one, can
      open a short conversation among three sessions across worktrees that ends by itself at the time limit and leaves
      no transcript in the repository; if no or partial, the watercooler does not start (org/PROTOCOL.md §15) and the
      answer names what is missing. It reuses probe 1's method and may not be run before probe 1 has an answer
    traces_to: [R-31, MG9]
    verified_by: >-
      `grep -E '^answer: (yes|no|partial)$' ops/probes/P4-watercooler.md` matches once; the observation states the group
      size reached, the time at which it ended and that nothing was written under the tree (`git status --porcelain`
      pasted, empty of probe conversation); the reviewer repeats it
    validated_by: >-
      org/PROTOCOL.md §15's gate ("starts only once S0/WP1b has shown that a watercooler can be convened") can be
      applied from the answer alone
  - id: S0/WP1b-R5
    text: >-
      Every probe file is a repeatable experiment record with the same fixed lines, in this order: `question:`,
      `method:`, `procedure:` (numbered commands or steps another agent can run), `observation:` (raw, with every
      figure reduced to a shape or a boolean), `answer:` (yes, no or partial), `fallback:` (what it triggers, in
      org/PROTOCOL.md or limits terms), `repeated:` (the reviewer's date and result), `date:` (UTC)
    traces_to: [R-29, MG9]
    verified_by: >-
      `for f in ops/probes/P[1-4]-*.md; do for k in question method procedure observation answer fallback repeated date; do grep -q "^$k:" "$f" || echo "$f missing $k"; done; done` prints nothing
    validated_by: >-
      the organisation's rule that nothing is assumed about a limit not yet found (org/PROTOCOL.md §14, DIR-13): each
      limit has a measured answer or a recorded "not measurable"
  - id: S0/WP1b-R6
    text: >-
      ops/probes/README.md summarises the four answers in one table (probe, answer, fallback in force, who must act
      next) and ends with a section "Requests to the ACE" naming each shared-file or ACE-owned effect as a request:
      the line for ops/state.md if the spend alarm is not live, any change the answers imply to ops/limits.yaml (the
      lateral and spend blocks) and to org/PROTOCOL.md §15's defaults; this package edits none of them
    traces_to: [R-29, R-31, MG9]
    verified_by: >-
      `grep -c '^| P[1-4] |' ops/probes/README.md` prints 4; `git diff --name-only dev...HEAD` lists no path outside the
      blast zone
    validated_by: >-
      the ACE can accept phase 0 against gate:phase-0-accepted's two probe conditions by reading this file only
  - id: S0/WP1b-R7
    text: >-
      The public-repository rules hold in every deliverable: no absolute or home-directory path, no personal name, no
      account, plan or billing identifier, no figure that identifies the chief engineer's usage, no credential, no AI
      attribution; probes run no Python except through uv and push nothing to main
    traces_to: [R-29, MG9]
    verified_by: >-
      `! grep -rEn '/Users/|/home/|@[A-Za-z0-9-]+\.|sk-[A-Za-z0-9]|[Cc]o-[Aa]uthored|[$][0-9]' ops/probes spikes/wp1b-probes` prints
      nothing; `git log dev..HEAD --format=%B` has no attribution lines; any Python in spikes/wp1b-probes is run as
      `uv run -I`
    validated_by: >-
      the reviewer's read of the files as a stranger would, finding nothing that identifies the user or the account
  - id: S0/WP1b-R8
    text: >-
      Throwaway code, if any, is under spikes/wp1b-probes/ with a LOG.md listing what was run and what was seen
      (org/PROTOCOL.md §11); no scratch elsewhere in the tree, and every session or container a probe starts is closed
      or removed when the unit ends
    traces_to: [R-29, MG9]
    verified_by: >-
      `test -f spikes/wp1b-probes/LOG.md || ! test -d spikes/wp1b-probes`; `git status --porcelain` is empty after the
      last commit; the PM lists no session or `glassbox-` container left running
    validated_by: null
blast_zone:
  - "ops/probes/**"
  - "spikes/wp1b-probes/**"
factoring:
  boundaries: []
  capabilities_touched:
    - {capability: "phase-0 organisational probes (docs/design/capability-map.yaml does not exist until phase 1; this is the office's own work, not a product capability)", owner: S0}
  contracts_consumed: []
  contracts_provided: []
  shared_file_requests:
    - "org/records.yaml: add the row `{path: ops/probes/<id>.md, kind: md, writers: [S0-delivery], via: edit, note: ...}` and `ops/probes/README.md` (a markdown record with fixed lines; no schema is needed, so no new schema is requested); until then the files are working data under ops/ (org/PROTOCOL.md §1)"
    - "ops/state.md (the ACE's): the spend alarm's status line, and the probes' effect on the day-one list, from ops/probes/README.md's requests"
    - "ops/limits.yaml (the ACE's): `spend.tokens_per_window_guide` once a measured window exists; any lateral change (cadence, enforcement by count and duration) the answers imply"
team:
  - {role: build-engineer, units: 3, points: 4}
  - {role: reviewer, units: 1, points: 1}
depends_on: ["S0/WP1a"]
---

# S0/WP1b — phase 0 probes (sessions, token counts, extra usage, watercooler)

## Purpose

Several rules in the organisation rest on facts about Claude Code that nobody has measured: whether agents in
different sessions can reach each other, whether an agent's tokens can be counted, whether paid extra usage beyond the
chief engineer's plan allocation can be seen, and whether a watercooler can be convened (`org/PROTOCOL.md` §15, §14;
`ops/limits.yaml`, `lateral` and `spend`). The mission's principle is that a limit not yet found is a reason to
measure, not to assume (DIR-13). This package runs four probes, each an experiment recorded either way, so that
phase 0's gate (`gate:phase-0-accepted`: "S0/WP1b's probes recorded either way"; "paid extra usage observable, or a
named proxy recorded; if neither, ops/state.md says the spend alarm is not live") can be applied from a record and not
from belief. A `no` is as good an answer as a `yes`, if it is observed, repeatable and names its fallback.

The four probes:

| Probe | Question | Fallback if no or partial |
|---|---|---|
| P1 | Can agents in different sessions reach each other directly? | peer asks relayed through the asker's PM (§15, the default already) |
| P2 | Can each agent's token count be read in Claude Code? | the watercooler limit is enforced by the count and length of sessions; worklog `tokens` stays null where unread |
| P3 | Can paid extra usage beyond the plan's allocation be detected, or which proxy stands in? | the named proxy; if none, the spend alarm is not live and ops/state.md says so (DIR-35) |
| P4 | Can a watercooler be convened? | the watercooler does not start; the lateral mechanism is limited to peer asks and the postboard |

## Method (default)

*(default)* Each probe is a short, bounded experiment that uses only what the app or the command line already exposes
(its documented commands and files for the session itself), run by a build engineer in a worktree of its own, with a
reviewer who repeats the procedure on a fresh session. Candidate routes, to be tried in this order and each recorded
whether it worked or not (the scope does not decide which route exists; the probe finds out):

- **P1.** Start two sessions in different worktrees; from one, send the other a one-line, content-free message through
  whatever session-to-session route the app exposes (a messaging or send-input facility, a shared task or inbox
  mechanism the app provides, an agent-addressing feature); ask for a one-line reply. Record which route, if any,
  delivered it, and whether it needed a permission the session did not hold (a refusal is the answer, never worked
  around). The shared repository as a mailbox is not "directly": it is the postboard (§15) and is recorded as such.
- **P2.** For a single known session, look for a token count in each place the app and command line expose it: a usage
  or cost command, the status-line input, the session's own transcript records, and the exit summary. Record per place
  whether it exists, its granularity (per turn, per session, per account) and timing (live or after). Test per-agent
  attribution by running a main agent and a sub-agent in one session and seeing whether the two can be told apart.
- **P3.** Look, in the same places and in any usage or plan screen the command line shows, for a field that separates
  usage within the plan's allocation from paid extra usage. Reading only. If none, evaluate the proxies named in
  `ops/limits.yaml` (`spend`): session count and hours, and probe 2's tokens. A proxy is named only if it can be
  computed from local data and moves with extra usage; say how well, in words. The probe never tries to exceed the
  allocation, and never opens a billing page on the user's behalf (see Open decisions).
- **P4.** After P1 has an answer: with a scheduled task, or by hand if scheduled tasks are not there, try to open a
  three-session conversation across worktrees with a 15-minute limit (`lateral.watercooler_window_minutes`) and a
  content-free topic; check that it ends, and that `git status --porcelain` shows nothing it wrote. Use the smallest
  group that tests the route if three sessions cost more than the guidance allows (see Agent's defaults).

The record for each probe is the same shape (S0/WP1b-R5) so that a later agent, or the same agent after a Claude Code
update, can repeat it. Probes are repeated when the app changes in a way that touches them; that trigger is a request
to the gate PM, not a duty of this package.

## Definition of good

Four probe files and a summary, each answer yes, no or partial, each with a raw observation reduced to shape,
a procedure another agent repeated and got the same shape from, the fallback written in the organisation's own terms
(PROTOCOL §15, limits), and a "Requests to the ACE" section so that the effects on `ops/state.md` and `ops/limits.yaml`
are decisions the ACE makes with the evidence in front of it. Where a probe turned up a route that works only with a
permission the sessions lack, the answer says which permission and why it was not changed. Where the answer is
`partial`, it says exactly which part holds (for example, sessions reach each other only within one worktree).

## Definition of good enough

S0/WP1b-R1 to R8 are met: four probe files with answers and fallbacks, each repeated once by the reviewer; the summary
table and requests present; the public-repository checks print nothing; no extra session, container or file left
behind; the answer to P3 is `yes`, `partial` with a named proxy, or `no` with the exact ops/state.md line requested;
the work fits its estimate of 5 points (4 to build, 1 to review). Where a probe cannot be answered at all (the
app exposes nothing and nothing can be tried), that is itself recorded as `no` with the fallback it triggers; a probe
is never left blank.

## Definition of done

Good enough is met, no open item remains, and the gate holder has accepted it by the record above.

## Units (indicative; the PM sets the real split)

| Unit | Blast zone | Probes | Points | Notes |
|---|---|---|---|---|
| S0/WP1b-U1 | `ops/probes/P1-*.md`, `ops/probes/P4-*.md`, `spikes/wp1b-probes/**` | P1, then P4 | 2 | P4 is not started before P1 has an answer; at most three sessions started, closed within the window |
| S0/WP1b-U2 | `ops/probes/P2-*.md`, `spikes/wp1b-probes/**` | P2 | 1 | records shapes only; per-agent attribution test with one main agent and one sub-agent |
| S0/WP1b-U3 | `ops/probes/P3-*.md`, `ops/probes/README.md`, `spikes/wp1b-probes/**` | P3, the summary and requests | 1 | needs U2's answer to judge the token proxy; U3 starts after U2 closes |
| review | the units' diffs | every unit, repeating each procedure on a fresh session | 1 | the reviewer does not read the building agent's observation before repeating the procedure |

Units U1 and U2 can run in parallel (they share only the spikes folder, where each writes its own subfolder
`spikes/wp1b-probes/p1-p4/` and `spikes/wp1b-probes/p2/`; the PM keeps the blast zones disjoint by giving each unit its own
subfolder). Units are not re-estimated; a unit that turns out wrong is dropped and replaced (org/PROTOCOL.md §10).

## Agent's defaults

- *(default)* Probe records live in `ops/probes/` (working data, markdown with fixed `key:` lines, no schema). This
  avoids inventing a record kind that needs a schema; `org/records.yaml` is asked to list the path (a shared-file
  request), and nothing reads these files mechanically except the checks above. If the ACE prefers the answers in
  `docs/design/` (the product design record), a later move is cheap, but the probes are about the organisation, not
  the product, so `ops/` fits.
- *(default)* Throwaway code, if any, goes in `spikes/wp1b-probes/` with a LOG.md; Python only through `uv run -I`;
  no code is promoted to the tree.
- *(default)* Bounds on spending: at most three probe sessions at once, each closed within 15 minutes, all messages one
  line and content-free; spend is guidance and not a cap (DIR-35), but probes deliberately cost almost nothing.
- *(default)* A session-to-session route that needs a permission, a settings change or an approval the probing agent
  does not hold is recorded as `no` or `partial` with the permission named; the agent stops and reports rather than
  changing a setting (org/PROTOCOL.md §11).
- *(default)* Observations are recorded as shapes and booleans ("a per-turn usage record exists; per-session sum
  available; no per-sub-agent split"), never as the user's counts, plan names, account identifiers or paths. A figure
  needed to judge a proxy is recorded as a ratio or a rank.
- *(default)* The probes are dated in UTC from `date -u +%Y-%m-%dT%H:%MZ`; the date records the version-sensitive
  context, so that a later reader knows which app version the answer describes (version recorded as the output of the
  app's version command, which carries no personal data).
- *(default)* The reviewer for each unit is a fresh agent (`.claude/agents/reviewer.md`) and repeats the procedure; the
  specialist reviewer is the code-reviewer (T8), brought by the office at approval and acceptance.
- *(default)* This scope has no subsystem scope above it (S0's scope is the mission's S0 entry, approved by the mission
  merge), so each requirement traces directly to a mission requirement and goal.

## Open decisions

1. **How P3 may read plan usage if the command line shows none locally.** The only remaining places to look might be a
   plan or billing web page of the chief engineer's account. Reading it asks his time and touches his account.
   *Recommended default:* the probe looks only at what the app and command line show locally; if that is not enough,
   P3's answer is `no` or `partial` (proxy named), and the ACE offers him a single human task (org/PROTOCOL.md §17) to
   say, once, whether his plan shows extra usage in a place a script could read. It does not open his account itself.
2. **Whether probe sessions may be started by a build engineer.** P1 and P4 start more than one session, and starting
   sessions may need a permission or the PM's help (the delivery PM holds the worktrees). *Recommended default:* the
   delivery PM starts the sessions the build engineer names (at most three, in separate worktrees), and the build
   engineer runs the probe inside them; if the harness refuses either, that refusal is the P1 observation.

## Could not be determined from the repository

- Which exact session-to-session, token and usage facilities the current Claude Code exposes: no file here says, and
  the probes exist to find out. The Method section therefore lists routes to try, not facts.
- `docs/design/capability-map.yaml` does not exist yet (phase 1), so the capability touched is stated as the office's
  own work with owner S0, not matched to a map entry; the PM or ACE may replace the entry once the map exists.
- `records.py` (S0/WP2a) does not exist yet, so the front matter was validated against
  `org/schemas/work-package-scope.schema.yaml` with `uv run … jsonschema`, not `records.py check`, and the trace is
  not yet assembled by `records.py trace`.
- Every `traces_to` here is a mission id (R-29, R-31, MG9); S0 has no subsystem requirement ids (S0Rn) to trace to
  since its scope is the mission's S0 entry. The mission's goal for each R-n is not in `mission.yaml` per
  requirement; MG9 (a team that can be supervised) is chosen because every probe serves supervision, spend and the
  lateral mechanism.
- Schema gap: `org/schemas/_defs.schema.yaml`'s `scope_id` pattern (`WP[0-9]+`) rejects requirement ids of a lettered
  package such as `S0/WP1b-R1`, though its `package` pattern accepts `S0/WP1b`. The ids here are the correct ones; the
  front matter validates except for that pattern. A shared-file request to S0: widen `scope_id` to `WP[0-9]+[a-z]?`
  (also needed by S0/WP1a, WP2a, WP2b).
