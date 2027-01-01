# Pool log (S0/WP7-U3)

Throwaway spike log for the pool half of R3. Unit U7 assembles the spike's LOG.md from the units' logs. One host (a 4-CPU, 8 GB
container runtime, linux/arm64), a few runs: these are measurements, not a benchmark.

## 2027-01-01: the keyed REPL pool, its tests and its measurements

What it is: `spikes/walking-skeleton/pool/` is a crate of its own (`glassbox-pool`, std only, no dependency, `[workspace]` empty so it
joins no other manifest; the server U2 depends on it by path `../pool`). `run.sh pool` builds (warnings denied), tests and measures
INSIDE the `glassbox-skeleton` container (Rust 1.92.0 and the REPL pinned at a82fa1a9 are in the image); the Mathlib volume is mounted
read-only; cargo's target directory is inside the container (`/tmp`), so nothing is built on the host. `run.sh pool test-only` skips the
measurement. The measurement writes `results/pool.json` (not committed: `results/` is the spike's run output).

The tests run against the REAL REPL (no fake of mine), with the header `import Lean` (quick to spawn). Each is a stated behaviour of R3:

| test | behaviour |
|---|---|
| `same_key_same_process_other_key_other_process` | keyed by import header: one process per key, reused; shutdown leaves no process |
| `reply_is_the_repls_text_unchanged` | the pool returns the REPL's reply text and never reads it |
| `timeout_kills_the_group_and_respawns` | a timeout kills the whole process group of the pid the pool started (checked by `ps`), respawns a new process, records the time, and the next call works |
| `late_reply_is_never_the_answer_to_the_next_call` | a command answering after its timeout: its marker never reaches the next call |
| `recycles_after_max_uses` | the (max_uses+1)-th call runs on a new process; the old group is gone |
| `a_crashed_repl_gives_an_error_and_is_respawned` | a REPL killed from outside gives `Crashed`, then a fresh one answers; no retry |
| `cancel_in_flight_kills_and_leaves_no_orphan` | a cancel token set mid-call returns `Cancelled`, the group is gone by `ps` |
| `a_reply_streams_line_by_line_and_the_lines_make_the_reply` | the callback sees lines as they arrive; they make the reply |
| `call_ids_are_distinct_and_increasing` | every call carries an id; the reply carries the id of its call |

Red then green: the tests were first committed against a stub whose every call returns `NotImplemented` (9 failed, 0 passed). The first
green run found a fault in MY TESTS, not the pool: `IO.sleep` is `BaseIO`, so my sleeping `#eval` was a type error that the REPL
answered at once; the three tests that needed a long command then saw `Ok` where they expected `Timeout`/`Cancelled`. Fixed with
`show IO Unit from` in the green commit (that edit to `tests/pool.rs` is in the green commit, not the red one). The next run had one failure
in the test that checks the group is gone after shutdown: SIGKILL is asynchronous for the other members of the group and a killed
process is a zombie until its parent reaps it (the container's PID 1 was `bash`). Fixed in the test (poll up to 3 s, a zombie is not
alive) and by `docker run --init`.

### Design, as built

- Key = the import header text. The pool sends it as the first command of a fresh REPL (which yields environment 0) and then sends every
  command as `{"cmd": ..., "env": 0}`. It never reads the header's reply; an import that fails gives a reply from Lean and
  every later command an error from Lean, passed through. A spawn that produces no reply within `startup_timeout` is `Spawn`.
- One REPL process per key, in its own process group (`CommandExt::process_group(0)`, std). Kill = `kill -KILL -- -<pid>` (the `kill` of
  procps, in the image) on the pid the pool started, then `wait`. `lake env` is the REPL's parent here; killing the group takes both.
- A reader thread per REPL sends lines down a channel; a reply is the lines up to a blank line. The channel belongs to the process: when
  the process is killed its channel is drained and dropped, the lines found are logged as `dropped-late` (`Pool::events()`), and a new process
  has a new channel, so a late reply has no route to the next call. (The REPL answers one request at a time; with one call in flight per key,
  this is also why the wrong call cannot be answered: the reply is read only by the call that wrote the request.)
- Errors are causes only: `Timeout`, `Cancelled`, `Crashed(text)`, `Spawn(text)`. No status word exists anywhere in the crate.
- Recycling: a counter of served commands per REPL; when it reaches `max_uses`, the next call first kills and respawns (event `recycle`).
- Timeout, cancel and crash each kill the group and respawn eagerly (the respawn, with its import, is inside the failed call's time, and
  `Pool::last_respawn()` is the kill-to-ready time). `prewarm(key)` starts a REPL ahead of the first call.
- `call_with(key, cmd, timeout, &Cancel, &mut on_line)`; `call` is the same without cancel and streaming. One `&mut Pool`, one call at a
  time: the pool is not thread-safe. The server U2 needs either a `Mutex<Pool>` held for a call (which serialises ALL keys) or one pool
  thread per key; a finding for the server, not solved here.

### Measured (one host; `results/pool.json`; two runs of the full step, both exit 0)

Header `import Mathlib.Tactic`, Mathlib from the cache volume (page cache not dropped between runs):

| figure | run 1 | run 2 |
|---|---|---|
| REPL start, first of the run ("cold") | 21.0 s | 4.5 s |
| REPL start, after a kill ("warm") | 4.5 s | 3.5 s |
| trivial command (`example : 1 + 1 = 2 := rfl`), median of 30 | 5.6 ms | 5.4 ms |
| the same, min / max | 4.0 / 39.9 ms | 4.2 / 21.3 ms |
| timeout kill to new REPL ready | 3.55 s | 3.06 s |
| cancel kill to new REPL ready | 3.69 s | 1.87 s |
| RSS of one REPL (group) | 3.25 GB | 3.29 GB |
| PSS of one REPL (group) | 2.66 GB | 2.78 GB |
| three REPLs on one header: start each (three pools, in turn) | 3.2, 4.6, 5.5 s | 2.8, 3.1, 3.6 s |
| three REPLs: RSS each / sum | 3.27 GB / 9.82 GB | 3.27 GB / 9.82 GB |
| three REPLs: PSS each / sum | about 1.0 GB / 2.99 GB | about 0.99 GB / 2.96 GB |
| orphans after timeout and after cancel (`ps`, zombies not counted) | 0, 0 | 0, 0 |

Reading: the import, not the process, is the cost: a cold start is 3 to 21 s and depends on whether Mathlib's files are in the host's page
cache (my first probe, before these runs, took 41 s). Kill-to-respawn is the same cost (about 2 to 3.5 s warm), so a timeout costs the
caller the timeout plus that. RSS counts file-backed `.olean` pages that the REPLs share; the PSS sum shows that three REPLs on one header cost
about 3 GB together, about the same as one REPL's PSS when it is alone (2.7 GB), because the first REPL is charged the whole of what the others later
share. Against the 8 GB container figure of S0/WP7c's benchmark, one Mathlib REPL is about 3 GB and a few REPLs fit only because they share.
The cold figure misses the 25% tolerance of R3 between my two runs (21.0 s against 4.5 s): it is the host's page cache, not the pool; the
other figures are within 25% except the cancel respawn (3.7 against 1.9 s) and the later starts in the three-REPL row. R3's tolerance
needs either a stated page-cache state or a tolerance on the warm figures only; that is a finding for the PM and U7.
The figures are those of "three pools of one REPL each on one header", not of one pool with three replicas of a key: the pool keys by header and
has one REPL per key. Replicas per key are not built (a finding for the server's pool-key choice).

### Not done, and what the scope did not foresee

- rustfmt and clippy are not in the image (rustup minimal profile), so Tier 0's `cargo fmt --check` and `cargo clippy -- -D warnings` were NOT run.
  Only `cargo build` with `RUSTFLAGS=-D warnings` and `cargo test` ran. Adding the components is a fetch of binary content and needs the ACE's approval.
- The real cancel is a kill: the REPL has no cancel of its own, so cancelling a call costs the REPL's whole environment (the import, 2 to 3.5 s
  with Mathlib) and any state the key had. A "cancel" that keeps the REPL warm does not exist with this REPL.
- The pool keeps no state across a kill: environments other than 0 are not used; a proof session that wants to continue from an earlier result
  would need the REPL's `env` numbers, which the pool does not parse. This is S2's question; here it is a consequence of passing replies through unread.
- Not thread-safe (above). No request-id on the wire: ids are the pool's own call ids; the server's request ids are its own to map.
- stderr of the REPL is discarded. Memory per REPL is not limited.
- The measurement's "cold" is the first start of a run, not a dropped page cache (the container cannot drop it).
