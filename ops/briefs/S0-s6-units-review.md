# Review: S0 section-6 units (A: role-file line, B: rules into AGENTS.md)

- Reviewed after the merge, for the record. The units were merged to dev before this review. Nothing here was a gate.
- Date: 2026-12-31. Reviewer role: reviewer (fresh; did not build either unit). Read-only; scratch copies only, in a scratch directory outside the repository (one `git archive` directory per commit).
- Unit A: tests-first f5ab393, fix 8f8f6ad, merged by c3ac0dc (parents f01fc0c, 8f8f6ad). Call: register entry 3eea71f.
- Unit B: tests-first e4ff213, fix bab2776, merged by 47edfc0 (parents 504785d, bab2776). Call: register entry a8642ae.
- Later commit seen: 43b7661 (test that AGENTS.md item 2 points at item 3). Not reviewed in depth.

## Verdicts
- A: PASS (two observations, no push-back).
- B: PASS WITH PUSH-BACKS (2 stale references the move left behind, plus 1 record note). No defect in the move itself.

## Unit A

### Check 1: exactly what the call says
- `git diff --name-only f01fc0c c3ac0dc` lists 26 files: 24 `.claude/agents/*.md`, `ops/logs/register.jsonl` (1 line, the 3eea71f call) and `org/tools/tests/rolefiles/test_rolefiles.py` (73 new lines).
- Each of the 24 role files differs from its parent only by two added lines: the line "Before acting, read org/PROTOCOL.md section 6 (every agent)." and one blank line after it. I ran `diff` file by file. The only hunk in every file is `7a8,9` (pm.md: `6a7,8`, because it has no `tools:` line). There are no other hunks and no edited lines.
- The line sits as the first line of the body, straight after the closing `---` of the frontmatter.
- The stat says 2 insertions per file, and the call says "one line at the top of its body". The extra blank line is the separator, so it matches.
- Coverage: 24 files in `.claude/agents/` at f01fc0c, 24 at c3ac0dc, 24 at the current tip. The listings are identical, so none was missed and none has been added since.

### Check 2: blast zone
- Three paths, all named in the call: `.claude/agents/`, the register line, and a test under `org/tools/tests`.
- The call's evidence also names AGENTS.md and org/PROTOCOL.md, but the unit did not edit them. That is consistent.
- Nothing else was touched. The register diff is one added line, no edits to earlier lines.

### Check 3: tests bite (`UV_PYTHON_PREFERENCE=only-managed uv run pytest org/tools/tests/rolefiles -q`, exit codes captured)
- At f5ab393 (tests first): exit 1, 24 failed, 4 passed.
- At 8f8f6ad (fix): exit 0, 28 passed.
- At c3ac0dc (merge): exit 0, 28 passed.
- Planted defect 1, line removed from scout.md in a copy of 8f8f6ad: exit 1, 1 failed (`test_role_file_opens_with_the_line[scout.md]`).
- Planted defect 2, one word altered in pm.md ("read" to "skim"): exit 1, 1 failed (`[pm.md]`).
- The test globs `*.md`, so a future role file without the line would also fail. I read this in the code (line 47) and did not plant it.

### Check 4: gates at c3ac0dc
- `ruff check org/tools`: exit 0, "All checks passed!".
- `ruff format --check org/tools`: exit 0, "84 files already formatted".
- `uv run org/tools/records.py check`: exit 0, "0 finding(s)". It warned "history-unavailable org: rule-change checks not run", because a `git archive` copy has no git history. That is a limit: the rule-change part of the check was not run at c3ac0dc.

### Check 5: hygiene
- No model vendor, model name, personal path, email or AI-attribution line in the added text. The only hits were `.claude` paths, which are directory names. The commit messages have no attribution.

### Observations (no push-back)
- 1. The phase-0 rule-change table (`ops/briefs/phase-0-rule-changes.md` row 13a) says there is no fresh review in the worklog for this unit (register-audit IN-ACE-48). This review is that review, after the merge.
- 2. The line now points at a section that is a one-line pointer (see B). The ACE's second call (a8642ae) says probes showed role-file pointers do not make agents open files. So line A is harmless but indirect. That is a design point for the ACE, not a defect against the call.

## Unit B

### Check 1: exactly what the call says
- Word-for-word move.
  - Old `org/PROTOCOL.md` section 6 body (504785d, lines 169 to 182): 203 whitespace tokens, of which 9 are bullet dashes. That is 194 words.
  - New AGENTS.md item 3 body (47edfc0, lines 19 to 33, from "Every agent, whatever its role:" to the last bullet): the same 203 tokens in the same order. `diff` of the token lists: IDENTICAL, no changed word. The differences are line wrapping and a 3-space indent.
  - The 194 is confirmed. The call says "207 words", which is not what the text measures.
- Item 3 also has a lead-in that was not in section 6: "**The rules that bind every agent** (what was section 6 of `org/PROTOCOL.md`, which now points here; a § number in them is a section of `org/PROTOCOL.md`)." That is 32 new words. They are an explanatory addition, not a rule, but they are not "verbatim" and the call does not mention them. See push-back 3.
- AGENTS.md diff (504785d to 47edfc0): the old item 3 heading "3. **Rules that bind everything.**" became "4. **Rules that bind everything.**". The item 3 text above is inserted. Nothing else changed. (Item 2 still said "org/PROTOCOL.md section 6" at this commit. 43b7661 later fixed it to "item 3".)
- PROTOCOL.md diff: the 14-line rule block is replaced by one line, "The rules that bind every agent are in `AGENTS.md`, which every agent receives; they are not copied here.", under the unchanged heading "## 6. Every agent". No other hunk.
- `diff -r` of the two trees: AGENTS.md, PROTOCOL.md, `register.jsonl` and the new test directory `org/tools/tests/rules_s6/` differ, and nothing else.

### Check 2: blast zone
- The four files match the call and rule-change row 13b: AGENTS.md, org/PROTOCOL.md, the rules test, and 1 register line.
- The call's own evidence lists `.claude/agents/` (touched by A, not B).

### References to "section 6" after the move
- Role files (24): each says "`org/PROTOCOL.md` §6 (every agent)" in its Read line, and now also the A line. Both resolve to the heading plus the pointer, which then leads to AGENTS.md. They work, with one hop.
- `org/README.md:42` says "`PROTOCOL.md` §6" as the reading for a unit agent or reviewer. It resolves to the pointer, not to the rules. Stale wording. See push-back 1.
- `org/PROTOCOL.md:6` says "Every agent reads the parts that apply to it before working here (§6 says which)." Section 6 no longer says which. The "sections its role's definition names" rule is now in AGENTS.md. See push-back 2.
- Other hits for "§6" or "section 6" in `docs/` and `org/SCOPES.md` are sections of other documents (`users.md` §6 and so on), and are unaffected. The hits in `ops/consultations/vsm-review.md` cite PROTOCOL §6 for escalation and reporting. They are historical consultation text, which is fine.

### Check 3: tests bite (`org/tools/tests/rules_s6`)
- At e4ff213 (tests first): exit 1, 3 failed, 1 passed.
- At bab2776 (fix): exit 0, 4 passed.
- At 47edfc0 (merge): exit 0, 4 passed.
- Planted defect 1, "never to the chief engineer" changed to "never to the chief" in AGENTS.md item 3: exit 1, 2 failed (`test_agents_md_holds_every_bullet_verbatim`, `test_rule_list_has_the_original_word_count`).
- Planted defect 2, the pointer line deleted from PROTOCOL.md: exit 1, 1 failed (`test_protocol_section_6_points_to_agents_md_without_a_copy`).

### Check 4: gates at 47edfc0
- `ruff check org/tools`: exit 0, "All checks passed!".
- `ruff format --check org/tools`: exit 0, "85 files already formatted".
- `uv run org/tools/records.py check`: exit 0, "0 finding(s)". The same history-unavailable limit applies as for A.

### Check 5: hygiene
- No vendor name, personal path, email or attribution in the added text or commit messages. The product-document rule holds.

### Push-backs
1. `org/README.md:42` sends unit agents and reviewers to "`PROTOCOL.md` §6" for the rules. After the move it should name AGENTS.md item 3. It is a reading-order row, not a rule, and it resolves with a hop, so it is low risk.
2. `org/PROTOCOL.md:6` says "(§6 says which)". Section 6 now holds only the pointer, so the parenthesis is wrong. It should say "AGENTS.md item 3 says which".
3. Record hygiene. The a8642ae call says 207 words. The text measures 194 words (203 tokens counting the 9 dashes). The lead-in added to item 3 (32 words) is not mentioned in the call or in the rule-change row. No rule is added or changed, so this is a wording correction for the register or the row, not a reason to revert.

## Full suite, once, at the tip
- `uv run pytest org/tools/tests -q` in a `git archive` copy of origin/dev (the ref read c309ac0 at the start and 5300f4a at the end; it moved during the review, and I did not record which one the archive was taken from): 1 failed, 1512 passed in 401.98 s, exit 1.
- The one failure is `org/tools/tests/history/test_rulechange.py::test_this_test_module_never_touches_the_real_history`. An earlier `-x` run stopped on a `git rev-parse HEAD` returning 128, so the failures are git-dependent. It failed because the copy is not a git repository. I take that to be an artefact of the copy, and I did not run it in a real checkout.

## Limits
- All runs were in `git archive` copies with no git history. The rule-change part of `records.py check` and the git-dependent test were not exercised.
- The chosen files and commits are limited to those named in the brief. I did not review 43b7661 and 8138713 in depth.
- The review is after the merge and cannot affect the merge gate. Whether the 3 probe results recorded in WP1a R4 are true was not re-run: it needs a fresh session.
- No commits, pushes, appends or sessions were made.

## Addendum (delivery PM, 2026-12-31)

The one failure in the reviewer's full-suite run, test_this_test_module_never_touches_the_real_history, is a scratch artifact: `git archive` leaves no `.git`. Rerun in a real checkout at the dev tip after 5300f4a: `UV_PYTHON_PREFERENCE=only-managed uv run pytest org/tools/tests/history/test_rulechange.py -q` gave 28 passed. The review came after both merges; the reviewer's push-backs on unit B (the 32-word lead-in the register call does not mention, the 194-word count against the call's 207, and the stale references at org/README.md:42 and org/PROTOCOL.md:6) are the ACE's to rule on.
