# S0/WP24-U9 review (the fixed-wait scan and its allow-list)

Three fresh reviews of branch `S0-WP24-U9`, each a separate reviewer with mutation on copies outside the repository; the
delivery PM summarises their replies here.

## Round 1 (22b77f4): PASS with gaps

Three vacuity gaps: a number with a leading dot (`sleep(.5)`) was not seen; the allow-list counted files and calls, not
sites, so a second site of an allowed call went unseen; a root with no Python file passed for nothing. The count of entries
was also misreported (15 entries and 16 sites, not 14 and 18).

## Round 2 (433c4dd): RETURN, scan correct, five surviving mutants

Zone exactly the two unit files. The three fixes worked (leading dot, per-site `count`, zero-file guard); 15 entries and 16
sites confirmed by the reviewer's own grep (`merge_gate` `sleep(0.05)` twice, count 2). Survivors: the zero-file guard
skipped for one root only (either position), and the `count` handling (`setdefault` 1, minimum 0, a missing count read as
10**9), because `load_allowed` was only ever called on the real file.

## Round 3 (4a102fc): PASS (narrow fresh review of the delta 433c4dd..4a102fc)

The round changes logic the unit delivers (the scan is the unit's product), so the ACE ruled a narrow fresh review, not a
PM check. One file changed. `walked` only observes; the scan returns the same findings as before (16 on the real tree);
`type(count) is int` accepts every JSON integer and refuses `True`, `1.0` and `"3"`. All five earlier survivors are killed
by named tests, and the reviewer's own mutants on the count check (`isinstance`, `> 1`, directories counted for files, a
guard asserting `>= 0`, a message no longer saying "no count") were killed. One advisory survivor: no test pins that the
refusal message names the entry. Clean at 4a102fc: `org/tools/tests/wp24` 21 passed, ruff clean, `records.py check` 0
findings; the builder's full run gave 1907 passed (the reviewer did not rerun the full suite).

Known limits (in the scan's docstring): a literal-number text scan; it does not see a variable or expression argument, an
`Event().wait(N)`, a `Popen().wait(N)` or a shell `sleep N` in a string; R9(a) is met for literal waits only.
