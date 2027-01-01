---
id: S0/WP22
title: a fair merge lock, the watchdog off it, and one spool of queued requests that the next lock holder drains
type: T8
subsystem: S0
status: draft
approval: the ACE, for S0's own work (org/PROTOCOL.md §4; T8 is not a PM self-approval type); in the register
acceptance: the ACE, in ops/records/S0/WP22.yaml and the register
depends_on: []
goals:
  - {id: S0/WP22-G1, text: "the merge lock has a queue: the merge gate and `append --wait` get it in the order they arrived, so no taker waits past the holds of the takers ahead of it (the ACE's diagnosis of 2027-01-01, IN-ACE-53: back-to-back gates and waiting appenders took the lock between holds and starved the hourly watchdog, which recorded nothing and wrote no heartbeat)"}
  - {id: S0/WP22-G2, text: "the watchdog, which stays on a clock because it detects the absence of events, no longer needs the merge lock: its heartbeat, its alarms and its notification are local and immediate, and its repository record is a queued request that the next lock holder commits (DIR-39: event rules before clock rules)"}
  - {id: S0/WP22-G3, text: "the lock waits are measured per taker, and the gate folds a summary of them into a tracked log as an event, so the waits can be recalibrated as contention grows without any taker writing a tracked file"}
non_goals:
  - "a priority for any taker: the order is first in first out for the gate and for appenders (the ACE's decision)"
  - "a notifying queue (a queue that wakes a session or sends a message): no session is started; a waiter polls"
  - "any change to the lock's time to live (`time_boxes.merge_lock_ttl_minutes` stays 20) or to any limit: this package adds no key to `ops/limits.yaml` and no quiet window (the convention the gate PMs keep until this lands, no gate run started after :30 in the hour until :55, ends when U1 is merged)"
  - "a launchd calendar time (`StartCalendarInterval`): not done, see Purpose"
  - "reloading the watchdog's launchd agent, or copying the plist to the user's LaunchAgents: the chief engineer's acts, named in the delivery record; the new watchdog works under the installed plist unreloaded (R4)"
  - "editing S0/WP20's scope or units: the changes this package asks of them are listed as a request to the ACE (section Requests to the ACE about S0/WP20)"
  - "changing who may hold the lock, the lock file's record, its token semantics or the `mkdir`-never rule"
  - "changing any clock-based rule in `ops/limits.yaml`, `org/signals.yaml` or the job files: the section Clock-based rules that could be event-triggered only lists candidates for the next step-back"
  - "the chief engineer's acts: merging to `main`, release tags, repository settings"
deliverables:
  - {id: S0/WP22-D1, path: "org/tools/records_lock.py (the queue, the one `acquire` helper, the wait measure and `waits`) and org/tools/recordslib/append.py (`_take` calls the helper)", serves: [S0/WP22-G1, S0/WP22-G3]}
  - {id: S0/WP22-D2, path: "org/tools/scheduled/watchdog.py (no merge lock; the spool writer; the drain entry point) and org/tools/merge_gate.py (the drain step under the gate's lock)", serves: [S0/WP22-G2, S0/WP22-G3]}
  - {id: S0/WP22-D3, path: "org/tools/recordslib/spool.py (new: the one spool reader, writer and drain, used by the watchdog, the lock helper and the gate)", serves: [S0/WP22-G2, S0/WP22-G3]}
  - {id: S0/WP22-D4, path: "org/tools/tests/wp22/ (new), org/tools/scheduled/tests/ (the merge-lock tests replaced as R4 says) and the edited plist test in org/tools/scheduled/tests/test_jobs.py", serves: [S0/WP22-G1, S0/WP22-G2, S0/WP22-G3]}
  - {id: S0/WP22-D5, path: "org/tools/scheduled/launchd/glassbox-watchdog.plist (the template: `--commit` and `--push` dropped from the arguments, `StartInterval` unchanged)", serves: [S0/WP22-G2]}
  - {id: S0/WP22-D6, path: "org/records.yaml (one entry for the new log), org/schemas/lock-waits.schema.yaml (new) and .gitattributes (its union-merge line)", serves: [S0/WP22-G3]}
  - {id: S0/WP22-D7, path: "org/PROTOCOL.md (§12 and §13: a few sentences on the queue, the spool and the watchdog's local record)", serves: [S0/WP22-G1, S0/WP22-G2, S0/WP22-G3]}
requirements:
  - id: S0/WP22-R1
    text: >-
      **The queue.** `records_lock.py` has one helper, `acquire(common, top, name, ttl, wait, ...)`, that every taker of
      the lock uses: `records_lock.py take` (so `merge_gate.py --wait`, which runs `take --wait`, needs no edit for it) and
      `records.py append --wait N` (`recordslib/append.py`'s `_take`, which today loops over `attempt` itself). A taker takes a
      ticket on arrival; only the head of the queue may try the lock; the holder's release makes the next ticket the
      head (nothing is sent: the head's next poll finds the lock free). The order is a sequence number given under the
      short `flock` the tool already uses on the common directory (the largest number in the queue plus one), never a
      clock reading, so skew cannot reorder takers. A ticket is a file `glassbox-merge.lock.q-<sequence>-<random>` in the
      git common directory, next to the lock, holding one JSON line (`name`, `pid`, `host`, `worktree`, `arrived_at`,
      `seen_at`); it is created, refreshed and removed only by the tool, never by hand or by any other program. The lock's
      own file, token, ttl, stale-reclaim and the `mkdir`-never rule are unchanged. The head takes the lock by the existing
      `attempt` and removes its own ticket as it takes it; a taker that arrives to a free lock and an empty queue takes the
      lock at once (its ticket lives for the one call, with no poll and no sleep before the first try). `take` with no
      `--wait` refuses at once with exit 3 when the lock is held or anyone is ahead in the queue, naming the holder and the
      number ahead, and leaves no ticket. A waiter polls every 0.2 s and refreshes its ticket's `seen_at` on each poll
    traces_to: [R-31, MG9]
    verified_by: >-
      tests in `org/tools/tests/wp22/`, each written first and red (without the queue a later taker wins between holds),
      each on a throwaway repository under `tmp_path` (R6): **the ACE's own test**: three takers looping on the lock (each
      takes, holds 0.2 s, releases and at once takes again), and a late taker (an `append --wait` caller, standing for
      the taker the night's load starved) arriving while they loop must get the lock within one hold, meaning after at most
      the holds of the takers already in the queue ahead of it, never starved; **arrival order**: N = 6 takers started one
      after another, each waiting, are served in exactly the order of their arrival (the order of acquisition, read from
      the holders' records, equals the order of the tickets' sequence numbers); a single taker with nobody waiting takes
      the lock at once (no ticket left behind and the helper's `sleep` is never called; the lock file is as today);
      `take` without `--wait` against a held lock exits 3 naming the holder and leaves no ticket; a test reads
      `append.py` and requires that it does not loop over `attempt` itself (one helper); the whole of
      `org/tools/tests/wp2b/` stays green unedited (the race test's "the round leaves exactly the lock file" holds
      because every ticket is gone when its taker has exited)
    validated_by: >-
      **the night replayed for the gate and the appenders**: gates back to back (takers that take, hold 0.2 s, release and
      retake, beside `append --wait` callers) and a late gate run: it is served within one hold after those ahead of it
      and never waits the length of the load, where on the old lock it loses for the whole wait
  - id: S0/WP22-R2
    text: >-
      **Nothing wedges the queue, and a taker that leaves takes its own ticket.** (a) Every exit path of a taker removes
      its own ticket: the acquire helper removes it in a `finally` on acquisition, on timeout (the wait ran out), on an
      interrupt (`KeyboardInterrupt`, SIGTERM and SIGHUP as `append` already treats them) and on any exception, so a
      waiter that gives up never makes the head behind it wait for it, and the next taker proceeds at once, within one poll
      (0.2 s), not after a time to live. (b) A ticket whose taker died without removing it (a kill, power loss) is swept by
      the next taker to read the queue, under the `flock`, and reported on stderr. **Which test decides, and why:** a
      ticket is stale (i) at once when its `host` is this host and its `pid` no longer exists (the ticket's pid is the
      polling process itself, unlike the lock's recorded holder, so it is reliable), or (ii) when its `seen_at` is older
      than the lock's ttl (`time_boxes.merge_lock_ttl_minutes`, the taker's own reading as for the lock; a live waiter
      refreshes it on every poll, so one that waits longer than the ttl is never stale), which covers another host's
      ticket and a reused pid. A killed head therefore costs the others one poll on this host, and at most the ttl
      elsewhere. (c) Clock skew: arrival order never reads a clock (R1); a ticket whose `seen_at` is later than the
      sweeper's clock by more than one minute ("dated in the future") is treated as stale, and so is one whose `seen_at`
      cannot be parsed; a clock that steps back by less than a minute does not age a live waiter out. (d) A `.q-` name whose
      content is not the record, or that is a directory, is never deleted by the sweep unless it is a regular file of this
      tool's name older than one hour, like the tool's own temporary files
    traces_to: [R-31, MG9]
    verified_by: >-
      planted tests, each red first: **the head gives up**: the head waits `--wait 0.5` behind a held lock and times out;
      the second taker, polling behind it, takes the lock within one poll of the head's exit (0.2 s plus a scheduling
      allowance stated in the test; the ttl is set to 10 minutes so it cannot be the ttl) and the head's ticket is gone;
      the same for a head interrupted by SIGTERM and for a head whose acquire raises; **a killed head**: a ticket written
      by a process then killed with SIGKILL (pid gone) does not stop the next taker, who proceeds within one poll and
      sweeps it with a stderr line; **a stale ticket from a crashed taker** of another host (a planted `host`) with
      `seen_at` older than the ttl is swept, and the same ticket younger than the ttl is not; a live waiter waiting longer
      than the ttl (ttl 1 second, wait 3 seconds, its ticket refreshed) keeps its place and is served before a later
      arrival; **skew**: a planted ticket dated 10 minutes in the future is swept, one whose `seen_at` is "not a time" is
      swept, and neither reorders the live takers; a taker that gives up leaves no ticket and no `.tmp-` debris (the
      common directory's listing is equal before and after)
    validated_by: "a gate PM kills a waiting `merge_gate.py --wait` in the throwaway repository and the waiter behind it is served at once; no hand removal of a ticket is ever needed or logged"
  - id: S0/WP22-R3
    text: >-
      **One spool of queued requests, defined once.** A request is a repository record that a party which must not take
      the merge lock (the watchdog, R4) or must not write a tracked file (the lock helper, R5) asks the next lock holder
      to commit. **Location:** `spool/` under the directory that holds the watchdog's heartbeat, `~/.glassbox/spool/`
      (`HOME` as the watchdog already reads it; never inside the repository, which the watchdog already refuses for its
      state file). **Format:** one file per request, `<ts compact>-<kind>-<id>.json`, written atomically (a private
      temporary name, then rename), holding `{"v": 1, "id", "kind", "ts", "payload"}`; `id` names the request's episode
      and `ts` (UTC) is when it was first raised. Two kinds exist: `watchdog-entry` (R4) and `lock-wait-summary` (R5); an
      unknown kind or version is left in place and reported, never guessed. **Who commits:** the merge gate, as an event: after
      its merges and its clean-tree check, under the lock it already holds, and before the classification of the merge, it
      runs the merged tree's `watchdog.py --drain-spool --root <top>` (the same way S0/WP20 R8 runs `--check-heartbeat`,
      with the gate's interpreter, bounded at 60 seconds), which applies every request, **in the order of `ts` then `id`**,
      and the gate commits the files changed as its own commit, a commit apart from R8's alarm commit, on the merged head
      before the checks, so that the tree checked is the tree pushed. The paths of the drain commit join the merge's
      classified paths as records paths (as R8's alarm path does). **Only after the push succeeds** does the gate delete
      the applied requests' files (the drain lists them in its output); a merge whose checks are red pushes nothing and
      leaves every request in the spool. **Idempotence:** a request applied twice is one entry. A `watchdog-entry` is
      applied by its check ref: if the inbox file already has an open item with that ref (`watchdog:<check>`), the item is
      updated in place only when the request's `count` is greater than the item's, and otherwise nothing changes; if it has
      none, the item is created with the request's `ts` and the next id the committer allocates under the lock. A
      `lock-wait-summary` is applied by its `id` (`LW-<first n>-<last n>`): a line with that `id` in the log is never written
      twice. So a crash between the push and the deletion, or a re-run of the drain, changes nothing. **A request that
      cannot be applied** (a malformed file, an item the inbox schema refuses) is moved to `spool/rejected/` with the
      reason beside it, reported on the gate's stderr, and never stops the merge. `append` does not drain (default; see
      Open design questions): it writes a line into the caller's own tree and commits nothing, so a drain there would
      leave uncommitted inbox edits in a PM's worktree. **A stale spool:** when nobody takes the lock for long, the spool
      waits; the record in the repository is a mirror, and the truth about the watchdog's liveness and alarms is its
      local heartbeat file and its local notification, which never wait for a drain. The watchdog reads the spool on each
      run and, if its oldest request is older than `gates.gate_pm_silent_hours` (an existing limit, 2 hours: the gate PM
      silent is exactly "nobody merging"), says so once per notification step of `gates.watchdog_notify_hours` in its
      notification, with the count and the age, and writes nothing to the repository
    traces_to: [R-31, R-29, MG9]
    verified_by: >-
      tests in `org/tools/tests/wp22/` and in the scheduled suite's throwaway-repository harness, red first: a planted
      request of each kind is applied by a gate run in the harness (`--checks-file` stubs) and is in the pushed commit,
      the file is deleted after the push and `records.py check` exits 0 on the result; **twice is once**: the same request
      drained twice (and a run killed between push and deletion, replayed) leaves one inbox item and one log line;
      **ordering**: three requests of different `ts` written in the reverse order are applied oldest first (their item ids
      ascend in that order); an escalation of the same check (a greater `count`, same `id`) updates the open item in place
      and never adds a second; a red check pushes nothing and the spool is byte-equal afterwards; a malformed file and an
      unknown kind land in `rejected/` with the merge's exit status unchanged; the drain commit touches only the inbox
      files and the log the requests name; a drain past its bound (a planted sleep) does not stop the merge and leaves the
      spool; the spool's location is under the test's `HOME`, and a test that the tool refuses a spool path inside the
      repository; a watchdog run against a spool whose oldest request is 3 hours old notifies once with the count and the age
      and again only at the next step
    validated_by: >-
      a watchdog entry raised while the lock is busy reaches `dev` in the next merge's commit, with the same text and
      `ts` it had when it was raised, once, however often the drain runs
  - id: S0/WP22-R4
    text: >-
      **The watchdog takes no merge lock, and its record is local first.** `org/tools/scheduled/watchdog.py` no longer
      calls `records_lock` at all: `merge_lock`, `lock_tool`, `tool_path`'s lock use, `publish`'s commit and push and the
      lock wait are removed (the constant `LOCK_WAIT_SECONDS` and `--lock-timeout` with them). A run reads the records (after
      the fast-forward of its own worktree, a git call on that worktree that needs no lock), runs its checks, and **the
      moment they finish**: stamps its heartbeat (the local file it writes today, only when every check completed), writes
      each entry it raises or escalates as a `watchdog-entry` request in the spool (R3), and notifies at once, in that
      order, with nothing in between that can wait on another party. A run that fails writes its failure the same way (the
      `watchdog:run-failed` request and the local `watchdog-failures.log` line it writes today) and notifies at once: no
      second wait for the failure entry. For the deduplication it used to do against the repository's open entries, the run
      reads both the inbox files in its worktree and the spool, so it never raises a second entry for a check already open
      or already queued. `--commit` and `--push` are still accepted and are no-ops with a note on stderr (the installed
      launchd plist passes them, and the new code must work under it unreloaded); the plist template drops them (D5). The
      gate's heartbeat check of S0/WP20 R8 is unchanged: it reads the **local** heartbeat file (`watchdog-last-run` under
      `HOME`) through `watchdog.py --check-heartbeat`, which is the truth for liveness and is never delayed by a drain;
      R3's drain runs before it in the gate, so an alarm request and the heartbeat alarm are both committed by the same
      gate run (two commits). The alarm that R8 appends for a stale heartbeat is written by the gate in its own worktree, as
      R8 says, and is not a request
    traces_to: [R-31, MG9]
    verified_by: >-
      scheduled-suite tests, red first: with the merge lock held by another taker for the whole test and records that
      raise an entry, a watchdog run exits 0 quickly, its heartbeat file is stamped, a `watchdog-entry` request is in the
      spool and the notification command was run (a recording stub), and `records_lock` was never run (a test patches
      the lock tool's entry points to raise and the module has no import of `records_lock`: `grep -n records_lock
      org/tools/scheduled/watchdog.py` finds nothing, exit status 1); a failing run (an unreadable limits file) writes the
      local failure line, the request and the notification, with no wait; a check raised twice in two runs gives one
      request file with a greater `count`; a check whose item is already open in the inbox gives no request; the old
      tests of the lock wait, the timeout, the legacy directory and the release not masking an error are removed with
      the code and replaced by these (named in the report, none weakened elsewhere); `--commit --push` together is accepted
      and changes nothing in the repository (the worktree is clean and `git log` unchanged after a run)
    validated_by: >-
      **the overnight load replayed**: gates back to back hold the lock for the whole test, and the watchdog still stamps
      its heartbeat and notifies within its own run time, and the gate's next run puts its entry in the repository
  - id: S0/WP22-R5
    text: >-
      **The lock wait is measured per taker, locally, and the gate folds a summary.** The helper appends one JSON line per
      call of `acquire` (one that waited, one that gave up, one that took the lock at once) to
      `glassbox-merge.lock.waits.jsonl` in the git common directory: a local append-only file beside the lock, never a tracked
      file, so no taker writes into a tree. A line has `n` (a sequence number, one more than the last line's, given under the
      `flock`), `ts` (UTC, the helper's clock at the end of the call), `taker` (the `--as` name), `kind` (`merge-gate`,
      `append` or `other`, from the name the caller gives), `wait_seconds` (from arrival to the end of the call, on the
      monotonic clock, so skew cannot make it negative), `position` (tickets ahead at arrival, 0 when first), `holder` (who held
      the lock at arrival, or null) and `outcome` (`acquired` or `gave-up`). It is written with one `O_APPEND` write after the
      ticket is removed; a failure to write it (a full disk) is a note on stderr and never changes the outcome. The helper keeps
      the last 10,000 lines (rewriting under the `flock`, `n` kept). `records_lock.py waits [--since <ts>]` prints per kind
      the count, the median, the 95th percentile, the largest wait and the gave-up count; read-only. **The fold:** in the
      gate's drain (R3) a `lock-wait-summary` request is made by the drain itself from the lines with `n` above the last
      folded one (the last `n` is recorded in the tracked log's last line, so no local state is needed and the fold cannot be
      lost or repeated): `{id: "LW-<first n>-<last n>", ts, first_n, last_n, from_ts, to_ts, kinds: {<kind>: {count,
      median_seconds, max_seconds, gave_up}}}`, and it is written as one line of the new log `ops/logs/lock-waits.jsonl`,
      **through `records.py append`'s own library path** (`recordslib/append.py`, in process, with the gate's lock token, so
      the future-`ts` rule, the schema and the union-merge discipline apply as for any log; the line's `ts` is the gate's
      clock). The log has a schema (`org/schemas/lock-waits.schema.yaml`), an entry in `org/records.yaml` (writers
      `[S0-gate]`, via `append`, `merge: union`) and a union-merge line in `.gitattributes`. Nothing is folded when no new
      line exists since the last fold (no empty lines). Takers never write the log
    traces_to: [R-29, R-31, MG9]
    verified_by: >-
      tests, each red first: a take that waits behind a holder writes one line with outcome `acquired`, the right `kind`,
      `position` 1 and a `wait_seconds` at least the holder's hold; a taker that gives up by timeout writes a line with
      outcome `gave-up` and its ticket is gone; an immediate take writes position 0; `ts` parses as UTC and is not later
      than the test's clock plus 5 seconds; an unwritable file leaves the take succeeding with a stderr note; a planted
      file of 10,500 lines is cut to 10,000 with `n` continuing; `records_lock.py waits` over a planted file prints the
      median and 95th percentile a test computes by hand; a gate drain over a planted file of 6 lines writes one summary
      line whose counts, median and max equal the hand computation and whose `last_n` is 6, a second drain writes nothing,
      a drain after 2 new lines folds exactly those 2 (`first_n` 7); a summary line with a future `ts` (a planted gate
      clock 10 minutes ahead) is refused by `append`'s rule and the merge goes on with the summary left for the next drain;
      the schema refuses a line lacking `id` or with a negative count; `git status --porcelain` is empty after a take in
      the throwaway repository (nothing tracked is written by a taker); `UV_PYTHON_PREFERENCE=only-managed uv run
      org/tools/records.py check` exits 0 on a tree with the log present and on the real repository
    validated_by: >-
      after the units have merged, one window of real merges shows, in `ops/logs/lock-waits.jsonl`, the waits per taker kind
      with their positions and gave-ups, which is the evidence for any retune of the ttl or the waits
  - id: S0/WP22-R6
    text: >-
      **Unchanged where nobody waits; tests never touch the real lock; the fairness bound is not flaky.** A single taker
      takes the lock with no visible delay (R1's test); the lock file, its token, ttl and reclaim behave as before (the WP2b
      tests unedited). No test of this package reads or writes the real common directory, the real lock, the real queue,
      the real spool or the real `ops/logs`: every test runs against a `git init` repository under `tmp_path` (the WP2b
      harness, `wp2bhelpers.make_repo`) and a `HOME` under `tmp_path`, and a test asserts the real common directory's listing
      and `~/.glassbox` are byte-equal before and after the package's tests. **Not flaky, by construction:** the helper
      takes an injectable clock and sleep (`now`, `sleep` arguments defaulting to the real ones), so the order, ttl,
      staleness and skew tests run on a fake clock with no real waiting; the process-level tests (the three loopers and the
      late taker, the replay) hold 0.2 s each and assert **order, never elapsed time**: the order in which holders acquired
      is read from the measure file's lines, and the late taker's place is compared with the number of tickets ahead of it at
      arrival (its acquisition index is at most that number); a wall-clock bound appears only as a generous hang guard (60 s)
      that turns a deadlock into a failure, never as the claim
    traces_to: [MG9]
    verified_by: >-
      the tests above; the fairness test repeated 20 times in one pytest call (a parametrised repeat), all green, the result
      pasted; the byte-equal listing test; the WP2b suite green unedited
    validated_by: "a reviewer reruns the whole package's tests three times, once under load, and gets the same result"
  - id: S0/WP22-R7
    text: >-
      **The one logged call and the shared files.** At approval the ACE logs one call naming, in `evidence`, the shared
      files this package changes: `org/records.yaml`, `org/schemas/lock-waits.schema.yaml`, `.gitattributes` and
      `org/PROTOCOL.md` (§12 and §13: a few sentences saying the lock has a queue in order of arrival, the watchdog takes no
      lock and records locally first, its repository record is a queued request drained by the merge gate, and the waits
      are measured). No limit key is added, so `ops/limits.yaml` and its schema are not touched
    traces_to: [MG9]
    verified_by: >-
      the reviewer finds each of the four names in the register call's line (`grep -c`, at least 1); `UV_PYTHON_PREFERENCE=only-managed uv run
      org/tools/records.py check` exits 0 on `dev` after each unit; `git diff --stat origin/dev` of the package's units lists
      neither `ops/limits.yaml` nor `org/schemas/limits.schema.yaml`
    validated_by: "a rule change is never unlogged (PROTOCOL §14)"
blast_zone:
  - "org/tools/records_lock.py"
  - "org/tools/recordslib/append.py"   # `_take` only
  - "org/tools/recordslib/spool.py"   # new
  - "org/tools/scheduled/watchdog.py"   # the lock and publish code removed, the spool writer and `--drain-spool` added: a large hunk; see Requests to the ACE about S0/WP20 for its order with U5, U6, U7
  - "org/tools/merge_gate.py"   # the drain step only, beside S0/WP20 R8's heartbeat step; merges after WP20's U7 (or its row flips with it)
  - "org/tools/tests/wp22/**"   # new
  - "org/tools/scheduled/tests/**"   # the merge-lock tests replaced (R4), the plist assertion
  - "org/tools/scheduled/launchd/glassbox-watchdog.plist"   # two arguments dropped
  - "org/records.yaml"   # one entry
  - "org/schemas/lock-waits.schema.yaml"   # new
  - ".gitattributes"   # one line
  - "org/PROTOCOL.md"   # §12 and §13, a few sentences
  - "ops/logs/lock-waits.jsonl"   # created by the gate's first fold, never by hand
factoring:
  boundaries: []
  capabilities_touched:
    - {capability: "the merge lock and merge gate", owner: S0}
    - {capability: "the scheduled watchdog", owner: S0}
    - {capability: "the records tool's logs and schemas", owner: S0}
  contracts_consumed: []
  contracts_provided: []
  shared_file_requests:
    - "org/records.yaml (the ACE's): one entry, `ops/logs/lock-waits.jsonl`, kind jsonl, schema `lock-waits.schema.yaml`, writers `[S0-gate]`, via append, merge union, batch immediate, note: folded by the merge gate's drain (R5)"
    - "org/schemas/lock-waits.schema.yaml (new, under `org/schemas/**`): the summary line of R5"
    - ".gitattributes (shared): `ops/logs/lock-waits.jsonl merge=union`"
    - "org/PROTOCOL.md (the ACE's): §12 and §13, a few sentences; rule text lands under the ACE's logged call naming the file (R7). S0/WP20 edits §7, §12 and §14 in other sentences"
    - "org/tools/scheduled/watchdog.py and org/tools/merge_gate.py (S0's; also edited by S0/WP20): see Requests to the ACE about S0/WP20"
team:
  - {role: build-engineer, units: 3, points: 7}
  - {role: reviewer, units: 1, points: 1}
---

## Purpose

The merge lock has no queue. The hourly watchdog waited up to 25 minutes for it but retried every 0.25 s, and the merge
gates and `append --wait` callers that were also waiting took the lock between holds; with gates back to back the watchdog
lost for the whole wait, recorded nothing and wrote no heartbeat (IN-ACE-53, the heartbeat stale since 04:53Z). Two
changes answer it, and a third makes them measurable.

1. **A first-in first-out queue** for the takers that must hold the lock: the gate and `append`. Every taker waits for
   those ahead of it and no more; a taker that leaves takes its own ticket; a dead taker's ticket cannot wedge the queue.
2. **The watchdog leaves the queue.** The chief engineer's rule is event-based rules rather than clock-based ones (DIR-39).
   The watchdog must stay on a clock, because it detects the absence of events and no event can signal an absence; but it
   does not need the merge lock to do that. It writes its heartbeat and its alarms locally and notifies at once; its
   record in the repository is a request in a local spool, committed by the next lock holder (the merge gate, an event
   that happens on every merge). A watchdog that no longer waits cannot be starved, and the wait it used to need, and the
   limit and rule that bounded it, go away (Requests to the ACE about S0/WP20).
3. **The waits are measured** per taker, in a local file; the gate folds a summary into a tracked log through the same
   spool, so no taker ever writes a tracked file and the record still reaches the repository.

**The queue and the event-driven spool are the lasting mechanism; the timings are tunables**, and the chief engineer expects
continued development of both. The **launchd calendar time** (`StartCalendarInterval` at a fixed minute) is not done: it
existed to put the watchdog's run in a quiet part of the hour for the lock, and a watchdog that takes no lock has no
reason to care where in the hour it runs. The heartbeat threshold is two periods, so a run that drifts by minutes changes
nothing. The quiet window of the gate PMs ends when U1 lands, for the same reason, and no key is added for it. The reload
of the launchd agent stays the chief engineer's act, and is not needed for this package to work (R4).

## Definition of good

Takers get the lock in the order they arrived; a taker that leaves or dies costs the others at most one poll; a watchdog
that arrives while the gates run back to back finishes its run, stamps its heartbeat and notifies without waiting for
anyone, and its entry reaches `dev` in the next merge's commit, once; the waits of every taker are measured and
summarised in the repository by the gate; where nobody waits nothing is different.

## Definition of good enough

S0/WP22-R1 to R7 met, shown by: each new test red before its change and green after, both pasted by the unit's report;
the replays of the overnight load (R1 and R4 validations) green; the fairness test green 20 times in one run; the WP2b
suite green unedited and the scheduled suite green with the merge-lock tests replaced as R4 states; a code-reviewer's (not
a trust reviewer's) rerun of the replays at acceptance; the checks below green on `dev` after each unit's merge. Not
claimed: that 0.2 s polling is the best interval (a constant of the helper), that a spool file survives a deleted home
directory, or that a request is in the repository before a merge happens (it is not; the local heartbeat and notification
are the immediate record).

## Definition of done

Good enough is met, no open item remains, and the ACE has accepted it by the record above. The chief engineer's reload of
the watchdog's agent (optional for function) is noted in the delivery record as pending until he does it; it does not
hold acceptance.

## Trace

| Requirement | Parent | Goal | Verification | Validation |
|---|---|---|---|---|
| R1 (the queue, one helper) | R-31 (the watchdog and merge gate are mechanical and do not starve); IN-ACE-53 | MG9 | the ACE's three-loopers test, arrival order, single taker, one-helper test | the night replayed for gates and appenders |
| R2 (a leaver takes its own ticket; nothing wedges) | R-31 | MG9 | head gives up, killed head, stale and future-dated tickets, no debris | a killed waiter's successor is served at once |
| R3 (one spool, drained by the gate) | R-31, R-29; DIR-39 | MG9 | drain, twice-is-once, ordering, red merge keeps the spool, rejected, stale notice | a raised entry reaches `dev` once |
| R4 (the watchdog takes no lock, records locally first) | R-31; DIR-39 | MG9 | lock held all test, run completes, spool written, no `records_lock` | the overnight load replayed: heartbeat and notice on time |
| R5 (the wait measure and the fold) | R-29, R-31 | MG9 | lines, give-up, statistics, fold idempotent, `append`'s rules, tree clean | a window of real waits in the log |
| R6 (unchanged alone; real state untouched; no flaky bound) | MG9 | MG9 | WP2b suite, byte-equal listings, 20-fold repeat | reviewer's three runs |
| R7 (the logged call) | `org/PROTOCOL.md` §14 | MG9 | grep of the call, `records.py check`, no limits file in the diff | rule change in the record |

## Team (the T8 template)

- **build-engineer**, 3 units, 7 points. Python tooling through uv only; tests first, each failing before its change and
  passing after, both outputs pasted, the red tests a separate commit (`.claude/agents/build-engineer.md`). No addition to the
  template.
- **reviewer**, 1 unit, 1 point: a fresh reviewer who reruns the units' checks and the replays. **Specialist at approval
  and acceptance: the code-reviewer** (`org/work-package-types.yaml`, T8). **No trust-reviewer**: this is not the trust path
  and no boundary B1 to B13 is touched. No systems architect: no contract is provided or consumed.

Units total 7 build points and 1 of review, 8 in all, the estimate (the plan's scale is 1, 2, 3, 5, 8, 13, 21), under the
cap of 21. The first brief was one build unit of 2 to 3 points, estimate 3; the event-driven watchdog and the spool touch
`watchdog.py`, the lock helper, `merge_gate.py` and `append.py`, and the measure's fold rides the same spool, so the honest
estimate is 8. If the ACE wants to keep this package at 5, the cut is U2 (the spool and the watchdog, 3 points) and U3
together into a package of their own, S0/WP23, after U1: this package would then be U1 (2) plus a review point, est 3,
and the fairness fix would land alone first.

### Indicative units *(default; the PM cuts them, each at most 8 points and about 2 hours; titles `S0/WP22-U<k>: <summary>`)*

| Unit | Points | Touches | Delivers | Waits for |
|---|---|---|---|---|
| S0/WP22-U1 | 2 | `org/tools/records_lock.py`, `org/tools/recordslib/append.py` (`_take`), `org/tools/tests/wp22/**` | R1, R2, R6: red tests first as their own commit (the ACE's three-loopers test, arrival order, head gives up, killed head, stale and future-dated tickets, one helper, the replay for gates and appenders), then the queue, the helper and its two callers | nothing |
| S0/WP22-U2 | 3 | `org/tools/recordslib/spool.py` (new), `org/tools/scheduled/watchdog.py`, `org/tools/merge_gate.py` (the drain step), `org/tools/scheduled/tests/**`, `org/tools/tests/wp22/**`, the plist template, `org/PROTOCOL.md` §12 and §13 | R3 (the watchdog-entry kind) and R4 | U1 merged; for the order with S0/WP20's units, see Requests to the ACE |
| S0/WP22-U3 | 2 | `org/tools/records_lock.py` (the measure, `waits`), `org/tools/recordslib/spool.py` (the `lock-wait-summary` kind), `org/tools/merge_gate.py` (none beyond U2's drain), `org/records.yaml`, `org/schemas/lock-waits.schema.yaml`, `.gitattributes`, `org/tools/tests/wp22/**` | R5 and R7's shared files | U1 and U2 merged |

U1 runs ahead of S0/WP20's remaining units; nothing in it needs them.

## Requests to the ACE about S0/WP20 (this package does not edit WP20)

Decision taken here: **the watchdog's lock wait, `time_boxes.watchdog_lock_wait_minutes`, becomes moot and is not kept.**
The queued-commit wait does not exist (the gate commits the request under the lock it already holds), so the key would
bound nothing. The requests:

1. **WP20 R6 and R7 and unit U5** (the key, the constant's removal, the rule that the ttl is below the wait, which is below
   the period): drop them. This package removes `LOCK_WAIT_SECONDS` and `--lock-timeout` itself (R4). U5 then has nothing
   left but its limits-order rule, which has nothing to order; the whole unit (2 points) can be dropped from WP20. If U5
   has already merged, U2 of this package removes the key, its schema line and the ordering rule in hunks of its own, with a
   limits `history` entry under the ACE's call.
2. **WP20 R11 and R12** (the failure path's total bound and the lock test's bound): vacuous, since nothing waits; drop them
   from U6.
3. **WP20 R9, R10, R13** (fast-forward first, the future-dated heartbeat, the job notes): unchanged and still wanted.
4. **WP20 R8 and unit U7** (the gate's heartbeat check): unchanged. It reads the local heartbeat file, which this package
   leaves as it is; this package adds the drain step before it in the same gate (R3), as a commit apart from R8's alarm
   commit. U7 and U2 both edit `merge_gate.py` at that step: whichever merges second is rebased by its author.
5. **Order in `watchdog.py`:** U2 removes the lock and publish code that WP20's U5 and U6 edit. The cleanest order is U2
   first, then U6 cut to R9, R10 and R13; if U6 merges first, U2 is rebased by its author and R11 and R12 are removed
   with the code.

## Clock-based rules that could be event-triggered (candidates for the next step-back; none is changed here)

The parameter is named where one exists; "stays" means the rule detects an absence, which no event signals, or is a human
or outside-world clock. Sources: `ops/limits.yaml`, `org/signals.yaml`, `org/tools/scheduled/jobs/`; `org/cadences.yaml` does not
exist yet (S0/WP17 builds it).

| Rule | Today | The event that could trigger it instead, or why it stays |
|---|---|---|
| `cadence.standup` | every 2 hours | a unit delivered, a gate item arriving or the gate's drain finding an open alarm; S0/WP20 R13 names this, the timer is the backstop |
| `cadence.sync` | each reporting window | a unit merged or a board change |
| `cadence.reporting_window` | daily | stays: it is the unit of the agent clock's burnup and step-back counts; `concurrency.step_back_units` (50 units landed) is already event-driven |
| `cadence.register_audit` | every 6 hours | N register lines or merges since the last audit; the `audit-missed` check stays on a clock as the absence detector |
| `cadence.clean_rebuild` | every 6 hours | a push to `dev` (CI already runs on it; S0/WP10) |
| `cadence.running_skeleton` | every 2 hours | a push to `dev` |
| `cadence.watercooler` | every hour | a PM session start or a unit boundary; the share limits (`lateral.watercooler_max_share`) already count, not time |
| `cadence.chief_engineer_report` | weekly | stays: human clock |
| `cadence.watch` | daily | stays: the outside world emits no event to us |
| `cadence.watchdog` | hourly | stays: detects absence; only its repository record is event-driven now (R3) |
| `cadence.debrief` | milestones and returned packages | already an event |
| `gates.latency_target_hours` | 1 | the arrival of an office item is the event that starts the handler; the time limit stays as the absence detector |
| `gates.queue_max_hours`, `gates.gate_pm_silent_hours`, `signals: watchdog checks` (`inbox-stale`, `alarm-stale`, `gate-pm-silent`, `inbox-incomplete`, `audit-missed`, `chief-engineer-waiting`) | 4 h, 2 h, and the checks' limits | stay: each detects something that did not happen |
| `gates.moving_hours` | 2 | a commit or a worklog line is the event; "work is moving" is a window over events, so it stays a window |
| `gates.watchdog_notify_hours` | [0, 4, 24] | stays: escalation steps are ages of an open entry; each watchdog run is the tick |
| `alarms.dev_red_hours`, `alarms.guard_block_hours` | 0.25 each | the red or the refusal is already an event (CI, the guard); the grace is a timer for "not fixed in time" and stays |
| `alarms.alarm_open_hours` | 1 | stays: an alarm not closed in time is an absence |
| `alarms.session_restarts_max` | per window | a count of restart events; could be checked at each restart instead of each window |
| `spend.extra_usage_windows`, `spend.extra_usage_lookback_days` | windows and days | a usage reading showing extra usage is the event; the lookback is a window over events |
| `time_boxes.unit_target_hours`, `scout_hours`, `spike_hours`, `trade_study_hours` | hours | stay as the absence-of-finish bound; could also trigger at a measured spend threshold |
| `time_boxes.merge_lock_ttl_minutes` | 20 | stays: a holder that died emits nothing; the dead-pid test in the lock is already the event form |
| `human.chief_engineer_silent_days`, `human.human_task_stale_days` | 3, 14 days | stay: absence on a human clock |
| `lateral.postboard_stale_hours` | 4 | the post being answered is the event; the limit detects no answer, so it stays |
| `lateral.watercooler_window_minutes` | 15 | stays: a session length |

## Contracts and boundaries

Provided: none. Consumed: none. Boundaries B1 to B13: none touched. Capabilities: the merge lock, the watchdog and the
records tool's logs are S0's (`docs/design/capability-map.yaml`).

## Risks

- **A polling waiter is not a notifier.** Each waiter wakes every 0.2 s; the cost is small and bounded. The queue makes the
  wait fair, not short: a full gate holds the lock about 8 minutes, and S0/WP20's tiers make holds short.
- **A ticket or a request is a file and can be stranded.** A SIGKILL leaves a ticket; R2's two tests bound the cost to one
  poll or to the ttl. A request in the spool waits for a merge; R3's stale notice says so, and the local heartbeat and the
  notification are the truth meanwhile. Nobody removes a ticket or a request by hand.
- **The repository record can lag.** Between a raise and the next merge the inbox in the repository does not show the
  entry (the notification and the heartbeat do). The watchdog's own `gate-pm-silent` and `inbox-incomplete` checks read
  the repository, so they may also see the entry late; they read the spool too (R4) to avoid raising twice.
- **The spool is per user on one machine.** A second clone of the repository on the same home would drain the same
  spool; both are the same repository and the applied requests are idempotent (R3), so the cost is one commit in the wrong
  clone at worst. Whether the spool belongs in the common git directory instead is an open design question.
- **A large hunk in a file WP20 edits three times.** See Requests to the ACE about S0/WP20; the later author rebases, never
  on `dev`.
- **The measure is local.** Its file lives in the common directory of one clone, as the lock does; the tracked summary is
  the shared record.

## Checks by exit status (each run from the repository root of a clean clone; each must exit 0)

- `UV_PYTHON_PREFERENCE=only-managed uv run ruff check .`
- `UV_PYTHON_PREFERENCE=only-managed uv run ruff format --check org/tools`
- `UV_PYTHON_PREFERENCE=only-managed uv run pytest org/tools/tests org/tools/scheduled/tests -q`
- `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check`

## Agent's defaults

- **Poll interval** 0.2 s, a constant of the helper; **ticket names** `glassbox-merge.lock.q-<sequence, 8 digits>-<random>`;
  **the sequence** is the largest in the queue plus one, given under the `flock`.
- **`kind`** in the measure is derived from the `--as` name the caller already passes (`append --as ...`, the gate's holder
  name); an unknown name is `other`.
- **Request file names** `<ts compact>-<kind>-<id>.json`; the drain's bound is 60 seconds.
- **Hand steps** are logged in the worklog with `note: manual`. Constraints that bind the units: Python only through uv; the
  repository is public (no secret, private path or personal name); no AI attribution in commits or documents; never a push
  to `main`; `dev` never rewritten; no agent touches the real merge lock, its queue, the real spool or `ops/logs` by hand,
  and no agent runs `launchctl`.

## Open design questions for the ACE

1. **Who drains.** Default: only the merge gate (R3). `records.py append` could also drain, but it writes a line into the
   caller's own tree and commits nothing, so a drain there would leave uncommitted inbox edits in a PM's worktree. If the
   ACE wants appenders to drain, they would need to commit, which changes `append`'s contract.
2. **Where the spool lives.** Default: `~/.glassbox/spool/`, beside the watchdog's heartbeat (per user). The alternative,
   the git common directory beside the lock and the waits file, is per clone and cannot be drained by a second clone; but
   the watchdog's worktree may not be a worktree of the clone the gate runs in, in which case the common directory would
   not be shared. Which clone the watchdog's worktree belongs to decides it.
3. **The stale-spool notice** reuses `gates.gate_pm_silent_hours` (2 hours) rather than a new key. If the ACE wants its
   own limit, it is one key and one history entry.
4. **S0/WP20 U5** (and its R6, R7, R11, R12) dropped, per the requests above; the ACE rules, and if U5 has merged the key
   is removed by U2.
5. **The estimate**: 8 as written, or the cut into two packages (this one est 3, the spool and the measure as S0/WP23).
