# U6 delivery: the linked three-worlds page (R5, R18)

THROWAWAY SPIKE (S0/WP23). Host code only; no container runs here. `views/index.html` and `views/out/open.json` are trusted
outputs, written only by host code through U4's `explore/safeio.py` (a symlink, hard link or directory at an output name, or a
symlinked output directory, is refused).

## What it does

`run.sh views` builds the page from the records: the five statuses from `intent/status.py`, U4's outputs validated with
`explore/provenance.py` first, the labels from `intent/labels.py`, the opening from U4's row code. A section whose records do not
validate renders "not established" with its cause and plots nothing. Output is byte-deterministic.

U11 (finding F1): `build_open` also refuses, as "not established" with "the initial domain was altered" and no value, a loaded symbol that carries any assumption beyond `real`; the loader refuses it first.

## Fix pass (first trust return: status honesty, escaping, chrome)

1. **Cross-status guard (small, independent of U5).** The full route (b) precondition list lives in U5 only. The page backstops two
   facts a reader checks by eye: (a) formal, and every formal (route (b)) row, is green only if the audit badge is green; (b) the
   audit badge is green only if `audit/report.json`, read by the page itself, names exactly `leanchecker`, `leanchecker-paranoid`
   and `lean4lean`, once each, all accepted. Otherwise the page renders "not established" with the cause and shows no route (b) row
   as a result. Tested with U5's status functions stubbed to return green: a green formal over a non-green audit (three plants), and
   a green audit (and formal) over a duplicated, unknown, missing or rejected tool (four plants).
2. **Escaping and policy.** `el()` escapes every plain `str` (text and attribute values); markup passes only as `Raw`, which `el`,
   `esc`, `ns`, `code`, `label_box` and `join` return. The content security policy is
   `default-src 'none'; script-src 'sha256-<page script>'; style-src 'sha256-<page style>'; form-action 'none'; base-uri 'none'`,
   hashes computed at build time, no `unsafe-inline`. Three payloads (markup, a fake green badge, an attribute-breaking handler)
   are planted in every field the review named, in record fields and in store-entry fields (history and confirmation); each shows
   as text, and no `img`, no `on*` attribute, no extra `script`, no fake badge survives.
3. **Lean claims in the page's own words.** The one sentence that says Lean checked something renders only when formal is
   "established" (`data-note="formal-evidence"`); otherwise the state word and cause render. The loose "instance of the Lean result"
   and "cover every real number" sentences are gone. Tested for established, not established and no result.
4. **Vocabulary.** The builder-word list has proof, declaration, statement, hypotheses, export, replay, instance, lake and abs; the
   lookbehind no longer skips hits after a dot. The page's chrome was reworded (premises, "pinned source", "Lean's proof"). The
   `record` exemption is kept but policed: every record or label span that names a builder word must be words a record, a label or
   U5's output carries. Composed text no longer sits in a record span.
5. **CSP pinned** by a test (exact directives; script and style hashes recomputed from the text).
6. Route words separated by " · "; the formal guard and `_gap_problems` each have a direct test.

## Limits and deviations

- **The guard's reach.** `audit_preconditions` checks replay tool names (exactly the three, once each) and their results only. It
  does not read the audit's top-level `result`, exit codes or binary hashes. That is by the ACE's ruling: the full route (b)
  precondition list lives in U5's verdict. The corrected-claim block also requires the audit badge to be green, because its row
  comes from `choices.choose` and does not pass through `guard_cross`.
- **Partial write.** The two outputs are written one after the other (`index.html`, then `open.json`). If the second write is
  refused, the first stays. The next run regenerates both; a test asserts the delivered pair equals a fresh build.
- **No script runs.** Shown by the CSP test (hashes, no `unsafe-inline`) and by the absence of any planted `on*` attribute or extra
  `script` element in the markup; the node check runs only the page's own script. A real browser enforcing the policy was not used.
- The selection check is the page's own script in host `node` against a DOM stand-in (`[attr]` selectors only).
- The area picture is in the conceptual panel; the five status cards are in the formal panel, with the full audit rows, the round
  trip and route (c) below the panels.
- Tests write only to temporary stores; the delivered store is never written.
- **Mutant hygiene (a process slip, corrected).** In this pass I first applied some one-line mutants directly in the tracked
  `views/build.py` and restored them; a security scan flagged them before the restore was confirmed. A grep for the mutant marker
  comment over `views/` and `tests/` is now empty. Every result below was re-run in a scratch copy outside the repository.

## Test-first evidence

The new tests were red before the changes (15 failed, 50 passed on the first run) and green after. One-line mutants, run in a
scratch copy, were each caught: cross guard off, tool check off, escaping off, the Lean sentence always shown, the formal row
downgrade off, the gap check off, `unsafe-inline` added, the script hash removed.

## PM-run mutants (PM-run, not reviewer evidence)

The trust-reviewer role had no Write or Edit tool, so the recheck of 1e7ff66 produced no mutants. The PM applied these with the Edit
tool to a copy of 1e7ff66 outside the repository, then removed the copy.

| mutant (in `views/build.py`) | tests run | result |
|---|---|---|
| `if names.count(want) != 1:` to `if names.count(want) < 1:` | `tests/test_views.py` | killed: 1 failed, 68 passed |
| `if not audit_green:` to `if False:` | `tests/test_views.py` | killed: 7 failed, 62 passed |
