# S0/WP24-U6 review (clock findings become warnings; the backstops; check isolation)

U6 is a T8 package: the register refuses a PM self-approval there, and the ACE ruled that every fix round, even test
only, goes to a narrow fresh reviewer. Each round below was reviewed fresh; the delivery PM summarises the replies.

| Round | Commit reviewed | Outcome |
|---|---|---|
| 1 | 5d821de | RETURN narrow: the backstop pairing (implementation sound) |
| 2 | 362e442 | interim findings (zone, check isolation, the flap, a missing ACE/office test); its final report was never delivered |
| 3 | e8f26ae (delta 362e442..e8f26ae) | RETURN narrow: malformed-line tests vacuous (the fallback finding shares the id `audit-missed`); `missing_from_ace` in `run()` unguarded for a non-dict line or an `audit-exception` with a bad `ts`; weak extends test |
| 4 | 3e29312 (delta e8f26ae..3e29312) | PASS on the four items; two survivors: the `run()` wrap and its fixed phrase unpinned |
| 5 | 1c58e1e | RETURN: the mutant "phrase plus `str(exc)`" survived |
| 6 | a7331f0 (642aa2e plus the merge of dev) | PASS; the merge hunk read against dev; mutants run through `org/tools/mutate.py` |

## What the last rounds certified

- The flap rule (`inbox-mismatch`): every case gives the same result at +30 minutes, +1 day and +30 days. Pinned residue:
  an item citing `A-S3-10` while `A-S3-1` has no item is an error until an `A-S3-10` record lands; a mistyped id that does
  not extend the record's token is only the `inbox-missing` warning (the watchdog's `inbox-incomplete` is its backstop).
- Check isolation: a raising check becomes one finding with a fixed phrase and no exception text; 30 hourly runs left one
  spool entry with notifications at 4 h and 24 h.
- The malformed-line tests assert the real finding's text, not the fallback's; the offset-format `ts` blind spot is pinned
  (the register schema's `utc` form forbids it).
- The wrap around `missing_from_ace` in `run()` prints only the fixed phrase to stderr (exact-equality assertion) and the run
  exits 0 with the heartbeat stamped.

## Pairing of the backstops

`inbox-late` to `alarm-stale` covers an office-triaged late item only; a now-triaged late item and a late blocker-post item
have no backstop, accepted in writing by the ACE (both strict xfails kept). Judged by per-pair tests for three cases and by
reading for the two named gaps.

## Carried

- Round 6 survivor: after a failed read, `notes = []` (dropping the notices of the findings) survives; the wrap test asserts
  exit 0, stderr and the heartbeat, not the notices. Other tests pin the notices for the register-line faults. Named to the
  ACE for its ruling.
- Round 6 survivor `missing_ref(m)` replaced by `m[1]`: read as behaviourally equivalent (the spool dedupes by name).
- Not guarded in U6 (the ACE opened WP24-U11 for them): `open_alarms`, the alarms and channel loops of `missing_from_ace`,
  and `moving()` over the worklog on a bare-string or no-`ts` line.
- Zone calls (ACE register line 191): `watchdog.py` hunks approved; `corpus_runner.py` two small hunks approved.
- Mutation: rounds 1 to 5 by hand with the Edit tool or a small driver (two refusals in one round-1 review by a reviewer with
  no Edit tool); round 6 through `org/tools/mutate.py` (it could not run the full scheduled directory or the org profile in
  its sandbox: the baseline was red there; the isolation file, baseline green, was used).
- Builder slips: a no-op heredoc to `/dev/null`; one stale mutant edit that made a first run unmutated (redone).
