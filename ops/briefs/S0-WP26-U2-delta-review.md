# S0/WP26-U2 delta trust review, round 2: the relay (crate glassbox-lean-relay)

Reviewer: trust reviewer (did not build it). Reviewed: commit 5f5e46c on branch S0-WP26-U2, on f6763be; read-only in the unit's worktree (S0-WP26-U2 beside this one). Scope: only whether the five push-backs of the first review (ops/briefs/S0-WP26-U2-review.md) are closed and whether the new code opened a hole (R3, R6, R7; T1, T2, T5, T6, T9, T11; B1, B11, B13). No Docker, no fetch. All probes and mutants were planted on a copy of the crate in the session scratchpad (folder d2); the unit's worktree was not edited (its git status stayed clean).

## Verdict: PASS (five of five push-backs closed; no verdict-forging hole; four small defects of the new code recorded as notes N1 to N4, none a blocker)

I did not find a way for the relay to emit, or to let claim code steer it into emitting, a reply that reads as a status Lean did not produce. The notes below are fidelity gaps of a tripwire (N1, N2), a hang that needs a writer in the claim's directory (N3) and an exposure window of a directory mode (N4). I do not require another round for them; the office may have the builder fix N1 to N3 (each is a few lines) or carry them. If the office would rather carry nothing, it should treat N1 to N3 as a RETURN of those three only.

## Checks run

- cargo test --locked --offline -p glassbox-lean-relay in the unit worktree: 2 + 5 + 9 + 9 + 25 + 9 + 11 + 9 = 79 tests, all passed, no network needed. Certifies the crate's own tests are green at 5f5e46c.
- cargo fmt --check -p glassbox-lean-relay: exit 0. cargo clippy --locked --offline -p glassbox-lean-relay --all-targets -- -D warnings: clean.
- records.py check; echo rc=$? in the scope worktree before the commit of this report: see the last section.

## The five push-backs

1. **Image digest (policy.rs:124-142, called at :149): CLOSED.** check_image needs `name@sha256:` and exactly 64 lowercase hex digits, a repository part that starts alphanumeric and is in the alphabet of letters, digits and `_.:/-`; a tag, a bare name, a short or upper-case digest are refused. Mutant M-A (`if ok || true`): killed by `the_image_must_be_pinned_by_a_full_sha256_digest` and `refusals` (policy tests). The shape is checked, not which digest: that is the operator's configuration, as it must be.
2. **Mandatory stop program, failure surfaced (runner.rs:59-66, :118-131, :157-184; relay.rs:187-197, :244-252): CLOSED.** stop_program is a String; stop_container returns Err when it cannot start, exits non-zero, or runs past 10 s (then kills what it started); the error goes to the `stop_error` of the TimedOut and Cancelled outcomes and into `Outcome.detail` ("container stop FAILED ... may still be running"). The cause stays timeout or cancel: a fault, never a verdict. Mutant M-B (stop error dropped in the runner): killed by `a_real_runner_whose_stop_program_fails_reads_a_fault_with_the_detail`. The residual risk is U4's (N5 below).
3. **Claim copy (claim.rs, relay.rs:147-158): CLOSED, with N3 (a hang) opened.** The relay canonicalises the path (must equal itself), lstats it (regular, one link, at most 16 MiB), opens with O_NOFOLLOW (constants per OS and architecture, compile_error otherwise), checks the handle's fstat (regular, one link, same device and inode as the lstat), reads take(max+1) and refuses above the cap, writes with create_new into the fresh 0700 run directory, sets mode 0644 exactly, and mounts the copy (`claim_file: claim_copy`). The policy's own checks then run on the copy. The copy is named claim.lean in the run directory, never under out/ (so no claim can name itself into the artefact directory, and the policy's "claim inside the output directory" refusal cannot be reached by the request). A claim path that points into a run directory that does not exist yet fails canonicalize. Mutant M-C (mounted from the request's path, copy still taken): killed by `the_claim_is_mounted_from_a_private_copy_in_the_run_directory`; only that one test kills it (the swap plants test the snapshot, which the mutant keeps). The TOCTOU plants of the claim test file (symlink, hard link, swapped file between check and open) pass and each refuses.
4. **F08 scan (scan.rs): CLOSED as a tripwire; gaps recorded as N1 and N2.** A real lexer pass now decodes escapes and continuations, handles nested block comments, raw, byte and multi-line strings; flags literals equal to a word or key, fragments of three characters or more, the schema pointers, the type names, the field forms, the "spellers" (concat!, from_utf8, char::from, as char, and so on) and any call of schema_enum_words with a non-literal argument; and one function (reads_unknown_status_word, in validate.rs) is the only exception of the relay's logic (two helpers of scan.rs itself are also listed). The allow-listed function is small and is exactly the membership test (validate.rs:78-95); it returns a flag and can only produce UnknownStatusWord or fall through to the schema check. The builder's fourteen evasions all flag; the documented limits (scan.rs module doc) are honest about run-time keys, generated code, dependencies, pieces under three characters, and the skipped directories.
5. **Cancel plant under a no-op kill (tests/relay.rs:418-451): CLOSED.** The plant now asserts the call returns within 10 s and that the child's pid is gone. Mutant M-D (kill_group a no-op, the mutant then reaps after 20 s): killed by `plant_cancel_really_kills_and_gets_no_reply` (relay level) and by `a_cancel_kills_the_group_and_reads_cancelled` and `an_unbounded_loop_hits_the_wall_clock_and_the_whole_group_dies` (runner level).

## New evasions of the scan (scope item 4)

Each planted through scan_source or scan_tree on the scratchpad copy (three probe test files named d2_evade, d2_tree and d2_fifo there). "Evades" means zero findings.

| # | evasion | result |
|---|---|---|
| E1 | a status word inside a longer literal: a hand-built reply such as `{"status":"proved"}` in one string | evades |
| E2 | the word with its quotes, a literal holding `"proved"` | evades |
| E3 | the word with punctuation or text, `starts_with("proved:")`, `format!("{} proved", x)` | evades |
| E4 | a dotted path `claims.0.status` (only slash paths are flagged) | evades |
| E5 | the word reversed, compared after `.chars().rev()` | evades |
| E6 | two-character pieces joined: `["pr","ov","ed"].join("")` | evades (a stated limit) |
| E7 | byte chars: `s.as_bytes() == [b'p',b'r',...]`; a char array collected into a String | evades |
| E8 | `c. status` (space) and `c.r#status` (raw identifier) with no compare token on the line | evades |
| E9 | the allow-listed function's closing brace and a new function on the same line (`} fn evil(..) { s == "proved" }`) | **evades: the exception is decided by the function open at the start of the line** |
| E10 | a nested function inside the allow-listed one | evades (stated: the whole function is exempt) |
| E11 | production code in a src subdirectory named tests or target (directories named tests, target, .git, .lake are skipped at any depth) | evades (stated for tests) |
| E12 | a symlinked .rs file under src (the tree walk uses DirEntry::file_type, which does not follow) | evades |
| E13 | include! of a non-.rs file, and an upper-case .RS extension | evades |
| E14 | a xor or rot of the bytes, compared with `.eq(*b"...")` | evades |
| E15 | a unicode confusable identifier (Cyrillic a in "status") | evades |

Flagged, for the record: "pro" and "ved" pieces, a hex escape in a byte string, a "prove\x64" literal, a "stat" piece, a word in a macro body, a char-literal desync attempt (`'\''`), a lifetime before a string, "proved\n", "proved ".

Is the tripwire acceptable? Yes for what it is for: catching the accidental or lazy `== "proved"`, the schema's enum read by a non-literal, a key named in a literal, a type named Status. Every evasion above needs someone who knows the scan and wants to get round it, and the relay's own code (a grep of all of src) contains no status word or key outside the allow-listed function and the fixed fault template (cause.rs:49 and :59, which writes only the disposition no_result and a concerns entry). Review is the control, as the scan's own doc and the README say; I do not ask that the scan be made sound. N1 and N2 ask for cheap fixes where the scan's stated guarantee is wider than what it does.

## Notes (none blocks the pass)

- **N1. The exception leaks by one line (scan.rs, function_at_line_starts and allowed; evasion E9).** The scan says one function is exempt; it is exempt for every line that starts inside it, so code after the closing brace on the same line is exempt too. Fix: decide per finding with the innermost function at the column of the offending token, or refuse a line that holds the closing brace of the allow-listed function followed by anything but whitespace; add a plant (the allow-listed function closed on a line that then defines another function comparing a status word, in validate.rs, must fail). The existing test `the_unknown_status_word_read_is_allowed_in_exactly_one_named_function_in_one_file` does not cover it.
- **N2. The scan skips more than its doc says (E11 to E13).** The doc lists the skipped directory names but not symlinked files, non-.rs includes or .RS. Fix: skip tests only at the crate's top level (a sibling of src), not below src; refuse a symlink in the tree (it is itself a finding); say in the doc that include! and a path attribute naming a non-.rs file are not seen (or flag the two tokens). Add the embedded-literal case (E1) to the doc's limits: a word inside a longer literal is not seen, which is the form a hand-built reply would take. Acceptable to carry the doc part alone.
- **N3. A regular file swapped for a FIFO between the check and the open hangs the relay (claim.rs:47-52).** O_NOFOLLOW does not stop the open of a FIFO from blocking until a writer appears. Planted on the scratchpad copy: the hook replaces the claim by a FIFO; snapshot_with did not return in 5 s (the scratch test exits the process to get out). It needs a writer in the claim's directory and gives a hang, not a verdict (fail-stop: there is no reply), but the relay thread has no timeout and a cancel cannot reach it. Fix: add O_NONBLOCK to the open flags (the fstat regular-file check then refuses the FIFO; a regular file is unaffected) and a plant that swaps in a FIFO and expects a refusal in under a second. copyout.rs is not affected (it lstats first and checks the handle).
- **N4. Directories are created, then chmodded (relay.rs, make_private_dir: create_dir then set_permissions).** For an instant they carry the umask's mode (for example 0755 for the run directory). A local user holding an open directory descriptor across that window keeps access after the chmod. It matters only if the run root is on a shared host, which the contract's hosting note rules out for the hosted case; the fix is DirBuilder with mode 0700 (and the exact mode set after). Not required.
- **N5 (carried to U4, not for this crate).** Two real-container facts the stubs cannot show: (a) a timeout that fires before the daemon has created the container makes `docker kill NAME` fail ("no such container") and the container may then start after the client was killed; the detail says so, but U4's test must start a run with a very short wall clock and show no container is left; (b) the run directory is 0700 and out/ is 0777 inside it, which works when the daemon runs as root and not under a user-namespace-remapped or rootless daemon; U4's docker inspect test (C2) must show the three mounts are usable on the real daemon. The conditions C1 (provenance of stdout), C2 (docker inspect as the oracle) and C3 (no byte quota on /out; Outcome::close reports a failed cleanup) of the first review are now written into the crate's README; they remain conditions for U1 and U4 and the office should not accept R6 without C1's plant.

## Mutation table

org/tools/mutate.py only runs pytest and the unit's worktree is not to be edited; mutants were written into the scratchpad copy with the Write tool (whole-file replacement, as no edit tool was available) and run with cargo test --locked --offline, time-bounded by a perl alarm where a hang was possible. The runner mutants share one file switched by an environment variable of the copy.

| id | mutant | result |
|---|---|---|
| M-A | digest check forced true | killed: `the_image_must_be_pinned_by_a_full_sha256_digest`, `refusals` |
| M-B | stop error dropped in the runner | killed: `a_real_runner_whose_stop_program_fails_reads_a_fault_with_the_detail` |
| M-C | claim mounted from the original path (copy still taken) | killed: `the_claim_is_mounted_from_a_private_copy_in_the_run_directory` (only this test) |
| M-D | kill_group a no-op | killed at relay and runner levels (three tests, above) |
| M-E | scan exception widened (to any function of validate.rs) | by reading only (a whole-file rewrite of 452 lines for one token was not worth it); the test `the_unknown_status_word_read_is_allowed_in_exactly_one_named_function_in_one_file` asserts the moved function is flagged, so it would die; the live leak of the exception is N1 and is covered by no test |

## Scratch

Session scratchpad, folder d2: a copy of the crate, the three probe test files, and probe folders that the tests remove. Nothing was written to the unit's worktree, to ops/logs, the lock, queue, spool or the user's glassbox home.
