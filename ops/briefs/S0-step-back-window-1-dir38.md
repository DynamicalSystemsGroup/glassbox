# DIR-38 data for the step-back: merge steps, lock waits, and which layer caught each defect

Gathered by S0's gate PM for the org-trade-analyst, at the ACE's direction (DIR-38 in `ops/decisions.yaml`; step-back
pack IN-ACE-26). This brief holds data only and decides nothing. It covers 2026-12-31 up to about 22:00Z, on `origin/dev`.
The figures are indicative because the sample is small. Times are UTC.

## 1. Merge steps measured (the gate PM's own `merge_gate.py` runs)

Each run was started in the background with `--wait 1500`. The columns are measured as follows:
- **Start** is when the log file was created (its birth time).
- **Lock got** is the committer time of the merge commit the gate made. It is created just after the lock is taken and
  `origin/dev` is fetched.
- **End** is the log file's last write, just after the push or the refusal.
- **Wait** is Lock got minus Start, which is queue time behind other holders.
- **Hold** is End minus Lock got: the five checks plus the push, under the lock.

| Run | Start | Lock got | End | Wait | Hold | Result |
|---|---|---|---|---|---|---|
| WP2b accepted (aaca344) | 12:43:51 | 12:44:14 | 12:51:37 | 0.4 min | 7.4 min | exit 0 |
| stamp (2a99fec) | 12:53:28 | 12:59:27 | 13:06:42 | 6.0 | 7.3 | exit 0 |
| IN-CE-1 closed (d778450) | 13:50:02 | 13:54:39 | 14:02:36 | 4.6 | 8.0 | exit 0 |
| triage 27-34 (e417ee9) | 14:02:41 | 14:02:46 | 14:10:26 | 0.1 | 7.7 | exit 0 |
| IN-ACE-28/34 (0a814b2) | 14:19:07 | 14:26:26 | 14:34:00 | 7.3 | 7.6 | exit 0 |
| DIR-37 (7ea4e19) | 14:53:21 | 14:53:22 | 15:00:42 | 0.0 | 7.3 | exit 0 |
| IN-ACE-31/34 (9cab8e2) | 15:17:25 | 15:31:27 | 15:39:08 | 14.0 | 7.7 | exit 0 |
| triage 35-43 (8d5fe2f) | 20:33:51 | 20:41:05 | 20:48:41 | 7.2 | 7.6 | exit 0 |
| ce-inbox-3 (1fb0650) | 20:48:51 | 20:48:52 | 20:57:27 | 0.0 | 8.6 | exit 0 |
| audit2-calls (f01fc0c) | 20:58:52 | 20:58:52 | 21:07:07 | 0.0 | 8.3 | exit 0 |
| closures 35-42 (6e9a3fa) | 21:07:49 | 21:15:07 | 21:22:51 | 7.3 | 7.7 | exit 0 |
| settings allowlist (a72de33) | 21:22:51 | n/a | 21:30:00 | n/a | about 7 (start to end) | exit 5, red at the main suite, not pushed |
| WP15 reports and ce-inbox-4 (504785d) | 21:30:17 | 21:38:02 | 21:45:34 | 7.8 | 7.5 | exit 0 |

Summary of the 12 green runs:
- **Hold:** 7.3 to 8.6 min, median about 7.7. Almost all of it is the main suite (1350 tests, about 7 min as of 21:30Z).
- **Wait:** 0 to 14 min, median about 5. The longest waits were behind the delivery PM's runs (15:17Z) and behind the
  scheduled jobs' merges.
- **Size:** every run was a records-only change, a few lines of YAML or JSONL. Each still paid the full 7 to 8 min
  suite.
- **Lock TTL:** 20 min, about 2.5 times the median hold.
- **What is not measured here:** the delivery PM's and the scheduled jobs' runs. Their lock-hold times are in their own
  logs, if kept, or can be read off `records.py merge-lock` events, where logged.

## 2. Merges and CI on dev

- 172 merge commits reached `dev` on 2026-12-31 (`git log --merges`).
- The test suite grew through the day: 1074 tests at about 10:50Z, 1153 at about 12:00Z, 1322 to 1350 by 21:00Z. The
  hold grew with it.
- **CI after each push to dev:** 22 of 22 runs since 14:26Z (the first, at 6065828) were green, on both legs
  (`gh run list`). CI on dev caught nothing the merge gate had not already passed. Its red runs today were all planted
  trials on `ci-trial/**` branches (WP15's U4 and its acceptance).
- **What CI adds over the gate:** linux arm64 and amd64 (the gate runs on the macOS host), the pin check and its tests,
  the link check, and `uv lock --check`. Only the planted trials exercised those additions.

## 3. Defects by the layer that caught them (first catch only)

The sources are `ops/logs/worklog.jsonl` (done and pushback lines), `ops/logs/register.jsonl` (the audit lines), the gate
logs above, `ops/inbox/ACE.yaml`, and the WP15 acceptance reports (`ops/briefs/S0-WP15-*.md`). Counts are by unit or
incident, not by finding.

| Layer | Caught | Examples |
|---|---|---|
| Unit's fresh review, before merge | 13 units with at least one push-back round. WP2a-U2, U3, U7, U8; WP1a-U3; WP1b-U3; WP2c-U1, U4; WP2b-U2 (3 rounds), U6, U7, U8; WP15-U2 | WP2a-U8: symlink escape, backdated ts, TOCTOU, FIFO. WP2b-U2: a stale-reading lock and temp-file leaks. WP2c-U1: R3 outside the worklog |
| Merge gate (the five checks, under the lock) | 2 code or record defects stopped before push | the delivery PM's 12:52Z run (exit 5, rule-change-unlogged on limits.schema.yaml); the settings allowlist (exit 5, the OD-30 guard test) |
| Merge gate, misfire | 1 | the old text-grep guard refused a green run containing "xfailed". Since then guards decide by exit status |
| Merge step before `merge_gate.py` existed, missed | 2 merges landed red | 12eec4b (WP1b-U2) and 2a6fba9 (WP1b-U3), with the ops/probes row not yet an ancestor. Found later by register audit (IN-ACE-27, 41) |
| `records.py check` and `append` rules | 1 sweep | `ts-in-future` exposed 36 estimated worklog timestamps (0589aff); `append` vs `check` mismatch (worklog 190), fixed by WP2c R12 |
| CI after push to dev | 0 | 22 of 22 green |
| Acceptance review | 2 packages with findings | WP1b-U3's late and mis-cited lines (worklog 214); WP15's record missing the twine limit, plus M1 (`env -u` evasion) and M2 (floating host-job deps), from the T8 code review |
| Register audit (runs 1 and 2) | 17 exceptions, 7 held | mostly record defects: missing reviewers, ambiguous corrects, an unsupported claim, one limit breach (IN-ACE-39), two red merges (above) |
| Watchdog | 1 real alarm, 1 false | gate-pm-silent at 17:40Z (real, the gate PM silent 2 h 23 min); audit-missed (false, no writer until IN-ACE-34) |
| Self-reported or seen by a PM | 5 | host-Python slips (worklog 189 and others), a WP2c started line written early, WP2b's estimate-21 step never logged (seen by the gate PM) |

## 4. Observations for the analyst (not proposals)

- The merge gate's hold is set by the main suite, not by the change. A records-only change pays the same 7 to 8 min as
  a code change. This is the queue DIR-38 names.
- Most code defects were caught by the unit's fresh review, before the merge gate. The gate's own catches were one
  record rule and one config guard. CI on dev caught nothing new today.
- The audit layer caught what the others cannot: record and process defects, and red merges from before the gate
  existed.
- If tiering is studied, the test layers can be told apart by path. Records-only diffs (ops/logs, ops/inbox, ops/briefs)
  touch only `records.py check`'s inputs. Diffs under org/tools, org/schemas, build or .github touch the suites.

## 5. A limit question carried for the analyst (IN-ACE-39, IN-ACE-47)

The ACE recorded a breach of `work_packages_in_flight_per_subsystem` (2) at register line 85 (2026-12-31T20:57:40Z). A
temporary reading, under which a package waiting only on acceptance did not count, stayed in use after its end
condition: WP2c, WP2b and WP15 each started while three packages counted. The ACE did not ratify it. The question for
the analyst is whether the limit should count packages that are delivered and waiting only on acceptance, and at what
value. Today's evidence is in sections 1 to 3 above: acceptance waits of 0.5 h to 10 h, because the acceptance
evidence is bound to the clock. This section carries the question to the step-back, as register line 85 says.
