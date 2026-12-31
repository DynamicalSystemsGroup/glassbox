# Working data

The organisation's records: what it committed to, what it delivered, and what happened on the way. They change all
the time; each file has one writer, and `org/records.yaml` is the one statement of who (this table is its summary; where they
differ, `org/records.yaml` wins). Structured files are checked against
`org/schemas/` by `org/tools/records.py check` (S0/WP2a is building the tool: `check` runs today with the rules that have landed, and each rule that has not yet landed is done by hand as `org/PROTOCOL.md` §1 says). Records cite commits and file paths rather than copying them.

| Where | What | Writer |
|---|---|---|
| `state.md` | the ACE's state, for a clean restart | the ACE |
| `decisions.yaml` | the chief engineer's decisions and directions, verbatim, append-only | the ACE |
| `driver-log.md` | the ACE's calls and step-backs, prose | the ACE |
| `limits.yaml` | every tunable limit, with its history | the ACE |
| `risks.yaml` | the risk register | S0's delivery PM |
| `work-packages/<S>/` | **what we committed to**: `scope.md`, `plan.yaml`, `board.yaml`, `WPn-scope-of-work.md` (revisions are its change log) | the subsystem's PM |
| `records/<S>/WPn.yaml` | **what we delivered**, accepted or not: commits, files, CI run, the review, the verdict | S0's gate PM, with the gate holder's verdict |
| `logs/` | append-only JSON lines: `worklog`, `register`, `channel`, `alarms`, `learnings`, `human-tasks` | per log, in `org/records.yaml` |
| `teams/<S>.yaml`, `teams/ACE.yaml` | the team registry | the PM; the ACE |
| `postboard/` | questions (one YAML file each) and `answers.jsonl` | the asker; the answerer |
| `debriefs/<S>/` | debrief notes, prose | the PM |
| `briefs/` | handovers | the writer of each |
| `inbox/ACE.yaml`, `inbox/chief-engineer.yaml` | inboxes, kept as data: one entry per item with its source, kind, pile and state (`org/PROTOCOL.md` §10) | S0's gate PM; the ACE; the watchdog (its own alarms, in the chief engineer's; missing auditor exceptions, in the ACE's) |
| `scouts/<beat>.md` | each standing scout's beat: where its part of the outside world stands (first: the Lean 4 ecosystem) | the scout on that beat |
| `consultations/` | consultants' reports, verbatim, and the ACE's responses | the ACE |
| `trades/` | org trade studies | the org trade analyst, for the ACE |

A file or folder named in the table that is not there yet (`scope.md`, `records/`, `debriefs/`, `briefs/`, `trades/`) is
created by its writer the first time it has something to hold. `ops/work-packages/` holds a folder for each of S0 to S10;
S1 to S10 start with an empty `plan.yaml` and `board.yaml`.

## Old paths

Records written before the layout change (decisions up to DIR-22, the consultations, the driver log and the worklog
up to then) name the old paths. Map:

| Old | New |
|---|---|
| `MISSION.md`, `mission.yaml` | `org/missions/1/` |
| `ORG.md`, `PROTOCOL.md`, `SCOPES.md`, `work-package-types.yaml`, `schemas/` | `org/` |
| `work-packages/records.py` | `org/tools/records.py` |
| `work-packages/ace-state.md` | `ops/state.md` |
| `work-packages/{decisions.yaml,limits.yaml,risks.yaml,driver-log.md}` | `ops/` |
| `work-packages/*.jsonl` | `ops/logs/` |
| `work-packages/<S>/team.yaml`, `work-packages/ace-team.yaml` | `ops/teams/<S>.yaml`, `ops/teams/ACE.yaml` |
| `work-packages/<S>/WPn-review.yaml` | `ops/records/<S>/WPn.yaml` (now the delivery record) |
| `work-packages/<S>/debriefs/` | `ops/debriefs/<S>/` |
| `work-packages/<S>/` (scope, plan, board, scopes of work) | `ops/work-packages/<S>/` |
| `work-packages/{postboard,consultations,briefs,trades}/` | `ops/` |
| `docs/glossary.md` §11 (the organisation's terms) | `org/glossary.md` |
