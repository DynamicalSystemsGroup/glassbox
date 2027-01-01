# Proof explorer: requirements **[proposal]**

A client experience for moving around a proof: **out** to one result and its label, **in** to the network of results
and steps that make it up, and **along** the legs of a route. At any node the user can open the three-worlds viewer
(Tall's three worlds, `users.md` T1) for that node. Nothing is assumed to be prebuilt. The content is computed or
generated on request, through the glassbox MCP server and an assistant. Every element shown stays traceable to the
canonical Lean artefact.

Status: a proposal from the office of the ACE, drawn from the chief engineer's direction on 2027-01-01 and from the
sign-loss demonstrator (S0/WP23). It sets requirements and acceptance tests. It does not design an implementation.
The ids are PX-1 to PX-38. Each traces to `users.md` goals (G), practice requirements (P) and trust boundaries
(`interpretation-loop.md` B).

## 1. Why

- **The power is in moving around.** One result seen from outside is a label. Zoomed in, it is several related results
  with their relations made explicit, and that can be read as a network. Moving up, down and along is what turns a
  checked proof into understanding (G7, G11, P9; "turn-by-turn without the map produces people who can follow a proof
  without understanding it").
- **Intuition needs a home at every node.** Today the three-worlds view exists for one claim in one demonstrator.
  The explorer makes it available for any node the user reaches, so intuition stays bound to the Lean statement at
  that node (G9).
- **Subjective, but situated.** Being at a node in Lean's space means standing among concepts that are proved. Then
  you look around, get a feel for it, and try things. The Python layer is for that: experiments, samples, pictures,
  made from a vantage (§5 H). It is subjective, but always situated. Every experiment is anchored to the node it
  was made at and to the environment it was made in. It never asserts. What it teaches can return to Lean only as a
  new statement to check (B6).
- **This adds little.** Lean already records the network, and the route graph is already a capability
  (`capability-map.yaml`: "the route graph and legs, extracted from Lean's InfoTrees and proof terms"). The explorer is a way of
  navigating what glassbox already holds. Most of it is client rendering and assistant work, not core code.

## 2. Where each part lives

glassbox is an MCP server with no UI (`users.md` §4, Surfaces). So the explorer is a **client**. glassbox supplies
structured content linked by id. The thin core stays thin, and interpretation stays modular.

| Part | Provides | Authority |
|---|---|---|
| Lean, wrapped (B7) | the environment at a pin, proof terms, InfoTrees, goals before and after each step, axioms | canonical (B1) |
| glassbox core, over MCP | the network for a node at one level, labels (B13), node statements, reflection of a node (B3), exact evaluation, checking a drafted statement | deterministic; no meaning of its own (B11) |
| Domain modules | reflection entries and view templates for their vocabulary: phase portraits, regions, number lines (B8) | deterministic; they add no authority |
| The assistant (a language model, through MCP) | drafts: explanations, a choice of picture, candidate samples, candidate waypoints, narration of legs | none until checked (B2) |
| The client | layout, navigation state, rendering, the trail | none |
| The user's repository | the record: trail, confirmations, generated content kept as produced (B12) | system of record |

## 2a. Two interfaces, one selection

The explorer is two complementary interfaces that share one selected node (direction, 2027-01-01).

| | **Navigator** | **Three-worlds viewer** |
|---|---|---|
| For | moving around proofs | playing with one node |
| Shows | the network at one level, labels, the trail | the node in the conceptual, symbolic and formal worlds, with one shared selection key |
| Actions | step in, step out, refocus on a neighbour, step over | pick samples, move a parameter or the time cursor, toggle assumptions, ask for explanations, confirm or refuse |
| Requirements | §5 A, plus PX-8 | §5 B and C |

- **Navigator to viewer.** The navigator hands the viewer one node anchor. The viewer hands back nothing but U
  events: selections, confirmations, refusals.
- **Shared rules.** §5 D, E and F bind both.
- **The crossings.** PX-31 and PX-32 govern moving between the two.

## 3. Words

These are core words (`glossary.md` §1, §2), plus two that the explorer adds.

- **node**: something the user can select. Three kinds:
  - a **claim**: a packaged component, your own or imported;
  - a **destination**: what remains to prove at a point inside a route (Lean's goal), shown as a statement with its pins;
  - a **floor item**: an axiom, `sorry`, a sealed constant or trusted code.
- **edge**: a relation taken from the proof. **becomes** links one destination to the next along a leg. **rewrites**,
  **closes**, **applies** and **discharges** link the claim a leg used to the destination it acted on. **uses** is assembly
  at the level above.
- **level**: the network inside one claim, one packaging level down (G7). **Step in** opens a claim's level, and
  **step out** returns to the enclosing one (G11).
- **neighbour**: a node adjacent to the selected node in the network at the current level. "Related" means
  neighbour, and nothing else.
- **trail**: the ordered record of selections and zoom changes in a session.

## 4. Provenance: the traceability spine

Every element the explorer shows belongs to one of four provenance classes. It carries its class and an anchor.

| Class | What | Anchor | Reproducible? |
|---|---|---|---|
| **L** Lean | statements, edges, destinations, Lean status, axioms, floor items | constant name, pin (toolchain and library), position in the proof, content hash | yes, by Lean |
| **D** derived | reflections, exact evaluations, sample tables, template wording (P1), plotted values | the L anchor it came from, plus the name and version of the deterministic tool | yes, by the tool |
| **G** generated | assistant explanations, a choice of picture, proposed samples, proposed waypoints, narration | the L anchors it speaks about | no: kept as produced |
| **U** user | selections, zoom, confirmations, refusals | the node, plus the responsible agent (B5) | recorded |

The rule that keeps generated content honest: **the assistant chooses and narrates. It never supplies a value, a status
or an edge.** When a generated element asserts mathematics, one of three things happens:

1. it becomes a Lean statement and is checked, and the result shows as L, with its route;
2. it is evaluated by a deterministic tool, and the result shows as D;
3. it is shown as unchecked assistant content and visibly marked, and it never sits where a status or a value goes.

## 5. Requirements

### A. The network and zoom

| Id | Requirement | Traces | Acceptance test |
|---|---|---|---|
| PX-1 | The core returns, for a claim at a pin, the network at one level: its nodes (claims used, destinations, floor items) and its edges with their kinds, computed from InfoTrees and the proof term. It computes one level per request, never the whole closure | G7, P2, B7 | For `Real.sqrt_sq_eq_abs` at the pinned Mathlib, the reply lists the claims its proof cites and at least one destination, and every edge names a kind from §3 |
| PX-2 | The default grouping is one leg per named claim, merged where no decision is made. Detail is a user control: legs / full / kernel | P2, P3, P4 | The same claim at "legs" and at "full" gives networks whose destinations nest: every "legs" destination appears at "full" |
| PX-3 | Step in on a claim opens its level. Step out returns to the enclosing level with the same node selected. The user never loses their place | G11 | A scripted step in, then step out, restores the previous selection and level |
| PX-4 | Step in stops at the floor. A floor item shows what it is (axiom, `sorry`, sealed constant, trusted code) and can't be opened | G7, G8 | On a claim resting on a `sorry`, the network shows the floor item and refuses step in with its kind |
| PX-5 | Automation steps (`simp`, `omega`, `decide`) appear as black boxes, not as ordinary steps. When Lean can supply a trace (`simp?`), the box can be opened; when it can't, the box says so | G7, anti-goal "black boxes rendered as ordinary steps" | A leg closed by `simp` is marked a black box. Its opened form lists the lemmas `simp?` reports |
| PX-6 | Up: for a claim in the user's own assembly, the core lists the claims that use it, within the user's project. Up across the whole imported library is optional and, when offered, says how much of the library it searched | G7, G11 | In a project where the user's claim cites `Real.sqrt_sq_eq_abs`, asking up from `Real.sqrt_sq_eq_abs` lists the user's claim |
| PX-7 | A node's neighbours are exactly its adjacent nodes at the current level. The explorer does no semantic search for "related" results | direction 2027-01-01 | The neighbours shown for a node equal the nodes its edges reach, in both directions |

### B. Selecting a node, and the three-worlds offer

| Id | Requirement | Traces | Acceptance test |
|---|---|---|---|
| PX-8 | Selecting any claim or destination shows its label: statement, Lean status, audit (pins, axioms, floor items beneath it), validation status. The label is computed, never written (B13) | G8, P12, B13 | A label field changed by hand in the record is overwritten by the recomputed value, and the difference is reported |
| PX-9 | Selecting a claim or destination offers **Open in three worlds**. The offer is present even when not every world can be filled. It then says which worlds are available, before the user opens it | G9, direction 2027-01-01 | For a node whose statement the reflector doesn't support, the offer reads, for example, "formal only: reflection unsupported (reason)" |
| PX-10 | Destinations are selectable and open in three worlds like claims. Their pins are shown as the assumptions in force | G2, G4 | Selecting `|x| = x ↔ 0 ≤ x` inside `sign_loss` opens its three worlds, and the formal world shows it as a step of the enclosing proof, not as a packaged result |
| PX-11 | The three worlds share one selection key: a sample, a parameter value, a time step, or a combination. The node's statement and its active module decide the key. Selecting in one world selects in all three | S0/WP23 R18, G11 | On a dynamic node, moving the time cursor in the symbolic world moves it in the other two |
| PX-12 | An assumption in the formal world (a hypothesis, a pin, a parameter region) can be toggled. The conceptual and symbolic worlds then highlight the samples or parameters it excludes | S0/WP23 R18 | On `Real.sqrt_sq`, toggling `0 ≤ a` highlights every negative sample in both other worlds |
| PX-13 | The formal world states what the node claims about all cases, and marks finite samples and animations as evidence, not proof. A sample where the claim fails links to a refutation route when one exists (the negation proved) | G4, B1 | A dynamic view with 20 steps shown carries the "evidence, not proof" marker. A failing sample shows "refuted, negation proved" only when Lean has checked the negation |

### C. Three worlds, generated on request

| Id | Requirement | Traces | Acceptance test |
|---|---|---|---|
| PX-14 | Nothing is prebuilt. Opening a node's three worlds requests: the node's reflection (D), the module's view templates for it (D), and optionally an assistant's choice of picture (G). Results are cached by the node's content hash and the tool versions | B3, B8 | Opening the same node twice with unchanged inputs makes no second reflection request. Changing the pin invalidates the cache |
| PX-15 | The symbolic world is deterministic reflection: the node's expression, the definitions it unfolds to on request, and an exact sample table, all D | G9, B3, B9 | Every number in the symbolic world can be recomputed from the reflection record by the named tool, with the same result |
| PX-16 | The conceptual world draws only D values. A picture may be chosen by a module template (D) or proposed by the assistant (G). Either way, every plotted number comes from deterministic evaluation of the reflected expression, and a G-chosen picture is labelled "picture chosen by the assistant" | B2, B3 | Replace the assistant's picture specification with one that embeds a literal number. The client refuses to plot the literal, and draws only evaluated values |
| PX-17 | The assistant may propose samples, parameter ranges and a time horizon. Their values are evaluated deterministically before display, and a proposal the evaluator can't handle is dropped with its reason | B2, B6 | An assistant proposal to sample at `x = 1/0` is shown dropped, with the evaluator's reason, and no value is displayed for it |
| PX-18 | The formal world is L: the statement as elaborated, the attachments (types chosen, coercions, junk-prone operations), the route reference and the check reports with their routes | G8, P10 | For `Real.sqrt_sq_eq_abs` the formal world names `Real.sqrt` as the nonnegative root with the zero-on-negatives caveat, taken from the attachments |
| PX-19 | When a world can't be filled (no reflection, no module template, a construct the reflector doesn't support), the viewer shows the gap and its reason in that world's place. It never fills the gap with generated content | B3, anti-goal "an assistant's explanation standing in for the deterministic reflection" | With the reflector returning `unsupported`, the symbolic world shows the reason. No assistant text appears in that slot |

### D. Generated content and traceability

| Id | Requirement | Traces | Acceptance test |
|---|---|---|---|
| PX-20 | Every displayed element carries its provenance class (L, D, G or U) and its anchor. A client can filter the view by class | B2, B3, P11 | Filtering out G leaves a view in which every remaining element resolves to an L anchor, directly or through D |
| PX-21 | Assistant explanations appear beside the worlds, anchored to the nodes and edges they discuss. They never appear as a label field, a status or an edge | G10, B2, B13 | A generated explanation that names a node the network doesn't contain is shown with a broken-anchor marker |
| PX-22 | The assistant may propose a waypoint: an intermediate fact that would split a leg (`have`). A proposed waypoint appears as a draft node, with its Lean status (open, proved, failed) from Lean. It joins the network only once Lean has checked the route through it | P5, B2 | A proposed waypoint whose proof fails shows as failed, keeps Lean's reason, and is not drawn on the route |
| PX-23 | A generated claim about a node ("this holds for all positive x") is offered as a statement to check. When checked, its result replaces the wording as L. Until then it is marked unchecked | B2, P14 | An unchecked generated claim carries the unchecked marker. The same claim, once Lean proves it, shows a route reference instead |
| PX-24 | The wording of legs and labels comes from deterministic templates (P1) in the glassbox core and active module vocabulary. Assistant narration is an extra, marked G, and can be switched off without losing anything required | P1, G3, B10 | With assistant narration off, every leg still has template wording |

### E. Honesty, statuses and vocabulary

| Id | Requirement | Traces | Acceptance test |
|---|---|---|---|
| PX-25 | Every node shows both statuses: Lean status, and validation status with the responsible agent. Under assembly, Lean status carries up and validation doesn't (confirming the parts never confirms the whole) | G11, B4, B5, B13 | A claim whose parts are all confirmed, but which is not confirmed itself, shows "not confirmed" |
| PX-26 | Reachability is never overstated: a node reached from pins says so, and "merely connected" is never shown as "reached" | G4 | A destination under the pin `0 ≤ x` shows "reached from pins", not "reached" |
| PX-27 | User-facing words follow the glassbox core and the active module's vocabulary. Words from other namespaces are qualified (Lean's `theorem`, SymPy's `Abs`) | G1, B10 | A vocabulary check over the rendered text finds no unqualified word from a fixed list of builder namespaces |

### F. Trail and record

| Id | Requirement | Traces | Acceptance test |
|---|---|---|---|
| PX-28 | The trail records each selection, step in, step out and world opened, with the node anchors. It can be replayed, and the replay reproduces the same views from L and D, with G shown as recorded | P11, G5 | Replaying a saved trail at the same pin gives identical L and D content at every step |
| PX-29 | Confirm and refuse can be given at any node from its three-worlds view. They are recorded against that node with the responsible agent (B5) | G9, B4, B5 | A confirmation given at a destination is recorded against the destination and the enclosing claim's statement hash, not against the claim as a whole |
| PX-30 | The record lives in the user's repository: the trail, confirmations, and generated content kept as produced, with its anchors. The core keeps nothing between sessions (B12) | B12 | After a fresh session on the same repository, the trail and confirmations are present, and the core holds no copy |

### G. Crossing between the two interfaces

| Id | Requirement | Traces | Acceptance test |
|---|---|---|---|
| PX-31 | Opening the viewer from the navigator keeps the navigator's place (level, selection, trail). Closing the viewer returns to exactly that place | G11 | Open the viewer on a destination, change samples, close it: the navigator shows the same level and selection, and the trail has one "world opened" entry |
| PX-32 | When the viewer shows a node reference (the claim that closes a leg, a refutation route, a floor item beneath the node), the user can **refocus the navigator there**. This is the only way the viewer changes the navigator's focus, and it is recorded in the trail | G11, P9 | In the formal world of `|x| = x ↔ 0 ≤ x`, choosing `abs_eq_self` refocuses the navigator on that neighbour, and the trail records it |

### H. Vantage: the environment the worlds are seen from

The proof layer is shared. The interpretive layer is not, and can't be made universal: an environment of active modules
is a vantage point. The same Lean node can be seen differently from different environments. Several vantages can
work, and none is simply right, though many are useless for a given purpose (direction, 2027-01-01). The formal world
is the same from every vantage. The conceptual and symbolic worlds depend on the vantage.

**Given its vantage, the map is unique** (direction, 2027-01-01). A reflection depends on two inputs: the Lean node and
the environment's lock. Every user in the same environment gets the same reflection of the same node, whether that
user is a human, an assistant or an agent. So G10's "the same reflections" means the same reflections for the same node
under the same lock. That makes the map explicit and unique. When two users' views differ, a difference in their locks
explains it, never who is asking.

**Building environments is cartography** (direction, 2027-01-01). A module environment is a chart of the proof
territory, drawn at a chosen scale, for a chosen purpose. Lean guarantees the land, and the environment decides what
shows, what is named and what is left out. Composing an environment is mapmaking. Judge a map by whether it serves its
purpose, as §H says, and by whether it contradicts itself (PX-34): it must never show one feature twice under two names.

| Id | Requirement | Traces | Acceptance test |
|---|---|---|---|
| PX-33 | The three-worlds viewer names its vantage: the active modules and their versions (the environment's lock). The conceptual and symbolic worlds are computed in that vantage, and the formal world is independent of it | B3, B8, B10 | The same node, opened in two environments, shows identical formal worlds, and each viewer names its own lock |
| PX-34 | Within one environment, each Lean anchor (a constant, or a pattern a module declares it interprets) has at most one interpretation. Two active modules competing for the same anchor is a conflict at activation, even when they use different words. It is resolved by choosing the vantage, never by the core merging the two meanings | B8, B10; module contract | Activating two modules that both declare a reflection for `Real.sqrt` is refused, and the refusal names the anchor and both modules |
| PX-35 | The user can open the same node from a second vantage, side by side. The viewer states that the two are interpretations, and does not rank them | G9 | Opening one node in two environments shows both, with no "correct" marker on either |
| PX-36 | Confirm and refuse are recorded against the vantage as well as the node. A confirmation given from one environment does not count as confirmation from another | B4, B5 | A node confirmed in environment A shows "not confirmed" when it is opened in environment B |
| PX-38 | A reflection is determined by the node and the lock. The same node under the same lock gives the same reflection, whoever asks. Every reflection carries the lock it was computed under | G10, B3, B5 | A human client and an agent client, in one environment, request the same node and receive reflections that are identical byte for byte and name the same lock. When one module version changes, the reflection names the new lock |
| PX-37 | When a vantage can't interpret a node (no active module declares its anchor), the viewer says so and names the modules that would, if any are known. It doesn't fall back to another vantage silently | B3, PX-19 | A node with no interpreting module shows "no interpretation in this environment", and lists any module whose manifest declares the anchor |

## 6. Acceptance scenarios

1. **Sign-loss, zoom and look around.** The walk-through shown to the chief engineer on 2027-01-01, run end to end by
   a user and by an agent through the same channel (G10):
   - start on the user's claim;
   - step in;
   - select the rewrite by `Real.sqrt_sq_eq_abs`, then the destination `|x| = x ↔ 0 ≤ x`, then its neighbour `abs_eq_self`;
   - step into `Real.sqrt_sq_eq_abs`, then step out twice.

   Each selection opens three worlds that agree with the formal statement at that node. The trail replays.
2. **A dynamic node: "closer, but no sooner caught".** The case is the homicidal chauffeur game (the queued
   demonstrator), on a certified patch of parameters.

   *Navigator.* Start on the claim that a certified arc of starting positions gets closer to the car while the
   optimal survival time stays T. Step in. Its network shows:
   - the equal-time circle centred on the car's **future** position;
   - the negative derivative of the initial distance along the arc;
   - the regional certificate that fixes the game value.

   Refocus on the certificate, then step out.

   *Viewer.* Open the arc claim in three worlds:
   - the shared keys are the arc parameter and time;
   - the conceptual world shows the car, the runner and the capture disk;
   - the symbolic world shows the distance falling while T stays fixed, at true scale;
   - the formal world shows the arc's bounds as the domain.

   Moving the slider off the certified arc visibly leaves the theorem's domain, and any further simulation is
   labelled exploration. The formal world marks the finite run as evidence.
3. **An unsupported node.** Select a node whose statement the reflector doesn't support. The offer says "formal
   only" with the reason, and no generated content fills the symbolic or conceptual world.
4. **A generated claim that is false.** The assistant proposes "this holds for every x", which fails. The check
   refutes it (the negation proved), or leaves it unchecked with Lean's reason. It never appears as a status.

## 7. What the core must add, and what it must not

The core's new surface is small:
- the network for one claim at one level (PX-1), built on the route-graph capability;
- destinations as nodes with their pins (PX-10);
- reflection requested by node anchor (PX-14);
- the provenance class and anchor on every reply (PX-20).

Everything else is client rendering, module templates, or assistant work through existing tools. The core builds no
search, no layout, no picture, and no store.

## 8. Calls made in this draft

- **Destinations are selectable** (PX-10): the intuition usually lives in the steps between named results.
- **Up across the whole library is optional** (PX-6): it is costly, and the user's own assembly covers the value first.
- **Neighbour, not search** (PX-7): follows the chief engineer's definition. A semantic search, if wanted later, is a
  separate feature and not this one.
