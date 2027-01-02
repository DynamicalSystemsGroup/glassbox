# glassbox-lean-relay

S2's relay. It runs the Lean status library (`lake exe glassbox-status <claim> <declaration>`) in a container that one policy
function builds, copies the output directory out with refusals, and either returns the library's reply bytes untouched or
emits the reply-level `no_result` with a fixed cause from the closed list of contract lean-status v0
(`docs/design/contracts/lean-status.md`). It holds no meaning: it never reads, maps, defaults or compares a status (F08).

## What it does, in the order of a call

1. Takes a private copy of the claim file into a new 0700 run directory (open with `O_NOFOLLOW`, then `fstat` checks
   regular file, one link, same inode as the checked path) and mounts the copy, never the path that was checked.
2. Builds the argv with `policy::build_argv` (the only command form) and asserts it against `policy::expected_argv`
   before anything starts. The image must be named `name@sha256:<64 hex>`.
3. Runs it through a `ContainerRunner`. On a wall-clock timeout or a cancel the runner kills the process group it started,
   then runs the mandatory stop program (`docker kill NAME`) and reports if that failed.
4. Only then looks at what the run left: the reply is checked against the embedded v0 schema, and the output directory is
   copied out refusing symlinks, special files, hard links, directories, unexpected names and oversize files.

## Limits recorded here (conditions for U1 and U4)

- **C1, provenance of stdout (interface requirement for U1 and U4).** The relay trusts the library's stdout: an exit 0 and
  a v0-valid reply that names the requested declaration are returned as they are. The library must therefore run the claim
  as a separate process whose streams it captures, and write its reply where the claim's process cannot. U4's real-container
  tests must plant claims that print a complete forged reply and exit 0, that write the expected artefact with chosen
  content, and that kill the library process. Until that passes, "every status comes from Lean" rests on U1's design, not
  on this crate.
- **C2, the argv assertion is a tripwire, not an oracle.** `build_argv`, `expected_argv` and the golden list in the
  tests are written by one author in one crate. U4's real-container test must run `docker inspect` on a started container
  and assert network `none`, read-only root, `CapDrop ALL`, `no-new-privileges`, the user, memory and swap, pids, cpus,
  exactly three mounts of which exactly one is read-write and it is `/out`, and no `Privileged`; and it must show the
  container is gone after a timeout.
- **C3, no byte quota on `/out`.** The output directory is a bind mount the claim can fill (only `/tmp` has a size
  limit). Cleanup of the run directory can fail: on Linux a directory the container's user creates under `/out` cannot be
  removed by a host user. `Outcome::close()` reports that in `detail` (`cleanup FAILED ...`); dropping the outcome tries
  silently. A size-limited volume for `/out` is the chosen bound to build; U4 must run a claim that writes a subdirectory
  and a large file and show the host state afterwards.
- **The F08 scan is a tripwire.** It flags the forms listed in `src/scan.rs` outside one named function
  (`validate.rs`, `reads_unknown_status_word`) and states what a text scan cannot see there. Review is the control.
- A failed container stop is a fault with a `detail`, never silence: the container may still be running.
- Non-zero exit is `crash` (137 is `resource_limit`), even with a valid reply on stdout. The artefact list applies to every
  reply, so the library must always write the expected artefacts.

## Tests

`cargo test --offline` from the repository root. The tests use the provider's fixtures under
`docs/design/contracts/lean-status-fake/` and throwaway directories; no container is started. The real-container tests
are U4's.
