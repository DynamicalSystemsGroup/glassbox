# Logical decisions

Written by S0/WP4a (requirements R4, R5 and R6). It records the three decisions that need no measurement: who computes a
status, a label and a validation status (LD1); what the Confirm can guarantee over plain MCP and what it cannot (LD2);
and what `links/` and `record/` are and what they prove (LD3). Each decision has the same six parts: the decision, what
it guarantees, what it does not guarantee, the alternatives refused, the negative tests the contracts must carry, and
what would reopen it. The contracts of S0/WPn+1a and WPn+1b are written from this record; this record writes no contract.

How to read it:

- The **status set** is the glossary's Lean status: proved, open or failed (`docs/glossary.md`, "Lean status"). The
  validation status is confirmed, refused (with the gap) or not yet confirmed; this record writes *unconfirmed* for
  "not yet confirmed", as B4 and R-42 do.
- `no_result` is not a member of either set. It is the typed answer "there is no result", with a cause.
- **The transport** means the typed relay that S2 owns (`glassbox-lean-relay` in `docs/design/capability-map.yaml`): the
  Rust crate that carries a typed request to the Lean worker and the library's reply back. **A reader** means S7's Rust
  reader of `links/` and `record/` or S8's Lean reader of the same files.
- Each decision quotes the mission, the trust model or the context documents it rests on. Where those do not settle a
  point, the point is listed under "Open points for the ACE" at the end and is not decided here.
- These tests prove the form of this record. The trust reviewer's reading proves that the content holds.

## LD1 Status, labels and their aggregation

### Grounds

- B1: "Lean is the only source of mathematical truth: the Lean runtime verifies; the Python runtime interprets and never
  asserts." (`docs/interpretation-loop.md` section 5)
- B11: "The orchestration runtime passes messages and data and enforces processes, rules and boundaries through interface
  contracts. It holds no mathematical or interpretive authority: it never asserts, rewrites or interprets content."
- B13: "A component's label (statement, Lean status, audit including every floor item beneath it, validation status) is
  computed from Lean and the record, never written by hand or by an LLM. Packaging may hide detail from view; it never
  hides what a result rests on."
- B4: "unconfirmed claims do not advance as 'meaning what was intended'."
- R-1: "Every Lean status glassbox reports comes from Lean. No LLM output is ever reported as a status."
- R-7: "Each component's label is computed from Lean and the record, never authored."
- R-17: "The orchestration runtime carries no meaning: it passes messages and data and enforces contracts."
- R-18: "`verify` needs only Lean and Lake."
- R-42: "until the responsible agent's Confirm is recorded, every status, label and report shows the claim's meaning as
  unconfirmed, whatever Lean has proved (B4)."
- B7: glassbox "does not build Lean-native construction, import or analysis tools: it wraps and exposes them".
- The scope of S0/WP4a, requirement R4, and the ACE's ruling on the U3 decomposition (register line 119): who emits
  `no_result` for what cannot be parsed.
- The ACE's call of 2027-01-01 (register line 120): the audit floor.

### Decision

One Lean library, owned by S2 and run by `verify` with Lean and Lake alone (R-18), computes each declaration's status, its
label and the aggregation of both up the levels, and emits them as typed output. It is the only place in glassbox where
a status, a label or a validation status is computed. The library extracts and formats with Lean's own metaprograms and
wraps Lean's own audit. It builds no checker (B7).

The audit floor, by the ACE's call of 2027-01-01 (register line 120), which rests on public Lean tracker reports that a
reviewer checked against the primary issues: the library takes the floor items from Lean's environment API, and no status
and no audit result rests on `#print axioms` output, on `collectAxioms` (the engine `#print axioms` calls, so it reads
the same environment and is blind to the same bugs) or on the exit status of the checked file, alone or together. Three
open reports, not yet reviewed by the Lean maintainers, are the reason. Their reporters tested a nightly (17691), nightly
4.39.0 (17623, which also lists 4.38.0-rc2, 4.37.1 and 4.37.0 with the same output, reported by its reporter as
reproduced on 4.37.0; not run by glassbox) or v4.31.0 to
v4.37.0-rc2 (17089). Whether the pinned v4.37.0 is affected by 17691 is not tested, and the decision does not wait for
that.

- Issue 17691 (open, unreviewed): a tactic or metaprogram that calls `Lean.throwInterruptException`, or sets a cancel
  token, makes a false theorem compile with exit 0 while `#print axioms` says "no axioms". `lean --trust=0` and
  `lake build` also exit 0. The reporter says `lake check --paranoid` is not affected and lists stable 4.37.1.
- Issue 17623 (open): a proof attempt (a `grind` run) that hit `maxHeartbeats` leaves its name in the environment, and
  `#print axioms` says "no axioms", although `lean` exits 1 and writes no `.olean`. The reporter does not think it is a
  soundness bug and did not run `lake check --paranoid`.
- Issue 17089 (open): two ordinary library modules let a third module prove `False`, with `#print axioms` saying "no
  axioms" and exit 0. `lake check` rejects it, and the reporter claims no kernel bug.

The reporters of 17691 and 17089 say the export route is not affected (17691's reporter because the interrupted theorem
never reaches the export); the reporter of 17623 did not run it. The Lean reference's guide recommends the comparator and
the external checkers for a possibly malicious proof and does not mention these reports. Glassbox has not tested the
route on v4.37.0; the two planted tests below are where it is first tested.

The confirming step for an audit is the export route: `lake check --paranoid` or the comparator. The `leanchecker`
`.olean` replay modes are never a confirming step. Issue 16730 reports that the replay modes accepted an axiom-free
`False` through `Expr.proj`; it is fixed on main by PR 16717 (merged 2026-11-24), not in the v4.37.0 release branch, and
the maintainers do not recommend those
modes as the check route. The pinned toolchain is v4.37.0, so this decision is in force for it. A commenter on 16730
reports that the bundled nanoda 0.4.31 does not type-check recursor rules, fixed upstream in 0.4.32. The v4.37.0 source
lists it as bundled, and the shipped linux/arm64 archive's file list contains `nanoda_bin` (read, not run): its
behaviour is not verified here. Until a fixed build is pinned it is not counted as an independent check (`docs/tools-inventory.md` carries the audit floor (register line 120); its
remaining lines on the audit (the rung 3 mark, and the lines that describe `#print axioms` as the re-check) are aligned to
LD1 by a later unit, with the ACE's call). Glassbox wraps Lean's own tools and does not claim to fix these Lean
bugs.

The ACE's ruling of 2027-01-01 (register line 121, corrected by this text; it follows the pin call of line 120) on the
basis of the audit: the library runs or consumes a result that Lean code produced from the export route, and emits a
typed field `export_check` in the audit part of the label, with the values `accepted`, `rejected` or `no_result` with a
cause. No Rust component runs the route or writes its verdict. Rust reads no exit status and no text of the export
route, and the library alone judges its outcome. A `no_result` for the export route follows the amended R4: the
component that meets the failure emits it and the rest relay it unchanged. A crash of the route that the library itself
meets (the route runs in a process the library started, including on a 64 KiB-page host, issue 17675) gives
`export_check: no_result` with cause crash, emitted by the library. A timeout or crash that the transport meets yields the
reply-level `no_result`, never an `export_check` value. The surface shows `export_check` exactly as the library
emitted it (`accepted`, `rejected`, or "no result" and the cause), beside the status. The caption "not confirmed by the
export route" is a field of the audit part that the library emits for any value but `accepted`; no Rust code derives it
from `export_check`, and a surface never fills in an absent `export_check`.

By the same ruling, `accepted` means that the route ended without rejecting and that every declaration of the level is
present in the checked export; a declaration absent from the export is not `accepted`. Issue 17691's reporter says the
route is not affected because the interrupted theorem never reaches the export, so without this presence condition the
route would accept that plant.

On the interactive path, before the route has run, `export_check` is `no_result` with cause "not run" (the same ruling).
`proved` there rests on the library's read of Lean's elaboration, not yet confirmed by the export route, and may be
emitted before `export_check` is `accepted`. `verify`, and any release claim, require `export_check: accepted` for a
stored or exported record (a record file of LD3 written for the user's repository, or an exported project); `verify`,
which is Lean, fails a record whose `export_check` is not `accepted`. Writing a Confirm is not gated on it, so a Confirm
written before the route has run stays unverified until it does.

The library and the code under check share the worker process. If no in-process channel exists that the checked code
cannot write to, the library must run as a separate process on the built artefact (open point 19).

The Rust layer relays, routes and stores that typed output. It does not compare, classify, aggregate, default or parse any
of it as text, and it applies no rule of its own to a status. A request for a level is one request to the library. Rust
does not split it into requests for the members and combine the replies, because that would be aggregation in Rust.

The typed output has these fields, at the level of names and meanings. The exact encoding is the contract's.

- `status`: a member of the status set (proved, open or failed), for a declaration and for each level above it. An open
  claim may carry the glossary's note that a counterexample was found.
- `floor_items`: every floor item beneath the declaration, each with its kind and the declaration that holds it. The
  kinds are `sorry`, a user `axiom`, `partial def`, `implemented_by`, `extern`, `opaque` and `native_decide`. They come
  from Lean's own audit and from Lean's own environment API for what `#print axioms` misses (`collectAxioms`,
  `implementedByAttr`, `isExtern` and the like) (B13). These reads say what to look for. By the audit floor above, no
  audit result rests on them alone or together.
- `label`: its parts are the statement, the status, the audit (pins, axioms, open roads, the floor items beneath and
  `export_check`) and the validation status. `export_check` is `accepted`, `rejected` or `no_result` with a cause.
- `validation_status`: computed by the library from the record slice it is given, one value for each level, never
  aggregated across levels: confirming the parts never confirms the whole (R-4, the glossary). Where the slice holds no
  Confirm, the library's own output says unconfirmed.
- `no_result`: a variant outside the status set that carries a `cause`: timeout, crash, malformed reply, unparseable
  input, untrusted channel or, for `export_check` only, not run. It names the member it concerns: `status`, `validation_status`, `export_check` or the whole reply; a `no_result` naming `export_check` is emitted by the library only.

The library's typed request carries a record slice as data, not files (decomposition record, open question 9). A reader
builds that slice from the files. It puts every file of `record/` in the slice, whole, and neither selects nor drops one.
The library picks the files of a level by their own `level` and `reflection_id` fields. The reader adds no flag. The slice
carries the Confirm's `hash` and `reflection_id` and the stored copy's `hash` and `id`, and the library compares them
(what it emits for a mismatch is open point 3). A file that parses but does not fit the slice's typed shape yields
`no_result` with cause unparseable input from that reader. A reader that cannot parse a record file puts the typed
`no_result` (cause unparseable input) in the slice in that file's place. The library then emits the claim's Lean status
and, as the validation status, that `no_result` unchanged. Because the placeholder cannot say which level the file was
for, the library emits that `no_result` as the validation status of every level.

One request to the library gets one reply. The transport does not retry, does not keep the better of two replies, and
discards a reply that arrives after it has emitted `no_result`. It relays that `no_result`.

The component that meets a failure emits `no_result`, and every other component relays it unchanged:

- The transport emits `no_result` with cause timeout or crash when the Lean worker does not reply in time or stops.
- Rust may check a reply against the library's own typed schema and emit `no_result`, with cause malformed reply, for a
  reply that fails it. This is validating typed output, which is not parsing status text. The schema is the library's
  own: Rust neither owns nor narrows it, so a schema check cannot decide a status. `no_result` is outside the status set,
  so at worst Rust withholds a valid status.
- Rust emits `no_result` with cause untrusted channel for a reply that reached it on a channel that checked code can
  write to (the contract fixes the channel).
- The Lean library emits `no_result` for a typed request it cannot parse.
- S7's Rust reader and S8's Lean reader each emit `no_result`, with cause unparseable input, for a record file that they
  cannot parse. Whichever reader fails to parse the file emits it; the library, the transport and the verify output only
  relay it unchanged.
- A Rust reader never emits a status, never unconfirmed and never confirmed for a file it cannot parse.
- Nothing outside the library ever writes `unknown`, a member of the status set, or a validation status (confirmed,
  refused or unconfirmed). That covers the Rust layer and any code of the worker that is not the library.

What the surface shows:

| typed output | the surface shows |
|---|---|
| a status | the status, exactly as the library emitted it |
| a label | its parts, exactly as the library emitted them |
| a report line | the status, label part or validation status it carries, exactly as the library emitted it |
| a validation status | the validation status, exactly as the library emitted it |
| `no_result` | "no result" and the cause |

A surface that shows a status or a label part shows the validation status of the same level beside it. A proved claim
with no recorded Confirm is shown as proved and unconfirmed (R-42).

`no_result` is never rendered as a status, as "not proved", as "failed" or as "unconfirmed": the surface shows "no result"
and the cause, and nothing else stands in for it. The Lean status does not depend on the record, so where only the record
fails, the surface shows the claim's Lean status beside "no result" with the cause, and does not show the validation
status as confirmed or unconfirmed. Whether R-42 accepts that is an open point (below).

How the library is invoked inside the Lean worker (as a command through the REPL, or as a Lean program) is the contract's
to choose. Whichever it is, what crosses to Rust is the library's typed output, and no message of the REPL or of the
language server that carries a Lean status is read as text by Rust. A REPL command's typed output is parsed by its
schema, and that is not reading status text.

The typed output reaches Rust on a channel that the code under check cannot write to. The contract fixes the channel. A
reply that reached Rust on a channel that checked code can write to is not the library's output, and Rust emits
`no_result` for it, with cause untrusted channel.

### Guarantees

- A status, a label and a validation status that leave glassbox's own output are a schema-valid reply, relayed
  unchanged. The Rust layer adds, removes and alters no field of it. That the library wrote it rests on the channel, and
  is not guaranteed until the contract fixes one (Does not guarantee).
- A reply that fails the library's own schema yields `no_result` with cause malformed reply. A reply that passes the
  schema is relayed unchanged and in time, and no reply that passes it is withheld for a reason of content.
- A timeout or a crash of the Lean worker yields `no_result`, emitted by the transport.
- A typed request that the library cannot parse yields `no_result`, emitted by the library.
- A record file that cannot be parsed yields `no_result` with cause unparseable input, emitted by whichever reader fails to
  parse it (S7's Rust reader or S8's Lean reader) and relayed unchanged by the transport or the verify output. It never
  yields a status, unconfirmed or confirmed.
- The floor items beneath a declaration all appear in the label of every component above it. The aggregation is the
  library's and it drops none.
- No audit result is taken from `#print axioms` output, from `collectAxioms` or from the exit status of the checked file,
  alone or together, and a result that only those support is not shown as confirmed by the export route.
- The audit is shown as confirmed by the export route only where the library's `export_check` is `accepted`. `verify`,
  and any release claim, require it for a stored or exported record, and `verify` fails a record without it; on the interactive path a `proved` with `export_check`
  not yet accepted carries the library's caption that it is not confirmed by the export route.
- Text from a model that claims a proof is never a status. Only a reply that passes the schema reaches the `status`
  field; that the library wrote it is not guaranteed (Does not guarantee).
- The validation status of a level comes from the record slice for that level only. The library does not carry it up from
  the parts.
- The contract tests plant each case above with a fake. The fake's verdict is test input and shows the contract's shape;
  it is not evidence that Lean produced a status.

### Does not guarantee

- **That the Lean library is correct, or that Lean is sound.** A status is as trustworthy as the library, the pinned
  toolchain and the kernel under it. The kernel and the auditor itself are the floor of every unrolling. Residual check:
  S2's own tests against the real library, and the adapter tests against the real tools in the image, which run first
  when the toolchain is bumped.
- **That a reply that passes the schema is right.** The schema check establishes form. A wrong status that fits the
  schema passes it, and Rust has no way to know. Residual check: the library's tests, and a reviewer's reading of where
  statuses are produced (R-1).
- **That a schema-valid reply was written by the library.** Until the contract fixes a channel that checked code cannot
  write to, a drafted `#eval` that prints a valid reply passes the schema. Residual check: the adapter test plants such a
  declaration and must see the library's own reply or `no_result`, never the planted content.
- **That the audit is sounder than the export route it runs.** Glassbox's audit is only as sound as that route
  (`lake check --paranoid` or the comparator), and issues are open (17691, 17623, 17089) or fixed only after v4.37.0
  (16730) on the public tracker, so `export_check: accepted` is only as sound as the route. The bundled independent checker does not count as independent until a fixed build is
  pinned.
  The route's rejection of 17089 rests on the non-standard-axiom policy or on a crash of nanoda, the checker this record
  does not count as independent. The interactive `proved` rests on the library's read of the environment, which 17623
  shows can hold the names of failed declarations; it carries the caption that it is not confirmed by the export route.
  Sentence-level form tests (the `LD1X-` checks in `tests/design/test_design_record.py`) check that this record says:
  `export_check` is a required field of the audit part; the caption is library-emitted; no surface fills in, derives
  or defaults it; the interactive case before the route has run is `no_result` with the cause "not run"; and no
  sentence has a Rust-side actor compare, fill in, derive, default or parse it (a fixed list of actors and verbs: a
  phrasing outside the list passes). They test this record's sentences, not a running system: that a component obeys
  them is for S1's and S2's contract tests, with a fake that emits `export_check` and the caption.
  Residual check: the two planted negative tests below, run again at each toolchain bump, and the tracker reports.
- **That the audit finds every kind of trusted code.** It covers the seven kinds listed above. A kind that a later Lean
  adds, or one that the list omits, is absent from the label until the list changes. Residual check: the planted
  declarations of each kind in the adapter tests, and the toolchain-bump review.
- **That a valid status is always given.** A timeout, a crash or a reply that fails the schema withholds a result that the
  library may have had. This is the cost of the rule and is accepted. Residual check: none needed for safety; the cause
  tells the user what to retry.
- **That the cause names the reason.** The cause names what the emitting component met (a reply that did not come, one
  that failed the schema, a file that would not parse), not why it happened.
- **That the record slice is complete.** The library says unconfirmed where the slice holds no Confirm. A record file
  that was deleted after a Confirm leaves the claim unconfirmed, which is the safe direction, but the loss goes
  unnoticed at this layer (LD3). Residual check: git history.
- **That glassbox itself stays up.** If the orchestration layer fails, no component is left to emit `no_result`, and the
  client sees a failure of the MCP session. That is neither a status nor `no_result`. The tool surface's contract (S1)
  says what the client sees (open point).
- **That a client, or an assistant between glassbox and the user, shows a status or `no_result` faithfully.** This is the
  presentation gap of LD2. An assistant's explanation is not a reflection and never stands in for one (B3).

### Alternatives refused

- **Rust picks the worst of several statuses, or otherwise aggregates.** Refused, because the place that aggregates is the
  place that decides a status (B1, B11). The library aggregates and drops no floor item.
- **A stand-in for a missing status in Rust.** A reply that is absent or invalid is `no_result`. Rust supplies no
  default, because any default would read as a result.
- **A status value `unknown` for the case where no reply arrives.** Refused: it would be a fourth member of the status set,
  and a consumer might treat it as a result. `no_result` is outside the status set on purpose.
- **A partial status for a reply that fails the schema.** Refused. Such a reply yields `no_result` only, and a reply that
  passes the schema is never answered with `no_result`.
- **Reading Lean's message text in Rust to find a status.** Refused (R-1, B13). The library extracts with Lean's own
  metaprograms and Rust receives typed output.
- **A second implementation of the aggregation in Rust for speed, checked against the library.** Refused: two owners of
  one capability (MG7), and a check of one against the other would be a comparison of statuses in Rust.
- **Requests split per member, with the replies combined in Rust.** Refused for the reason above: combining is
  aggregating.
- **An assistant's summary of the status in place of the typed output.** Refused (B2, B3, R-1).
- **Rendering `no_result` as "open", "not proved" or "unconfirmed" so that the surface looks uniform.** Refused: each would
  read as a result that Lean or the record did not give.

### Negative tests for the contracts

Each test below is written by the provider of the contract it sits in and run by its consumers, with a fake Lean emitter
where Lean is not available. The titles are fixed. The two audit-floor tests and the declaration that prints a valid reply
need the real toolchain in the image, and a fake cannot produce them.

- A fake Lean emitter's verdict passes through Rust unchanged. The fake gives each member of the status set and
  `no_result`. The consumer's copy is identical to what the fake gave, field for field.
- No Rust crate parses status text. A check over every Rust crate finds no code that branches on the value of a status,
  a label part or a validation status, and none that reads a status out of a string. The generated types of the library's
  schema are allowed; branching on their values is not.
- An LLM's text claiming a proof is never reported as a status. The test plants model text that says a claim is proved
  and finds no `status` field holding it.
- Aggregation up the levels never drops a floor item. The test plants one declaration of each kind of floor item
  (`sorry`, a user `axiom`, `partial def`, `implemented_by`, `extern`, `opaque` and `native_decide`) beneath a component
  and finds each in that component's label, and in the label of every component above it (B13).
- "no_result is never rendered as a status, as not proved or as failed". Every surface is read for each cause: the
  status, the label, the report and the verify output. None shows a status word in place of "no result" and its cause.
- "an unparseable record yields no_result, never unconfirmed or confirmed". The planted file is refused by the reader,
  and the surface holds neither word for it.
- "a Rust reader's no_result for an unparseable record file is never a status". The test feeds S7's Rust reader each
  planted file of LD3 and finds `no_result` with cause unparseable input, and no status, no unconfirmed and no
  confirmed, at the reader's output and after the transport has relayed it. S8's Lean reader carries the same test for
  the verify output.
- "on a schema failure Rust emits only no_result, never a status, a partial status or unknown, and never for a reply that
  passes the schema". Two halves: a reply that fails the library's own schema gives `no_result` and nothing else; a
  reply that passes it, including an unusual but valid one, is relayed and is never answered with `no_result`.
- A fake's verdict is test input and no contract test with a fake is evidence that a status came from Lean. The
  acceptance evidence for a status is the adapter test and the library's own tests against the real tools.
- A timeout and a crash of the fake worker each yield `no_result`, emitted by the transport, with the right cause. A typed
  request that the library cannot parse yields `no_result` emitted by the library.
- A planted declaration whose elaboration is interrupted (17691's interrupt case), absent from the checked export while
  #print axioms prints no axioms and the exit status is 0, gets an export_check that is not accepted because the
  declaration is absent, and its audit is not shown as confirmed by the export route.
- A planted pair of library modules (17089's two-module case) whose third module proves False while #print axioms prints no
  axioms has an `export_check` that is not `accepted`, and its audit is not shown as confirmed by the export route.
- If one of these two cases does not reproduce on the pinned toolchain, the test records that and stays as a plant.
- A planted assembly of confirmed parts, with one part left unconfirmed, is not confirmed as a whole (R-4).
- A planted record of N files gives a slice of N files, each whole (no file selected or dropped).
- A late valid reply after a timeout is discarded, and the surface shows the `no_result`.
- A declaration that prints a schema-valid status reply does not reach the `status` field. The expected outcome is the
  library's own reply or `no_result`, never the planted content.
- A planted proved-but-unconfirmed claim reads as unconfirmed on the status, the label, the report and the `verify`
  output (R-42).

### Provisional until

S0/WP4b fixes the reflection representation and the record slice's shape; the typed fields may move with it. Nothing
measured affects the decision that Rust computes no status. The audit floor reopens when any of 17691, 17623 or 17089 is
closed or reviewed, when issue 17675 is closed, when the pinned toolchain changes, when a fixed nanoda build is pinned,
when the scope's R4 is amended, or when the ACE's ruling on R-42 (open point 1) is made.

## LD2 What B3 and B5 can guarantee over plain MCP

### Grounds

- B3: "Every reflection is derived deterministically from the Lean artefact, LLM-free, human-interpretable whatever the
  form of user, and reaches the responsible agent unaltered, as structured content with an id, which any client presents
  without altering it."
- B5: "Every Confirm names its responsible agent, designated by the user through the API and recorded in the loop record,
  never inferred by an LLM ... The responsible agent receives the reflection unaltered (B3) and issues the Confirm
  itself, through the API; the orchestration runtime records it unaltered in `links/` and `record/`, and the next commit
  saves it (a commit is never the Confirm); no other party issues it on their behalf."
- R-2: "Reflection is deterministic and LLM-free, derived from the Lean artefact, and reaches the responsible agent
  unaltered."
- R-4: "Confirm and refusal are recorded only by the named responsible agent, at a level, never inferred."
- R-11: "A commit is never a Confirm."
- R-36: the server speaks standard MCP only, and a client matrix is tested over the same server
  (`org/missions/1/mission.yaml`).
- MG3: "The boundaries B1 to B13 hold, each with a test."

MG3 asks for a test for each boundary. For the presentation half of B3 and for the identity half of B5, no test over
plain MCP can show the boundary holds, because both depend on what a client or a caller does. This decision says so and
tests only what the server does.

### Decision

A Confirm is a tool call that carries four inputs: the reflection id, the hash of the Lean artefact it was derived from,
the level, and the responsible agent designated by the user. It is refused for an unknown reflection id, for a hash that no
longer matches the artefact, for a reflection of an earlier revision of the claim, for a second Confirm of the same id
(replay), for a responsible agent that the user's designation step did not name, and when the call is a commit.

B3 is split in two halves.

- The server-side half is the derivation (deterministic and LLM-free), an id, a hash and the issued copy. It can be
  tested, and S5 provides it.
- The presentation half is that the client presents the structured content without altering it. It cannot be guaranteed
  over plain MCP, and is stated apart.

The server guarantees what it does and can check. It records only a Confirm that cites a reflection it issued for that hash
and revision, once, and it writes the reflection as issued beside the Confirm (S7 accepts and records it, LD3 gives the
files). It does not guarantee what depends on a client or a caller: that the client presented the structured content
unaltered; that the responsible agent read it; who the caller of `confirm` is; who put an agent in the designated set; and
that a model between glassbox and the human passed the reflection on whole.

Against a client that alters a reflection, glassbox detects nothing at run time. The id and hash are intact, and the
stored copy is the issued one. A client that alters a reflection is therefore visible only to a person who later compares
the stored copy with what the client showed. Glassbox holds no transcript of what the client showed; the comparison needs
the person's own copy of it.

Each gap below names its residual check. There are two kinds. One is a test-time check: the client matrix's rendering
check (S0/WP7b); until it has run, the presentation rows read "not measured". The other is a later human comparison of the
stored copy with what the client showed. Any skeleton result cited is a finding that informs the design and is never
acceptance evidence.

### Guarantees

- **Issued once.** The server records only a Confirm that cites a reflection it issued for that hash and revision, and only
  once. A second Confirm of the same id is refused.
- **Stored as issued, at write time.** The server writes the reflection as issued beside the Confirm. Once written it is a
  file in the user's repository; the written copy is the file. Writing a Confirm is not gated on `export_check`, so a
  Confirm written before the route has run stays unverified until it does (LD1); `verify` fails a stored record whose
  `export_check` is not `accepted`.
- **Six refusals.** A Confirm is refused for an unknown reflection id, a hash that no longer matches the artefact, a
  reflection of an earlier revision, a replay, an agent the designation step did not name, and a call that is a commit.
- **Deterministic derivation.** The reflection's content and its hash are derived from the Lean artefact by a
  deterministic, LLM-free derivation: the same artefact gives the same content and hash.
- **A commit is not a Confirm.** A commit made through glassbox leaves every validation status unchanged, and the next commit only saves a
  Confirm that was already recorded through the API (R-11, B5).
- **Designated-set check.** The server checks that the named responsible agent is in the set the user designated.
- **Recorded as received.** The server records the Confirm's four inputs as they arrived and changes none of them.

### Does not guarantee

- **Presentation of the reflection, unaltered.** That the client presented the structured content unaltered. A client can
  drop, reorder or reword it, and the server cannot see that happen, because the id and hash it receives back are intact
  and the stored copy is the issued one. Residual check: the client matrix's rendering check (S0/WP7b), which reads "not
  measured" until it has run, and a later human comparison of the stored copy with what the client showed.
- **Responsible agent read it.** That the responsible agent read the reflection before the Confirm. A Confirm is a call
  that holds an id and a hash. Residual check: none at run time; a person's later review of the record and the stored
  copy, and asking the responsible agent.
- **Caller identity.** Plain MCP does not authenticate who calls `confirm`. The drafting model in the same session
  receives the id and hash as tool output, so it can call `confirm`. The pin proves only that the caller held the issued
  id and hash. It says nothing about whether the claim means what was intended. Residual check: none at run time. A
  person asks the responsible agent whether it confirmed. Git history shows that glassbox committed the file, not who
  called `confirm`. Authentication of callers is item 18 of `docs/users.md` section 8 and is not built in v1, because item 21 builds no hosting.
- **Designation provenance.** The server can check the named agent is in the designated set, not who put it there; the
  designation is a call like any other. Residual check: the designation as it stands in the record, read by the user.
  Git history helps only against a hand-forged file, not against a designation made through the API.
- **Relay through an assistant.** A model between glassbox and the human can paraphrase or omit the reflection, and the
  server cannot see it. An assistant's explanation is not a reflection (B3). Residual check: the human comparison of the
  stored copy with what the assistant said (glassbox holds no transcript of what the assistant said, so the person needs
  their own copy of it), and the client matrix's check of how each client passes structured content
  on (S0/WP7b, not measured).

### Alternatives refused

- **Trusting the client's report of what it presented.** Refused: the server cannot verify it, and a client that alters
  a reflection can report that it did not.
- **A client-supplied digest of what was presented, checked by the server.** Refused as a guarantee: a digest proves that
  the sender held the issued content, and an altered presentation can return the issued digest. It would add a field and
  claim nothing more than the id and hash already do.
- **Treating the id and hash as proof of who is calling.** Refused: the drafting model receives both as tool output.
- **Hiding the id and hash from the drafting model.** Refused as a guarantee: over plain MCP a tool result is returned
  to the client that made the call, and a client decides what its model sees. The server cannot make a client withhold it
  from the model (whether an `audience` annotation or elicitation narrows this is open point 11). This statement is
  unverified against the MCP specification.
- **An assistant's summary standing in for the reflection at Confirm.** Refused (B3): an assistant's explanations are not
  reflections.
- **Inferring the responsible agent from context, or letting a commit carry the Confirm.** Refused (B5, R-4, R-11).
- **Other MCP mechanisms that might narrow a gap** (for example the server asking the user directly through the client).
  Not weighed by the scope and not decided here; a client would have to be shown to implement them (open point).

### Negative tests for the contracts

Written by S0/WPn+1a with the Confirm contract (S7, consumed by S1) and the reflection contract (S5).

- A replayed Confirm is refused: the second call with the same reflection id changes nothing.
- A Confirm with a stale hash is refused: the artefact changed after the reflection was issued, and the hash no longer
  matches.
- A Confirm naming an undesignated agent is refused.
- A Confirm with an unknown reflection id is refused, and so is one for a reflection of an earlier revision of the claim.
- A commit that carries a Confirm is refused, and a plain commit made through glassbox leaves every validation status
  unchanged (R-11).
- A Confirm is recorded with the reflection written as issued, and the copy as written equals the issued copy at write
  time.
- The same artefact derives the same reflection content and hash twice.
- Gap pin (not a requirement; expected to change with hosted authentication), caller identity: a Confirm from the drafting model's session that holds the issued id and hash is
  accepted. The test exists so that the record is not read as saying otherwise, and so that a later change (hosted
  authentication) shows up as a deliberate change to this test and to this record.
- Gap pin (not a requirement; hosted authentication would not change it), client alteration: after a reflection is altered on the client side, the Confirm that follows is
  accepted with the intact id and hash, and the stored copy is the issued one. The server's outputs show no difference.
- Gap pin (not a requirement; expected to change with hosted authentication), designation provenance: an agent designated by a call from the drafting model's session is accepted as
  designated.

### Provisional until

S0/WP7b measures how the client matrix renders structured content. Until it has run, the presentation rows read "not
measured". A skeleton result is a finding that informs the design and is never acceptance evidence.

## LD3 links/ and record/ as plain YAML

### Grounds

- B12: "Lean and Python work, the links between them, and the loop record are saved there [in the user's repository], so
  nothing exists only on the server or is lost with it."
- `docs/interpretation-loop.md` section 8: the loop record is kept "in human-readable form".
- R-11: "A commit is never a Confirm." R-13: a repository rebuilds from a clean clone, "re-checking every link". R-18:
  "`verify` needs only Lean and Lake." MG4: "Anything not committed can be rebuilt (B12)."
- `docs/users.md` section 8, item 9: "`links/` and `record/` as Markdown with YAML front matter, a rebuild script, the image
  pinned by digest" was proposed and tried in spike 3, and "whether the Confirm *record* carries the responsible agent's
  signature" and "whether reflections are committed or regenerated" are open. Item 22: "a Confirm should pin what it
  judged ... so rebuild flags a Confirm whose object a merge or rebase changed, without ever recomputing validation
  status".

### Decision

`links/` and `record/` are plain YAML in the user's repository, readable by a human in an editor and by `verify`, with no
database, binary or tool-specific format. A commit never writes a Confirm: a Confirm is written only when the responsible
agent's `confirm` call is accepted (LD2), and a commit only saves it.

Neither file holds a Lean status, a label or a validation status. Those are computed by the library (LD1) and
regenerated on rebuild; a value in a file that a person could edit would be a label authored by hand (B13).

`links/` carries, in `declarations`, which Lean declarations project, in `inputs` which inputs they project, in
`reflection_id` which reflection came from them, and in `level` the level the link applies to. `record/` carries the Confirm
and who made it: `reflection_id` (the reflection it cites), `hash` (the hash of the Lean artefact the reflection came
from), `reflection` (the reflection stored as issued beside the Confirm, with its own `id` and `hash` and its `content`),
`level` and `responsible_agent`. The Confirm's `hash` and `reflection_id` must equal the `hash` and `id` of the copy stored
beside it. Where they do not, the library is given both pairs and compares them (LD1); a reader raises no flag.

The restricted YAML subset is block mappings and sequences, with every value written as a quoted string, so that no plain
value reads as another type. It has no anchors, aliases, tags or duplicate keys, no flow style (braces or brackets), no
binary fields and no implicit typing such as `no` or `1e3`. Both readers refuse anything outside it: S7's Rust reader
and S8's Lean reader. Because `verify` runs with Lean and Lake alone (R-18), the Lean reader is a second parser of these
files. The design tests' strict loader is a reference for the refusals listed, not for the quoting rule. It accepts an
unquoted value that reads as a string, which this subset refuses, so the same-document test also plants an unquoted plain
string and both readers must refuse it (the contract's author adds one: no fixture holds it yet, and the design tests'
strict loader accepts it). A file outside the subset yields `no_result` with cause unparseable input from the reader that fails to parse it, and never a status (LD1).

The subset's remaining edges are not settled here: block scalars, escape sequences inside a quoted string, more than one
YAML document in a file, key order, encoding and line endings. Until the contracts close them, each reader refuses what it does not implement, with
`no_result`, and the same-document test shows any difference between the two readers.

```yaml
# links/claim-1.yaml
reflection_id: "r-0001"
level: "element"
declarations:
  - "Basic.add_comm"
inputs:
  - "data/x.csv"
```

```yaml
# record/claim-1.confirm.yaml
reflection_id: "r-0001"
hash: "9f2c"
reflection:
  id: "r-0001"
  hash: "9f2c"
  content: "Addition of natural numbers is commutative."
level: "element"
responsible_agent: "alice"
```

A refusal by the responsible agent is recorded in `record/` in the same form, with the gap stated. Its extra fields are not
fixed here (open point).

What the files carry as provenance: each is plain text that anyone with write access to the repository can edit, and none
is signed. `verify` re-derives the Lean artefact's hash and compares it with the `hash` of each Confirm and of the copy
beside it, so that a Confirm whose hash does not match shows in the library's output. `verify` cannot tell a Confirm that the responsible agent
made from one that someone wrote by hand with consistent fields. The residual is git history and the user's review of the
diff.

### Guarantees

- **Readable by a person.** Both files are plain text that can be read and followed in an editor, and are read by
  `verify`. Neither needs a database, a binary or a tool-specific format.
- **One subset, two readers.** A file outside the subset is refused whole, with `no_result` and cause unparseable input, by
  whichever reader meets it; neither reader reads part of it or guesses at a value.
- **A mismatched Confirm shows.** `verify` shows, through the library's output, a Confirm whose hash does not match the
  Lean artefact, and one whose hash or reflection id differs from the copy stored beside it.
- **A stored record without an accepted audit fails `verify`.** `verify` (Lean) fails a stored or exported record whose
  `export_check` is not `accepted` (LD1); the files themselves carry no such key, and writing a Confirm is not gated on it.
- **The copy is written as issued.** A person can compare it later with what the client showed (LD2), as long as the file
  is unedited. `verify` does not detect an edit of `content` (below).
- **A commit never writes a Confirm.** No commit creates or changes a Confirm file by being a commit.

### Does not guarantee

- **Who confirmed.** The files are plain text that anyone with write access can edit and carry no signature. `verify`
  can re-derive the artefact's hash and detect a Confirm whose hash does not match, which is a tamper of content. It
  cannot detect a forged Confirm whose fields are consistent, that is a hand-written one with the right id, hash, level
  and agent. The residual is git history and the user's review of the diff. Nothing in the files or in `verify`'s output
  says that the named agent confirmed.
- **That the responsible agent saw what the copy says.** The stored copy is what the server issued. Whether a client
  presented it unaltered is LD2's gap. Residual check: the human comparison of the copy with what the client showed.
- **That the stored `content` is unedited.** The hash is of the Lean artefact, not of the reflection text, so an edit of
  `content` that leaves `id` and `hash` alone is not flagged. Residual check: git history and the user's review of the
  diff.
- **That the files are complete.** A deleted file is a missing Confirm, and the claim is unconfirmed. That is the safe
  direction, but the loss does not announce itself. Residual check: git history.
- **That the two readers agree beyond what the same-document test covers.** Two parsers of one subset can differ on an
  input nobody planted. Residual check: the same-document test's growing corpus, and each reader's refusal of what it
  does not implement.
- **That the hash covers what a reader might assume.** What the hash is taken over, and with which algorithm, is
  provisional (below).

### Alternatives refused

- **A database.** Refused: it is not readable in an editor, and it is not what the user's repository holds (B12).
- **A binary or tool-specific format.** Refused for the same reason, and because `verify` could not read it with Lean and
  Lake alone (R-18).
- **Markdown with YAML front matter**, proposed in `docs/users.md` item 9 and tried in spike 3. Not adopted: the Lean
  reader would need a Markdown splitter as well as the YAML subset, which is a second format to guess. This changes a
  proposal of a context document (open point).
- **Full YAML in both readers.** Refused: anchors, aliases, tags and implicit typing are where two parsers of the same
  file most easily differ, and the Lean reader would have to be kept equal to the Rust one and to the tests' loader on
  every corner.
- **A commit, a commit message or a git note as the Confirm.** Refused (B5, R-11).
- **Regenerating the reflection instead of storing it beside the Confirm.** Refused for the Confirm's copy: a later
  comparison with what the client showed needs the copy as issued. This settles only the Confirm's copy; the question in
  item 9 of whether other reflections are committed or regenerated is not decided here.
- **Carrying a Lean status, a label or a validation status in the files.** Refused (B13, item 22): a derived value in an
  editable file is a value authored by hand.

### Negative tests for the contracts

Written by S7 and S8 with their contracts (`repository-format` and `verify-cli`).

- A same-document test in both readers: the same document, taken from the planted files of
  `tests/design/fixtures/record/` (a duplicate key, an anchor and alias, a tag, an implicit-typed agent name (`no`), a
  binary field and flow style), and one the contract's author adds: an unquoted plain string (no fixture holds it yet),
  is given to both readers, and both refuse it with `no_result`. A reader that accepts one of them fails the test.
- A record file that carries a status, label, `validation_status` or `export_check` key is refused.
- A file that the reader cannot parse yields `no_result` with cause unparseable input from that reader, never a status. S7's contract carries this
  test for the Rust reader, and S8's for the Lean reader, which refuses a file outside the subset with `no_result`. In
  both, the result is also not unconfirmed and not confirmed.
- A Confirm whose hash does not match the reflection stored beside it shows in `verify`'s output, through the library, and
  the reader raises no flag.
- A forged Confirm with consistent fields is accepted by `verify`. The test pins this gap so that no document and no
  output claims that `verify` shows who confirmed.
- A commit never writes a Confirm: after a commit with no accepted `confirm` call, no Confirm file has appeared or
  changed.
- Both readers accept the good example files of this record and agree on every field.

### Provisional until

S0/WP4b fixes the reflection representation: what `content` holds, what the hash is taken over and with which algorithm,
and what `verify` can re-derive with Lean and Lake alone. Those may change the `reflection` mapping and nothing else in
this decision.

## Open points for the ACE

The scope and the context documents do not settle these. None is decided above, except points 15 (its last sentence), 17, 18 and 22, which
record settled rulings. Points 4, 5, 6, 9 and 10 are owned by the S1, S7, S8 and S5 contracts and need no ACE decision.
Point 3 is S2's and S8's contract, fixed with the ACE; point 19 is S2's contract, and the ACE rules only on its cost; the
others need the ACE.

1. **R-42 and `no_result`.** R-42 says that until a Confirm is recorded every surface shows the claim's meaning as
   unconfirmed. LD1 has an unparseable record yield `no_result`, shown as "no result" and the cause, never as unconfirmed
   (the ACE's ruling). The claim then advances as nothing, but R-42's planted test reads every surface for
   "unconfirmed". The ACE should say whether that test accepts "no result" with its cause in place of unconfirmed.
2. **"Computed" against R-4 and the glossary.** B13 and the scope say the validation status is computed by the library
   from the record. R-4 says it is "never computed" and the glossary says "recorded ... never computed". This record reads
   "computed" as read off the record slice by a fixed rule, with no inference and no carrying up. The ACE should confirm
   the reading or correct the wording of R-4 and the glossary.
3. **A Confirm whose hash no longer matches.** The scope says `verify` flags it. Here the library is given both pairs and
   compares them. The validation status that the library emits for a mismatch, and the typed field that carries it, are
   not in the scope. They are S2's and S8's contract to fix with the ACE. Until the ACE rules, the library's output
   carries that a mismatched Confirm is not shown as confirmed.
4. **What the client sees when glassbox itself fails.** Neither a status nor `no_result` (LD1). S1's tool contract states
   it.
5. **The designation's record.** B5 says designation is recorded in the loop record. The scope's layout for LD3 fixes a
   Confirm file and a links file, not the file or fields of the designated set. S7's contract fixes them. Residual
   checks of LD2 rest on them.
6. **The refusal's record.** The fixed layout shows a Confirm. A refusal with its gap (R-4) is recorded in the same
   directory; its fields are left to S7's contract.
7. **Markdown with front matter.** LD3 replaces the proposal of `docs/users.md` item 9 (spike 3). The ACE should confirm,
   and the context document's item is to be brought in line.
8. **The responsible agent's signature** (item 9's open question) is not decided. A signature field would change the
   subset and could narrow LD3's forged-Confirm gap; it needs a verifier that `verify` does not have today.
9. **The subset's edges** (block scalars, escapes, key order, encoding, line endings) and **file names** that merge cleanly
   across session branches (item 22). S7's and S8's contracts close them.
10. **The id's scheme.** Whether a reflection id is fixed by the artefact or is new at each issue is S5's contract to state.
    LD2 needs only that a second Confirm of the same id is refused.
11. **Other MCP mechanisms** that might narrow LD2's caller-identity or presentation gaps are not weighed. If the ACE
    wants them weighed, it is client-matrix work for S0/WP7b.
12. **Statuses in `links/`.** The glossary's entry for `links/` lists a Lean status and a validation status among what a
    file names. LD3 keeps both out of the files (B13, item 22). The ACE should confirm, and the glossary entry is to be
    brought in line.
13. **The transport's name.** The scope says "the transport"; this record takes it to be S2's typed relay crate. The
    ACE should confirm, as the capability map's row for it is the one that names the emitting of `no_result` for a
    timeout, a crash or a failed schema.
14. **What `verify` re-derives.** The scope says `verify` can re-derive the reflection. This record says it re-derives the
    artefact's hash only, because the reflection's derivation is S5's and WP4b's. The ACE should confirm, or require
    that `verify` re-derive the content.
15. **A Confirm at another level.** The scope fixes six refusals. A Confirm whose level differs from the level the
    reflection was issued for is not among them. The ACE should say whether it is a seventh refusal. Whether a Confirm may
    be written while `export_check` is not `accepted` is settled (the ACE's ruling, register line 123): it is not
    refused, because a Confirm judges meaning and the export route judges the kernel check, the label shows both, and
    only `verify` fails a stored record that lacks `accepted`.
16. **MG3 and the two halves that no test can close.** MG3 asks for a test for each boundary. For B3's presentation half
    and for B5's "no other party issues it", this record offers only gap-pinning tests. The ACE records the accepted
    residual risk or requires a mitigation.
17. **The audit floor and the scope's R4.** The approved scope (R4) fixes the audit floor as the seven kinds. The ACE's
    call (register line 120) adds the requirement that the confirming step is the export route, and that no status rests
    on `#print axioms` or on the exit status alone or together; the ruling of line 121 adds `export_check`. The scope's R4 needed an
    amendment, which has been made there (settled). Issue 17675 (an arm64 64 KiB-page item) is
    open. `docs/tools-inventory.md` carries the audit floor (register line 120); its remaining lines on the audit (the rung
    3 mark, and the lines that describe `#print axioms` as the re-check) are aligned to LD1 by a later unit, with the ACE's
    call.
18. **The basis of the audit, `proved` and the meaning of `accepted` (settled: the ACE's ruling of 2027-01-01, register
    line 121, corrected by the LD1 text).** The library runs or consumes a result that Lean code produced from the export
    route and emits `export_check` (`accepted`, `rejected` or `no_result` with a cause) in the audit part of the label.
    `accepted` needs the route to end without rejecting and every declaration of the level to be present in the checked
    export. Before the route has run, `export_check` is `no_result` with cause "not run", and `proved` may be emitted.
    `verify`, any stored or exported record and any release claim require `export_check: accepted`. Listed so it is not
    reopened by accident.
19. **Where the library runs.** The library and the code under check share the worker process. If no in-process channel
    exists that the checked code cannot write to, the library must run as a separate process on the built artefact. S2's
    contract decides, and the ACE should say if that costs too much.
20. **Several, conflicting or stale Confirms and refusals in one slice.** The rule that the library applies (which one
    counts, whether a later refusal overrides an earlier Confirm) is not in the scope. S2's `lean-status` contract states the
    rule; the ACE approves it.
21. **The quoted-string rule.** LD3 requires every value to be a quoted string. The scope's R6 says "plain strings quoted
    where they could read as another type", which is looser. The stricter rule makes the Lean reader simpler; the ACE
    should confirm it.
22. **Whether `export_check` is a required field of the label's schema (settled: the ACE's ruling, register line 123).**
    It is required: an absent one is a malformed reply and gives `no_result`, so a surface always has a row for it.
    Listed so it is not reopened by accident.
