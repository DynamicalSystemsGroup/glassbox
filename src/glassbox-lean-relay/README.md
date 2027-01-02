# glassbox-lean-relay

S2's relay. It runs the Lean status library in two containers that one policy function builds, checks what the first left
for the second, and either returns the library's reply bytes untouched or emits the reply-level `no_result` with a fixed
cause from the closed list of contract lean-status v0 (`docs/design/contracts/lean-status.md`). It holds no meaning: it
never reads, maps, defaults or compares a status (F08).

## What it does, in the order of a call

1. Takes a private copy of the claim file into a new 0700 run directory (created with that mode in one call; the claim is
   opened with `O_NOFOLLOW | O_NONBLOCK`, then `fstat` checks regular file, one link, same inode as the checked path) and
   mounts the copy, never the path that was checked. The request's declaration may be `*` (every top-level theorem): the
   reply must then hold at least one claim.
2. Builds BOTH argv lists with `policy::build_argv` (the only command form, for the two stages) and asserts each against
   `policy::expected_argv` before anything starts. The image is named in ONE of two forms and exactly one of
   `RelayConfig.image_digest` / `RelayConfig.image_id` is set (both or neither is refused before anything starts). Each
   form has its own check and neither pattern admits the other: `image_digest` is `name@sha256:<64 lowercase hex>` (a
   registry digest); `image_id` is `sha256:<64 lowercase hex>` (the local image ID of an image built on this host, with
   no tag, short id, uppercase, flag, space or newline). CI builds the image and passes its ID in the same job (CI does
   not push to a registry), and the dev form is the local id as well; the digest form is for a registry image. The
   reference is carried verbatim into both containers' argv and covered by the argv assertion; a refused id is never
   echoed in the reply detail. The library is the
   compiled executable run directly (`RelayConfig.executable`, `RelayConfig.lean_path` as `LEAN_PATH`).
3. **Stage 1, `elaborate`**: the claim copy and the cache read-only and ONE writable mount, `/out`. The claim's code runs
   here. The relay ignores its stdout and its exit code except to bound time and resources (a timeout, a cancel, exit 137).
   Command: `<exe> elaborate /claim/claim.lean <decl|*>` with `GLASSBOX_STATUS_SCRATCH=/out`; the library writes
   `/out/handoff/` (`Claim.olean`, `export-<n>.ndjson` per declaration, `elab.json`). After stage 1 ends the relay stops
   its container by name (a failed stop is not a fault: `--rm` has normally removed it) BEFORE the tree is checked or
   mounted, and the tests pin that stage 2 never starts while stage 1's container is recorded as running.
4. **The handoff check**: the directory stage 1 wrote is walked; every entry must be an expected, single-link, bounded
   regular file (`RelayConfig.handoff` is `Option<Handoff>`: `None` is refused with `RequestRefused` before any run
   directory or container exists, and a `Handoff` cannot be empty, so no config means "the directory must be empty";
   the product sets `Some(library_handoff())`, which lists the library's three names, where `<n>` in
   `export-<n>.ndjson` is one or more ASCII digits; its byte caps are the relay's own, the library README gives none, and
   none is required); a symlink, special file, hard link, extra name, oversize file or missing required
   file reads `artefact_missing_or_mismatched`, and stage 2 never starts. Nothing is copied: the directory itself is mounted.
5. **Stage 2, `judge`**: a fresh container with a different name that shares only that directory, mounted read-only at
   `/in` (the handoff is `/in/handoff`, `GLASSBOX_STATUS_HANDOFF`), with no writable bind mount; `--read-only` plus the
   `/tmp` tmpfs is its scratch (`GLASSBOX_STATUS_SCRATCH=/tmp`). Command:
   `<exe> judge <decl|*> /claim/claim.lean`, the mounted claim as the second argument. Its stdout is the library's reply: checked against the embedded v0
   schema and returned byte for byte, or replaced by the fixed-cause fault.
6. On a timeout or a cancel the runner kills the process group it started, then runs the mandatory stop program
   (`docker kill NAME`) and reports if that failed. Each stage gets the request's full wall clock.

## Limits recorded here (conditions for U1 and U4)

- **C1, provenance of stdout (interface requirement for U1 and U4).** The relay trusts stage 2's stdout: an exit 0 and a
  v0-valid reply that names the requested declaration are returned as they are. The stage split is the mitigation: the
  claim's code runs only in stage 1, whose stdout and exit code are ignored and which is gone before stage 2 starts; stage
  2 is a fresh container that sees stage 1's directory read-only after the handoff check. What the claim can still do is
  write the handoff files with chosen content, so the library's `judge` must treat them as untrusted input. U4's
  real-container tests must plant claims that print a complete forged reply and exit 0, that write the handoff files with
  chosen content, and that kill the process; until they pass, "every status comes from Lean" rests on U1's design, not on
  this crate.
- **N5, interface notes for U4.** (a) A timeout that fires before the container exists leaves nothing for the stop program
  to stop, and a failed stop of a container that is already gone is reported as information for stage 1 (the stop after a
  stage 2 kill), not as a failure: U4 must show no `glassbox-relay-*` container is left after each fault. (b) `docker
  inspect` must be run on both started containers (see C2), including the read-only `/in` mount of stage 2. (c) On a
  daemon with user-namespace remapping the container's user and the host's differ: the 0777 handoff directory and the
  cleanup limit of C3 must be re-checked there.
- **C2, the argv assertion is a tripwire, not an oracle.** `build_argv`, `expected_argv` and the golden list in the
  tests are written by one author in one crate. U4's real-container test must run `docker inspect` on a started container
  and assert network `none`, read-only root, `CapDrop ALL`, `no-new-privileges`, the user, memory and swap, pids, cpus,
  exactly three mounts (stage 1: exactly one read-write and it is `/out`; stage 2: none read-write, `/in` read-only), and
  no `Privileged`; and it must show the
  container is gone after a timeout.
- **C3, no byte quota on `/out`.** The output directory is a bind mount the claim can fill (only `/tmp` has a size
  limit). Cleanup of the run directory can fail: on Linux a directory the container's user creates under `/out` cannot be
  removed by a host user. `Outcome::close()` reports that in `detail` (`cleanup FAILED ...`); dropping the outcome tries
  silently. A size-limited volume for `/out` is the chosen bound to build; U4 must run a claim that writes a subdirectory
  and a large file and show the host state afterwards.
- **The F08 scan is a tripwire.** It flags the forms listed in `src/scan.rs` outside one named function
  (`validate.rs`, `reads_unknown_status_word`) and states what a text scan cannot see there. Review is the control.
  Each crate owns its scan: this one covers only this crate's own `src/` (`scan::own_src_dir`), never a sibling crate's.
  The MCP crate is covered by its own scan, which allows the contract's disposition-to-exit-code map and the tool and
  command name; neither crate may read a status word per claim.
- A failed container stop is a fault with a `detail`, never silence: the container may still be running.
- In stage 2 a non-zero exit is `crash` (137 is `resource_limit`), even with a valid reply on stdout. In stage 1 only 137
  counts. The relay returns no artefact; but a required handoff file that stage 1 did not write stops the call before
  stage 2, so the library must always write the files marked required.
- The stage 2 `judge` command takes the declaration only; the stage 1 claim copy is mounted in both containers.
- The scan's known limits (line-based exemption, `tests/` skipped at any depth, embedded-literal forms, non-`.rs` files)
  are listed in `src/scan.rs`.

## Tests

`cargo test --offline` from the repository root. The tests use the provider's fixtures under
`docs/design/contracts/lean-status-fake/` and throwaway directories; no container is started. The real-container tests
are U4's.
