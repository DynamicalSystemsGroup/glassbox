# The organisation

How glassbox is built: who decides, how work is cut and moves, and where its records live. The product itself is
described from the repository's [README](../README.md); nothing here is needed to use glassbox.

## The repository's three parts

| Part | Where | Changes |
|---|---|---|
| **Product** | `README.md`, `docs/`, `src/`, `tests/`, `evaluation/`, `build/`, `spikes/`, `.github/`, the community files | through work packages, reviewed and merged |
| **Organisation, stable** | `org/` (this folder) and `.claude/agents/` | only by the chief engineer's decision or a logged ACE call |
| **Organisation, working data** | [`ops/`](../ops/README.md) | all the time, by the writer each file names |

Org documents may name the tools the organisation runs on (Claude Code, its sessions and scheduled tasks). Product
documents may not: glassbox is no more specific to one model vendor than to one operating system (DIR-19).

## What is here

| File | What it settles |
|---|---|
| [`missions/1/MISSION.md`](missions/1/MISSION.md), [`mission.yaml`](missions/1/mission.yaml) | Mission 1: intent, scope, phases, governance, acceptance; its addressable parts (subsystems, goals, deliverables, requirements) |
| [`ORG.md`](ORG.md) | who builds it: the chief engineer, the ACE and its office, a PM per subsystem, the agent roles, who answers for what |
| [`SCOPES.md`](SCOPES.md) | how work is cut: mission, subsystem and work package scopes, factoring rules, templates |
| [`work-package-types.yaml`](work-package-types.yaml) | the eleven work package types, with team templates and reviewers |
| [`records.yaml`](records.yaml) | every record: path, format, schema, writers, merge; the shared files and their keeper |
| [`gates.yaml`](gates.yaml) | every gate: who runs it, holds it, exercises it, reviews it; PM self-approval; named gates |
| [`lifecycle.yaml`](lifecycle.yaml) | the states of work packages and units, their events and allowed moves |
| [`signals.yaml`](signals.yaml) | alarm triggers, thresholds, triage and closers; thrash signals |
| [`PROTOCOL.md`](PROTOCOL.md) | how work moves, §1 to §18: lifecycle, types and scoping (pointing to `SCOPES.md`), approval, teams, every agent's duties, execution, acceptance, change control, records and reports, hygiene, git, alarms, limits, lateral information, debriefs, human tasks, consultants |
| [`glossary.md`](glossary.md) | the organisation's vocabulary |
| [`schemas/`](schemas/) | a JSON Schema (in YAML) for every structured record |
| `tools/records.py` | the records tool: `check` runs today (core in S0/WP2a, rules landing unit by unit; merge-lock and sample in WP2b; reporting in WP8) |
| [`../.claude/agents/`](../.claude/agents/) | the agent library: one role per file (the path Claude Code requires) |

## Read this if you are

| Reader | Read, in order |
|---|---|
| **The chief engineer** | `MISSION.md` (what you approved and what stays yours), `ORG.md` (the chain), then `ops/state.md` and your weekly report; your decisions are in `ops/decisions.yaml` |
| **The ACE** | everything here, then `ops/state.md`, `ops/driver-log.md`, `ops/decisions.yaml` |
| **A PM** | `.claude/agents/pm.md`, `ORG.md`, `PROTOCOL.md`, `SCOPES.md`, your subsystem's entry in `mission.yaml`, then `ops/work-packages/<S>/`, `ops/limits.yaml`, `ops/teams/` |
| **A unit agent or reviewer** | your role's file in `.claude/agents/`, `AGENTS.md` item 3 (`PROTOCOL.md` §6 points to it), and your brief |
| **A consultant** | `.claude/agents/consultant.md`, `PROTOCOL.md` §18, and your brief |

Who writes which record is the Records row of `PROTOCOL.md` §12.

## What exists yet

This folder, `.claude/agents/` and `ops/` hold the rules, the roles and the records so far; `ops/work-packages/` has
a folder for each of S0 to S10. Phase 0 builds the rest: `tools/records.py`, CI and the scheduled tasks. Until each exists, `PROTOCOL.md` §1 (before the tools exist) says how its job is done by hand.
