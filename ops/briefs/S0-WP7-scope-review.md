# Specialist review of the scope of S0/WP7

Commissioned by S0's delivery PM for the ACE's approval. Two specialists read the scope in three passes each; the reports are reproduced in order. The earlier passes were returned to the writer and fixed; the last pass of each is the verdict that counts, with its notes folded in afterwards.

---

## Architecture review of the scope of S0/WP7 (draft)

- Scope: S0/WP7, the walking skeleton and its performance benchmark (T1 spike); plan.yaml: WP7 est 21, new S0/WP7b, edits to WPn+1a and WPn+1b
- Branch: S0-scope-WP7, head 69b1c08 (base: dev at a471acd)
- Files read: ops/work-packages/S0/WP7-scope-of-work.md, ops/work-packages/S0/plan.yaml (diff against origin/dev)
- Date: 2026-12-31
- Role: architecture reviewer, for the office of the ACE (read-only; nothing committed, appended or pushed)

### Verdict: RETURN (5 blocking push-backs, each an edit to text or a blast zone; 7 notes)

The split into WP7 and WP7b is sound, the plan has no cycle, every trace exists, the points add up, and the spike rules and hard limits are kept. The blocking items are the dependency argument's two gaps (who checks a decision of S0/WP4b that lands after WP7, and where the checker lives), a start rule that contradicts the package's own dependency, and blast zones that are stated disjoint but are not.

### Push-backs

1. **blocking.** WP7-scope-of-work.md:342 and :364 (U1) against the front matter `depends_on: [S0/WP4a]` (:282) and plan.yaml (WP7 depends on S0/WP4a): U1 "starts when the in-flight limit of 2 gives S0 a slot and the ACE has approved this scope" and its dependency cell is "a free in-flight slot and the ACE's approval", while the same bullet says "there is no earlier start" and the next says the half-skeleton starts after WP4a. A package whose dependency is not accepted does not start (org/PROTOCOL.md, the `depends_on` paragraph at line 86); a unit cannot start before it. Rule broken: SCOPES §4 (no contradiction). Fix: either give U1 the dependency S0/WP4a like U2 and U3 (the plan and the front matter then hold), or, if the ACE wants the pinned image early, move U1's image work into a separate package and say so; strike "the ACE decided there is no earlier start" if it is the opposite of what U1's row does.
2. **blocking.** WP7-scope-of-work.md:204-220 (R10) and :330-334: the argument is "WP7 checks the decisions of WP4a and WP4b that exist; the contract packages add rows for their contracts and are not accepted without them". It leaves one class unchecked: a decision of S0/WP4b that lands after WP7 is accepted (WP7 does not depend on WP4b, and WP4b is provisional until WP7 reports). R10 only rows "each of S0/WP4b's decisions that has landed", so a later one gets no row and no owner; it is not a contract, so the ACE's decision for WPn+1a/b does not reach it. Rule broken: SCOPES §2 rule 2 and §1 "sum to the whole". Fix: add to the recorded requirement on S0/WPn+1a and WPn+1b (and in their plan purposes) that each also adds a row for every S0/WP4b decision its contracts rest on that has no row when it starts, or state that S0/WP4b adds its own rows and is not accepted without them (WP4b's plan entry then carries it).
3. **blocking.** WP7-scope-of-work.md:211 (R10) and :330-334, :255-256: two problems with the same file. (a) `the skeleton-checks file` is in WP7's blast zone and both WPn+1a and WPn+1b add rows to it; both depend on the same packages, so they can be in flight together, and SCOPES §2 rule 4 says no two packages in flight share a file. (b) The only check of the file's form is `spikes/walking-skeleton/checks/check_checks.py` (:214), which WPn+1a/b would have to run from outside the spike, but R11 (:231-233) says no file under `spikes/walking-skeleton/` is referenced from outside it, and the code is throwaway. So the condition "not accepted without their rows" has no check the contract packages can run that is allowed to exist. Fix: (a) one file per package under docs/design/ (skeleton-checks.yaml for WP7's rows, skeleton-checks-<package>.yaml for each contract package), or a section per package with a named keeper; (b) add `the skeleton-checks schema` to WP7's deliverables and blast zone, have check_checks.py validate WP7's file against it, and state the contract packages' condition as "validates against the schema and every contract they write has a row", a check that lives in docs/design or tests/design, not in the spike.
4. **blocking.** WP7-scope-of-work.md:69-74 (R2), :89-93 (R3), :364-366 (U2, U3): the scope does not say which runtime hosts the REPL pool. R2 has a Python worker "drive the REPL pool"; U3 (lean-engineer) owns `pool/**` with no language; the capability line (:261) puts "the REPL pool and Lean Beam driving" under S2, whose mission entry is "the Lean runtime and its Rust drivers", and docs/users.md §8 item 1 (settled by the owner, revisited only by the parity study) has the Rust runtime drive Lean directly, with Python drivers as references. If the pool is Python, the skeleton tests a different architecture from the one the logical decisions and S0/WP4b's transport assume (what crosses the Rust-Python transport differs), and the findings on transport and pool keys would not transfer. Fix: state in R2, R3 and the units table that the pool is in Rust (U3's code then belongs in the server crate, so its blast zone changes) or, if Python, state that this is a deliberate departure from item 1 and S2's description, the reason, and which LD or decision it tests.
5. **blocking.** WP7-scope-of-work.md:357-359, :364-371 (the units table): "Blast zones are disjoint inside `spikes/walking-skeleton/`" is not true of three places. (a) `run.sh` is in U1's zone (env-check) but every later unit adds a step (smoke, pool, smoke-faults, real-claim, module, session-git, confirm, two-sessions, bench, checks), and no other unit lists it. (b) U2 owns `server/**`, which contains U5's `server/sessions/**`. (c) the checks named in the units' own requirements, `run.sh checks no-status-parse` (R2, :81), `no-model` (R4), and `findings-cite` are in U8's `checks/**` although U2, U4 and the others need them to show a failing-then-passing test first, and U8 depends on all of U2 to U7. Rules broken: SCOPES §2 rule 4 (no two units share a file; units' zones inside the package's) and PROTOCOL §6 (test first). Fix: make `run.sh` a dispatcher that runs `steps/<name>.sh`, each step file in its owning unit's zone; carve `server/sessions/**` out of U2's `server/**`; give each unit the check for its own requirement (for example `checks/no_status_parse.*` in U2's zone), leaving to U8 only `check_checks.py`, hygiene and findings-cite.

### Notes (not blocking)

- N1. Size. 19 points by units (est 21) for one spike with a time box of 4 hours (limits `spike_hours`) is three boxes of 4 hours by the scope's own statement (:312-315). The half-skeleton gives S0/WP4b its "first measured facts" (G1), but WP4b can only read them from the log after the whole package is accepted. Consider splitting along the three boxes (half-skeleton; widened slice; benchmark and checks) so WP4b has a clean dependency; the ACE has set est 21 and that is within the cap, so this is a note.
- N2. Window claim (:336-352). The chain (WP4a, about 9 hours; WP7 about 12 hours) fits before 2027-01-04T01:00Z on the units' own arithmetic (19 x 0.5 = 9.5 hours of work, 12 on the critical path), and every unit is S0's own, so no subsystem PM is needed. But the in-flight limit (2 per subsystem) is shared with the standing S0/WP5 (recurring) and the drafted S0/WP3, and with S0/WP4b, which also wants the slot WP4a frees; the Risks line (:437) counts only WP4a, WP4b and WP7b. Name WP5 and WP3 and say which of WP4b and WP7 goes first; either order works with the rows (WP4b first gives WP7 more rows to check).
- N3. Capabilities (:259-267) omit S8: R6's re-check of the fetched tree with Lean and Lake alone is S8's capability ("verify", the re-check of a commit). Add `{capability: the re-check of a commit (prototype only), owner: S8}`. The other names and owners match mission.yaml (S1 the MCP surface; S2 the REPL pool and Beam; S5 reflection; S6 the Python worker; S7 session branches and Confirm records; S9 the module contract).
- N4. R9's trace to R-37 (:195) is thin: the benchmark queries Lean Beam once, but R-37 is parity with lean-lsp-mcp. Trace R9 to R-14 and R-26 (or S0/WP4b's decision) and drop R-37, or say which sentence of R-37 the Beam query serves.
- N5. Pins (hard limits): R1 pins the base image by digest, the Lean toolchain and the Mathlib revision, and Mathlib arrives by cache in a named volume with no `lake build`; good. The Rust toolchain version is pinned in the defaults (:444) but uv and rustup/elan installers are not; add "each fetched installer by version and hash, in the image's manifest" to R1's env-check, so that "the image is pinned" covers what the image downloads.
- N6. R10's `check_checks.py` asks for "every landed WP4b decision" to have a row (:214) but gives no list of what has landed; name the source (the decisions in S0/WP4b's delivery record or a list in the checker's own input) so that the exit code is reproducible.
- N7. "the ACE decided" phrases (:321, :330, :461) record the answers of the first draft; fine, but the section "Open decisions: None" should also say that the plan.yaml changes (WP7 est 21, WP7b, WPn+1a/b purposes and WPn+1b's new dependency on WP7b) are the whole set, which they are per my diff.

### Checks, by check

| # | Question | Result |
|---|---|---|
| 1 | Sound decomposition and split; no cycle or dangling id (script `dag.py` in a scratch dir, `UV_PYTHON_PREFERENCE=only-managed uv run --with pyyaml dag.py <plan>`) | branch plan.yaml: 29 packages, 0 duplicates, 0 dangling, 0 cycles, exit 0. Merged with the WP4a branch's plan (WP4c added): 30 packages, exit 0. New edges: WP7b depends on WP7; WPn+1b also depends on WP7b (and on WP7, WP19, WP4b); WPn+1a is unchanged in edges. Nothing depends on WPn+1a/b except WPn+2 (and WP4c in the other branch), so WP7 never consumes their contracts (rule 3). |
| 2 | Traces exist; checks are checkable | script `tr.py`: 12 requirements, every traces_to id found in org/missions/1/mission.yaml (R-1 R-2 R-4 R-10 R-11 R-13 R-14 R-16 R-17 R-18 R-21 R-22 R-24 R-26 R-34 R-37 R-42, MG1 to MG7), every goal served, every requirement has verified_by and validated_by; exit 0. Verified_by are `run.sh <step>` exit codes with planted failures (tag-only FROM, killed worker, non-JSON reply, `axiom` entry, `x / 0`); validated_by are readings by named reviewers with yes/no questions (R7's three). R-37 is weakly traced (note N4). |
| 3 | Capability names, owners, contract pairs | see N3 (S8 missing). WP7 consumes and provides no contract (`contracts_consumed: []`, `contracts_provided: []`), correct for a spike (it checks decisions of S0/WP4a, whose ids D6 (`module-manifest.schema.yaml`) and the LD names it cites exist in the WP4a scope). R5's planted names (`axiom`, `skip_confirm`) and R7's four refusals match WP4a R7 and R5 exactly. The pool-runtime question is push-back 4. |
| 4 | Points; estimate; window | team 5 + 9 + 3 + 2 = 19 = units (2+3+2+3+2+2+3+2); no unit over 3; 19 is est 21 on the scale, at the cap; est 21 in plan.yaml (from 13) is honest (the plan's 13 lacked a test for each part of the widened slice and the reviews); WP7b est 5 = U9 3 + U10 2. The scope states that raising U7 to 4 at planning would make the total 20, still under the cap (:377). Window: note N2. |
| 5 | Blast radius; rule files; shared files | only `spikes/walking-skeleton/**` and two docs under docs/design; no org/ rule file (the capability-map schema is WP4a's, not this package's); `shared_file_requests` complete for WP7 itself (no dependency added to the root workspace; CI untouched). Overlaps and the shared rows file: push-backs 3 and 5. |
| 6 | Dependency argument; spike rules; hard limits | the argument is stated as a requirement on S0/WPn+1a and WPn+1b in the scope (:330-334) and in both plan purposes, and WP7 never consumes their contracts; sound except for the gaps in push-backs 2 and 3. Spike rules hold: all code under spikes/walking-skeleton/ with its own Cargo.lock, pyproject.toml and uv.lock; throwaway marking at the top of every file; the log is the deliverable; no import into src/ (R11 check); the T1 content (question, calls, time box) is present (:309-315). Hard limits: Mathlib only by cache, never built on the host or in the image layers (R1 check greps for `lake build` and `git clone`); base image by digest (env-check refuses a tag-only FROM); linux/arm64 first (uname recorded); all Python through `UV_PYTHON_PREFERENCE=only-managed uv run` (R11 check); the host builds nothing; containers `glassbox-` and removed; 8 GB, no swap, checked by `run.sh bench` exit. |
| 7 | Hygiene | grep for home paths, personal names, AI attribution: none (the only hits for "/Users" pattern were `docs/users.md`). The scope (an org document) names the clients in U9 (:417); the product documents it asks for say "the client matrix" (:453). The deliverables under docs/design name no vendor (R11 check). |
| 8 | `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check` on a detached worktree of 69b1c08 | exit 0 ("checked: 0 finding(s), 82 superseded") |

Factoring rules (SCOPES §2), one by one: 1 one owner (pass: every capability is named "prototype only, never kept", with no second kept implementation; but see push-back 4); 2 contract before code (pass: D-13 is the stated exception, R-22; this spike builds no contract); 3 one way (pass: WP7 depends on WP4a only; WPn+1a/b and WP7b depend on WP7); 4 small blast radius (fail in part: push-backs 3 and 5); 5 shared files (pass for WP7 itself); 6 split by type (pass: the client check and Loogle moved to T1 WP7b, contracts stay T3); 7 (none written); 8 no thrash signal.

### Limits (org/PROTOCOL.md §11 and AGENTS.md item 3)

- Nothing was built or run: the skeleton, the image and Mathlib were not touched; no host Python (only `uv run`); no secret or private path written in this report.
- Not verified by me (the scope also says so, :465-468): the base image digest, the Rust and MCP SDK versions, the cache's availability for the pinned Mathlib on linux/arm64, that the host holds an 8 GB container with Beam and the pool, and the window's token budget.
- Scratch worktrees under the review's scratch directory were removed after the checks.

---

## Architecture review, second pass, of the scope of S0/WP7 (walking skeleton spike)

- Scope: S0/WP7 (U1-U7, 18 points, est 21), with the proposed S0/WP7c (13) and S0/WP7b (5)
- Branch: S0-scope-WP7, head bf68e8d (first draft 1f0bc95, second 69b1c08, third 2155057)
- Files read: ops/work-packages/S0/WP7-scope-of-work.md (line numbers below are its lines), plan.yaml diff against origin/dev, org/SCOPES.md, org/schemas/work-package-scope.schema.yaml and _defs, the first review
- Date: 2026-12-31
- Role: architecture reviewer for the office of the ACE; read-only

### Verdict: RETURN (3 blocking push-backs, 7 notes). The first review's five items are resolved in the text, except that two of the fixes created a new defect each (B1, B2). The split is arithmetically sound and the plan graph is clean.

### 1. The earlier push-backs

| Earlier item | Result | Where |
|---|---|---|
| 1 start rule vs depends_on | Resolved. "Nothing starts before S0/WP4a is accepted ... U1 included" (:294-296); U1's dependency cell is S0/WP4a (:318); front matter and plan agree (:234). | :294, :318 |
| 2 WP4b decision landing after WP7 | Resolved in text: S0/WP4b adds a row for each of its later decisions, and each contract package for any WP4b decision it rests on that has none (:152-155); WP4b's plan purpose carries it (plan diff). Gap in N1. | :152-155 |
| 3 rows file, schema, checker | Mostly resolved: one file per package (:149-150), schema D5 and checker D6 kept under docs/design/skeleton-checks/ (:47-49, :164-165), not in the spike. But see B1. | :47-49, :158 |
| 4 REPL pool runtime | Resolved: Rust, stated in G1 (:12), R2 (:74), R3 (:96), capability line (:214), U3 (:320) and the risk line (:437). | |
| 5 disjoint zones | Partly resolved: dispatcher plus `<dir>/steps/<step>.sh` (:311-314); `server/**` no longer holds sessions (sessions moved to WP7c's own directory); each requirement's check sits in its unit's directory (:318-324). Two defects remain: B2, B3. | :311-324 |

### 2. Push-backs

**B1. blocking.** :158 (R5 verified_by): `check_rows.py docs/design/skeleton-checks/*.yaml` passes the schema file (D5) and `landed.yaml` to a rows-file validator. `skeleton-checks.schema.yaml` is not a rows file and `landed.yaml` has no stated form, so the command as written cannot exit 0, or validates two files against a schema they are not written to. The form and owner of `landed.yaml` (:141, :207) are also undefined: no schema, no check that it lists what S0/WP4b has delivered, although `walking-skeleton.yaml`'s completeness is measured against it (:161). Rule: SCOPES section 1 (checkable), section 4 (no contradiction). Fix: name the rows files (`walking-skeleton.yaml`, `walking-skeleton-c.yaml`, `<package>.yaml`) by a pattern that excludes `landed.yaml` and the schema (for example rows files in a `rows/` subfolder, or a `*.rows.yaml` suffix), and give `landed.yaml` a short schema section and a planted failing case.

**B2. blocking.** :311 and :324 (dispatcher). `run.sh` is owned by U7, which depends on U2 to U6 and is the last unit, yet every unit must show its step failing first (:310) and U1 to U6 run through `run.sh <step>`. The dispatcher cannot exist before the units that need it, so the units' order has a cycle in fact (U1 needs U7's run.sh, U7 needs U1). Rules: SCOPES section 2 rule 3 in spirit, PROTOCOL section 6 (test first). Fix: give `run.sh` (the dispatcher only) to U1, the first unit, and keep to U7 only the `all` step, `hygiene` and `findings-cite`; or state that each unit runs its step file directly and the dispatcher is a convenience added last.

**B3. blocking.** :324 against :203-209 and :367. U7's zone `docs/design/skeleton-checks/**` is a glob wider than the package's blast radius, which lists four files in that folder, and it covers the rows files of S0/WP7c (`walking-skeleton-c.yaml`, :367), S0/WPn+1a/b and S0/WP4b, which are other packages' files. A unit's zone must lie inside its package's (SCOPES section 2, contain down; rule 4). Also the "five files named in the blast radius" are listed in that radius as five paths including `skeleton-findings.md`, which is a different count from the four in the folder. Fix: replace the glob by the four named files in U7's zone (and state who edits which; the researcher holds all four).

### 3. Notes (not blocking)

- N1. Completeness of later rows. The check "every decision in `landed.yaml` has a row" runs only on `walking-skeleton.yaml` (:161). For WP4b decisions landing later, nothing checks that the row exists: the contract packages' condition (:153-154) has no command. Add a `check_rows.py` mode, `--landed <file>`, that the contract packages run against their own file, and put the "still has none" clause into the plan purposes of S0/WPn+1a and WPn+1b (their purposes carry only their own contracts; the clause about S0/WP4b decisions is only in the scope's R5, :153).
- N2. The LD2 rule "no `holds` while S0/WP7b has not run" (:147, :163) needs an input that says whether WP7b has run; none is named. Name it (for example, the existence of a log entry in the WP7b log), or drop the planted case.
- N3. Stale wording after the rulings recorded at :465. :275-276 ("Proposed here, for the ACE"), :282-286 ("should depend ... is the PM's or the ACE's to add"; "If the ACE refuses S0/WP7c, the units move back") and :364-366 ("proposed", "The ACE may approve this split") are out of date against :465 and plan.yaml (WP12 already depends on S0/WP7c; WP7c state proposed). Also WP7's plan purpose still lists the client check and Loogle before the split sentence; the reader meets both.
- N4. The moved requirements (:379-414). Dropped from the second draft (69b1c08, R5 to R9): all five `validated_by` entries (the Confirm's three yes/no questions for the trust reviewer; the session contract's fit for S7; the session lease from two sessions; the module manifest's fit; the benchmark's one-line answers), the result-file names (`results/two-sessions.json`, `results/bench.json` with its fields), "two MCP client connections interleaved", and the log of the lease each session needed. The schema requires `validated_by` for each requirement (_defs `trace`: required). All the verified_by content, the six refusals and the planted hostile client are kept or strengthened; the dropped R-37 trace is deliberate (:414). Fix: carry the five `validated_by` texts over, so the WP7c writer cannot lose them (this is near blocking; I leave it a note only because the scope of WP7c is written later).
- N5. WP7c's zones live inside WP7's `spikes/walking-skeleton/**`, and U11 is "in the Rust server" (:372) whose crate is U2's `server/**`; WP7c must say it edits `server/` (a path dependency or a feature), `LOG.md` and the `all` step, all WP7-owned files. Sequential (WP7c depends on WP7), so rule 4 holds, but the WP7c scope should list them, and the hygiene check's "inside the blast zone" should name both packages' zones.
- N6. Where the Lean manifest lives (R1 "pinned in the spike's own manifest", R6 "its own Lean manifest") is not assigned to a unit's zone; U4 and U6 each hold a Lean directory and U1 holds `image/**`. Name the owner (U1) and have U4 and U6 depend on it by path. Likewise R6 says "its own Cargo.lock" but U2 and U3 are separate crates with no shared workspace (:313): say the server's lock is the one.
- N7. Window. The critical path is said to be about 11 hours (:303-304); the stated arithmetic is 9 hours of work; fine. The slots are named (WP5, WP3, WP4b, :297-300). No issue.

### 4. Checks

**(2) The split.**
- Points: U1-U7 = 2+3+2+3+3+2+3 = 18 (:326); front matter team 5+7+3+3 = 18 with 7 units (:227-230); WP7c = 3+3+2+1+3+1 (rows) = 13; WP7b = 3+2 = 5; total 36 (:459, :461). Correct.
- Scale (1, 2, 3, 5, 8, 13, 21): est 21, 13, 5 all on it; 21 is at the cap, not over; the text says so (:279-280, :328: a U2 raise gives 19, still under). The 31-point figure is the pre-split sum 18+13 (:275) and is correct. No stale figure found: "24", "19 by units, est 21" and "21 in the first draft" are gone; the first draft's 12-hour path is now about 11 (:304).
- Lost or moved: goals G3 (widening) split, G5 renumbered G4 (:28-32); first-draft R5 to R9 became WP7c's five bullets (N4); R10 became R5, R11 R6, R12 R7, and R8's earlier R-numbers renumbered. Nothing dropped but the validated_by texts and the result-file names (N4).

**(3) Plan graph.** Script `dag.py` in the scratch directory (pyyaml; `gate:` tokens, which the plan uses for two entries, are not package ids; `S0/WP11..n` is the plan's range token and counted as the plan's own convention, as in the first review).

| Input | Result | Exit |
|---|---|---|
| branch plan.yaml | 30 packages, 0 duplicate, 0 dangling, 0 cycle | 0 |
| merged with the WP4a branch's plan (S0-scope-WP4a) | 31 packages, ok | 0 |
| merged with the branch S0-scope-WP16's plan (WP20) | 31 packages, ok | 0 |
| all three merged | 32 packages, ok | 0 |

New edges: WP7b -> WP7; WP7c -> WP7; WP12 -> WP7, WP7c; WPn+1a -> WP7, WP7c; WPn+1b -> WP7, WP7b, WP7c. Nothing WP7, WP7b or WP7c depends on consumes their contracts; rule 3 holds. est values in the plan: WP7 21, WP7b 5, WP7c 13.

**(4) records check.** `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check` in a detached scratch worktree of the branch head: "checked: 0 finding(s), 82 superseded", exit 0. The worktree was removed and is not listed.

**(5) Hygiene.** No home path, personal name or vendor attribution in the scope. The clients named (:420) are the ones R-36 names, allowed in a scope; the design documents it asks for say only "the client matrix" (:177, :455). "his yes" (:420) refers to the chief engineer's role without a name. The `check_rows.py` note (:223) that PyYAML and jsonschema come from the records tool's workspace member is true (org/tools/pyproject.toml).

**Factoring rules, one by one (SCOPES section 2):** 1 one owner: pass (every capability "prototype only", owner named; S8's re-check is in WP7c's list, not here, so nothing here touches it); 2 contract before code: pass (D-13 and R-22 are the stated exception; no contract built); 3 one way: pass; 4 small blast radius: fail in part (B2, B3, N5); 5 shared files: pass (no root manifest change, :222-225); 6 split by type: pass; 7 and 8: none.

### Limits

- Nothing built or run beyond the two checks above; the image, Mathlib and the dispatcher do not exist yet.
- WP7c's scope is not written, so its factoring, contracts and zone fit were read only from the table here.
- The `S0/WP11..n` range id was not expanded; the merged-plan checks cover only ids present in the three plan files.
- The review wrote no file in the repository; the detached worktree was under the scratch directory and removed.

---

## Architecture review, third pass (narrow), of the scope of S0/WP7

- Scope: S0/WP7 (U1-U7, 18 points, est 21), with S0/WP7c (13) and S0/WP7b (5)
- Branch: S0-scope-WP7, head 6a9f4f8
- Files read: ops/work-packages/S0/WP7-scope-of-work.md (line numbers below are its lines), plan.yaml diff against origin/dev, the second review
- Date: 2026-12-31
- Role: architecture reviewer for the office of the ACE; read-only

### Verdict: PASS. The three blocking items and the notes asked about are resolved; two small notes remain, neither blocking.

### 1. The three blocking items

- B1 (rows files, landed.yaml): resolved. R5 names rows files exactly as `rows/<package>.rows.yaml` (:150, :158); the command globs only `rows/*.rows.yaml`, so neither the schema nor `landed.yaml` is caught. `landed.yaml` has its own schema section and `check_rows.py --landed-form` (:158), a planted malformed case (:163), and a `--landed` mode the contract packages run (:163). WP7's own rows file is `rows/walking-skeleton.rows.yaml` (:140, :205).
- B2 (dispatcher): resolved. `run.sh` is in U1's zone (:319) and stated as owned by U1, the first unit (:310); later units add `<dir>/steps/<step>.sh` in their own directories only (:310-312). U7 keeps `hygiene`, `findings-cite`, `all` (:325).
- B3 (U7 zone): resolved. U7's zone is exact paths (:325): LOG.md, `hygiene/**`, and the four named files in `docs/design/skeleton-checks/` plus `skeleton-findings.md`; it equals the package's blast_zone (:203-208) in the folder. The other rows files are stated to belong to other packages (:327).
- Zones U1-U7 checked by script (`zones3.py`, pairwise prefix overlap over the zones in :319-325, docs paths under `D/`): no overlap, exit 0. Read also: U1 `run.sh`, `image/**`, `lean-project/**`; U2 `server/**`; U3 `pool/**`; U4 `lean-status/**`; U5 `worker/**`; U6 `lean-real/**`; U7 as above. Pairwise disjoint.

### 2. The notes

- N4 (WP7c validated_by): resolved. All five texts are carried (:394, :402, :410, :414, :420), with the result files `results/confirm.json`, `results/two-sessions.json`, `results/bench.json` and its fields, the two interleaved MCP connections and the lease log (:414, :420).
- N3 (stale "proposed"): resolved. "Proposed" no longer appears in the scope text; :271-285 and :367-371 read as approved splits; :471 matches. WP7's plan purpose now has the split sentence and no client check or Loogle in the list. Plan entries still read `state: proposed`, which is the plan's state field (all 28 entries on origin/dev), not wording.
- N2 (input for "WP7b has run"): resolved: the existence of `the client-matrix findings document`, default deny (:148, :163).
- N1, N5, N6: resolved or stated (:153-155, :163; :284-285; :313-315).

### 3. Points, scale, plan graph

- Points: U1-U7 = 2+3+2+3+3+2+3 = 18 (:329); WP7c 3+3+2+1+3+1 = 13 (:373-380); WP7b 3+2 = 5 (:429); 18+13+5 = 36 (:465). Front matter team 5+7+3+3 = 18 with 7 units (:226-229).
- Scale (1, 2, 3, 5, 8, 13, 21): est 21, 13, 5 in the plan diff, all on it.
- Plan graph, script `dag3.py` (git show of each branch's plan.yaml; `gate:` tokens and the range id `S0/WP11..n` are not package ids):
  - S0-scope-WP7 alone: 30 packages, 0 dangling, 0 cycle, exit 0
  - with S0-scope-WP4a: 31, ok
  - with S0-scope-WP16 (WP20): 31, ok
  - all three: 32, ok; exit 0 for the run.

### 4. Records check

`UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check` in a detached scratch worktree of 6a9f4f8: "checked: 0 finding(s), 82 superseded", exit 0. Worktree removed; none listed.

### 5. Hygiene

No absolute home path, personal name or vendor attribution in the scope or the plan diff (grep for home paths, names and vendors found only the client names at :426, which R-36 names and which stay in this organisation scope; "his yes" refers to a role). 

### 6. Notes (not blocking)

- N-a. :310-312, :319. Which directory holds U1's `steps/env-check.sh` is not stated (`image/steps/` or `lean-project/steps/`, both U1's); say `image/steps/` so the dispatcher's glob and U1's zone agree. Same for U7's `all`, `hygiene` and `findings-cite` (`hygiene/steps/`, inside `hygiene/**`). Fix: one sentence.
- N-b. :150, :370. "`rows/<package>.rows.yaml`" against the actual names `walking-skeleton.rows.yaml` and `walking-skeleton-c.rows.yaml`: `<package>` is not the package id. Say "one file per package, named in its scope" so a reader does not expect `S0-WP7.rows.yaml`. The glob is unaffected.

### Limits

- Nothing built beyond the checks above; the image, Mathlib and the dispatcher do not exist yet.
- WP7c's own scope is not written; its zones were read from the table here.
- The range id `S0/WP11..n` was not expanded; merged-plan checks cover ids in the three plan files.
- Script exit 0 for zones3.py and dag3.py; the dispatcher's step-name glob collisions were not exercised (no steps exist).
- No file in the repository was written; the scratch worktree was removed.

---

## Trust review of the S0/WP7 scope of work (T1 spike), at approval

- Scope: S0/WP7, the walking skeleton and its performance benchmark
- Draft: `ops/work-packages/S0/WP7-scope-of-work.md`, branch `S0-scope-WP7`, commit `69b1c08`
- Date: 2026-12-31
- Role: trust reviewer (specialist, B1 to B13). Read-only: nothing was edited, committed or run against the scope.
- Read: the trust-reviewer role file, AGENTS.md, org/PROTOCOL.md sections 6 to 8, org/SCOPES.md, docs/interpretation-loop.md
  sections 4 and 5, docs/tools-inventory.md (the Lean tools), the mission's R-14, R-22, R-36 and R-42, OD-26, OD-27 and
  OD-31, and the S0/WP4a draft. The line numbers below are the scope file's.

### Verdict: push back (9 blocking, 5 notes)

The scope is careful about what it is: throwaway, a log as the deliverable, `not exercised` allowed, no Mathlib build
on the host, Lean's tools wrapped. The problems are where the skeleton would show a trust property "holding" without a
test that could fail. The blocking items are that the status is derived by a component the scope never names (P1), that
nothing plants a `sorry` or an `axiom` (P3), and that the contract-row and acceptance wording would let the throwaway
skeleton stand as evidence for a trust property (P9, P10). Each fix is a small edit.

### Push-backs

#### P1 (blocking): who produces the status is unnamed, and the no-parse check covers only Rust (lines 69-86, 367)
R2 says "Lean's verdict, not the worker's and not the server's, is the status". The worker (Python, U4) drives the REPL
and "returns a typed reply". Unless a Lean-side program emits the typed status, the Python worker builds the status
from the REPL's messages (errors, `sorry` warnings), and that is Python classifying, the thing B1 and LD1 forbid. The
check `run.sh checks no-status-parse` (lines 81-82) greps only "the Rust source", and it is not shown red.
Change: (a) R2 says a Lean-side metaprogram (allowed by B7) or Lean's own output in a fixed typed form emits the status
and its floor items, and the worker and the server only pass it through; (b) extend the no-parse check to the worker,
and add a planted source file that compares or parses a status to show the check red; (c) add a behavioural test that
does not rely on grep: a fake emitter that sends a status value that no component has seen before (for example
`status-xyz`) arrives unchanged at the client, which a component that maps or classifies fails.

#### P2 (blocking): the skeleton itself writes `unknown` (lines 73-74, 79-80)
"A timeout, a worker crash and a malformed reply each read *unknown*". Rust or the worker writes that value, which is
a member of the status vocabulary, so the skeleton does by construction what LD1 says nothing but Lean may do. Use a
value outside the status set (`no_result`, with a cause) that no surface renders as a status, as "not proved" or as
"failed", and test each of the three faults and a fourth planted case, a reply of the wrong shape with a valid status
word in it, against that. The finding records whether WP4a's LD1 has the same variant (P3 of the WP4a review).

#### P3 (blocking): nothing plants a `sorry`, an `axiom` or `native_decide`, so "Lean's verdict" can be "proved" for a claim that rests on nothing (lines 69-86, 121-136; boundaries line 258)
B1 (modelling assumptions are hypotheses, never `axiom`s) and B13 (a label includes what `#print axioms` misses:
`implemented_by`, `extern`, `partial def`) are the reasons the audit exists. The scope says Lean's audit is wrapped
(line 40) but no requirement runs it, and B13 is not in the boundary list. If status is read from "no errors" alone, a
claim with `sorry`, a user `axiom foo : False`, a `native_decide`, or a `partial def` in its dependencies reads as
`proved`.
Change: add B13 (and B2, the client model drafts the claim) to line 258; add to R2 a planted set: a claim using `sorry`,
one with a user `axiom`, one using `native_decide`, one resting on a `partial def` or `implemented_by` definition. Each
must not read as plain `proved` and must show its floor item. If the skeleton will not run Lean's audit, R2 says so and
the findings record the LD1 row as `not exercised` for the audit half.

#### P4 (blocking): a stale reply can be read as the answer to the next call (lines 89-102)
R3 kills the process group on timeout and respawns, and cancels a call in flight. The known failure of such a
transport is a late reply to call N being taken as the reply to call N+1, which gives a status to the wrong claim.
Add to R3's `verified_by` a planted case: a REPL or worker that answers a timed-out or cancelled request after the
next request started. The client must never receive that answer for the new call (request ids must match), and the
run records `no_result` or the correct answer, never the stale one.

#### P5 (blocking): the Confirm and the module hook live in one process, and only one surface is checked for "unconfirmed" (lines 153-170, 367; B5, B8, B11)
1. Who records. U4 (line 367) puts "the Confirm tool and its four refusals" in the Python worker, the same process
   that hosts the stub module hook (R5). B5 has the orchestration runtime record the Confirm unaltered, and B8 says a
   module never bypasses Confirm. If module code runs where the Confirm is recorded, the skeleton cannot show that a
   module cannot record or skip one. R7 must say which component checks the hash and records, and R5 or R7 must plant
   a module hook that calls the Confirm recorder, or writes a validated state, and is refused.
2. Every surface. R7's "every report the skeleton produces shows unconfirmed" (lines 159-160) is checked on one report
   (line 164-165). The skeleton has the smoke reply (R2), the real-claim reply (R4), the fetched tree's re-check
   output (R6) and both sessions' replies (R8). R-42's own check reads every surface. Require the check to walk every
   tool reply and the re-check output for a proved-but-unconfirmed claim, with a planted surface that omits the field
   to show it red.
3. Designation. Over plain MCP the set of designated agents arrives on the same channel as the Confirm. State how the
   skeleton designates (a start-up parameter, a tool), that the refusal "agent not designated" shows only that the
   named agent is in the set, and record as `not exercised`: who set the set, and who called `confirm`.
4. A hostile client. The record byte-identity check (line 165-166) compares the stored copy with what the test's MCP
   client received. That shows only that the server stored what it issued. Add a planted client that alters the
   reflection's text before "showing" it and then calls `confirm` with the true id and hash. The expected result is
   that the server accepts (nothing at run time detects the alteration), and the finding says so. That is the honest
   statement of LD2's residual check and it prevents a later reader taking the stored-copy check as view integrity.
5. Replay. A Confirm that cites a reflection id issued to another session, and a second Confirm for the same id, are
   each a named refusal (or a named recorded outcome) in R7 and R8.

#### P6 (blocking): two sessions on one header can mix environments, and no planted case shows it (lines 171-185)
R8 says the pool serves both sessions "without their environments mixing" but the checks are a Confirm absent from
the other session and a killed worker. The trust failure is in the REPL environment: a declaration made in session A
(a `theorem` with `sorry`, or an `axiom`) becomes visible in session B's proof and B's status is `proved` on A's
assumption. Add: A declares `axiom a : False` and a lemma; B refers to both and must get an unknown-identifier error;
B's status for a claim that uses the name must not be `proved`. Also a session's Confirm, reflection ids and branch
must not be usable from the other (P5.5).

#### P7 (blocking): R5's B8 checks are at the manifest only (lines 121-136)
The two planted manifests (`axiom` entry, `skip_confirm` hook) show that WP4a's schema rejects two declarations. B8 is
also about the module's Lean: "its Lean is checked like any other" and "never adds an axiom". The stub's Lean file
(line 123) is where an axiom would be. Add a planted module whose manifest is valid and whose Lean file contains an
`axiom`, and one with a `sorry`; each must reach the label as a floor item (or the load is refused). Add a planted hook
that tries at run time to write a status or to record a Confirm (P5.1). If the skeleton cannot run these, R5's
findings say `not exercised` for the runtime half of B8 and the row must not read `holds` for "a module cannot
widen trust". Also require that a reflection entry from a module carries the module's name and version in the
reflection, so a reader can tell core entries from module ones; the check is that the entry appears labelled.

#### P8 (blocking): R6's re-check is compared with a record that nobody tampers with (lines 139-152)
The fetched tree reproduces "the recorded status". The risk in B13 and B12 is the reverse: a record, or a file in the
fetched tree, that says something Lean does not. Add planted cases: (a) a fetched tree in which the recorded status
was changed by hand must be shown as a mismatch against the re-check and the label takes Lean's; (b) a hand-written
Confirm in `record/` whose reflection hash does not match the re-derived reflection leaves the validation status
unconfirmed; (c) a hand-written Confirm that is consistent with the reflection is accepted, and the finding records
that the skeleton cannot detect it (`not exercised` for provenance; see the LD3 review).

#### P9 (blocking): the contract packages are gated on the skeleton's rows, which makes the throwaway stand as acceptance evidence (lines 330-334, 211)
"Each contract package ... adds its own rows to `skeleton-checks.yaml` and is not accepted without them." The rows
record what a throwaway skeleton did. Acceptance of a trust contract (status, Confirm, manifest) must rest on that
contract's own negative tests against its fake and its adapter test against the real tool. Change: the rows are
consistency checks and never evidence that a trust property holds in the product; say in R10 that a contract's
acceptance cites its own tests, and add to `check_checks.py` that each row has a field `scope: throwaway-skeleton`.
R-22 in the mission says the same.

#### P10 (blocking): `holds`, and the goal's binary wording (lines 25-29, 208-211, 213-217)
1. G3 says each row "holds, or is contradicted". R10 has three verdicts, with `not exercised`. The spike rule is that
   `not exercised` is a finding and is never reported as `holds`. Rewrite G3 to say so.
2. `check_checks.py` checks only the form (four fields, a verdict in the list, `contradicted` cites a log entry, the
   version starts `0.`). Add: a `holds` row names the `run.sh` step and a results file that exists and was written in
   this run; a `not exercised` row names the reason; a row for LD2's view-integrity half cannot read `holds` while the
   rendering check (S0/WP7b) has not run, and the check fails on such a file (plant one). Server-side LD2 rows (refusals
   of unknown id, hash mismatch, not designated, commit) may read `holds` for this run only.
3. The rule for every row that concerns B3 (presented unaltered), B5 (who called), B8 (runtime) and B13 (floor items
   beyond what was planted): `holds` only for cases that were planted.

#### P11 (note): R4's reflection checks can pass with a reflection that omits things (lines 103-120)
The checks are that the reflection lists "at least one cast", is byte-identical across two runs, runs with no network,
and flags `x / 0`. A reflection that omits a second cast or the quantifier order passes. Add planted claims: two casts
where one is implicit; a swapped quantifier order; a real power; the expected reflection lists every one, and a
reflection built from the source text (not the elaborated artefact) differs when the same term is written with an
explicit cast and with an implicit coercion (the artefact is the same, so the reflection must be). Determinism: add a
run in a fresh process and after another claim, not just two runs. `checks no-model` is a grep for a model client and
should itself be shown red on a planted worker that imports one. B9 (reflection and projection are separate
components): the one worker both drives projection input and writes the reflection; the findings record that B9 is not
exercised, or the two are separate modules.

#### P12 (note): R1 and R11's checks are planted for one sub-check only (lines 59-63, 230-235, 426)
`env-check` is shown red for a tag-only `FROM`. The same command also promises: no `lake build` of Mathlib, no host
build, `glassbox-` names, removal after each run. Plant one more failure for the Mathlib source build and one for a
host Lean or Rust build. R11 lists the checks for home paths and vendor names but not for personal names, and the
Risks section (line 426) says every file begins "throwaway" with no check that does it; add both.

#### P13 (note): boundary list (lines 7, 258, 390)
Add B2, B9 (P11), B13 (P3) and B6 (the worker is the runtime where reflected objects can be used; the check that a
reflected value does not feed back into a proof other than through a new expression is `not exercised`, say so). B12
is named and handled by R6.

#### P14 (note): two unverified tool references (lines 443, 448)
"`lean-beam serve`" is not the name that `docs/tools-inventory.md` gives (`lean-beam`, `lean-beam-mcp`,
`beam-daemon`); confirm the command at U1 and log it. "A Mathlib revision ... the one `lean-toolchain` names" (line
443): `lean-toolchain` names the Lean version, and the Mathlib revision is the one that matches it; reword. The
repository's `lean-toolchain` does say v4.37.0, so the version itself is right.

### The checks

1. Truth and status only from Lean: stated in R2 and R7, but not structurally enforced (P1, P2, P3). Rust, the stub
   and the skeleton set no label in the text, and the skeleton asserts no mathematics; those are the intentions the
   fixes make testable.
2. Boundaries: B1, B3, B4, B5, B7, B8, B11, B12 named correctly. B3: the server side is tested, the presentation half
   is correctly left to S0/WP7b, but the stored-copy check must not read as view integrity (P5.4). B5: designation and
   caller identity are not tested (P5.3). B8: manifest only (P7). B11: one process holds both Confirm and module (P5.1).
   B13 and B2, and B6, B9 are missing or unexercised (P3, P11, P13).
3. Confirm and pinning: described as a server record check, not overstated in R7. The findings sentence at line
   169-170 ("what the skeleton could not guarantee over plain MCP") is the right instruction; P5 names what to find.
4. Spike rules: throwaway, its own pins, `not exercised` allowed in R10 and in the Risks. Fails at lines 330-334 (P9)
   and G3 (P10).
5. Module hook and manifest: the manifest cannot widen trust at the declaration level; the module's Lean and the
   runtime are untested (P7, P5.1).
6. Lean's own tools: wrapped (non-goal, line 40; Beam "wrapped, not patched", line 448; `git` wrapped, R6). Mathlib:
   cache only, not on the host, not in image layers, and checked by grep (P12 for the planted case). Pass.
7. Planted failures: shown red for a tag-only `FROM` (R1), three faults and a text claim (R2), `x / 0` (R4), two
   manifests (R5), a planted file for the checks (R10). Missing: P1 to P8, P10, P11, P12.
8. Hygiene: pass. A search found no absolute home path and no personal name. Line 417 (U9, a unit moved to S0/WP7b)
   names the clients of the client matrix; R-36 names them, so it is allowed. Line 453 keeps the documents to "the
   client matrix".

### Limits
- Read the scope and the documents it cites. I did not run `run.sh` (it does not exist yet), Docker, Lean or the
  records tool, and I did not check the Debian digest, the Rust MCP SDK, or the cache's availability on linux/arm64
  (the scope says it did not either).
- I cannot judge the 8 GB figure or the tolerances (25 percent, 50 percent); they are defaults and their reading is the
  architecture reviewer's.
- Where I say "planted" I mean a case that must fail the check as written; I did not build any.

---

## Trust review 2 of the S0/WP7 scope (T1 spike), after the fold-in and the split

- Scope: S0/WP7, branch S0-scope-WP7, head bf68e8d. Line numbers are the scope file's at that head.
- Earlier review: WP7-trust-review.md (P1 to P10 blocking, P11 to P14 notes).
- Date: 2026-12-31. Role: trust reviewer (second pass). Read-only; nothing edited, committed or run.
- Read: trust-reviewer role file, AGENTS.md item 3, org/PROTOCOL.md section 6, docs/interpretation-loop.md B-table (B2, B3, B4, B9, B11), the scope, the earlier review.

### Verdict: push back, 1 blocking, 6 notes

Every earlier item is resolved in the text, and the split loses no trust case. One blocking item: the rows rule still requires WP7 to hold rows for decisions whose tests moved to WP7c (B1 below).

### Push-backs

#### B1 (blocking): WP7's rows file must carry LD2, LD3 and the manifest, but the tests for them moved (lines 138-141, 150-151, 161)
R5 lists LD1, LD2, LD3, the module manifest and the external-interface list as rows in `walking-skeleton.yaml`, and the check
fails a file missing "every LD" (line 161). Lines 150-151 give the Confirm, module, session and benchmark rows to S0/WP7c.
WP7 has no Confirm, no session and no module (non-goal line 37), so its LD2, LD3 and manifest rows can only be
`not exercised`, but nothing says so. As written the PM must either invent a `holds` row WP7 cannot back or fail the checker.
Fix: R5 states that in `walking-skeleton.yaml` the LD2 (Confirm half), LD3 and manifest rows read `not exercised (moved to
S0/WP7c)`, and that WP7 claims only LD1 and the reflection half of LD2's view. Plant a file whose LD3 row reads `holds` in WP7's
file.

#### N1 (note): "a view-integrity row cannot read holds before S0/WP7b has run" has no stated oracle (lines 147-148, 163-164)
The planted file says "while S0/WP7b has not run", but the checker has nothing to read that says so. Fix: default deny. The
row fails unless a named file (S0/WP7b's accepted findings) exists; say which.

#### N2 (note): a `holds` row is checked for fields, not for existence (lines 159-161)
Only a `contradicted` row must cite a log entry that exists. A `holds` row should too (the entry exists, its command equals the
row's command, the exit status is 0). Otherwise a fabricated `holds` row passes. Fix: extend the check and plant one.

#### N3 (note): "no surface renders `no_result` as a status" is checked at one place (lines 98-100, 108-109)
`run.sh faults` checks each fault gives `no_result` and no status. It does not check that the surfaces that show a reply show
`no_result` as neither proved, failed, nor unknown. Fix: add that to `faults` (the client's reply text) and plant a renderer that
maps it. Also say that the wrong-shape check (line 99) is structural only and never reads the status value, or it contradicts
the passthrough rule at lines 77-78 and the `status-xyz` test.

#### N4 (note): `partial def` and `implemented_by` are not in `#print axioms` (lines 80-81, 76-77)
B13 exists because the audit misses them. R2 says the floor item is "what Lean gives". The emitter needs a further Lean-side
check (a metaprogram, allowed by B7) and the findings must say what it had to add beyond Lean's own audit (line 92 half covers
it). Fix: R2 says the emitter includes that check, and the `partial def` plant fails if the emitter only runs `#print axioms`.

#### N5 (note): boundaries claimed but not fully tested in WP7 (lines 7, 121-122, 211, 340-341)
B9: the separation is required (line 121, U5 line 322) but no step checks it (P11 note only half taken). B3: WP7 tests
derivation from the artefact; "reaches the agent unaltered" is tested only for the status and floor item (`status-xyz`), not
for the reflection. Fix: add the reflection text to the passthrough test, or say B3's unaltered half is not exercised here; add
a check that the reflection module imports nothing from projection.

#### N6 (note): stale and overlapping wording after the split
- Line 275 says S0/WP7c is "Proposed here, for the ACE", line 364 "proposed", line 465 and the head commit say approved. Make one.
- U7's `docs/design/skeleton-checks/**` (line 324) overlaps WP7c's `walking-skeleton-c.yaml` (line 367). Name the five files.
- `landed.yaml` is in the blast zone (line 207) but not a deliverable (lines 44-49).
- U9's `the client-matrix findings document` (line 420) must not name clients, if design documents say only "the client matrix"
  (line 455). That is WP7b's to fix; flagged so it is not lost.
- The moved WP7c requirements (lines 379-414) carry step names and expected results but no `verified_by` with exit statuses;
  WP7c's scope must add them.

### The checks

1. Earlier items, resolved at:
   - P1 (status only from a named Lean-side emitter; pass-through): lines 76-78, 86-90, U2 and U4 (319, 321). No-parse check covers Rust, worker and glue with a planted file in each of three languages (line 87-88) plus the behavioural `passthrough` with `status-xyz` (88-90). Resolved.
   - P2 (`no_result`, never `unknown`): lines 98-100, 108-109, 111-112. Four faults including the wrong-shape reply with a valid word. Resolved; N3 for the rendering half.
   - P3 (sorry, axiom, native_decide, partial def; B13): lines 79-81, 85-86, 211. B2 and B13 named. Resolved; N4.
   - P4 (request ids, late reply): lines 100-102, 108-109. Resolved.
   - P5 (Confirm recorder apart from the module; every surface; designation; hostile client; replay): moved, lines 381-390 (recorder in the Rust server, six refusals, walk, start-up parameter, hostile client, id-replay), 396 (hook in a different process). The walk over WP7's own replies: lines 131-132. Resolved in the moved text.
   - P6 (session mixing): lines 405-408, including the same header and the unknown-identifier case. Resolved.
   - P7 (B8 at load and call): lines 391-397. Resolved, including the labelled module entry and "not exercised" for the rest.
   - P8 (tamper, hand-written Confirm): lines 398-404, all three cases with provenance `not exercised`. Resolved.
   - P9 (rows not acceptance evidence; scope field): lines 26-27, 36, 143, 148-149, 159, 162-163, 167-168, 256-258, 433. Resolved.
   - P10 (three verdicts; `holds` needs planted case, command, date, exit status; `not exercised` needs a reason; LD2 view row; B3, B5, B8, B13 rows): lines 24-27, 143-148, 159-164. Resolved; N1 and N2 for the checker's teeth.
   - P11 to P14: R4 lines 121-135 (casts, quantifier order, power, `x / 0`, explicit/implicit twin, fresh process, planted `no-model`, B6 `not exercised`); R1 lines 66-67 (four plants); R6 lines 184-185 (personal-name plant, notice plant); boundaries line 211; Beam name and toolchain wording lines 59-60, 452, 447. Resolved; B9 test N5.
2. The split: every trust case has an owner. Confirm, hostile client, designation, replay, module at load and call, tamper, session mixing, the benchmark are in U11 to U15 and the requirements (lines 372-414). Units and boundaries named there (B5, B11, B8, B12, B13). The non-goal (line 37), definition of good enough (357-358), and the dependency and fallback text (282-286) carry the owner and the way back if WP7c is refused. WP7 alone tests LD1, reflection derivation, fault safety, late replies, floor items and the unconfirmed walk over its replies, and claims nothing about Confirm, modules or sessions (line 121 "No Confirm exists in this package"). Boundary claims beyond that: N5. Row ownership: B1.
3. Widening: no new text lets a row read `holds` early. Rows stay findings (lines 26-27, 148-149), LD2's view row is barred until WP7b (147-148; N1), module and tamper rows `holds` only for planted cases (396-397, 146-147). No new text grants authority to Rust or Python.
4. Spike rules: throwaway notice, blast zone, own pins (line 172-178); Mathlib by cache only and never on the host or in layers (53-58); image by digest, installers by hash (53-57, 447-448); uv-only Python (183-184, 158); the checker is a kept design document, not spike code (164-165). Pass.
5. Hygiene: a search of the file for home paths and personal names found none. Clients are named only in the organisation scope (lines 420, 455), allowed; the design documents it asks for say "the client matrix" (line 177, 455), with the U9 point in N6.

### Limits
- Read the scope and documents only. I did not run `run.sh` (it does not exist), Docker, Lean or the records tool, and did not check the plan.yaml change or the digests.
- "Planted" means a case that must fail the check as written; none was built.
- WP7c's own scope does not exist yet; what I read of it is the requirements text at lines 364-414.

---

## WP7 trust review, pass 3 (narrow)

- Scope: S0-scope-WP7 head 6a9f4f8, ops/work-packages/S0/WP7-scope-of-work.md (line numbers below are that file at 6a9f4f8). Diff read: bf68e8d..6a9f4f8.
- Earlier: WP7-trust-review.md, WP7-trust-review-2.md.
- Read: trust-reviewer role file, AGENTS.md item 3, org/PROTOCOL.md section 6.

### Verdict: push back, 0 blocking, 1 note

Pass-2 B1 is resolved, five of the six notes are resolved, and the new text widens no trust claim. One note (N5, B3 half) is still open.

### Push-backs

#### N5b (note): B3's "reaches the agent unaltered" half is neither tested for the reflection nor declared not exercised (lines 7, 89-91, 147, 210)
The B9 half of pass-2 N5 is taken (line 122, `run.sh b9-separation`, planted). The B3 half is not. `run.sh passthrough` (lines 89-91) sends
`status-xyz` and a floor item, and nothing about the reflection text. No line says that the server's limit is "it
passes the Lean-side reply unaltered and nothing here checks it for the reflection". Line 7 and line 210 still list B3
as a boundary this package touches, and line 147 lets a B3 row read `holds` for planted cases. Those planted cases can
only be the status and floor item. Fix: add the reflection text to the `passthrough` fake (a planted mutation of the
reflection between worker and client fails the step), or state at R4 that B3's unaltered half for the reflection is
`not exercised` here and is WP7c's, and that a B3 row in WP7's file is limited to status and floor item.

### Checks

1. Pass-2 B1: resolved.
   - Line 147: WP7 claims only LD1 and the reflection half of LD2's view. The LD2 Confirm half, LD3 and the module manifest read
     `not exercised (moved to S0/WP7c)`.
   - Line 163: a planted `holds` LD3 row in this package's file must fail.
   - Lines 147 and 150-151, plus the rows-file line in the WP7c section: S0/WP7c's rows go in their own file,
     `rows/walking-skeleton-c.rows.yaml`.
   - The rows file is D4 (line 47) and is in the blast zone (line 205).
   - Line 161 still requires a row for every LD in WP7's file, and these are `not exercised` rows. That is consistent.
2. The six notes.
   - N1, resolved: line 148 says "default deny" unless `the client-matrix findings document` exists, and names it as WP7b's
     accepted findings. The plant is at line 163. Weak point, not blocking: the oracle is that the file exists, not that it is
     accepted. A later WP7b draft file would satisfy it. The ACE may want "accepted" made checkable, for example by a
     record.
   - N2, resolved: line 160 says a `holds` row's log entry exists in LOG.md with the same command and exit status 0.
     Line 163 plants a different command or a non-zero exit.
   - N3, resolved: line 109 says the client's reply text shows `no_result` as neither proved, failed nor unknown, with a planted
     renderer. Line 109 also says the wrong-shape check is structural only and never reads the status value.
   - N4, resolved: line 78 has the emitter with a Lean-side check for `partial def`, `implemented_by` and `extern`. Line 87 has
     the `partial def` claim fail when the emitter is swapped for an `#print axioms`-only one. Line 322 (U4) carries it.
   - N5, B9 half, resolved: line 122 and line 323 (`b9-separation`, planted).
   - N5, B3 half: open (N5b).
   - N6 was not in the brief's list, so I did not re-audit it. Spot check: line 275's "proposed" is now "approved as a split", the
     WP7c rows file is named once, and D7 is now a deliverable (line 50).
3. Text added since bf68e8d. It does not widen trust, and no trust case is lost.
   - The rows-file renames, the emitter check, `b9-separation`, the checker strengthening and the WP7c exit statuses all add checks.
   - The WP7b sentence that design documents name no client is consistent with R6.
   - The moved WP7c requirements keep their cases (Confirm, hostile client, module, session, tamper, benchmark).
   - Exit statuses were added for them.
4. Private paths and personal names: a search of the whole file for `/Users`, `/home`, and the chief engineer's
   and maintainer's names finds none. The added region has none.

### Limits

- Read-only. I read the scope text and its diff, and ran no checker, because `check_rows.py` does not exist yet.
- I did not re-read units U1 to U15 beyond the lines cited. I did not read WP7c's or WP7b's own scopes, which do not exist yet.
- I did not verify plan.yaml, or that `landed.yaml` and the `--landed` option are designed consistently, which is the architecture reviewer's.

