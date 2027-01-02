# S0/WP24-U5 review (the alarm's inbox item, the closers in help and refusals, the watchdog's pickup)

Two fresh reviews with mutation of branch `S0-WP24-U5`: the unit at 8b7f489 (cut from a2a0ca0) and the fix round 2c5fe65.
The reviewers ran their mutants on copies outside the repository; their replies are summarised here by the delivery PM.

**Which round each fresh reviewer saw: the first reviewer saw 8b7f489; a second, narrow fresh reviewer saw the delta
8b7f489..2c5fe65.** The delivery PM first meant to check the fix round itself; the register refused a `by: PM` line
(`register-pm-tier`: WP24 is T8, and a PM may approve its own T1, T4, T9 and T10 only), and the ACE ruled that on T8 packages a
test-only fix round goes to a narrow fresh reviewer too. So no round of this unit is PM-checked.

## Round 1 (8b7f489): RETURN, behaviour sound, two tests weaker than their names

- Zone: exactly the seven files of the unit; the `org/records.yaml` and `inbox.schema.yaml` hunks are one-line note and
  title-description edits (no field, `required`, enum or rule changed).
- The item: written under the lock after the alarm line; the `origin/dev` read happens before the lock; the whole new
  document is validated against the inbox schema before it is written; six concurrent appends gave unique numbers and one
  duplicate-id refusal that wrote neither an alarm nor an item; a failed item write exits 2 with the alarm kept and the
  message naming the watchdog's backstop; a copy of the real inbox (67 items) took IN-ACE-68 with every earlier byte unchanged.
- Closers: `append --help` reads the closers from the `--root` tree and stays loud when `signals.yaml` is broken; the
  refusals name the closers; no permission widened (only the two message strings changed; `S0-delivery` still cannot close
  an alarm).
- Pickup: `alarm-item-<id>` goes through the same spool and drain as the auditor-exception path; once only; the pile follows
  the trigger's triage; the watchdog stays lock-free and commit-free; the drain assigns the number, so no collision.
- Mutation: 9 of 11 killed in the unit's own tests. **M4** (schema validation dropped before writing) SURVIVED. **M9**
  (pickup fires for an alarm that already has an item) survived the unit's tests and was killed only by older ones, because
  the drain absorbs a spurious request. M11 (both once-only guards removed) is equivalent in bytes (the spool rewrites the
  same-name request in place).
- Clean: `org/tools/tests` 1900 passed, scheduled suite 141 passed, ruff clean, `records.py check` 0 findings.
- Nits: the numbering scan reads plain `- id: IN-ACE-<n>` only; `origin/dev:<path>` is top-relative.
- Carried to the ACE or the PM: the stale header of `ops/inbox/ACE.yaml` and the `signals.yaml` text (landed with the ACE's
  doc call on `ace/wp24-u5-doc-call`), and `writers:` for `ACE.yaml` in `org/records.yaml` (not changed here).

## Round 2 (2c5fe65, on top of 8b7f489): PASS (narrow fresh review of the delta 8b7f489..2c5fe65)

The commit changes `append.py` (docstring only, confirmed with `git diff -w`) and two test files; three files, +30/-1, all in
the unit's seven-file zone. The second reviewer killed M4, M9, and its own mutants (the inbox rewritten before the refusal,
the alarm line lost, the message changed, the age condition dropped, closed alarms not ignored) by named tests; with the
inbox-bytes assertion removed from a test copy the M4 variant that rewrites the inbox passes, so that one line is the only
check that catches it. The spool assertion is the only check that catches M9 (it is redundant for young and closed alarms).
The quoted-id test is not vacuous (it fails if the scan starts seeing quoted ids) and will fail when someone fixes the
numbering, which is the intended signal. The `origin/dev:<path>` top-relative limit is stated and has no test. Clean: wp24
u5 files 16 passed, scheduled suite 141 passed, `org/tools/tests` 1902 passed at `-n 2`, ruff clean, `records.py check` 0
findings. What the round did, from the builder:

- M4 is killed by `test_an_inbox_the_new_item_would_break_is_left_as_it_was`: with an existing item missing `pile`, the
  append exits 2, keeps the alarm line, leaves the inbox bytes unchanged. Shown red against the mutant (`if bad:` replaced
  by `if False:`: `assert 0 == 2`), green on the real code.
- M9 is killed inside the unit: the pickup test now also reads the spool and asserts no `watchdog-entry` request exists for
  the alarm that has an item, the young one or the closed one. Shown red against the mutant, green on the real code.
- The numbering limits are in the `_origin_last` docstring and pinned by `test_a_quoted_id_is_not_seen_when_numbering`.
- Builder's results: `org/tools/tests` 1902 passed, scheduled 141 passed, ruff clean, `records.py check` 0 findings.
