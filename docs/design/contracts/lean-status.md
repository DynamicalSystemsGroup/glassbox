# Contract: lean-status, version 0

The typed answer to "what is the status of this claim". Schema: [`lean-status.schema.json`](lean-status.schema.json). Fake:
[`lean-status-fake/`](lean-status-fake/). Tests: `tests/contracts/test_lean_status.py`. This is the slice of the
lean-status contract that S0/WP26 builds (v0); it is not a second status contract, and it does not change LD1.

## Provider, consumers, version

- **Provider: S2.** The Lean library (`GlassboxStatus`) is the only place a status, a floor item or `export_check` is
  computed, and it computes the file-level `disposition`. The S2 relay (`glassbox-lean-relay`) emits the reply-level
  `no_result` for the faults it detects, and otherwise passes the library's bytes through unchanged.
- **Consumers, as listed:** S7 and S8 (capability map). S1's `glassbox` binary and renderer are **not** a listed consumer:
  they reach status through S2's relay (`lean-runtime`, which incorporates this contract by reference) and only pass the
  reply through and map `disposition`.
- **Version rule.** Every reply and request carries `"version": "0"`, the only value the schema accepts. A change that
  adds, removes or renames a field, or adds a member to a closed list (status, disposition, cause, floor kind), is a new
  version, decided by S2's PM with the consumers. A reader that meets another version treats the reply as
  `no_result` with cause `malformed_output` and never guesses.

## The reply

One of two shapes (`$defs/reply`).

| Shape | Carries | Emitted by |
|---|---|---|
| file reply | `version`, `disposition`, `claims` (one or more) | the library |
| fault reply | `version`, `disposition: "no_result"`, `no_result {cause, emitted_by: "relay"}` | the relay |

**Per claim** (`$defs/claim`, every field required unless noted):

- `declaration`: the declaration the status is of.
- `status`: `proved`, `open`, `failed` or `no_result` (LD1). A status is a function of Lean's verdict alone (F12, F13); a
  Lean error on a claim reads `failed` and Lean's messages are quoted.
- `no_result {cause, concerns}`: present exactly when `status` is `no_result`. `cause` is from the closed list below;
  `concerns` is an optional array of strings naming what the no_result is about (for example `status`, `export_check`;
  F10). The reply-level `no_result` takes the same optional `concerns`.
- `floor_items`: every floor item beneath the declaration, each `{kind, declaration}` with `kind` from the closed list
  (T11): `sorry`, `axiom`, `native_decide`, `decide_native` (`decide +native`), `partial`, `implemented_by`, `extern`,
  `unsafe`, `opaque`, `debug_skip_kernel_tc`, `lean_of_reduce_bool`, `macro_introduced_axiom`. Kinds not on the list and
  declarations of `Init`, `Std` and `Lean` are a known hole (S0/WP26-R4), not a reason to read a claim clean. An
  optional `detail` string on a floor item carries what F10 needed (for `implemented_by`, the target).
- `messages`: Lean's own `--json` messages, verbatim and never rewritten (a counterexample reaches the reader here).
- `export_check`: `{value: accepted | rejected | no_result, cause, provenance: "lean_library"}`. `cause` is present
  exactly when `value` is `no_result`; `not_run` is its cause before the export route has run (LD1). `provenance` says
  the library emitted it (F09). `declaration_in_export` (boolean, F10) is the presence condition: required when `value`
  is `accepted` or `rejected`, absent when `no_result`, and `accepted` needs it `true` (LD1: an absent declaration is not
  accepted).
- `caption`: always `the status is of the file's declaration as written` (F14).
- `binding: "as_written"` and `elaborated_statement`: present exactly on a `proved` claim (T4); the statement is shown
  beside the status, because the status is not bound to the statement the drafter meant.

**`disposition`** (file level, computed by the library; Rust maps this one field to an exit code and aggregates nothing,
A3, T10). The worst claim wins, in the order: `no_result` (some claim is `no_result`), `failed`, `open`,
`proved_with_floor_items` (every claim proved, some floor item exists), `all_proved` (every claim proved, no floor item).
The schema enforces that the value agrees with the claims, so `all_proved` never stands beside a floor item.

**Closed `no_result` causes** (A4, T9): `spawn_failure`, `timeout` (an unbounded loop hits the wall clock), `cancel`,
`crash`, `malformed_output`, `unknown_status_word`, `artefact_missing_or_mismatched`, `declaration_absent`,
`not_a_claim`, `resource_limit` (an unbounded allocation, memory or process limit). The relay emits the reply-level form
with `emitted_by: "relay"`; the library emits the claim-level form. A cancelled call gets no reply over MCP (F04): the
`cancel` fixture is the relay's own record, not a message to the client.

## The request

`{version, claim_path, declaration, limits {timeout_seconds, memory_mib, pids}}`, nothing else. `claim_path` and
`declaration` cannot start with `-`, and there is no free-form argument field (T7). Path resolution (allowed root,
symlinks) is S1's rule on the binary's side; the schema only refuses what must never reach argv.

## The fake and the byte-identity rule

`lean-status-fake/index.json` maps each plant (and each closed cause) to a fixture file. Every fixture is a valid reply in
the canonical form: compact JSON, keys sorted by code point, UTF-8, one trailing LF.

- **Provider side (U1):** the library's real output for a plant equals its fixture **byte for byte**.
- **Consumer side (U2, U3):** Rust passes a fixture through unchanged; the test reads
  `docs/design/contracts/lean-status-fake/*.json` by the index and asserts the bytes out equal the bytes in. Rust never
  re-serialises a reply.

**Fixtures that are best readings, awaiting U1's real planted-claims table:** every plant fixture's messages, statement
text and `export_check` values (for example `initialize_block`, read as plain `proved` because the skeleton never ran the
block; `prelude_redefinition`; `macro_rules_rewrite`; the declaration names). U1 confirms or corrects them by agreement;
the schema shape is what v0 fixes.

## Error cases

A reply that fails the schema, has another version, or is not JSON is `no_result` `malformed_output`, emitted by the
relay. An unknown status word is `no_result` `unknown_status_word`. Neither is ever read as a status.

## F12

Until the chief engineer's M1 batch rules on F12, the status source is the separate process only (F13). A falsified claim
reads `failed` there. This contract records that reading as provisional and does not decide it.

## Hosting (R-23)

Hosting adds a transport (the relay behind a network edge), authentication and per-user limits, all on the relay and S1's
side. The shape survives it: the reply is self-contained JSON with a version and no path or host in it, the request names
a claim file by path that a hosted relay resolves inside its own root, and the limits are already request parameters.
Hosting would add fields only in a new version.
