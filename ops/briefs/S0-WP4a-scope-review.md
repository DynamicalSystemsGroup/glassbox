# Specialist review of the scope of S0/WP4a

Commissioned by S0's delivery PM for the ACE's approval. Two specialists, each read the scope in passes; the reports are reproduced in order. Pass 1 of each was returned to the writer and fixed; the verdict that counts is the last of each.

---

## Architecture review of the scope of S0/WP4a (draft)

- Scope: S0/WP4a, the decomposition, the capability map and the logical decisions (T3); plan.yaml: WP4a est 21, new S0/WP4c, WPn+2 depends_on
- Branch: S0-scope-WP4a, head cf5f0bc (base: dev at a471acd; origin/dev is now 898f7ee, no conflict in the two files)
- Files read: ops/work-packages/S0/WP4a-scope-of-work.md, ops/work-packages/S0/plan.yaml (diff against origin/dev)
- Date: 2026-12-31
- Role: architecture reviewer, for the office of the ACE (read-only; nothing committed, appended or pushed)

### Verdict: RETURN (3 blocking push-backs, each a small edit; 8 notes)

The decomposition is sound and the split is right. The rest of the scope is sound too. It holds one owner per capability, rule 3 is enforced by a test, and the points add up. The blocking items are stale or self-contradicting text that would make an approved check unpassable or send an agent to the wrong package.

### Push-backs

1. **blocking.** WP4a-scope-of-work.md:130 and :302 (also :344): the residual check of LD2 (the client matrix's rendering check) and "which S0/WP7 measures" still name S0/WP7. The ACE has moved the client rendering check to S0/WP7b, and the plan diff says so. Rule broken: SCOPES §4 (no contradictions between goals, requirements and the plan); R5's verified_by ("each Does not guarantee item names its residual check") would be checked against the wrong package. Fix: name S0/WP7b as the owner of the client rendering check at both lines; WP7 stays the owner of the running Confirm.
2. **blocking.** ops/work-packages/S0/plan.yaml:130-132 and :137 (the WP4a `purpose`): the entry still lists "the design record walks each of U1 to U4 ... (R-39) and works one representative claim per DSG client domain ... (R-40)" as WP4a's work, and only the appended sentence at :137 says they are WP4c's. It contradicts the scope's first non-goal and the WP4c entry. Rule broken: SCOPES §2 rule 1 (one owner; a plan text that gives R-39/R-40 to two packages). Fix: delete the two clauses from the WP4a purpose and leave the one-line pointer to S0/WP4c.
3. **blocking.** WP4a-scope-of-work.md:182 and :330 (R8, and the fixed layout): "all 90 ordered pairs of S1 to S10" is hard-coded, while R1 (:55-57) lets the decomposition propose merges and R2 forbids an owner that was merged away. If R1 proposes any merge the real matrix cannot both pass R8 and match R1/R2, and a merged pair would have to be a planted failure. mission.yaml is not changed until M1 (non_goals :38), so the test cannot read the merged list from it. Fix: state that the matrix covers the subsystems that remain after the merges R1 records (N(N-1) pairs, derived from decomposition.md's verdict column), and that with no merge N is 10 and the count is 90; the test reads N from decomposition.md.

### Notes (not blocking)

- N1. :283 says the package with the walks is "22 points of estimates"; the units give 16 and WP4c is est 8, so the sum is 24 by units (or 29 on the scale). The conclusion (over the cap) holds; correct the figure.
- N2. :321 is in the first person ("I disagree") and :345 says "the four logical decisions" where the scope has three (LD1 to LD3; the manifest is R7). :83 says "eleven bullets ... (S1 to S10)"; that is ten. Tidy.
- N3. The window claim (:287-295, all six units inside S0's two-PM window) ignores the in-flight limit (ops/limits.yaml `work_packages_in_flight_per_subsystem` 2) and the standing S0/WP5 and the drafted S0/WP3. U1 and U2 have no dependency on each other and can run at once, so the critical-path arithmetic (about 8 to 9 hours, U3 then U4 to U6 in parallel, three agents of the cap of 4) is consistent; but with WP5 recurring, WP4a holds one slot and WP4b and WP7 then share the other. Say so (WP7's Risks line 437 is the model).
- N4. R2 (:78) and R3 (:95) exit-0 checks of `records.py check` cannot hold on the unit branch that changes org/schemas/capability-map.schema.yaml until the ACE logs the call (rule `rule-change-unlogged`, org/tools/recordslib/rules/rulechange.py). The scope says "when the unit is ready to merge" (:246); say that the call is logged before the unit's review, so that the reviewer's run of the check is green.
- N5. The manifest schema (docs/design/module-manifest.schema.yaml) is in effect half of S9's module contract. Add one sentence: S0/WPn+1b's modules contract incorporates this schema by reference and does not restate it, and the schema passes to S9 with the contract (SCOPES §2 rule 5, last sentence). The same for the contract names in contract-matrix.yaml: a contract change in WPn+1a/b updates the map and the matrix in the same package.
- N6. Shared-file request :249 (a records.py xref rule for build units) is assigned to "S0/WP8 or a records unit". Name a package, or mark it as a gap for the ACE to assign; without it rule 1 for build units is a pytest only.
- N7. R-39 and R-40 have no scope until S0/WP4c is scoped, so `records.py trace` will show them untraced until then; the split is correct (the walks need the contracts), and WP4c's depends_on (WP4a, WPn+1a, WPn+1b) and WPn+2's new dependency on WP4c are right. Have the PM record the untraced state as deliberate.
- N8. Two WP4a checks are readings, not exit codes (R1 validated_by, R5 and R4 trust reviewer readings); each is framed as yes/no questions, which is acceptable.

### Checks, by check

| # | Question | Result |
|---|---|---|
| 1 | Decomposition sound; split sound; no cycle or dangling id in plan.yaml (script `dag.py` in a scratch dir, `UV_PYTHON_PREFERENCE=only-managed uv run --with pyyaml dag.py <plan>`) | branch plan.yaml: 29 packages, 0 duplicates, 0 dangling, 0 cycles, exit 0. The plan of the branch merged with the WP7 branch's plan (30 packages): exit 0. WP4c depends on WP4a, WPn+1a, WPn+1b; WPn+2 adds WP4c; nothing depends back on WPn+2 or WP4c. |
| 2 | Every R-n and MGn in traces_to exists; verified_by and validated_by present | script `tr.py`: 10 requirements, every traces_to id found in org/missions/1/mission.yaml (R-1 R-2 R-4 R-7 R-11 R-13 R-16 R-17 R-21 R-24 R-25 R-26 R-27 R-36 R-42, MG1 to MG7), every goal served by a deliverable; exit 0. Each verified_by is a command with exit status or named planted failures; each validated_by is a reviewer reading. |
| 3 | Capability names, owners, contract pairs match mission and plan | capabilities_touched owners (S0, S2, S5, S7, S8, S9, S1, S10) match the mission.yaml `what` of each subsystem (status and labels are S2's; Confirm records S7; re-check S8; module contract S9; message routing S1). The six hook kinds of R7 equal docs/interpretation-loop.md §4's six rows. The item list of R1 (1, 2, 6, 7, 8, 9, 10, 12, 13, 14, 15, 16, 18, 19, 20, 22, 23) equals MISSION.md "Phase 1 settles these open items". The xref rule `xref-capability-owner` exists (org/tools/recordslib/rules/xref.py). |
| 4 | Points and estimate; window | team 9 + 4 + 3 = 16 = units (2+2+3+3+3+3); no unit over 8 (max 3); 16 on the scale is est 21, the cap (21), so at the cap, stated and consistent with plan.yaml `est: 21`; WP4c est 8. The estimate is honest: the plan's 8 omitted the schema change, the structure tests and the manifest. Window: see N3. |
| 5 | Blast radius; rule files; shared files | org/schemas/capability-map.schema.yaml is named and the ACE's logged call is requested (:246); tests/README.md and CI named; the unit blast zones are disjoint (U1 schema and map tests; U2 the three record tests; U3 decomposition and map; U4 logical decisions; U5 manifest; U6 matrix and interfaces). No file is shared with another package in flight. jsonschema and PyYAML reach `uv run pytest` through the workspace member glassbox-records, so no pyproject change is needed. |
| 6 | (WP7 only) | not applicable |
| 7 | Hygiene | grep of the scope and its plan diff for home paths, personal names, vendor and client names: none. The design documents (R10) name no vendor and say "the client matrix". |
| 8 | `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check` on a detached worktree of cf5f0bc | exit 0 ("checked: 0 finding(s), 82 superseded") |

Factoring rules (SCOPES §2), one by one: 1 one owner (pass; the WP4a map makes S0 the owner of the map only, and the build-unit column is new); 2 contract before code (pass: writes no contract, fixes form and list); 3 one way (pass: R8 tests it, but see push-back 3); 4 small blast radius (pass; cap met); 5 shared files (pass; schema and map requests named); 6 split by type (pass: the walks are split out as T3 WP4c; no T4 mixed in); 7 contracts change together (pass; none written); 8 thrash signals (none seen).

### Limits (org/PROTOCOL.md §11 and AGENTS.md item 3)

- No Lean, Rust or Mathlib is built; no host Python (only `uv run`); no image is used by this package; linux/arm64 not touched. No kept code: the tests and the schema checks are design-record tests (R-22 allows them).
- Not verified by me: the real map and the real documents (they do not exist until the package runs); the token budget of the window.
- Scratch worktrees under the review's scratch directory were removed after the checks.

---

## Architecture review, second pass, of the S0/WP4a scope (T3)

- Scope: S0/WP4a, the decomposition, the capability map and the logical decisions; plan.yaml: WP4a est 21, new S0/WP4c, WPn+2 depends on WP4c
- Branch: S0-scope-WP4a, head 974ba63 (first draft 0c1ba76; first review at cf5f0bc)
- Read: the scope at 974ba63 (line numbers below are its), the plan diff against origin/dev, the first draft, the first architecture review, the trust review, the architecture-reviewer role file, AGENTS.md, org/PROTOCOL.md section 6, org/SCOPES.md, the work-package-scope schema
- Date: 2026-12-31
- Role: architecture reviewer, for the office of the ACE (read-only; nothing committed, appended or pushed)

### Verdict: PASS (0 blocking; 5 notes)

All three blocking push-backs and all eight notes of the first review are resolved in the text. The trust review's
P1 to P9 are resolved in the scope's text, so the trust reviewer should confirm them. The regex deletion cost
nothing: Risks and Agent's defaults are complete and nothing from the first draft is lost except what the split
deliberately moved. The five notes below are stale or loose wording and can be fixed at the PM's planning.

### 1. Earlier push-backs, each resolved

| Earlier item | Where resolved |
|---|---|
| Blocking 1: client rendering check still named WP7 | Now S0/WP7b at :148-149 (R5), :360 (window section) and :444 (defaults); "until it has run, rows read not measured" present. WP7 remains owner only of the half-skeleton (:330, :351, :361). |
| Blocking 2: plan purpose still gave R-39 and R-40 to WP4a | plan.yaml diff: both clauses deleted from the WP4a purpose; the pointer sentence names S0/WP4c; WP4c has its own entry (est 8, depends on WP4a, WPn+1a, WPn+1b). |
| Blocking 3: hard-coded 90 pairs against merges | R8 :227 and :233, fixed layout :388 and default :443: N read from decomposition.md, N(N-1), 90 only when nothing is merged; a merged-away subsystem has no cells. |
| N1 figure "22 points" | :341 and :423 now say 27 with the walks (19 + 8); consistent with the cap of 21. |
| N2 first person, "four logical decisions", "eleven bullets" | Gone: grep finds none; :83 reads "every subsystem's 'what' ... (S1 to S10)"; :402 says three. |
| N3 in-flight limit | :351 and :434 (WP5 recurring, WP4a one slot, WP4b and WP7 the other). |
| N4 rule-change call before review | :304 (call logged before the unit's review so `records.py check` is green). |
| N5 schema and contract names pass on | :445. |
| N6 xref rule for build units | :307 names it as a gap for the ACE. |
| N7 R-39 and R-40 untraced | :446. |
| N8 readings as yes/no | kept (R1 :66-68, R4 :125-126, R5 :160-161). |

Trust review, as it bears on the architecture: P1 planted LD documents at :122-126, :156-161; P2 the five gaps and the
B3 split at :136-150; P3 `no_result` and Lean-computed validation status at :107-116; P4 the YAML subset, provenance,
R-18 in R6's traces_to at :172-189; P5 closed schema, no status or label field, namespace check at :198-221;
P6 the three boundary lists now agree (:7, :291, :397); P7 fakes versus adapter tests at :116, :246-251, :259-261;
P8 WP7b; P9 the vendor list is no longer committed (:273-275).

### 2. Completeness and consistency against the first draft (0c1ba76)

- Goals G1 to G5, deliverables D1 to D10, requirements R1 to R10, blast zone (11 paths) and the four shared-file
  requests are all present. The first draft's non-goals are present, and one is added (:36).
- Risks: the six first-draft items are present plus two new ones (:433, :434); the manifest risk now points at WP4c
  (:430). Agent's defaults: all nine first-draft items present, three added or extended (:441, :445, :446). Est and
  Open decisions: present, and the open decision is closed by the ACE's call (:459).
- Deliberately removed: the Held-back units U7 and U8 and their test unit, and Open decision 1. The split is now
  decided (:421-423) and the plan's WP4c entry carries the walks' substance. Not a loss, but see note N5.
- No rule-file call lost: the only one is the `build_units` schema property (:304).
- Figures: points 2+3+3+5+3+3 = 19 (:379); architect 3+5+3 = 11, test 2+3 = 5, python 3 (:309-311, :393-395); 19 by units,
  21 on the scale, plan est 21 (:452); 2 points of room (:380); 27 with the walks (:423). All agree. Units U1 to U6 and
  their blast zones match the blast_zone list. Requirement cross-references R1 to R10 resolve.

### 3. Plan graph

Script `dag2.py` in the scratch directory, `UV_PYTHON_PREFERENCE=only-managed uv run --no-project --with pyyaml python dag2.py <plan>`:

- branch plan.yaml: 29 packages, no duplicate, no dangling id, no cycle, exit 0; WPn+2 is the only package that
  depends on WP4c, nothing depends back on it.
- branch plan merged (git merge-file, clean) with origin/dev and the S0-scope-WP7 plan: 31 packages, no duplicate,
  dangling or cycle, exit 0. S0/WP7b, named at :148, :360 and :444, exists only in the WP7 branch's plan; it is in prose here,
  not in a depends_on, so the WP4a branch stands alone.

### 4. Records check

Detached scratch worktree at 974ba63 (removed afterwards): `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check`
exit 0 ("checked: 0 finding(s), 82 superseded").

### 5. New text of the revision

- Traceable: R4 traces R-1, R-7, R-17, R-42, MG3; R5 R-2, R-4, R-11, R-36, MG3, MG5; R6 adds R-18; R7 R-24, R-1, MG6, MG3. Every id
  exists in mission.yaml (R-18, R-39, R-40, R-42 confirmed). Every goal is served by a deliverable.
- Checkable with planted failing fixtures: R4 (four planted LD1s), R5 (five planted LD2s), R6 (six planted files),
  R7 (twelve planted manifests), R9 (four planted entries). The schemas are draft 2020-12, so `unevaluatedProperties`
  (:201) is supported by jsonschema.
- No new cycle: no new dependency edges beyond WP4c in the plan; the unit table's edges (U3 on U1, U2; U4 to U6 on U2, U3) are acyclic.
- Hygiene: grep of the scope and the plan diff for home paths, personal names and vendor or client names finds none
  (the matches are `docs/users.md`). R10 no longer commits a vendor list.

### Notes (not blocking)

- N1. :349 (and :351): the window arithmetic was not updated for the revision. U2 is now 3 points and U4 5, yet U1 and U2
  are "each about 1 agent hour" and U4 to U6 "1.5 each" at 0.5 hours per point. U2 is 1.5 and U4 is 2.5, so the critical path
  is about one hour longer than the "8 to 9 hours" implies. Correct the figures or say the 8 to 9 includes review slack.
- N2. :373 says U2 writes "the structure tests of R1, R4 to R10", but R10 has no test (its check, :271-275, is a reading
  and a grep), and R2, R3 are U1's. Say "R1, R4 to R9" and add that R10's grep is run by the reviewer. Relatedly R10's
  verified_by has no planted failing fixture: name one (a doc with a vendor name from the brief, run by the reviewer).
- N3. :236-237: the rule 3 check "flagged if they do" has no planted matrix in the list at :235-236. Add a planted
  matrix with a mutual pair, or the check cannot fail. The phrase "within a phase" also needs a phase field in the map
  or matrix; say where it is read from.
- N4. :216-218 (R7): "a declared Lean file path naming a core or Mathlib namespace it would shadow" is only checkable if the
  schema has a namespace or path field with a pattern; say so, and keep the real shadowing test with S9 (already stated at :205-208).
  Also :227 and :233 are unwrapped overlong lines (R8); rewrap.
- N5. The first draft's held-back unit outlines (U7: the "differs by more than priority" row; U8: the claim's Lean statement
  not proved; its test unit) are not carried into WP4c's plan purpose. The purpose holds the four domains and the four
  parts of each fit, which suffices; copy the outlines into WP4c's scope when it is written. Also :99 "R4" means WP4a-R4 and could be
  mistaken for mission R-4; write WP4a-R4.

### Limits

- Checked the text, the plan and the records tool; the documents, tests and schema the scope specifies do not exist yet, so
  "checkable" means the verified_by names a command and planted failures, not that they pass.
- The trust items were checked for their presence in the text, not for the adequacy of the content, which is the trust
  reviewer's reading.
- The plan merge was by `git merge-file` in scratch; not a real merge.
- Side effect: `uv run --with` in the review worktree recreated its ignored `.venv`; no tracked file changed (git status clean).
  The scratch worktree was removed.

---

## Trust review of the S0/WP4a scope of work (T3), at approval

- Scope: S0/WP4a, the decomposition, the capability map and the logical decisions (LD1 to LD3, the module manifest)
- Draft: `ops/work-packages/S0/WP4a-scope-of-work.md`, branch `S0-scope-WP4a`, commit `cf5f0bc`
- Date: 2026-12-31
- Role: trust reviewer (specialist, B1 to B13). Read-only: nothing was edited, committed or run against the scope.
- Read: the trust-reviewer role file, AGENTS.md, org/PROTOCOL.md section 6, org/SCOPES.md, docs/interpretation-loop.md
  section 4 and section 5 (B1 to B13), the mission's R-36 and R-42, OD-26, OD-27 and OD-31, the WP5 review's format.
  The line numbers below are the scope file's.

### Verdict: push back (5 blocking, 4 notes)

The shape is right. LD1's rule (Rust relays, never classifies) and LD2's split between what a server can and cannot
guarantee are the right decisions, and the scope names the right distinction. But the requirement text leaves the gaps
that an adversary would use, and every trust-relevant `verified_by` except R6's and R7's has no planted failure. Each
fix is a small edit.

### Push-backs

#### P1 (blocking): R4, R5 and the trust `verified_by`s cannot fail on a wrong decision (lines 111-116, 132-136, 148-151)
R4's and R5's checks are structure tests: the sub-headings exist and are non-empty, three titles are present, two lists
share no item. Only R1, R2, R3, R6, R7, R8 and R9 name planted bad cases, and R4 and R5, the two trust decisions, name
none. A document that writes "Rust may classify when Lean is slow" under Guarantees, or that lists "the client shows the
reflection unaltered" under Guarantees, passes. Requirement: a `verified_by` for a trust requirement can fail
(PROTOCOL section 7).
Change: add planted LD documents under `tests/design/fixtures/record/` that each fail with a named message: an LD1 with
an empty "Does not guarantee"; an LD1 missing one of the three negative-test titles; an LD2 whose Guarantees item
contains a client-behaviour phrase (the test keeps the phrase list: "displayed", "shown", "read by", "rendered"); an LD2
item appearing in both lists; a "Does not guarantee" item with no residual check. State in the Definition of good enough
that these tests prove the form and that the reviewer's reading proves the content.

#### P2 (blocking): LD2's Does not guarantee list is incomplete, and one sentence overstates (lines 121-139)
R5 names two gaps: the client's display and whether the responsible agent read it. Over plain MCP there are more, and
they are the ones that make a Confirm pinned to an id and a hash look stronger than it is:
1. Caller identity. Plain MCP does not authenticate who calls `confirm`. The drafting model in the same session
   receives the reflection id and the hash as tool output and can call `confirm` with them. The pin proves only that the
   caller held the issued id and hash, not that a person or the designated agent decided anything.
2. Designation. "Designated by the user" (B5) arrives over the same channel. The server can check "named agent is in the
   designated set"; it cannot check who put the agent in the set.
3. Relay by an assistant. The reflection reaches the human through a model, which can paraphrase or omit it. B3 says an
   assistant's explanations are not reflections; the record must say the server cannot see the paraphrase.
4. Staleness and replay: a second Confirm for the same id, and a Confirm for a reflection of an earlier revision of the
   claim.
Also, lines 138-139 (`validated_by`): "can say what glassbox detects". Against a client that alters a reflection,
glassbox at run time detects nothing: the id and hash are intact and the stored copy is the issued one. Say that, and
name the residual check as a test-time check (the client matrix) and a later human comparison of the stored copy. Split
B3 in the record: the server-side half (deterministic, LLM-free derivation, an id, a hash, the issued copy; testable)
from the presentation half (unaltered presentation; not guaranteeable over plain MCP).
Add to the named refusals and tests: replay, stale hash (already partly there), and a Confirm from an agent that the
user did not designate by an input that the user's designation step set.

#### P3 (blocking): R4 lets a non-Lean component write a status-like value and does not name who computes "unconfirmed" (lines 102-110)
R4 says any timeout, crash or malformed reply "reads *unknown*". Someone produces that value: if Rust or the worker
writes `unknown`, it writes a member of the status set, which is what the next clause forbids ("may not default").
Likewise "an unconfirmed claim reads as unconfirmed whatever Lean proved" (R-42, B4): the validation status is a label
component (B13), computed from Lean and the record. If Rust decides "no Confirm found, so unconfirmed", Rust defaults.
Change: (a) the typed output has a variant outside the status set (`no_result` with a cause: timeout, crash, malformed)
that the transport produces and nothing may render as a status, as "not proved" or as "failed"; the surface shows only
"no result, cause"; (b) the validation status is computed by the Lean library from the record, and Rust reads it; (c)
add to the negative tests at lines 107-109: aggregation up the levels never drops a floor item (B13: a planted
`partial def`, `implemented_by` and `extern` declaration beneath a component each appear in its label), and a record
that cannot be parsed yields `no_result`, never "unconfirmed" and never "confirmed".

#### P4 (blocking): LD3 does not say a plain-YAML Confirm has no provenance, and the parse is a second authority (lines 140-154)
`record/` is a file in the user's repository that anyone with write access, including a drafting agent acting on the
client side, can edit. B5 says no other party issues a Confirm; B13 computes validation status from the record. Plain
YAML carries no signature. The record must state: `verify` can re-derive the reflection and detect a Confirm whose hash
does not match (tamper of content), but cannot detect a hand-written Confirm whose fields are consistent; the residual
is git history and the user's review of the diff. Second: R-18 has `verify` run with Lean and Lake alone, so a Lean
reader parses the YAML while the tests use PyYAML. YAML differences between readers (duplicate keys, anchors, tags,
implicit types such as `no` or `1e3`) change a validation status silently. Decide a restricted subset and test it.
Change to R6: add `R-18` and `B13` to `traces_to`; the record names the subset; the planted cases include a duplicate
key (PyYAML's safe loader keeps the last one), an anchor and alias, an implicit-typed agent name, and a Confirm file
whose reflection hash does not match; the doc's "Does not guarantee" holds the forged-but-consistent case.
"an anchor-bearing blob" (line 151) is unclear: say "an anchor, a tag or a duplicate key".

#### P5 (blocking): the manifest's B8 refusal is a declaration check, and nothing says so or tests the rest of B8 (lines 155-173, 318)
The planted manifests (an `axiom` entry, a hook named `skip_confirm`) show that the schema rejects two declarations.
A module adds trust only through what it does: its Lean definitions (B8: checked like any other, "never adds an
`axiom`") and its hooks' effects. A manifest that declares nothing unusual can still point at a Lean file with
`axiom`, `sorry`, `implemented_by`, `extern` or `partial def`. Gaps to close:
1. The module's own documents need the LD form: Guarantees, Does not guarantee. The schema guarantees that a manifest
   names no axiom and no skip-Confirm hook. It does not guarantee that the module's Lean has none. That is caught by
   LD1's audit over the module's declarations, and the manifest doc must say so and name the negative test S9's loader
   carries: a module whose Lean holds an `axiom` is loaded and its label shows the floor item (or the load is refused).
2. A module cannot claim a label. Add to R7: the schema has no field for `status`, `label`, `validation_status`, or any
   effect on them, and the planted set gains a manifest with each of those.
3. B8 says reflection entries are deterministic and drafter context is guidance only. Add planted manifests: a
   reflection hook declaring a network or model dependency; an experiment-check hook declaring a verdict that feeds a
   status (B1: Python never asserts).
4. The schema must refuse the axiom and skip-Confirm names at any depth, not only at the top level
   (`additionalProperties: false` or `unevaluatedProperties: false` throughout): plant one nested entry.
5. Lifecycle step "load" has a namespace check: a module's Lean may not redefine or shadow a core or Mathlib name, or
   change notation that the core's reflection relies on. Without it a module can change what `=` or a cast means
   without an axiom. Add the row and a planted case to the contract's negative tests.
6. `verified_by` for "a module that fails to load leaves the core unchanged" (lines 162-163) checks only that a
   lifecycle row has a failure mode. That is documentation, and the scope should say the behaviour is tested by S9 and
   WP7, not here.

#### P6 (note): the boundaries list and the trust-reviewer line disagree, and two boundaries are missing (lines 7, 233, 339, 102-104, 210-213)
Line 7 and line 339 say B1 to B5, B8, B11, B13. Line 233 adds B12 (correct: LD3). B7 is missing (LD1's Lean library
extracts and formats with Lean metaprograms, which B7 allows, and must wrap Lean's own audit and not build a checker:
say so in LD1's Decision). B10 is missing (R10's vocabulary check). Make the three lists equal.

#### P7 (note): fakes and the adapter tests (lines 190-207, 35, 315)
The contracts carry fakes (a fake Lean emitter). Add to R9 and to LD1's negative tests: a fake's verdict is test input;
no contract test with a fake is evidence that a status came from Lean, and each status-bearing interface has an adapter
test against the real tool in the image. The REPL and Lean Beam adapter tests must include a planted declaration that
uses `sorry` and one with a user `axiom`, so that a change in the pinned tool's message format that turns either into a
"clean" result makes the test fail (the drift that the adapter test exists to catch).

#### P8 (note): a stale pointer to the rendering check (lines 129-130, 301-303)
The LD2 residual check is "the client matrix's rendering check, S0/WP7". WP7's own scope (decided by the ACE) moves
that check to S0/WP7b. Name S0/WP7b, and say that until it runs, the LD2 view-integrity rows read "not measured".

#### P9 (note): the vendor-name list in the test (lines 214-217)
The test that searches for vendor names keeps the list "in the test". Confirm that a test file under `tests/` is not a
product document under the rule (it names vendors by necessity), and say which file holds the list, so that the search
does not match itself.

### The checks

1. Truth and status only from Lean: the scope writes no code and asserts nothing mathematical. LD1 is the decision that
   gives status to one Lean library. Gap: P3 (who writes `unknown` and `unconfirmed`), P2 (a Confirm pinned to an id and
   hash still asserts nothing about meaning, which the record must say), P5 (a module cannot claim a label: not yet a
   requirement).
2. Boundaries: B1, B2, B3, B4, B5, B8, B11, B12, B13 named. B3 and B5: stated guarantees are correct but incomplete
   (P2); no negative test can fail (P1). B8: two planted manifests, but only the declaration half (P5). B13: the
   floor-item negative test is missing (P3). B7 and B10 not named (P6).
3. Overstatement: "a Confirm pinned to the reflection id and artefact hash" is described correctly as a server record
   check, and R5 (lines 126-130) says the view half is not guaranteed. What is missing is the caller-identity gap
   (P2.1), the designation gap (P2.2) and the wording at lines 138-139 that glassbox "detects" a client that alters a
   reflection.
4. Spike rules: not applicable (T3, no code). The scope cites WP7 for the residual check; it does not cite WP7 as
   evidence for a guarantee. Good. Fix the name (P8).
5. Module hook and manifest: cannot widen trust at the declaration level; P5 gives the remainder.
6. Lean's tools: wrapped, not built (non-goals, line 37; the library is S2's). Mathlib is not built (nothing is
   built). Say B7 (P6).
7. Planted failures: R1, R2, R3, R6, R7, R8, R9 each name planted cases. R4 and R5 do not (P1). R6's planted case is
   too narrow (P4). R7's are too few (P5).
8. Hygiene: pass. A search found no absolute home path, no personal name and no vendor name in the scope. The
   `docs/users.md` item numbers are not personal. P9 only asks about the test's own list.

### Limits
- I read the scope and the documents it cites. I did not run `tests/design` (it does not exist yet), the records tool
  or any Lean.
- I could not check the claim that U1 and U2 test first will fail before U3 to U6; that is the PM's reading at unit
  review.
- "Not checked": whether `docs/users.md` section 8 item numbers in R1 (line 58) match the mission's phase-1 list; that
  is the architecture reviewer's.
- I did not check the eight-interface list against the mission's text, or the 90-pair count, beyond their arithmetic
  (10 x 9 = 90).

---

## Trust review 2 of the S0/WP4a scope of work (T3), after the revision

- Scope: S0/WP4a (decomposition, capability map, LD1 to LD3, module manifest)
- Draft: `ops/work-packages/S0/WP4a-scope-of-work.md`, branch `S0-scope-WP4a`, head `974ba63`. Line numbers are the file's at that commit.
- Date: 2026-12-31. Role: trust reviewer, second pass. Read-only; nothing run against Lean or the design tests (they do not exist yet).
- Read: the first review, trust-reviewer role file, AGENTS.md, PROTOCOL section 6, interpretation-loop section 5 (B1 to B13), glossary floor entry.

### Verdict: push back (1 blocking, 5 notes). P1 to P5 and notes P6 to P9 are resolved except as item 1 says.

### Push-backs

#### 1 (blocking): `no_result` has rules but no titled negative test, and its producer is ambiguous (lines 107-116, 119-126)
The requirement text (107-112) says `no_result` is never rendered as a status, "not proved" or "failed", and that an unparseable record yields `no_result`, never unconfirmed or confirmed. The list of negative tests the record must carry (112-116) does not include either. The form test checks titles (line 122), and the planted LD1 set (123-125) has "no `no_result` variant" but nothing for a contract that lets it render as a status. The two rules are exactly the P3 gap, and the contracts (S0/WPn+1a) will only carry tests the record titles.
Also, 107-108 says the transport produces `no_result`, but 111-112 has an unparseable record yield it; the record is parsed by the Lean library (R6, lines 172-173), so it is the library or the transport, and the text does not say which. Rust deciding a reply is "malformed" (107) is validation of typed output, which is not "parsing as text" (105), but the record should say so.
Fix: add two titled negative tests to 112-116: "no_result is never rendered as a status, as not proved or as failed" and "an unparseable record yields no_result, never unconfirmed or confirmed"; name who emits `no_result` for an unparseable record; add a planted LD1 that lets `no_result` render as "failed" or "unconfirmed".

#### 2 (note): floor-item negative test is narrower than the floor (lines 114-115)
The glossary's floor includes `opaque` and `native_decide` besides `partial def`, `implemented_by`, `extern` (and `sorry`, axioms, visible to `#print axioms`). The planted trio is a minimum; say "each kind of floor item in the glossary" or add `opaque`, `native_decide`, `sorry`, a user `axiom`.

#### 3 (note): LD2's form tests are keyword tests and can be evaded (lines 156-160)
The phrase list ("displayed", "shown", "read by", "rendered") and the word "detects" are passed by "presented", "flags", "notices". Line 160 says the tests prove form and the reviewer proves content, which is the honest position. Also "detects" may not appear under a client-alteration item at all (156), but line 147 itself uses "detects nothing"; the LD2 text will have to say "cannot see". Say so in the requirement so the test author does not encode the negation as a failure.

#### 4 (note): LD3's strict loader does not refuse implicit typing as written (lines 182-187)
The strict loader is listed as refusing "duplicate keys, anchors, aliases and tags" (183), but the planted `no` agent name (187) must also be refused. Add implicit typing to the loader's list, or name the separate check.

#### 5 (note): two planted items are tested against declarations, not behaviour (lines 215-218)
"a declared Lean file path naming a core or Mathlib namespace it would shadow" tests only a declared path. Real shadowing is in the module's Lean and is refused at load by S9's namespace check (206-208). The record already says the schema guarantees the declaration only (203), so this is not an overstatement; keep the namespace-check negative test titled in the manifest record. Closure of free-keyed maps (pinned dependencies) cannot ban a key like `axiom` without also banning a package of that name: say the name refusal applies to hook and field names only.

#### 6 (note): skeleton and future-test wording (lines 150, 188-189, 205-209, 263)
No change needed for trust: what S7, S8, S9 and the adapter tests will test is stated as a test the contract carries, not as done; a skeleton result is a finding, never acceptance evidence (150, 360, 444). Keep "S9's loader contract test, not here" (208-209).

### The checks

1. Resolution of the first review
   - P1: resolved. Planted LD1 documents at 122-125 (empty Does not guarantee, missing negative-test title, Rust writes `unknown`, no `no_result`); planted LD2 at 156-160 (client phrase, item in both lists, no residual check, no caller identity, "detects"); definition of good enough (415) says form versus content. Residual: item 1 above.
   - P2: resolved. Caller identity (142-144), designation provenance (144-145), relay (145-146), replay and stale hash and earlier revision as refusals (134-136), B3 split (136-138); "detects nothing at run time" (146-148); residual checks at 148-150 name WP7b and "not measured". Five gaps counted at 155. No overstated "detects" remains.
   - P3: mostly resolved. `no_result` outside the status set (107-109); no Rust or worker status write (109-110); the library computes unconfirmed (110-112); floor-item test (114-115). Gaps: item 1 and item 2.
   - P4: resolved. Restricted subset with duplicate-key, anchor, alias, tag, implicit-type refusal required of both readers (172-175); provenance stated honestly (175-178); planted cases (185-188); forged-but-consistent in Does not guarantee (184); R-18 in traces_to (180). Honest that the Lean reader's test is S7's and S8's (188-189). (B13 is not an R-id; not needed.) Residual: item 4.
   - P5: resolved. Closed at every depth (199-202) with a nested `axiom` plant (215); status, label and validation status fields (216); network and model dependency, verdict-feeding check (216-217); schema guarantees declarations only (202-205); Lean `axiom` negative test and namespace check (205-208); failure-to-load is S9's test (208-209). Residual: item 5.
   - P6: resolved, boundary lists equal at 7, 291, 397 (B1 to B5, B7, B8, B10 to B13); B7 in LD1 (105-106).
   - P7: resolved (116, 246-251, 259-261): fake is test input; adapter test against the real tool with planted `sorry` and `axiom`.
   - P8: resolved (148-149, 360, 444): S0/WP7b named, "not measured".
   - P9: resolved by removing the list (273-275): design documents and tests say only "the client matrix". A grep of the scope found no vendor name.
2. New text cannot widen trust, except item 1: `no_result` is outside the status set and is never to read as a status (107-109); no claim that a fake's verdict is evidence (116, 247). Not claimed as done: the Lean-side reader (188-189), S9's tests (205-209), S7 and S8 contracts, WP7b (148-149). The designation step (136) is referenced and its provenance gap named (144-145).
3. Skeleton results: findings, never acceptance evidence (150, 360, 444). Pass.
4. Hygiene: a search for home paths, personal names and vendor or tool names found none. `docs/users.md` item numbers are not personal. Pass.

### Limits
- I read the scope text and the reference documents only. I did not check that the planted-test approach will be implementable (the schema's `unevaluatedProperties` needs draft 2020-12 in jsonschema; the test-engineer should confirm), or any Lean behaviour.
- I did not recheck the architecture reviewer's items (matrix N, plan purpose) beyond what bears on trust.
- Not checked: whether a pinned dependency map's key refusals (item 5) conflict with the schema's actual shape, which does not exist yet.

---

## Trust review 3 of the S0/WP4a scope of work (T3), narrow re-read of R4 and LD1

- Scope: S0/WP4a R4 and LD1 only (status and labels from the Lean library's typed output; Rust and worker relay; `no_result`; floor items; titled negative tests; planted LD1 fixtures; any text naming a producer of `no_result` or `unconfirmed`)
- Draft: `ops/work-packages/S0/WP4a-scope-of-work.md`, branch `S0-scope-WP4a`, head `622e13a`. Line numbers are the file's at that commit.
- Date: 2026-12-31. Role: trust reviewer, third pass. Read-only; nothing run against Lean.

### Verdict: PASS (0 blocking, 3 notes)

### Notes (non-blocking)
1. Lines 107-110 vs 115: "malformed reply" has two possible emitters as worded. Line 110 lets Rust emit `no_result` for a malformed reply; line 108 lets the Lean library emit it for "a reply or record it cannot parse". The library cannot fail to parse its own output, so "reply" there is unclear (a reply from Lean's subprocess?). Fix: say which reply each emitter meets (library: the record and Lean-side inputs; Rust: the library's reply failing the schema). Not a hole, since either producer is outside the status set.
2. Lines 109-111 (the Rust validation line). Not a hole: `no_result` is outside the status set, and nothing may render it as a status (111). Rust can at worst withhold a valid status (availability, not a false status), so it cannot decide a status. Two things the record should add so that stays true: the schema Rust checks against is the library's own (not one Rust owns or narrows), and a negative test title "on a schema failure Rust emits only `no_result`, never a status, a partial status or `unknown`, and never for a reply that passes the schema". Line 112 (never writes `unknown` or any status) covers the first half in principle; no fixture plants the second half.
3. Lines 131-133: the planted fixtures are form tests; how "lets `no_result` render as failed" is detected is not stated (keyword list or title check). Same class as the LD2 note of pass 2 (keyword tests can be evaded); the verified_by already says the trust reviewer's reading proves content (line 133-134), so it is honest. Suggest the test author keep the phrase list in the test, as LD2 does.

### Checks
1. Pass-2 blocking item resolved.
   - The two titled tests exist at lines 121-122 ("no_result is never rendered as a status, as not proved or as failed"; "an unparseable record yields no_result, never unconfirmed or confirmed"). They sit in the list the contracts must carry (116-123), and the verified_by requires the negative tests "by their stated titles" (129).
   - Producer named: transport for timeout or crash (108); Lean library for what it cannot parse (108, 115); unparseable record is the library's, only relayed by the transport (114-116); Rust may schema-validate and emit for a malformed reply, named as validating typed output, not parsing text (109-111). Consistent apart from note 1. A search found no other line naming a producer of `no_result` or `unconfirmed`; the other mentions (line 136 onwards, the summary row) only say "who says unknown or unconfirmed" as a question for the record.
   - `unconfirmed` producer: the Lean library only; Rust reads it (113-115).
2. Planted LD1 fixtures (line 131-133). The three that bear on this re-read are well defined and each would be red if the guarantee broke: an LD1 letting `no_result` render as "failed" or "unconfirmed"; an LD1 naming the transport as emitter for an unparseable record; an LD1 with no `no_result` variant. The others (empty Does not guarantee, missing title, Rust writes `unknown` or computes unconfirmed) are unchanged from pass 2. Gap: note 2, no fixture for Rust emitting a status on a schema failure beyond the `unknown` case.
3. Pass-2 notes.
   - Note 2 (floor kinds): resolved, line 119-120 lists `sorry`, user `axiom`, `partial def`, `implemented_by`, `extern`, `opaque`, `native_decide`, "each kind of floor item in the glossary".
   - Note 3 (LD2 keyword tests): resolved, line 162-163 states the record says "cannot see" and a test must not fail on it; the form-versus-content split is kept (167-168).
   - Note 4 (implicit typing): resolved, lines 181 and 190 (strict loader refuses implicit typing) and 194 (planted `no`).
   - Note 5 (declaration vs behaviour; key refusal): resolved, line 207 (refusal of names such as `axiom` applies to hook and field names only), 225 (`lean_namespace` pattern field, declaration only, S9's namespace check titled), 215.
   - Note 6: no change needed; still holds.
4. Diff d545339 to 622e13a. Nothing widens trust. Changes: R3's `validated_by` now says "WP4a-R4" (an id fix); R8 matrix wording and a `phase` field for the mutual-consumption test (stricter, not looser); R9 manifest `lean_namespace` field (tightens a declaration check; the record still says it tests the declaration only); R10 grep is now run with a planted vendor name in a scratch copy, nothing committed (stricter); critical-path estimate and U2's test list reworded; the WP4c outline (a later package, not in this scope's requirements). The R4 text itself is unchanged in this span.
5. Hygiene: a search of the whole file for home paths and personal names found none. No vendor name seen in the R4 and LD1 region.

### Limits
- I read the scope text only; no Lean behaviour, and the design tests do not exist yet, so I did not check that the fixtures can be detected by the test that is described.
- Outside R4 and LD1 I read only what the diff and the pass-2 notes required (LD2, LD3 and manifest lines cited above); I did not re-review them in full.
- I did not recheck the architecture notes beyond the diff.

The three notes of this third pass were folded into the scope by its writer afterwards (R4 and LD1, wording and one titled test); the final head carries them.
