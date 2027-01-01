# The subsystem decomposition

Written by S0/WP4a (requirement R1). It confirms or revises the decomposition of `org/missions/1/mission.yaml`
(`subsystems`, S1 to S10) on grounds drawn from the capability map (`docs/design/capability-map.yaml`), which it is read
with. The mission says phase 1 "may merge subsystems the capability map shows are too thin to stand alone, each remaining
subsystem keeping its own PM" (`org/missions/1/MISSION.md`, Subsystems) and "Phase 1 merges thin subsystems so the PMs
active in phase 2 fit the cap" (How the work is organised). This record states what the map shows. A merge or a split in
`mission.yaml` is the ACE's logged call, brought in line at the milestone PR; this record proposes and decides nothing
there. The map counts below are rows of that file (76 capabilities, 14 contracts, 28 provider-consumer cells).

## Verdicts

| subsystem | verdict | reason |
|---|---|---|
| S1 | keep | 7 capabilities, 3 Rust crates, the consumer of 7 of the 14 contracts (`lean-runtime`, `routes`, `projection`, `reflection`, `interpretive-runtime`, `persistence`, `module-contract`; routing, contract enforcement, the MCP surface, limits): the hub that B11 requires to hold no meaning, so nothing else can hold its work; its merge into any provider would put the checker of a contract in the provider's own scope |
| S2 | keep | the largest owner, 13 capabilities: the one Lean library for status, label and aggregation (LD1), the drivers (REPL, Lean Beam, language server, Loogle), the worker pool, the typed relay; it is already near the size a PM can hold (two Lean packages, six Rust crates), so nothing is merged into it; splitting the Lean library from the Rust drivers was considered and refused: the drivers and the relay are the only Rust that handles the library's typed output, and LD1 wants one owner for both sides of that rule |
| S3 | keep | 6 capabilities around the route graph, its scoped pins, zoom, unrolling and the overview linked to the directions by ids, in one Lean package that only S1 and S5 consume; distinct from S5 (structure here, wording there: P1) and from S2 (it owns no status) |
| S4 | keep | 4 capabilities, one Rust crate, the drafter-facing side of the loop; B9 and R-3 require projection and reflection to be separate components, so it is not merged with S5, and it shares no capability with S6 (S6 produces the context bundle, S4 reads it) |
| S5 | keep | 6 capabilities: the reflection engine, ids and the issued copy, Python delivery, deterministic text, round trips, the Lean namespace; B3 makes the stakes of a reflection error the highest in the system (a reflection error defeats the loop), so it keeps its own PM and its own tests |
| S6 | keep | 6 capabilities in two languages (Python sandbox, Rust process isolation) that no other subsystem can own: Ingest, environment alignment, experimentation, relational content and the caps on user code and on imported Lean (R-19, R-20) |
| S7 | keep | 7 capabilities: git and the five rules, session branches, the loop record and links, Confirm acceptance and record, state reporting, the template and rebuild script; the only writer of the user's repository (B12); its Rust reader emits `no_result` for a file it cannot parse and never a status |
| S8 | keep | the thinnest: 2 capabilities and one Lean package; kept because it must be independent of the writer it checks (R-18: Lean and Lake only; LD3: a second reader of the same files), so a merge into S7 or S2 would let one PM build both the writer and its check; its Lean reader emits `no_result` for a file it cannot parse |
| S9 | keep | 7 capabilities and the most build units (the loader, the contract, four modules each in Lean and Python); the module contract is consumed by six subsystems (S1, S2, S4, S5, S6, S10), which is the test of B8 and R-24, so it has one provider with its own PM |
| S10 | keep | 4 capabilities, one Python package, no capability that is also someone else's; independence from the builders is what makes its integration suite and acceptance test (R-25, R-26) evidence, so it is not merged into a subsystem it tests |

## Merge proposal

None: no subsystem is thin; none is merged. The mission merges only thin subsystems and anticipates subsystems waiting
for a PM (`org/missions/1/MISSION.md`, How the work is organised); the map shows no thin subsystem, so the PMs run in
waves (four at a time, as slots free), critical path first, and `pm_sessions` stays 6 (the ACE's ruling; the cap goes to the next step-back).
Each alternative was weighed against the map:

- The cap would need the subsystems reduced to four (`pm_sessions` of 6 less S0's two PMs). That is six merges from ten.
  A merge's purpose here is the cap, so what it must retire is a PM; it retires no capability, build unit or contract,
  because no pair among S1 to S10 shares one, and each merge was weighed for the independence it would cost. The merge candidates that
  share a contract are S7 with S8 (`repository-format` one way, `verify-cli` the other), S2 with S6 (`sandbox`), S5
  with S3 (`routes`) and S5 with S9 (`lean-namespace` one way, `module-contract` the other); other contract-sharing pairs
  (S1 with S2, S6 with S4, S9 with its six consumers) are provider to consumer in one direction and merging them would
  fold a checker into what it checks. Each candidate merge would remove an independence a boundary needs: S7 with S8 puts
  the writer of the records and the tool that checks them in one scope (R-18, LD3); S2 with S6 puts the sandbox of user
  code in the scope of the Lean runtime it protects (B1); S5 with S3 puts reflection's wording and the analysis it
  renders under one PM (P1, B9); S5 with S9 puts what the core names and the loader that checks a module against it
  under one PM (B8, B10).
- S8 is the thinnest and S4 and S10 follow, but a merge into a neighbour saves one PM at the cost of the independence each
  exists for (above; S10 tests what the others build).
- A merge would also change the tests: `tests/design/test_capability_map.py` requires each of S1 to S10 to own a
  capability, so a merged-away subsystem has none and the test turns red, and the decomposition row, the map and the
  matrix would all change together (the matrix has N(N-1) cells for the N that remain; 90 with no merge).
- The cap limits how many PMs run at once, not how many subsystems exist: `ops/limits.yaml` says the rest queue,
  critical path first, and the mission itself orders the first slots (S2, S5, S1 and S7 first, S10 early, OD-20). The cost
  of ten subsystems under the cap is calendar, not design, and it is set out in the Active PM count section below.

## Open items of docs/users.md section 8

The items that `org/missions/1/MISSION.md` (phase 1) lists as settled in phase 1, each to the one remaining subsystem whose
scope would hold it. The second column says why that subsystem; where an item straddles two, the other is named there and
holds the part that follows from the owner's decision through its contract.

| item | what settles it | owner |
|---|---|---|
| 1 | driver pools and how sessions map onto Lean processes: the Lean worker pool and the drivers are S2's capabilities; the mission grounds S2 in items 1 and 23 | S2 |
| 2 | the projection tools and the reflection architecture with its first fragment: the open and trust-bearing half is the reflection architecture (its intermediate representation is measured in S0/WP4b), so S5 settles it; the projection tools' surface is S4's own capability and is not derived from it (B9); the mission grounds both S4 and S5 in item 2, a double grounding this table resolves to one, provisionally (question 2) | S5 |
| 6 | the MCP tools: the tool surface is S1's capability, the mission grounds S1 in item 6 | S1 |
| 7 | the sandbox and environment alignment: S6's capabilities (environment alignment, process isolation with caps); the mission grounds S6 in item 7 | S6 |
| 8 | limits and concurrency for one user and a swarm: sessions, queueing and per-session limits are S1's capability (the registry of sessions); S2 and S7 hold their own pool and disk limits as inputs through their contracts | S1 |
| 9 | the loop record's format and the repository layout (the open points): S7's record and links formats, the template and the rebuild script; the mission grounds S7 in item 9 | S7 |
| 10 | the channel: the content format and how much presentation hinting it carries is the content envelope of S1's tool surface, which is syntax and carries no meaning (B11); the content inside it is S3's and S5's | S1 |
| 12 | the domain-module contract: S9's module contract and loader; the mission grounds S9 in item 12 | S9 |
| 13 | ids for levels and relational meaning: S6's capability (ids for neighbourhoods and the body of work, relational content held in the runtime; the proposal of named graphs is in the Python runtime); the mission grounds S6 in item 13; an element's id is a Lean declaration name, which needs no decision (question 3) | S6 |
| 14 | glassbox's own Lean namespace: the root namespace and naming rule for the reflection engine's and the modules' declarations within B10; S5 holds the largest body of Lean under it, and S9's namespace check at module load follows its rule | S5 |
| 15 | the orchestration runtime: which parts, if any, run as WebAssembly (deferred until a trade study finds a case), the contract language and the git library; the runtime is S1's, the mission grounds S1 in item 15; S7 uses the git library the study picks | S1 |
| 16 | importing Lean built on another toolchain: the toolchain check and the Lean environment are S2's capability (refuse, port or run per-project toolchains changes how Lean processes are launched) | S2 |
| 18 | identity, for attributing Confirms locally and for designating the responsible agent: S7's Confirm acceptance and record; the contracts leave room for hosted authentication in each Hosting section, and S1 carries the transport (question 4) | S7 |
| 19 | sessions against the user's repository: the session branch lifecycle is S7's capability; the mission grounds S7 in item 19 | S7 |
| 20 | transport between clients and the service: the git transport, bundles and how code, data and lockfile cross; the mission grounds S7 in item 20; the MCP transport is a standard's and a Hosting addition of S1's adapter | S7 |
| 22 | branches, merges and Confirms under the git model: S7's formats and Confirm record; the mission grounds S7 in item 22 | S7 |
| 23 | labels: S2's status and label library; the mission grounds S2 in item 23 | S2 |

## Active PM count

6 of 6 (`pm_sessions`)

The cap in `ops/limits.yaml` is 6 active PM sessions at once, S0's two included. With no merge the remaining
subsystems are ten and every one has its own scope and PM (R-25), so the count is the cap: S0's two PMs (the gate PM and
the delivery PM) and four subsystem PMs at a time. The other six queue, critical path first (`ops/limits.yaml`), and their
peer asks and contract negotiations go to the office meanwhile (`org/missions/1/MISSION.md`, How the work is organised).

What queueing costs, as a count:

| wave | PMs running (besides S0's two) | waiting |
|---|---|---|
| need | 10 subsystem PMs | 4 slots exist (6 less S0's two), so 6 must wait |
| 1 | S2, S5, S1, S7 | S10, S6, S4, S3, S9, S8 |
| 2 | S10 in the first slot freed (early, OD-20), then S6 in the next | S4, S3, S9, S8 |
| 3 | S4, S3, S9, S8 as slots free, in the order S0/WPn+2 sets | none |

The waves are indicative; S0/WPn+2 sets the order. What waits is the queued subsystem's own work package scoping and
building. Its consumers are not held: they build against the providers' fakes, and the peer asks go to the office in the
meantime. The calendar cost (how many window-lengths the third wave starts after the first) is unmeasured: the worklog
holds no subsystem unit yet, so there is no throughput or cycle time to multiply, and `spend.tokens_per_window_guide`
stays null until the first measured window (`ops/limits.yaml`). It is to be read from the forecast at the first step-back
after phase 2 begins, not estimated here. `pm_sessions` stays 6 and goes to that step-back (the ACE's ruling).

The first slots are the mission's own order, S2, S5, S1 and S7 first, and S10 early. The ACE starts each PM within the
cap as a slot frees: S10 takes the first slot freed, then S6, S4, S3, S9 and S8 in an order that S0/WPn+2 sets. The map
supplies two facts for that order and settles none. S6 provides `sandbox` to S2 and `context-bundle` to S4, and S9
provides `module-contract` to six subsystems, so their fakes are needed early; a consumer builds against the provider's
fake and never waits for its build (`org/SCOPES.md` section 2, rule 2), so a queued provider does not stop a consumer.

## Open questions for the ACE

Decided by the ACE (2027-01-01 rulings, logged as a call), stated here as rules and not open: no subsystem is thin and
none is merged; the PMs run four at a time as slots free, critical path first; `pm_sessions` stays 6 and goes to the next step-back.
A reader that cannot parse a file emits `no_result` (S7's Rust reader, S8's Lean reader) and Rust never emits a status; the
scope's R4 and LD1 receive a one-line amendment from the ACE, and this record does not edit the scope. The process
isolation stays in S6 as a Rust crate running in the orchestration runtime (question 6).

1. **Merges or queueing.** Decided (above): no merge, queueing in waves. Listed so the question is not reopened by accident.
2. **Item 2 has two halves (PROVISIONAL, to be revisited in S0/WP4c).** The table names one owner, as its test requires. S5
   settles the reflection architecture;
   the projection tools' surface is S4's capability and S4 also owns item 11 (no drafter) through the mission. If the ACE
   wants the item split into two owners, the table's layout has to change.
3. **Item 13 has two halves.** The table follows the mission's grounding (S6: relational content, ids for collections).
   The ids of elements are Lean declaration names; the ids of neighbourhoods and the body of work are S6's; S7's `links/` carries
   them as fields, so no other subsystem decides an id scheme. The real consumers of the scheme are S1 (the tool surface
   queries both statuses by level) and S7 (the `level` and member fields), and the carrier is the `interpretive-runtime`
   contract (S6 to S1, S5, S7; both cells exist). S2 is not a consumer: it receives members as typed request members, strings
   it never interprets, and aggregates over them. S3 is not a consumer either: its ids link the overview and the directions
   and are Lean declaration names and its own leg ids, none of which is a neighbourhood or the body of work, so it needs
   none of S6's.
4. **Item 18 has two halves.** S7 owns attribution and designation of the responsible agent; S1 owns the MCP transport
   and where hosted authentication would attach. The table names S7.
5. **Capabilities no mission `what` names, placed by this record** (the mission says the ACE assigns a capability no
   subsystem owns): the attachments of a claim (S2, because analysis surfaces them and reflection renders them,
   `docs/interpretation-loop.md` section 8; PROVISIONAL, to be revisited in S0/WP4c); LeanCert numeric certificates (S2 with its
   interface, `lean-runtime`, consumed by S4 at projection; if a numeric reflection's promotion to a theorem is read as
   S5's reflection work, the row moves to S5); exporting a self-contained Lean project (S7, with the template and the
   repository; J8); the as-built documents, the maintenance roles with the toolchain-bump procedure, release preparation and
   the risk register (S0: D-9, D-14, D-16 and the office's records); the exploration record and the schemas and techniques catalogue (S3, with
   routes); the service image, CI, the documentation site and the client setup guides (S0: D-2, D-17); the container boundary
   on the host side and the limits and concurrency (S1); the client matrix run and its test-only bridge (S10); the process
   isolation (S6, with item 7, consumed by S2 as `sandbox`); the parity with the pinned `lean-lsp-mcp` (S2, with item 1).
6. **Process isolation in S6, consumed by S2 (decided by the ACE).** The caps and the process-group kill are S6's, as a
   Rust crate that runs inside the orchestration runtime, so `docs/interpretation-loop.md` section 3 (sandbox supervision
   in the orchestration runtime) holds. Owning it in S1 was refused because S1 consumes S2's `lean-runtime`, and a
   supervisor that S2 consumes would make the pair consume each other in one phase (rule 3 of `org/SCOPES.md` section 2).
   S6 owns it because item 7 is S6's; S2 consumes it for imported Lean.
7. **The two-way pair S7 and S8.** S7's rebuild script delegates the re-check of links to `verify` (one owner of the
   re-check), so S7 consumes `verify-cli` from phase 3 and S8 consumes `repository-format` from phase 2. Rule 3 allows a
   mutual pair in two different phases; the matrix (S0/WP4a-U6) carries the two phases. The alternative, a second
   re-check inside the rebuild script, would be a second implementation and is refused.
8. **One contract per pair.** The matrix has one cell per ordered pair, so two capabilities of one provider that one
   consumer uses must share a contract. S2's `lean-runtime` carries the typed output of `lean-status` by reference to the
   consumers that reach the library through the relay (S1, S3, S4, S5); `lean-status` is named on its own for S7 and S8,
   which read the library's typed schema (S7 is Rust and reads the schema; S8 is Lean and uses the library). If the ACE wants two contracts for one pair, the matrix's cell has to hold a list.
9. **Who parses the record (decided by the ACE, option a).** Whichever reader fails to parse a file emits `no_result`: S7's
   Rust reader for the service's path, S8's Lean reader for `verify`. Rust never emits a status, and `no_result` is outside
   the status set, so a reader that fails withholds a result and decides nothing. The status library takes a typed request
   (a record slice as data, not files), so S2 consumes nothing from S7, and the library emits `no_result` only for a typed
   request it cannot decode. The ACE amends the scope's R4 and LD1 by one line; S0/WP4a-U4 words LD1 and LD3 to agree.
10. **S3's language.** `docs/users.md` section 8 item 17 (where analysis-side extraction runs: Lean metaprogram, Rust or the
    Python sandbox) is not among the items phase 1 settles, and the mission does not list it. The map names a Lean package
    for S3 because route structure and reachability classes are facts about Lean terms and Rust may not decide them (B11, LD1);
    a PM or a trade study may move a part into a Rust crate under S3 without a change of owner.
11. **S2 has no Python package.** Item 17 settles that the Lean drivers are Rust and that there are no Python drivers, so
    none is listed; the fakes of S2's contracts are contract-test code (R-22), not a package.
12. **Build-unit names** are defaults, as the scope says; a PM's rename is a change to the map.
16. **A build dependency no contract names.** S1's `glassbox-orchestrator` links S6's `glassbox-sandbox-supervisor` (the
    decided placement inside the orchestration runtime), yet the `interpretive-runtime` and `sandbox` contracts name no
    S1 as consumer of the supervisor. S0/WP4a-U6 and the contract drafts should decide whether S1 is a consumer of
    `sandbox` (it would be a second cell with S6 as provider, which the one-contract-per-pair rule allows only by
    carrying `sandbox` in the S6 to S1 cell) or whether the link is a crate dependency outside the contracts.
17. **Export of a self-contained Lean project (S7, J8) has no source for directions and audit.** The export "with directions
    and audit" would need S3's `routes` and S2's audit, and S7 consumes neither; left open for S0/WP4c, which walks the
    journeys through the map.
13. **Item 20 has three halves.** S7 owns the git transport and bundles; the MCP transport is S1's adapter (a standard's
    choice, stdio locally, with streamable HTTP a Hosting addition); how code, data and a lockfile cross is S5's delivery
    format and S6's intake. The table names S7, as the mission does.
14. **Item 14 has two halves.** S5 owns the root namespace and naming rule; S9's loader applies it in its namespace check at
    load. The map carries this as the contract `lean-namespace` (S5 to S9, phase 1), beside S9's `module-contract` to S5
    (phase 2), so the pair runs one way in each phase (rule 3).
15. **The boundaries B1 to B13, each to one subsystem that holds its test.** The mission names owners for some and not
    others (B6 is named only by example in B11, and B10's check is R-16's vocabulary review at each gate; B9 is a structure,
    not a component). This record confirms those existing placements and places the rest. The ACE has confirmed the placements of B6 (S1) and B10 (S0) in the call at register line 119 (2027-01-01).

| boundary | held by | how |
|---|---|---|
| B1 canonical | S2 | the one Lean library computes status; the relay never restates it |
| B2 determinism | S4 | a draft is checked by Lean and returns valid or not |
| B3 view integrity | S5 | deterministic derivation, id and hash (the presentation half is measured in S0/WP7b) |
| B4 V and V | S2 | the library computes unconfirmed; S7 records the Confirm |
| B5 responsible agent | S7 | Confirm acceptance and record |
| B6 no back-flow | S1 | contract enforcement: the only path from Python into Lean is projection (B11 names it as its example, `docs/interpretation-loop.md` section 5) |
| B7 wrap, never build | S0 | the ledger review and every scope approval (no subsystem owns a negative) |
| B8 modules extend | S9 | the manifest schema and the loader's refusals |
| B9 directed capabilities | S0 | held by the decomposition itself (S4 and S5 are separate); S10's dependency-graph test checks it |
| B10 namespaces | S0 | R-16's vocabulary review at each gate; S1 and S5 write the tool descriptions and templates |
| B11 orchestration holds no meaning | S1 | routing and contract enforcement only |
| B12 the user's repository | S7 | the five rules |
| B13 labels computed | S2 | the label in the status library |
