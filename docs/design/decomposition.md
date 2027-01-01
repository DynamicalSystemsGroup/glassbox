# The subsystem decomposition

Written by S0/WP4a (requirement R1). It confirms or revises the decomposition of `org/missions/1/mission.yaml`
(`subsystems`, S1 to S10) on grounds drawn from the capability map (`docs/design/capability-map.yaml`), which it is read
with. The mission says phase 1 "may merge subsystems the capability map shows are too thin to stand alone, each remaining
subsystem keeping its own PM" (`org/missions/1/MISSION.md`, Subsystems) and "Phase 1 merges thin subsystems so the PMs
active in phase 2 fit the cap" (How the work is organised). This record states what the map shows. A merge or a split in
`mission.yaml` is the ACE's logged call, brought in line at the milestone PR; this record proposes and decides nothing
there. The map counts below are rows of that file (70 capabilities, 13 contracts, 27 provider-consumer cells).

## Verdicts

| subsystem | verdict | reason |
|---|---|---|
| S1 | keep | 7 capabilities, 3 Rust crates, the one consumer of nearly every contract (routing, contract enforcement, the MCP surface, limits): the hub that B11 requires to hold no meaning, so nothing else can hold its work; its merge into any provider would put the checker of a contract in the provider's own scope |
| S2 | keep | the largest owner, 12 capabilities: the one Lean library for status, label and aggregation (LD1), the drivers (REPL, Lean Beam, language server, Loogle), the worker pool, the typed relay; it is already near the size a PM can hold (two Lean packages, six Rust crates), so nothing is merged into it; splitting the Lean library from the Rust drivers was considered and refused: the drivers and the relay are the only Rust that handles the library's typed output, and LD1 wants one owner for both sides of that rule |
| S3 | keep | 6 capabilities around the route graph, its scoped pins, zoom, unrolling and the overview linked to the directions by ids, in one Lean package that only S1 and S5 consume; distinct from S5 (structure here, wording there: P1) and from S2 (it owns no status) |
| S4 | keep | 4 capabilities, one Rust crate, the drafter-facing side of the loop; B9 and R-3 require projection and reflection to be separate components, so it is not merged with S5, and it shares no capability with S6 (S6 produces the context bundle, S4 reads it) |
| S5 | keep | 6 capabilities: the reflection engine, ids and the issued copy, Python delivery, deterministic text, round trips, the Lean namespace; B3 makes the stakes of a reflection error the highest in the system (a reflection error defeats the loop), so it keeps its own PM and its own tests |
| S6 | keep | 6 capabilities in two languages (Python sandbox, Rust process isolation) that no other subsystem can own: Ingest, environment alignment, experimentation, relational content and the caps on user code and on imported Lean (R-19, R-20) |
| S7 | keep | 6 capabilities: git and the five rules, session branches, the loop record and links, Confirm acceptance and record, state reporting, the template and rebuild script; the only writer of the user's repository (B12) |
| S8 | keep | the thinnest: 2 capabilities and one Lean package; kept because it must be independent of the writer it checks (R-18: Lean and Lake only; LD3: a second reader of the same files), so a merge into S7 or S2 would let one PM build both the writer and its check |
| S9 | keep | 7 capabilities and the most build units (the loader, the contract, four modules each in Lean and Python); the module contract is consumed by six subsystems (S1, S2, S4, S5, S6, S10), which is the test of B8 and R-24, so it has one provider with its own PM |
| S10 | keep | 4 capabilities, one Python package, no capability that is also someone else's; independence from the builders is what makes its integration suite and acceptance test (R-25, R-26) evidence, so it is not merged into a subsystem it tests |

## Merge proposal

None. The map does not show a subsystem that is too thin to stand alone, and the merges that would bring every remaining
subsystem within the cap at once are not supported by it. Each alternative was weighed against the map:

- The cap would need the subsystems reduced to four (`pm_sessions` of 6 less S0's two PMs). That is six merges from ten.
  No pair among S1 to S10 shares a capability, a build unit or a contract that a merge would retire. The only pairs that
  share a contract are S7 with S8 (`repository-format` one way, `verify-cli` the other), S2 with S6 (`sandbox`) and S5
  with S3 (`routes`), and each merge would remove an independence a boundary needs: S7 with S8 puts the writer of the
  records and the tool that checks them in one scope (R-18, LD3); S2 with S6 puts the sandbox of user code in the
  scope of the Lean runtime it protects (B1); S5 with S3 puts reflection's wording and the analysis it renders under
  one PM (P1, B9).
- S8 is the thinnest and S4 and S10 follow, but a merge into a neighbour saves one PM at the cost of the independence each
  exists for (above; S10 tests what the others build).
- A merge would also change the tests: `tests/design/test_capability_map.py` requires each of S1 to S10 to own a
  capability, so a merged-away subsystem has none and the test turns red, and the decomposition row, the map and the
  matrix would all change together (the matrix has N(N-1) cells for the N that remain; 90 with no merge).
- The cap limits how many PMs run at once, not how many subsystems exist: `ops/limits.yaml` says the rest queue,
  critical path first, and the mission itself orders the first slots (S2, S5, S1 and S7 first, S10 early, OD-20). The cost
  of ten subsystems under the cap is calendar, not design, and it is counted below.

If the ACE prefers merges to queueing, the smallest change the map supports is not a merge of two thin subsystems but a
choice of which subsystem PMs run together, which is a start order (S0/WPn+2) and needs no change here. This is put to the
ACE as question 1 below.

## Open items of docs/users.md section 8

The items that `org/missions/1/MISSION.md` (phase 1) lists as settled in phase 1, each to the one remaining subsystem whose
scope would hold it. The second column says why that subsystem; where an item straddles two, the other is named there and
holds the part that follows from the owner's decision through its contract.

| item | what settles it | owner |
|---|---|---|
| 1 | driver pools and how sessions map onto Lean processes: the Lean worker pool and the drivers are S2's capabilities; the mission grounds S2 in items 1 and 23 | S2 |
| 2 | the projection tools and the reflection architecture with its first fragment: the open and trust-bearing half is the reflection architecture (its intermediate representation is measured in S0/WP4b), so S5 settles it and S4 writes the projection tools to it; the mission grounds both S4 and S5 in item 2, a double grounding this table resolves to one (question 2) | S5 |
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

The first slots are the mission's own order, S2, S5, S1 and S7 first, and S10 early. The ACE starts each PM within the
cap as a slot frees: S10 takes the first slot freed, then S6, S4, S3, S9 and S8 in an order that S0/WPn+2 sets. The map
supplies two facts for that order and settles none. S6 provides `sandbox` to S2 and `context-bundle` to S4, and S9
provides `module-contract` to six subsystems, so their fakes are needed early; a consumer builds against the provider's
fake and never waits for its build (`org/SCOPES.md` section 2, rule 2), so a queued provider does not stop a consumer.

## Open questions for the ACE

1. **Merges or queueing.** This record keeps all ten subsystems and counts the PMs at the cap by queueing. The mission's
   words ("Phase 1 merges thin subsystems so the PMs active in phase 2 fit the cap") could be read as asking for merges.
   The map supports none (above), and the two readings differ in whether S10, S6, S4, S3, S9 and S8 wait for a slot.
   If the ACE reads the mission as requiring fewer subsystems, the map, the matrix and `test_real_map_every_subsystem_s1_to_s10_owns_a_capability`
   change together, and which subsystems to merge is a decision this record cannot make from the map.
2. **Item 2 has two halves.** The table names one owner, as its test requires. S5 settles the reflection architecture;
   the projection tools' surface is S4's capability and S4 also owns item 11 (no drafter) through the mission. If the ACE
   wants the item split into two owners, the table's layout has to change.
3. **Item 13 has two halves.** The table follows the mission's grounding (S6: relational content, ids for collections).
   The ids of elements are Lean declaration names; the ids of neighbourhoods and the body of work are S6's; S7's `links/` carries
   them as fields and S2's library takes members as typed input, so no other subsystem decides an id scheme. The scheme
   has to be the same in S2, S3 and S7, and its carrier is the `interpretive-runtime` contract (S6 to S1, S5, S7).
4. **Item 18 has two halves.** S7 owns attribution and designation of the responsible agent; S1 owns the MCP transport
   and where hosted authentication would attach. The table names S7.
5. **Capabilities no mission `what` names, placed by this record** (the mission says the ACE assigns a capability no
   subsystem owns): the attachments of a claim (S2, because analysis surfaces them and reflection renders them,
   `docs/interpretation-loop.md` section 8); the exploration record and the schemas and techniques catalogue (S3, with
   routes); the service image, CI, the documentation site and the client setup guides (S0: D-2, D-17); the container boundary
   on the host side and the limits and concurrency (S1); the client matrix run and its test-only bridge (S10); the process
   isolation (S6, with item 7, consumed by S2 as `sandbox`); the parity with the pinned `lean-lsp-mcp` (S2, with item 1).
6. **Process isolation in S6, consumed by S2.** Owning the caps and the process-group kill in S1 (the orchestration
   runtime supervises workers, `docs/interpretation-loop.md` section 3) was refused because S1 consumes S2's
   `lean-runtime`, and a supervisor that S2 consumes would make the pair consume each other in one phase (rule 3 of
   `org/SCOPES.md` section 2). S6 owns it because item 7 is S6's; S2 consumes it for imported Lean.
7. **The two-way pair S7 and S8.** S7's rebuild script delegates the re-check of links to `verify` (one owner of the
   re-check), so S7 consumes `verify-cli` from phase 3 and S8 consumes `repository-format` from phase 2. Rule 3 allows a
   mutual pair in two different phases; the matrix (S0/WP4a-U6) carries the two phases. The alternative, a second
   re-check inside the rebuild script, would be a second implementation and is refused.
8. **One contract per pair.** The matrix has one cell per ordered pair, so two capabilities of one provider that one
   consumer uses must share a contract. S2's `lean-runtime` carries the typed output of `lean-status` by reference to the
   consumers that reach the library through the relay (S1, S3, S4, S5); `lean-status` is named on its own for S7 and S8,
   which use the library's types directly. If the ACE wants two contracts for one pair, the matrix's cell has to hold a list.
9. **The Lean reader and where the record is decoded.** The map puts the Lean-side reader of `links/` and `record/` in S8
   and gives the status library a typed request (a record slice as data, not files), so S2 consumes nothing from S7. LD1's
   text says the Lean library "parses the record" for `no_result`; it decodes that typed request, and S7's Rust reader and
   S8's Lean reader parse the files. S0/WP4a-U4 should word LD1 and LD3 to agree with this, or the ACE moves the reader.
10. **S3's language.** `docs/users.md` section 8 item 17 (where analysis-side extraction runs: Lean metaprogram, Rust or the
    Python sandbox) is not among the items phase 1 settles, and the mission does not list it. The map names a Lean package
    for S3 because route structure and reachability classes are facts about Lean terms and Rust may not decide them (B11, LD1);
    a PM or a trade study may move a part into a Rust crate under S3 without a change of owner.
11. **S2 has no Python package.** Item 17 settles that the Lean drivers are Rust and that there are no Python drivers, so
    none is listed; the fakes of S2's contracts are contract-test code (R-22), not a package.
12. **Build-unit names** are defaults, as the scope says; a PM's rename is a change to the map.
