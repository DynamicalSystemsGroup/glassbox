# S0/WP5-U3 review (the user and market evidence survey)

Two fresh reviews of `ops/scouts/user-evidence.md` (the reviewers had no write tool; their replies are summarised here
by the delivery PM).

## Review 1 (head e16acfd): RETURNED, three blocking items

- B1: rows 19 and 20 and "Where things stand" treated closed Lean tracker reports as fixed. Issues 17660, 17202, 16780
  and 14875 are closed "not planned" with no fix; 16730 was fixed by a pull request that is in v4.38.0-rc1 and rc2
  and not in v4.37.x; 16734 closed with no fix.
- B2: the hand-off item that exit status or `#print axioms` can show an unproved theorem as clean had to be split
  by issue (17691, 17623), with conditions and what each means for the pin.
- B3: missing were the flaw in the bundled `nanoda_bin` 0.4.31 (reported on 16730), pull request 16903 that turns the
  bundled checkers off, and issue 17089.
- Notes N4 to N7: the arm64 report's conditions, one source for a claim, the arXiv counts, the coverage row.

## Review 2 (head f6a67ee): PUSH-BACK on two factual points; B1, B3 and N4 to N7 resolved

- The scout's disputed note (N5) was withdrawn: the cited Zulip page does carry the sentence.
- Two blocking misstatements about versions: issue 17623's reporter also ran 4.38.0-rc2, 4.37.1 and 4.37.0 with the
  same output on all four, and issue 17691 lists nightly 2026-12-29 and stable 4.37.1; the file said "not tested" and
  "versions not stated".
- Notes: the link from 16730 to its fix is a collaborator's question answered "I think so"; the 17691 and 17623
  sentences about exit status were lumped though only 17691 and 17089 exit 0; one wording in row 7.

Closure: all fixed at 89da813 (checked by the delivery PM against the reviewer's lines: 17623 reported on 4.37.0 itself,
marked "reported, not reproduced"; 17691 on 4.37.1, 4.37.0 untested; the exit-status sentences split). The branch was
then merged with U1's (one conflict in this file, resolved by keeping both sides: the events section after the coverage
table and the `Read by` column on the findings table).
