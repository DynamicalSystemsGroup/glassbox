# Scopes

A scope says what a piece of work is for, what it delivers, what it may touch, and how anyone will know it is
done. This file is the meta for scopes: the levels they come at, how they nest, how work is factored between
them, the types of work package, the rules every scope keeps, and a template and worked example for each level.
`org/PROTOCOL.md` says how a scope moves through approval, execution and acceptance; `org/ORG.md` says who holds each
gate.

The aim is work that can be split across many teams without **thrashing**: no two teams building the same thing,
no team blocked on another's half-finished work, no contract that changes under the people using it.

## 1. Three levels, nested

| Level | One per | Owns | Says | Approved by | Example |
|---|---|---|---|---|---|
| **Mission** | mission | the goals (MGn), the requirements (R-n), the subsystems, the phases | what is built and why, and what good enough is for the whole | the chief engineer | `org/missions/1/MISSION.md` |
| **Subsystem** | subsystem (S0 to S10) | a set of capabilities (the capability map), the contracts it provides, its files | what this part delivers to the mission and to the other subsystems | the chief engineer for the initial scope, at M1; the ACE (exercised by its office, `org/ORG.md`) for revisions (OD-7). S0's scope is `org/missions/1/mission.yaml`'s S0 entry with phases 0, 1 and 5, approved by the mission merge | §6.2 |
| **Work package** | gated chunk of work | a blast radius inside its subsystem's files; one type (§3) | one increment, traced to the mission | the office of the ACE (the ACE for S0's); the PM for low-risk ones (`org/PROTOCOL.md` §4) | §6.3 |

Below the work package is the **unit**, which is not a scope but a brief: one task, one blast zone inside the
work package's blast radius, estimated points (`org/PROTOCOL.md` §5).

**How they nest.** Each level lives inside the one above and may not reach past it:
- **Trace up.** Every work package requirement traces to a subsystem requirement, and every subsystem requirement
  to a mission requirement (R-n) and goal (MGn). Nothing at a lower level lacks a parent. Something that would
  need a new mission requirement is a change to the mission's scope, which only the chief engineer approves.
- **Contain down.** A work package's blast radius lies inside its subsystem's files; a unit's blast zone lies
  inside its work package's blast radius. A subsystem's files are disjoint from every other subsystem's. The one
  exception is a contract change, whose work package may also hold the consumers' contract tests (rule 7).
- **Meet at contracts.** Subsystems touch only through interface contracts. A work package that needs something
  from another subsystem consumes that subsystem's contract (and its fake); it never reaches into its files.
- **Sum to the whole.** The subsystems' capabilities together cover every mission requirement (the trace,
  computed by `records.py trace`). A requirement no subsystem serves is a gap the office of the ACE assigns before work starts.

## 2. Factoring work so teams don't thrash

These rules decide where a piece of work goes and how it is cut. Whoever holds the approval (the office of the ACE,
or the PM for a low-risk work package, `org/PROTOCOL.md` §4) checks them at every approval
(`org/PROTOCOL.md` §4); breaking one is a reason to refuse a scope.

1. **One owner per capability.** Every capability has exactly one owning subsystem in the capability map. Work
   that would build a capability goes to its owner. A second implementation anywhere (a parser, a driver, a git
   wrapper, a renderer, a fake) is refused.
2. **Contract before code across a boundary.** When work on one side of a boundary needs the other side, the
   contract and its fake are approved first (a T3 work package). Consumers then build against the fake and never
   wait on the provider's build.
3. **Dependencies point one way.** Within a phase, if A consumes B's contract, B never consumes A's. A cycle is a
   sign a capability is in the wrong place, and goes to the systems architect.
4. **Small blast radius.** A work package owns the fewest files that let it deliver. No two work packages in
   flight share a file; for a contract change, a consumer's work package in flight yields its contract tests
   until the change lands (`org/PROTOCOL.md` §12). A work package is at most 21 points of estimates *(default)*; bigger is split. A
   unit is at most 8 points.
5. **Shared files have one keeper.** S0 keeps them (its PM edits them through units; the ACE approves each change, since they are the office's own work): `org/missions/1/MISSION.md` and `org/missions/1/mission.yaml`, `org/ORG.md`, `org/SCOPES.md`, `org/PROTOCOL.md`,
   `org/work-package-types.yaml`, the agent library and `org/schemas/`; the context documents and the glossary; the workspace manifests, lockfiles and toolchain
   pins (`Cargo.toml` at the root, `Cargo.lock`, `pyproject.toml` at the root, `uv.lock`, `lean-toolchain`,
   `lake-manifest.json`); CI configuration and `.gitattributes`; the capability map (`docs/design/capability-map.yaml`);
   the records tool (`org/tools/records.py`), `risks.yaml` (`limits.yaml` and `decisions.yaml` are written only
   by the ACE), and the formats of
   the worklog, the register, the alarms, the PMs' channel, the team registry, the postboard, the learnings log and human tasks (each writer appends its own records; the driver log is the ACE's; `org/missions/1/mission.yaml` changes only with the
   mission). Each crate's or package's own manifest belongs to its subsystem. **Lockfiles by rule** (OD-20): a unit
   that adds or changes a dependency in its own crate's or package's manifest may update the root `Cargo.lock` or
   `uv.lock` mechanically (the tool's own rewrite, nothing by hand), and those changes count as inside its blast
   zone; the office audits each reporting window's new dependencies against the decision rule.
   Interface contracts are drafted by S0 in phase 1 and then belong to their providing subsystem, changing only
   under rule 7. A work package that needs a change to one requests
   it in its scope; it never edits the file itself.
6. **Split by type.** A piece of work that spans two work package types is two work packages: for example a
   contract (T3) before the build (T4) that implements it, or a trust-assurance companion (T7) beside a change to
   the trust path.
7. **Contracts change rarely and together.** A contract change is decided by the office and recorded in the
   register, with both sides' tests
   changed in the same work package (`org/PROTOCOL.md` §9 and §12).
8. **Watch for thrash.** Each of these is a step-back trigger (`org/PROTOCOL.md` §10), and the same one twice raises an
   alarm (`org/PROTOCOL.md` §13): two push-backs on a unit for
   the same reason; the same file wanted by two work packages; a unit dropped and replaced twice; a consumer
   asking for a provider's internals; a contract changed twice in a phase.

**Worked example: the context bundle.** Projection (S4) reads the context bundle; Ingest, in the interpretive
runtime (S6), records it. Factored badly, S4 builds its own bundle reader and writer, and S6 builds another; the
two drift, and both teams rework when the format moves. Factored well:
- the capability map gives the bundle to S6;
- `S6/WP1` (T3) defines the bundle contract, with its fake, and S4's PM agrees it directly with S6's PM; the office approves it;
- `S4/WP2` (T4) builds projection against the fake, in parallel with `S6/WP3` (T4) building the real thing;
- the integration subsystem (S10) tests the pair once both have a first cut.
No file is shared, nobody waits, and the format changes in one place.

## 3. Work package types

Each work package has one type. The type sets what its scope must contain beyond §4, how it is verified and
validated, which team the PM provisions, and what acceptance looks for. A piece of work that spans two types is
split into two work packages.

The eleven types, T1 to T11, are in `org/work-package-types.yaml`: each with its purpose, what it adds to a scope,
what it delivers, its verification and validation, its team template (library roles), its typical phases, and the
specialist reviewer the office brings to its approval and acceptance (`org/PROTOCOL.md` §4 and §8). The file is
the one source for team templates and reviewer pairing. In brief: T1 spike,
T2 trade study, T3 architecture and contract, T4 build, T5 integration, T6 domain module, T7 trust assurance, T8
infrastructure, T9 user test, T10 documentation, T11 acceptance run.


Defects are not a type. A defect against a stated requirement is fixed inside the work package that owns the
files, as a unit, without asking anyone. A returned work package goes back into execution with its list.

## 4. Rules every scope keeps

**At every level**, a scope has:
- purpose, goals and non-goals, with no contradictions between them;
- deliverables at stated paths, each traced to a goal and to the level above;
- requirements, each with a check a reviewer can run, stated at the functional or logical level. A physical choice
  that is hard to undo is a trade study (T2), not a requirement that names a tool;
- **a trace** (the `requirements` entries): each requirement traced to its parent requirement and to a mission goal, with how it is
  verified (built right) and validated (serves the purpose) (OD-7). An untraced requirement is refused;
- a definition of good, and a concrete definition of good enough;
- the interface contracts it provides and consumes, and the boundaries (B1 to B13) it builds on;
- **the glossary's words in their namespaces** (`docs/glossary.md` §0): user-facing content in glassbox core and
  the active domain modules' words; every other namespace's word qualified. A word used in a sense its namespace
  does not give it is a defect;
- nothing outside the level above it.

**A subsystem scope also has:** the capabilities it owns (matching the capability map), the files it owns, the
contracts it provides with their consumers, the contracts it consumes, and its first work packages, typed.

**A work package scope also has:**
- its **type** (§3) and its owning subsystem, and the content its type requires;
- a **blast radius**: the files it owns, and nothing else, inside its subsystem's files;
- **its team**: the roles from its type's template, any additions with their reason, and estimated points;
- the factoring checks (§2) answered: who owns each capability it touches, which contracts and fakes it uses,
  which shared files it needs changed by S0.

Details become *(default)* items. Problem-level questions become open decisions for the gate holder, asked through
the decision loop (`org/PROTOCOL.md` §9). A work package's scope is drafted by a scope writer
(`.claude/agents/scope-writer.md`) for the subsystem's PM; the PM checks it against these
rules before handing it up, and the gate holder checks it again at approval. Its requirements, with their traces, stay in its front
matter; `records.py trace` assembles the whole trace from every scope when read, so there is no second copy.

## 5. Templates

### 5.1 Mission

`org/missions/1/MISSION.md` and `org/missions/1/mission.yaml` are the template and the example (§6.1). `org/missions/1/mission.yaml` holds the addressable
parts: subsystems, goals, deliverables, requirements (schema: `org/schemas/mission.schema.yaml`). `org/missions/1/MISSION.md`'s sections: a header table (status, supervisor, ACE,
records, home, inputs); intent; users; what success looks like; scope at a glance; goals; non-goals; subsystems;
how the work is organised; the high-level plan (phases and gates); deliverables; requirements; definitions of
good, good enough and done; governance; timeline; agent's defaults; decisions; open decisions.

### 5.2 Subsystem (`ops/work-packages/<S>/scope.md`)

A markdown file whose YAML front matter holds everything a tool or a check needs to address (schema:
`org/schemas/subsystem-scope.schema.yaml`); the body holds the prose.

```markdown
---
subsystem: <S>
name: <name>
status: draft            # draft | approved; approved only by the record below
pm: <session, once started>
approval: {initial: chief engineer's merge at M1, revisions: office of the ACE, in the register}
capabilities: [<each capability, matching docs/design/capability-map.yaml>]
files: [<globs; disjoint from every other subsystem's>]
boundaries: [<B1 to B13 this subsystem keeps>]
contracts:
  provides: [{id: <contract>, version: <v>, consumers: [<S>]}]
  consumes: [{id: <contract>, version: <v>, provider: <S>}]
deliverables:
  - {id: <S>-D1, path: <path>, serves: [<R-n or MGn>]}
requirements:
  - id: <S>-R1
    text: <requirement>
    traces_to: [<R-n>, <MGn>]
    verified_by: <runnable check>
    validated_by: <how it shows it serves the mission>
first_work_packages:
  - {id: <S>/WP1, type: T<n>, purpose: <one line>, depends_on: []}
---

# <S>: <name> — scope of work

## Purpose
## Goals / Non-goals
## Definitions of good and good enough
## Agent's defaults
## Open decisions
```

### 5.3 Work package (`ops/work-packages/<S>/WPn-scope-of-work.md`)

Same shape (schema: `org/schemas/work-package-scope.schema.yaml`).

```markdown
---
id: <S>/WPn
title: <short title>
type: T<n>
subsystem: <S>
status: draft            # draft | approved; nothing is executed before approval is in the register
approval: office of the ACE (the ACE for S0's), or the PM under the risk tier (org/PROTOCOL.md §4); in the register
acceptance: office of the ACE (the ACE for S0's), in ops/records/<S>/WPn.yaml and the register
goals: [{id: <S>/WPn-G1, text: <outcome>}]   # ids are global: never G1 (UX goals) or D-1 (mission)
non_goals: [<what it deliberately does not do>]
deliverables:
  - {id: <S>/WPn-D1, path: <path>, serves: [<S>/WPn-G1]}
requirements:
  - id: <S>/WPn-R1
    text: <requirement>
    traces_to: [<S>-Rn, <R-n>, <MGn>]
    verified_by: <runnable check>
    validated_by: <how>
blast_zone: [<globs it owns, and nothing else>]
factoring:                 # §2
  boundaries: [<B-n>]
  capabilities_touched: [{capability: <name>, owner: <S>}]
  contracts_consumed: [{id: <contract>, version: <v>, via: fake}]
  contracts_provided: []
  shared_file_requests: [<changes needed from S0>]
team:
  - {role: <library role>, units: <n>, points: <n>}
depends_on: [<work packages, units or contracts, any subsystem>]
---

# <S>/WPn — <short title>

## Purpose
## Definition of good
## Definition of good enough
## Definition of done
Good enough is met, no open item remains, and the gate holder has accepted it by the record above.
## Agent's defaults
## Open decisions
None, or each problem-level item, asked through the decision loop.
```

## 6. Worked examples

These show the shape. They are illustrations, not approved scopes: phase 1 writes the real ones.

### 6.1 Mission

`org/missions/1/MISSION.md` and `org/missions/1/mission.yaml`: one mission (glassbox v1), nine goals, 31 requirements, eleven subsystems, six phases, fifteen
deliverables, and the acceptance test (R-28).

### 6.2 Subsystem: S8, `verify` and the trust ladder

Front matter of `ops/work-packages/S8/scope.md` *(illustration)*:

```yaml
subsystem: S8
name: verify and the trust ladder
status: draft
capabilities: [re-check, compare-labels]   # re-check a commit on the user's side; compare the result with the recorded labels
# Not owned: the audit and labels (S2: S8 runs S2's Lean-side audit with Lake, rule 1); driving Lean in the
# service (S2); the repository format (S7).
files: ["crates/verify/**"]          # (default layout)
boundaries: [B1, B13]
contracts:
  provides: [{id: verify-cli, version: 1, consumers: [S10]}]   # and users, outside the system
  consumes:
    - {id: audit, version: 1, provider: S2}        # the Lean-side audit, run with Lake, through S2's fake
    - {id: repo-format, version: 1, provider: S7}  # the loop record and recorded labels, through S7's fake
requirements:
  - {id: S8-R1, text: verify needs only Lean and Lake, traces_to: [R-18, MG3],
     verified_by: verify runs in an image with no Python, validated_by: a user without the service can re-check}
  - {id: S8-R2, text: "It reports each declaration's status and its floor, from S2's audit, and any mismatch with
       the recorded labels", traces_to: [R-7, MG3], verified_by: planted-failure fixtures, one per floor kind,
     validated_by: "the report matches what the service's labels said"}
  - {id: S8-R3, text: It re-checks the result of a clean-clone rebuild, traces_to: [R-13, MG4],
     verified_by: the rebuild script followed by verify in CI,
     validated_by: "a fetched session branch re-checks on the user's machine"}
deliverables:
  - {id: S8-D1, path: crates/verify/, serves: [MG3, MG4]}
first_work_packages:
  - {id: S8/WP1, type: T3, purpose: the command-line contract}
  - {id: S8/WP2, type: T4, purpose: the status re-check (§6.3), depends_on: [S8/WP1]}
  - {id: S8/WP3, type: T7, purpose: planted failures for the floor}
  - {id: S8/WP4, type: T10, purpose: the user-facing page}
```

Body: purpose (let a user re-check any commit of their repository with Lean and Lake alone, without trusting the
service), goals, non-goals, definitions.

### 6.3 Work package: S8/WP2, the status re-check (T4 Build)

Front matter of `ops/work-packages/S8/WP2-scope-of-work.md` *(illustration)*:

```yaml
id: S8/WP2
title: the status re-check
type: T4
subsystem: S8
status: draft
goals:
  - {id: S8/WP2-G1, text: statuses and floors reported for every declaration}
  - {id: S8/WP2-G2, text: "a mismatch with the recorded labels is reported, never hidden"}
non_goals: [the command-line surface (WP1), planted-failure coverage beyond the fixtures this needs (WP3),
  "any change to the repository format (S7's)"]
deliverables:
  - {id: S8/WP2-D1, path: crates/verify/src/check/, serves: [S8/WP2-G1, S8/WP2-G2]}
  - {id: S8/WP2-D2, path: crates/verify/tests/check/, serves: [S8/WP2-G1, S8/WP2-G2]}
requirements:
  - {id: S8/WP2-R1, text: Every declaration in the commit gets a status from Lean, traces_to: [S8-R2, R-1, R-7, MG3],
     verified_by: "test over S7's fixture repository, with S2's audit fake",
     validated_by: "the statuses equal the service's for the same commit"}
  - {id: S8/WP2-R2, text: "Each sorry, extra axiom and trusted-code use, as S2's audit reports it, appears in the
       floor", traces_to: [S8-R2, R-7, MG3], verified_by: "one fixture per kind, each caught",
     validated_by: a reader sees what the claim rests on}
  - {id: S8/WP2-R3, text: Only Lean and Lake are invoked, traces_to: [S8-R1, R-18, MG3],
     verified_by: the test image has no Python; process audit in the test, validated_by: null}
blast_zone: ["crates/verify/src/check/**", "crates/verify/tests/check/**"]
factoring:
  boundaries: [B1, B13]
  capabilities_touched: [{capability: re-check, owner: S8}, {capability: audit, owner: S2},
    {capability: repo-format, owner: S7}]
  contracts_consumed: [{id: audit, version: 1, via: fake}, {id: repo-format, version: 1, via: fake},
    {id: verify-cli, version: 1}]
  shared_file_requests: ["a new Cargo.toml dependency, if any"]
team:
  - {role: rust-developer, units: 2, points: 8}
  - {role: lean-engineer, units: 1, points: 3}   # fixtures
  - {role: test-engineer, units: 1, points: 2}
  - {role: reviewer}                              # every unit
depends_on: [S8/WP1]
```

Body: purpose (given a commit in a user's repository, rebuild it with Lake and report each declaration's status
and floor, in the format `S8/WP1` defined); good enough: S8/WP2-R1 to R3 met on S7's fixture repository, tier 1
green, every unit reviewed (13 points).
