---
id: S0/WP5
title: the outside watch, two standing scouts and their first pass
type: T2
subsystem: S0
status: approved
approval: the ACE (S0's own work package, org/gates.yaml work-package-approval, own_work); in the register
acceptance: the ACE, in ops/records/S0/WP5.yaml and the register
goals:
  - {id: S0/WP5-G1, text: "the outside watch runs at the `watch` cadence of `ops/limits.yaml` (DIR-30), on events as well (DIR-39), carried by two standing scouts, one per beat: the Lean 4 ecosystem, and user and market evidence (OD-26)"}
  - {id: S0/WP5-G2, text: "each beat file says where its beat stands today, what each pass covered and did not (OD-27), and who read each finding before any card it feeds was committed"}
  - {id: S0/WP5-G3, text: "every finding is checked against every trade study's recorded reversal triggers, and the check is recorded in its beat file; every finding that matters to a decision lands in the risk register, so a fired trigger reopens its study and a change that matters to a decision reaches the ACE's inbox"}
  - {id: S0/WP5-G4, text: "the chief engineer has the first watch brief's finding on the related public Lean work he named (DIR-37) in the beat file and in his report"}
non_goals:
  - "building, forking, patching or packaging any Lean tool or any tool at all: scouts read, try things thinly in throwaway folders and report (AGENTS.md: wrap and expose Lean's own tools). Scout code is never merged, never cited as acceptance evidence, never a dependency"
  - "the trade studies themselves and their choices (phase 1 T2 packages); this package reads their recorded reversal triggers and reopens nothing by itself: a fired trigger is raised to the ACE, whose office reopens the study"
  - "the test cards, their skeletons and their runs (S0/WP6a to WP6c): the user-evidence beat feeds the cards' inputs, never their results"
  - "writing the risk register: S0's delivery PM writes `ops/risks.yaml` (`org/PROTOCOL.md` §10); the scouts hand it each finding and the trigger it touches"
  - "changing `docs/tools-inventory.md`, which the ACE alone changes by a logged call on a scout's proposal"
  - "the host scheduler and the watchdog (S0/WP1a); this package adds no scheduled job and no watchdog check of its own *(default)*"
  - "building or running any third-party repository, the one named in DIR-37 included: reference repositories are read-only and Mathlib is never built on the host (`org/PROTOCOL.md` §11). Any try a scout later needs is a separate bounded step that the ACE approves (a pinned linux/arm64 container named `glassbox-`, the Mathlib cache only, explicit CPU, memory and time bounds) and is outside this package's estimate"
  - "any outward act: no issue opened, no message sent, no contact with the repository's published author or any other project's maintainers; the scouts read public pages only. Whether to contact them is the chief engineer's decision, asked in the finding"
  - "a decision to adopt, depend on or fork any project found: that is a trade study under the decision rule"
deliverables:
  - {id: S0/WP5-D1, path: ops/scouts/lean-ecosystem.md, serves: [S0/WP5-G1, S0/WP5-G2, S0/WP5-G3, S0/WP5-G4]}
  - {id: S0/WP5-D2, path: ops/scouts/user-evidence.md, serves: [S0/WP5-G1, S0/WP5-G2, S0/WP5-G3]}
  - {id: S0/WP5-D3, path: "spikes/scouts/<yyyy-mm-dd>-<slug>/LOG.md (one folder per try)", serves: [S0/WP5-G1, S0/WP5-G3]}
requirements:
  - id: S0/WP5-R1
    text: >-
      The Lean 4 ecosystem beat file (`ops/scouts/lean-ecosystem.md`) is opened from "not yet surveyed" to a first
      survey that names, for each of Lean, Mathlib, the REPL, Lean Beam, the language server, Lake, Loogle, doc-gen4,
      verso, lean-lsp-mcp and the other drivers and MCP servers, lean4-skills, LeanArchitect, Astrolabe, rmcp and the
      MCP specification: its current version or date, its maintainer and licence, what changed since
      `docs/tools-inventory.md` was written, and which decision or requirement it touches. It also records the MCP
      support of each client in R-36's matrix, one row each: Claude, ChatGPT, Codex, and at least one third-party
      model in an open harness (the harness named in the row). Anything that could not be read is listed as not looked at
    traces_to: [R-21, R-36, R-37, MG7, MG1]
    verified_by: >-
      a reviewer checks the file against the list above, item by item (a table with one row per item, each with a
      dated source link or the words "not looked at"), and reruns two rows' facts from the source named; `uv run
      org/tools/records.py check` is green
    validated_by: "the decision rule's users (the architecture reviewer, a trade analyst) can start a trade study from the file without repeating the survey"
  - id: S0/WP5-R2
    text: >-
      **DIR-37.** The Lean 4 ecosystem scout's FIRST watch brief (written by S0's delivery PM, the first dated entry
      of the beat file's brief list) includes a read of `github.com/NicolasRouquette/dimensional-calculus.lean4` and of
      the repository's published author's related public Lean work, and its finding covers five things: (1) what the
      work states and proves, in the words of its own statements and with the Lean theorem or definition names read,
      not a paraphrase of its README; (2) how mature it is (age, activity, releases, tests, open issues, the Lean and
      Mathlib versions it names in its `lean-toolchain` and lake manifest, and what its published CI results show
      about whether it builds, read from the public pages; compared with glassbox's pinned toolchain on paper only); (3) its licence; (4) how it relates to glassbox's claims and the domain modules
      (units and dimensions for scientists and engineers: the module contract, the basic-maths test module, the
      optimization, dynamical systems and topology modules, Mathlib coverage); (5) whether it is a dependency, a
      reference or a possible collaborator, with the reason and what would change the answer. The finding goes to
      `ops/scouts/lean-ecosystem.md` under its own dated heading and, as a self-contained paragraph of at most 300
      words, into the chief engineer's next report (`org/PROTOCOL.md` §11): the scout hands the paragraph to S0's
      delivery PM, who drafts that report and adds it. In every document this package writes the person is "the
      repository's published author"; the repository URL is the only place the name appears; the scout reads only
      what is public and contacts no one. **Bounds.** (a) Reads only: the repository's files, published documentation
      and CI results, read on the hosting pages or, if cloned, in the scout's scratch area outside the repository
      tree; nothing in it is built or run, and no Lake or Lean command is run on it. (b) "Related public Lean work"
      means the other repositories under the same owner that contain Lean, read at the README and statement level
      (the names of the declarations and what they state), plus that owner's public Lean packages the repository
      depends on; what was not read is listed in the coverage row (R4). (c) A build or run, if the finding says one
      would settle a question, is recommended, not done: it is a separate step for the ACE's approval (see the
      non-goals)
    traces_to: [R-21, R-24, R-40, MG6, MG7]
    verified_by: >-
      a reviewer reads the finding against the five numbered points of DIR-37 (`ops/decisions.yaml`) and finds each
      answered, each with a source link and the date read; the finding cites its sources (file paths and CI run links) and
      states that nothing was built or run; `git ls-files` shows no third-party source in the repository;
      `grep -n "DIR-37" ops/scouts/lean-ecosystem.md` finds the finding; the paragraph is in the chief engineer's
      report as the delivery PM drafted it, and `wc -w` of it is at most 300; the coverage row lists the related
      repositories read and not read; `grep -rniE "<the published author's personal name>" ops/scouts spikes/scouts
      ops/work-packages/S0/WP5-scope-of-work.md | grep -v "github.com/"` finds nothing (the repository URL is the only
      allowed occurrence); `uv run org/tools/records.py check` is green
    validated_by: >-
      the chief engineer can say, from the paragraph alone, whether the work is something glassbox's units and
      dimensions modules depend on, read or invite, and the answer is recorded as a proposal for him, not a decision
      by the scout
  - id: S0/WP5-R3
    text: >-
      The user and market evidence beat file (`ops/scouts/user-evidence.md`) is opened with a first survey of
      competing and adjacent tools, of scientists' and engineers' needs as they show in public, and of the
      issue forms where they exist; each item names its source and date. Findings feed the test cards' inputs and
      say which card each is for; the beat never reports a card's result
    traces_to: [R-30, R-33, MG8]
    verified_by: >-
      a reviewer reads the file: every row has a dated source and the card (TC-1 to TC-10, per
      `docs/design/user-evidence.md`) it is an input to or "none yet";
      a search of the file for a result claimed for a card finds none; `records.py check` is green
    validated_by: "the user-evidence PMs (S0/WP6a) can name the inputs they took from the beat, with no survey repeated"
  - id: S0/WP5-R4
    text: >-
      Each beat file records its coverage: at every pass, a dated row says what was looked at, by what means (read,
      tried, or asked of an agent), what was not looked at, and the next pass's starting point, so a pass that found
      nothing differs from a pass that did not look (OD-27)
    traces_to: [R-29, R-31, MG9]
    verified_by: >-
      each beat file's `## Coverage` section has a row per pass with the four parts above; a reviewer takes the
      first pass's row (the second pass's row is S0/WP5b's) and confirms from the git history of the file that the sources it names were readable that day
    validated_by: "a reader who was not there can tell from the file whether the watch ran and what it left unread"
  - id: S0/WP5-R5
    text: >-
      Before any card or trade study that a finding feeds is committed, the finding carries a `Read by` entry: the
      agent or role that read it (the PM of the consuming package, the trade analyst, a reviewer), and the date. The
      beat file is the scout's alone to write (`org/records.yaml`), so the reader records the read in its own record
      (its worklog line or its PM's channel line, naming the finding's row) and the scout copies it into the `Read
      by` cell at the next pass or on the event, citing that line. The approver checking the entry before a card or
      study is approved is a *(default)*, not a new rule; the beat files' `## What changed` tables gain the column
      *(default: `Read by`, after `Tried?`)* (OD-27)
    traces_to: [R-30, R-29, MG8, MG9]
    verified_by: >-
      both beat files' tables have the column; every filled cell cites a worklog or channel line that exists
      (`grep` of `ops/logs/` for it); a reviewer reads each finding that the first test-card skeletons or the first
      trade-study scopes cite (as far as they exist when the package is accepted) and finds its entry, or finds no
      citation yet and the file says so
    validated_by: "no test card and no trade study rests on a finding nobody read"
  - id: S0/WP5-R6
    text: >-
      Every finding is checked against every trade study's recorded reversal triggers, and the check is recorded: the
      beat file row names each trigger it touched (study, trigger text, touched or not) or says that none was
      touched and which studies were checked. The studies checked are every file under `docs/design/trades/` and
      `ops/trades/` at the pass's date; when there are none yet the row says so. A finding that touches a trigger
      goes to the ACE's inbox through S0's gate PM with the trigger named (OD-26), and to S0's delivery PM for the
      risk register
    traces_to: [R-21, R-29, MG7, MG9]
    verified_by: >-
      a planted check: the reviewer sets a hypothetical release (a made-up bump of one tool named by a reversal
      condition in `ops/trades/limits-2026-12-31-window-1.md` or in a trade study when one exists) in the scout's
      brief and the scout's row names that trigger; for every real pass, the row lists the studies checked and
      `ls docs/design/trades ops/trades` at that date agrees with the list
    validated_by: "a change upstream that would reverse a recorded choice cannot pass the watch unseen"
  - id: S0/WP5-R7
    text: >-
      Each finding that matters to a decision lands in the risk register (`ops/risks.yaml`) as a new or updated risk
      with its trigger, written by S0's delivery PM from the scout's hand-off; a finding that matters to no decision
      stays in the beat file only. The scouts never write `ops/risks.yaml`
    traces_to: [R-29, MG9, MG7]
    verified_by: >-
      for each finding the beat file marks "to the register", `ops/risks.yaml` has the risk (`records.py check` green
      against `org/schemas/risks.schema.yaml`); `git log --format=%an -- ops/risks.yaml` shows no scout commit
    validated_by: "the step-back's risk review sees the outside changes beside the inside ones"
  - id: S0/WP5-R8
    text: >-
      The watch runs at the `watch` cadence in `ops/limits.yaml` (`cadence.watch`, daily at the time of writing) and
      never with more scouts in flight than `concurrency.scouts_in_flight` (2). The two standing scouts are the two
      places: a scout counts as in flight while a pass or try of its is running, not while it is idle between passes.
      An asked try (R9 event 2) is run by the standing scout of the beat it concerns, under the same `LOG.md` rule, so
      it never needs a third place; that scout's cadence pass yields to it and is taken after it, and the coverage row
      says so. A pass that did not run at its cadence is recorded as missed in the beat file's coverage by the next
      pass; the backstops that exist are the delivery PM's stand-up, which reports each beat's last coverage date, and
      the weekly report's line on whether the watch was done (`org/PROTOCOL.md` §11).
      The watch's limits are read from `ops/limits.yaml` and never copied here, so a retune by the ACE applies at once
    traces_to: [R-31, R-29, MG9]
    verified_by: >-
      the beat files' coverage rows show one dated pass per cadence interval since the scouts were commissioned, or
      a row marked missed with the reason; the stand-up record shows each beat's last pass date; the worklog's scout
      units show at most 2 open at once
      (`uv run org/tools/records.py check` and a reading of the worklog); no number from `limits.yaml` is copied into
      a beat file
    validated_by: "the report's line 'whether the outside watch was done' (`org/PROTOCOL.md` §11) is answerable from the files"
  - id: S0/WP5-R9
    text: >-
      Work moves on events as well as on the cadence (DIR-39); the cadence is the backstop. An out-of-cycle watch run,
      on the named beat and at the named scope of the event, starts when any of these happens. Route: whoever sees or
      needs it posts it to the office's inbox or the channel (`ops/logs/channel.jsonl`, a line naming the beat and the
      event), and S0's delivery PM dispatches the scout of that beat, at once and not at the next interval. Events:
      (1) a new upstream release of a tool the beat names is seen by anyone (a PM, a reviewer, a unit, a scout on the
      other beat); upstream releases cannot be detected without polling, so the cadence is their detection and this
      event is the shortcut when someone else notices first; (2) a
      scope, contract, requirement or trade study is about to rest on an untried assumption about a tool, and its PM
      or the office asks a scout to try it (`.claude/agents/scout.md`); (3) a trade study records a new reversal
      trigger (a change to a file under `docs/design/trades/` or `ops/trades/`, which the delivery PM sees in the
      merge and dispatches on), which is checked against the beat file at once; (4) a finding in a pass touches a trigger, which
      starts a narrower try of what the reading could not settle; (5) a new competing or adjacent tool, a public
      incident or an issue form appears on the user-evidence beat. The events and the order the scout takes them in
      (a fired trigger first, then an asked try, then a new release, then the cadence) are written in each beat file
      under `## Events that start a pass`
    traces_to: [R-31, R-29, MG9, MG7]
    verified_by: >-
      both beat files have the section with the five events; a reviewer replays one event (a release named in the
      brief, planted) and the scout's next coverage row is dated before the next cadence interval and says it was
      started by the event
    validated_by: "an untried assumption is tried before a scope rests on it, not at the next day's pass"
  - id: S0/WP5-R10
    text: >-
      The scouts keep the host rules: every try is in a fresh folder `spikes/scouts/<yyyy-mm-dd>-<slug>/` on the
      scout's own branch and within `time_boxes.scout_hours`, with a `LOG.md` (question, commands and output, what
      was seen, what surprised, what to tell whoever writes the spec); no Python except through `uv`; containers
      pinned by digest and named `glassbox-`, no other project's containers, images or volumes touched; reference
      repositories are read only, with nothing run or built inside them, and Mathlib is never built on the host; any
      try that would run a third-party repository is a separate step the ACE approves first (a pinned linux/arm64
      `glassbox-` container, the Mathlib cache only, explicit CPU, memory and time bounds); no secret read; no outward
      act. Nothing from a try is
      under `src/`, `docs/` or another work package's blast zone
    traces_to: [R-13, R-14, MG7, MG1]
    verified_by: >-
      `git diff --name-only <base>...HEAD` on each scout branch shows only `ops/scouts/**` and
      `spikes/scouts/**`; `git ls-files` lists no third-party source; every `LOG.md` has the five parts; a grep for
      command lines that start with `python`, `pip`, `docker run`, `docker build`, `lake` or `lean`
      (`grep -nE '^\s*(\$ )?(python3?|pip3?|docker (run|build)|lake|lean)\b'`) over the LOGs finds nothing, except
      `docker run` lines of an ACE-approved try that name `glassbox-` and an `@sha256:` digest (Python appears only
      as `uv run ...`); a reviewer reads the first try's `LOG.md` and
      runs its commands if it makes sense to
    validated_by: "a scout's try can be rerun by a reviewer and changes nothing outside its folder"
  - id: S0/WP5-R11
    text: >-
      No document this package writes names a model vendor outside the client-matrix rows of R1 (the clients R-36
      itself names, in an org document as `org/README.md` allows), a private path, or a person's name beyond
      published authorship, and none carries AI attribution. Findings use the glossary's words in their namespaces
      (`docs/glossary.md` §0): a word from the Lean or software namespace is qualified where it also has a glassbox
      sense
    traces_to: [R-29, MG9]
    verified_by: >-
      the repository's vocabulary and attribution checks where they exist; until then a reviewer's grep of
      `ops/scouts/` and `spikes/scouts/` for the vendor names in `org/README.md` and for `/Users/`, finding none outside
      the client-matrix table of `ops/scouts/lean-ecosystem.md`, and the name grep of R2 (which excludes
      `github.com/` URLs) finding nothing
    validated_by: "the public repository stays public-safe while it carries findings about other people's work"
blast_zone:
  - "ops/scouts/**"
  - "spikes/scouts/**"
factoring:
  boundaries: []
  capabilities_touched:
    - {capability: "the outside watch (Lean ecosystem, user and market evidence)", owner: S0}
    - {capability: "the risk register", owner: S0}
  contracts_consumed: []
  contracts_provided: []
  shared_file_requests:
    - "none to shared files (no watchdog check is requested here: see the open decisions). Reads only: `ops/limits.yaml`, `docs/tools-inventory.md`, `docs/users.md`, `docs/design/user-evidence.md`, `ops/trades/`, `docs/design/trades/`. `ops/risks.yaml` is written by the delivery PM from the hand-off, not by this package's units; a proposed change to `docs/tools-inventory.md` goes to the ACE as a proposal"
team:
  - {role: scout, units: 3, points: 10}
  - {role: reviewer, units: 3, points: 3}
depends_on: [S0/WP1a]
---

# S0/WP5 — the outside watch, two standing scouts and their first pass

## Purpose

glassbox wraps Lean's own tools and the work around them changes daily: a release of Lean, Mathlib, the REPL,
Lean Beam, the language server, Lake or the MCP specification can undo a choice the organisation made weeks before,
and a competing tool or a scientist's public complaint can change what the test cards should ask. The organisation
keeps the watch with two standing scouts (DIR-30, OD-26), each persisting through a beat file: one on the Lean 4
ecosystem, one on user and market evidence. This work package commissions both, runs each beat's first pass, and
settles the procedure (cadence, events, coverage, readers, the check against every trade study's reversal triggers,
the hand-off to the risk register) that every later pass follows. It starts after S0/WP1a (the watchdog and `dev`),
which is accepted, and may run in phase 0.

It is a T2 work package of the watch kind (`org/work-package-types.yaml`: "or watch, each reporting window, for
outside changes that fire a recorded trade's reversal condition"). It decides nothing hard to undo; it keeps the
organisation from deciding blind. Its team is the scout, not the T2 template's researcher and trade analyst, because
the work is a standing watch with reading and thin tries (`.claude/agents/scout.md`), with no choice to analyse; the
reviewer is the template's, and the architecture reviewer, T2's specialist, reads the trigger check at acceptance.

The scouts read, try things thinly and report. They never build a Lean tool: where a finding shows a gap, the
answer is to wrap or expose Lean's own tool, and that is a trade study's business.

## The first Lean brief (DIR-37)

The first watch brief for the Lean 4 ecosystem scout has two parts, in this order: the survey (R1) and the read of
`github.com/NicolasRouquette/dimensional-calculus.lean4` with the repository's published author's related public
Lean work (R2). The second is the chief engineer's own request, queued in DIR-37 until the scouts were commissioned.
The scout reads the statements before the README, builds nothing of its own, and does not build or run the
repository: it reads the files, the published documentation and the CI results, and the finding says what a build
would settle, if anything, as a recommendation for the ACE to approve separately. The finding is a proposal to the chief engineer (dependency,
reference or possible collaborator), not a decision, and no contact is made with anyone.

## How one pass runs *(the procedure this package settles)*

1. A pass starts on the cadence, or on an event (R9).
2. The scout reads its beat file and the list of trade studies' reversal triggers, then the sources for its beat.
3. It tries, within `time_boxes.scout_hours`, what reading cannot settle, in `spikes/scouts/<date>-<slug>/`, on
   glassbox's own tools and never on a third-party repository (that needs the ACE's separate approval, R10).
4. It updates the beat file: where things stand, a coverage row (R4), new rows in the changes table with the trigger
   check (R6) and the "read by" slot (R5).
5. A finding that touches a trigger or matters to a decision goes to S0's gate PM for the ACE's inbox and to S0's
   delivery PM for the risk register (R7); the delivery PM also drafts the weekly digest into the chief engineer's
   report (`cadence.watch`), with the DIR-37 paragraph.
6. When its context grows large the scout drains: the beat file is brought up to date and the scout stops; its
   replacement resumes from the file.

## Definition of good

A beat file anyone can read to know where its ecosystem or its evidence stands today, what the last pass looked at
and left unread, which decision each change touches, and who has already read it; a first Lean brief whose finding
the chief engineer can act on from one paragraph; a watch that runs on its cadence and starts early when an event
says an assumption is about to be rested on untried; and not one scout try that leaves a trace outside its own
folder.

## Definition of good enough

S0/WP5-R1 to R11 met, shown by:
- both beat files opened, each with a first coverage row, the `## Events that start a pass` section, and the
  `Read by` column;
- the DIR-37 finding present in `ops/scouts/lean-ecosystem.md` with all five points answered, and its paragraph in
  the chief engineer's next report;
- the first pass of each beat, with its trigger check against every trade study recorded at that date; the second
  pass of each beat (on its interval, or started by an event, R9) is S0/WP5b's, started when the reporting window
  has passed;
- each finding that matters to a decision in the risk register;
- every unit reviewed by a fresh reviewer; the architecture reviewer, as T2's specialist, reads the Lean beat's
  trigger check at acceptance and checks it against the studies then recorded.

The package does not wait on the first trade studies: where none exist when it is accepted, the check is shown
against `ops/trades/` and against the planted case in R6, and the standing watch applies to each study as it is
recorded.

## Definition of done

Good enough is met, no open item remains, and the gate holder has accepted it by the record above. The scouts stay
commissioned after acceptance: the beats persist, and the delivery PM's plan row for the recurring watch stays open
for the later passes.

## Indicative unit split *(default; the PM cuts the units, each at most 8 points and about 2 hours of a scout)*

- U1 (5 points): the Lean beat's survey (R1), the coverage row, the trigger check against the studies recorded, the
  `## Events that start a pass` section and the `Read by` column in both beat files.
- U2 (2 points): the DIR-37 brief (R2): the read of the repository, its documentation and CI results, the finding
  and its paragraph for the report. No build.
- U3 (3 points): the user and market evidence beat's survey (R3), with coverage and trigger-check rows.
- The second pass of each beat at its cadence, the event-started pass (R9), and the hand-off of each finding that
  matters to the delivery PM (R7), whose register entries are checked by the reviewer, were unit U4 (2 points). It
  spans one reporting window (the second daily pass cannot finish sooner), and a package must not hold an in-flight
  slot while it waits on a calendar window, so it is a package of its own, S0/WP5b (2 scout points and 1 review
  point), started when the window passes and depending on this one. Revised at the ACE's instruction of 2027-01-01.
- A reviewer unit of 1 point for each of U1, U2 and U3.

The estimate is 13 points: 10 for the scout, 3 for review, under `scope_caps.work_package_max_points` (21).

## Agent's defaults

- **Cadence and events.** Everything that comes from `ops/limits.yaml` is read from it: the watch cadence
  (`cadence.watch`), the number of scouts at once (`concurrency.scouts_in_flight`) and the time of a try
  (`time_boxes.scout_hours`). The events in R9 are the ones I found in DIR-39 and `.claude/agents/scout.md`; a PM or
  the office may name another by a line in the beat file.
- **Who commissions the scouts.** S0's delivery PM commissions them, one session per beat, and writes each first
  brief; the gate PM sends the findings that matter to the ACE's inbox (`org/PROTOCOL.md` §10). No scheduled host
  job is added: the cadence runs by the delivery PM's dispatch at each interval, and the backstops are the ones named
  in R8 (the stand-up's report of each beat's last pass, the weekly report's watch line). The watchdog has no check
  on a watch pass and this package does not claim one *(default)*.
- **The register columns.** The beat files' change tables gain `Read by` after `Tried?`. If the ACE prefers the
  reader recorded elsewhere, the requirement (R5) stands and only the place moves.
- **The weekly digest.** The delivery PM drafts the chief engineer's report (`org/PROTOCOL.md` §11) and takes the
  scouts' one-paragraph digests from the beat files' `## Where things stand` sections; the DIR-37 paragraph, handed to the delivery PM by the scout, is added to the first report after the finding
  exists. One route for the paragraph: scout, delivery PM, report.
- **Try limits.** A try that runs past `time_boxes.scout_hours` stops and reports what it has. A result a decision
  will rest on is rerun as a spike (T1) or by a reviewer; it is never cited as acceptance evidence.
- **The trade-study list.** Until `docs/design/trades/` has studies, the triggers checked are the reversal clauses
  in `ops/trades/` (the limits study) and in `docs/tools-inventory.md` where it records one. The scout keeps no
  copy of a trigger: it names the study and the clause.
- **Public-safe findings.** The scout names the repository's published author only by that phrase; the repository URL
  is the only identification and the only allowed occurrence of the name (the greps exclude `github.com/` URLs). A licence is quoted by its SPDX identifier and the file's path.
- Constraints that bind every unit: Python only through uv; the repository is public, so no secret, private path or
  personal name beyond published authorship; no AI attribution in commits or documents; never a push to `main`;
  `dev` never rewritten; product documents name no model vendor; containers, images and volumes are `glassbox-`
  prefixed and removed.

## Open decisions

None that block approval. A note for the ACE: a watchdog check for a missed watch pass (the `cadence.watch`
interval passing with no dated coverage row in either beat file) would belong to the watchdog hardening package after
the step-back, not to this one; until then R8's backstops stand. One for the chief engineer, carried by the finding and not by the scout: if the
DIR-37 finding recommends contact with the repository's published author, the chief engineer decides whether and how
(an outward act), at the next report.
