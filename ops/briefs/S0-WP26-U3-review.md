# S0/WP26-U3 review (fresh reviewer)

Unit: `glassbox` binary, `glassbox status`, MCP tool `status` (src/glassbox-mcp). Branch S0-WP26-U3, commit d4098bc (plus a9ecda7), on U0's 541149f.
Environment: macOS arm64 host, cargo offline with the populated lock, `--locked`; target dir and the mutant copy in the session scratchpad; the worktree was not touched (git status clean after).

## Verdict: PASS, with five non-blocking notes (N1 to N5) the PM should decide on

No blocker found. Every stated check ran and is green; the planted failures I made go red where they should. N1 (the scan can be evaded by a typed-enum spelling) is the one I would want a decision on before the trust reviewer reads the chain.

## Checks run (each with the sentence a pass certifies)

1. `cargo fmt --all -- --check`: rc 0. Certifies: formatting is clean.
2. `cargo clippy --locked --offline -p glassbox-mcp --all-targets -- -D warnings`: finished, rc 0. Certifies: no lint warnings in the crate or its tests.
3. `cargo test --locked --offline -p glassbox-mcp`: 21 tests pass, 0 fail (door_identity 7, faults 4, mcp_conformance 2, no_status_parse 3, path_rules 5). Certifies: the unit's own tests are green on this host. No network was needed.
4. Byte identity (T8): `cli_json_bytes_equal_the_library_bytes_for_every_fixture`, `mcp_payload_bytes_equal...` and `the_three_byte_strings_are_equal_for_every_fixture` compare against the index of U0's fake (at least 20 fixtures, all of them, plants and causes; the fixture files are read from the fake's directory, not copied). Certifies: for every U0 fixture, CLI `--json` bytes = MCP text payload bytes = fixture bytes. Caveat: the MCP leg is over an in-process duplex with a fixture relay; the binary over real stdio is only exercised with no relay wired (see N3).
5. Exit codes map only `disposition`: `exit_code` is a `match` over the `Disposition` enum only (0, 10, 11, 12, 13); faults 2 (usage), 3 (refused path), 4 (fault). Tests assert the mapping against a table written independently in the tests' shared support module from the fixture's own `disposition`. Floor items never exit 0: `a_proved_disposition_with_floor_items_never_exits_zero` (six floor plants all exit 10; smoke exits 0) and parse refuses `all_proved` beside any listed floor item (fault exit 4, tested in the faults test file). Certifies: a proved-with-floor-items reply cannot exit 0.
6. Path rules (T7): the path-rules test file refuses 16 inputs through the CLI (with and without `--json`) and through the MCP tool, and asserts the relay's `seen` list is empty afterwards: symlink to a file inside and outside the root, symlinked directory components, `..` (leading and middle), absolute outside the root, `/etc/hosts`, `-smoke.lean`, `--version`, `-rf/smoke.lean`, a directory, a missing file, empty, newline, NUL. Accepted paths reach the relay absolute and never starting with `-`. Certifies: the refused shapes never reach the relay through either door.
7. Unknown shapes are faults: 13 bad replies (empty, not JSON, array, `{}`, version 1, no version, unknown status word, unknown disposition, extra field, no claims, all_proved beside a floor item, invalid UTF-8, truncated) each give CLI exit 4 with empty stdout and a tool error over MCP; a relay that errors gives exit 4. Certifies: an unknown shape is never shown as a status or result.
8. Caption in the MCP tool description: `the_binary_speaks_standard_mcp_over_stdio` starts the built binary (`glassbox mcp --root ...`), drives it with the SDK's client (initialize, tools/list gives exactly one tool `status`, description contains the caption, input schema requires `path`, call, refused path, unknown tool), and exits cleanly. `TOOL_DESCRIPTION` also states the caption. Certifies: a standard MCP client sees the caption in the tool list.
9. Command is `status`, not `verify`. Run by hand on the built binary:
   - `glassbox status plant-smoke.json` -> `glassbox: relay unavailable: no relay is wired into this build (S0/WP26-U2's glassbox-lean-relay is not linked yet)`, rc=4
   - `glassbox verify x` -> `unknown command "verify"` plus usage, rc=2
   - `glassbox status -- -x` -> `path not allowed: a path that starts with '-' is never allowed ...`, rc=3
   - `glassbox status --json ../lean-status.md` -> `path not allowed: the path holds '..' ...`, rc=3
   Certifies: the binary refuses `verify`, refuses bad paths, and with no relay wired faults rather than answering.
10. Supply chain. Cargo.toml pins `rmcp = "=3.17.1"` (exact) with `default-features = false`; Cargo.lock has `rmcp 3.17.1`, registry source, checksum `1926ae6175835d2965f93664808b54539fee7e5a9a788369c3d23e7424627739`; `rmcp-macros 3.17.1` checksum `d8e03f27f6bbaefe16982bb28f011670157ab4272afc718a037d1c73535cdd6f`. Lock: 98 packages = glassbox-mcp + 97 registry crates (97 checksums; no git sources). Top-level direct dependencies: 4 (rmcp, serde, serde_json, tokio; the dev-dependencies are the same two crates rmcp and tokio with more features, so no extra crate). Transitive: 93. Note that `serde`, `serde_json` and `tokio` are not pinned exact (`"1"`), which the brief allowed only for the SDK: they need the PM's or the ACE's nod as "any other crate ... needs asking first". Transitives by name (from the lock): bitflags bumpalo bytes cfg-if cfg_aliases darling darling_core darling_macro dyn-clone equivalent errno futures futures-channel futures-core futures-executor futures-io futures-macro futures-sink futures-task futures-util getrandom hashbrown ident_case indexmap itoa jiff jiff-core jiff-static js-sys libc log memchr mio nix pastey percent-encoding pin-project-lite portable-atomic portable-atomic-util proc-macro2 process-wrap quote r-efi ref-cast ref-cast-impl rmcp-macros rustversion schemars schemars_derive serde_core serde_derive serde_derive_internals serde_path_to_error signal-hook-registry slab socket2 strsim syn (two versions) thiserror thiserror-impl tinyvec tokio-macros tokio-stream tokio-util tracing tracing-attributes tracing-core unicode-general-category unicode-ident unicode-normalization uuid wasi wasm-bindgen (and its macro, macro-support, shared) the windows crates (windows, -collections, -core, -future, -implement, -interface, -link x2, -numerics, -reference, -result, -strings, -sys, -threading, -time) zmij. Many are target-conditional (windows, wasm, r-efi) and not built on linux or macOS.
11. CI: `.github/workflows/ci.yml` adds job `mcp` on ubuntu-24.04 and ubuntu-24.04-arm: `cargo fmt --check`, `cargo clippy --locked --all-targets -- -D warnings`, `cargo test --locked -p glassbox-mcp` (this includes the conformance test). The checkout action is pinned by digest as elsewhere. I could not run CI; a green run on both architectures is not shown here.
12. `records.py check` in the scope worktree: must read 0 findings before commit (first run flagged a path in this text; fixed).

## Planted failures (mutants on a copy in the scratchpad; the worktree untouched)

`org/tools/mutate.py` was not tried: it runs pytest only and this is a Rust crate, as the brief says. Each mutant is a whole-file replacement of one source file in a copy under the scratchpad.

- M1 path: `symlink_metadata` -> `metadata` (symlinks followed, refusal dead). Red: `the_cli_refuses_each_plant_and_the_relay_is_never_asked` ("symlink to a file inside the root: refused exit code ... relay unavailable: no fixture named link", so the relay was in fact reached) and `the_mcp_tool_refuses...` FAILED. Killed.
- M2 path: leading-dash check deleted. Red: the same two tests FAILED. Killed.
- M3 bytes: `status_of` re-serialised the reply through serde_json. Red: `cli_json_bytes_equal...`, `mcp_payload_bytes_equal...`, `the_three_byte_strings_are_equal...` FAILED (bytes differ). Killed.
- M4 exit mapping: `ProvedWithFloorItems => 0`. Red: `a_proved_disposition_with_floor_items_never_exits_zero` FAILED at the `assert_ne!(code, 0)` (plus the byte and rendering tests, because my cut-down copy of reply.rs broke those too; the named test is the relevant kill). Killed.
- M5 scan evasion (see N1): `if matches!(c.status, ClaimWord::Proved) && ...` planted in `parse`. The scan test `the_crate_source_passes_the_scan` stayed GREEN. Not killed.
- M6 by reading, not run: deleting the `..` check does not make any refused plant pass, because `Component::ParentDir` is dropped when the parts are built, so `../outside/x` becomes `outside/x` under the root and is missing. The check is defence in depth, but no test pins it. A plant like `sub/../smoke.lean` (which resolves to a file that exists) would pin it.

## Read of the Rust code for B11 (not only the scan)

- reply.rs never compares or maps a claim status: the claim's `status` is a typed `ClaimWord` enum that is only deserialised and printed via `word()`. The one mapping is `exit_code` over `disposition`.
- It does know the claim status vocabulary (the enum rejects an unknown word as a shape fault) and `matches!(file.disposition, Disposition::AllProved)` in `parse` compares a disposition to look for floor items beside "all proved". Both are defensible guards, neither touches a claim status, but the second is a cross-field check beyond "maps only the disposition" (safe direction: turns a bad reply into a fault).
- The MCP door returns the relay bytes as the one text content and a fault as `is_error`; a non-UTF-8 reply becomes a tool error.

## Notes for the PM (non-blocking)

- N1 (scan hole, the question asked): yes, a planted comparison can pass the scan with a different spelling. The scan works on lines, status words as whole words and the names Status/Verdict. `matches!(claim.status, ClaimWord::Proved)` (the crate's own type, CamelCase variant) or `match c.status { ClaimWord::Failed => ..}` is not flagged (M5 shows the crate scan green with it planted), nor is a comparison split over lines, or built with `concat!`. The brief's literal requirement (passes this crate, fails a planted comparing file) is met; the hole is real. Suggested cheap closure: flag `ClaimWord::` and `Disposition::` variants anywhere outside the `exit_code` function and the enum definitions, and any `.status` field access. The trust reviewer should know.
- N2: a reply whose claim says `failed` but whose `disposition` is `all_proved` (and no floor items) parses and exits 0. I showed it with a probe test in the copy (`PROBE exit=0`). By design (Rust maps only the disposition and the library is the source), but the PM should confirm that the library side and the schema guarantee disposition = function of claims, because this door will not catch it.
- N3: the shipped binary wires `UnwiredRelay` (every call is a fault) since U2 is not linked; the byte identity over the real stdio binary is therefore not exercised, only in-process over a duplex. That becomes U2's or the integration unit's check.
- N4: `serde`, `serde_json` and `tokio` are non-pinned additions beyond the pre-approved SDK (see check 10); the brief says any other crate needs asking first, so the PM should record that it was allowed.
- N5: the unpinned `..` check (M6).

## Not done

No CI run, no amd64, no Docker, no real relay (none exists yet), no mutate.py run. Scratch copies were created only under the session scratchpad and removed afterwards.
