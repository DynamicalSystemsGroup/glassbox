# S0/WP4a-U7 review (the tests' follow-ups, the CI step and the closing lines)

One fresh review with mutations, plus a narrow trust check of one sentence. The reviewers had no write tool; their replies
are summarised here by the delivery PM.

## Pass 1 (81e193b): returned, one blocker and notes

Sound: gates, the blast zone, the `ci.yml` diff (one added step, no `continue-on-error`, no network, both architecture
legs), `decomposition.md` changed only at open question 16, and most of about thirty mutations caught (the required
sentence, the caption as a Rust judgement, a worker comparing `export_check`, a deleted reserved prefix or newline guard, an
open object inside an `allOf` node, a `network` property, an extra matrix cell key, a swapped contract name, an audit basis
moved to `#print axioms`). Blocker: the surface and caption checks searched all of LD1, so the stale "Does not guarantee"
sentence satisfied them and deleting the real rule went unnoticed. Notes: the actor and verb lists missed `orchestrator`,
`treats`, `judges`; the handler scan read LD1 only; a passive or negated phrasing passes; the audit-basis check accepted a
contradicting sentence; the red commits are vacuous for the tests that the real document passes.

## Trust check of the replaced LD1 sentence (dbd2c17): pass on substance, one rewording

Each listed claim has an `LD1X-` check; the sentence had to say it tests this record's sentences, within a fixed actor and
verb list, and that a component's obedience is for S1's and S2's contract tests. Applied, and worded so that it does not
itself satisfy the surface check.

## Fixes (ddf0089)

The audit-part, caption, surface, not-run and cause-list checks now read the LD1 Decision subsection only (the required and
absent-gives-`no_result` checks read the whole record, because the ruling's home is open point 22; a comment says which
check reads where); mutation tests on the real document delete each rule's last sentence and require its check to fail;
`orchestrator` and `treats`, `judges`, `interprets` are in the lists with planted fixtures; the handler scan now reads the
whole record and flags nothing in the real one; the audit-basis check refuses a contradicting sentence. The delivery PM checked
the head: `uv run pytest tests/design -q` 277 passed, records check 0, ruff check and format clean, and outside
`tests/design/` only `ci.yml` (one step), `decomposition.md` (open question 16) and `logical-decisions.md` (one sentence).

## Carried (documented limits of the form tests)

A phrasing outside the fixed actor and verb lists passes; a prohibition and an exception in one negated sentence are
skipped; a passive sentence with the object before the verb passes; a non-standard audit-basis phrasing passes. The
running-system checks belong to S1's and S2's contract tests with a fake that emits `export_check` and the caption.
