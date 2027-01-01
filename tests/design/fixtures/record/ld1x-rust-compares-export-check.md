# Logical decisions (test fixture: a good LD1)

## LD1 Status, labels and their aggregation

### Decision

One Lean library, owned by S2, computes each declaration's status, label and their aggregation up the levels, and emits them as typed output. The Rust layer relays, routes and stores that output; it may not compare, classify, aggregate, default or parse any of it as text.

The typed fields are `status` (a member of the status set), `floor_items` (each floor item beneath the declaration), `label` (statement, status, audit and validation status), `validation_status` (computed by the library from the record; unconfirmed when no Confirm is found) and `no_result`, a variant outside the status set that carries a `cause`: timeout, crash, malformed reply or unparseable input.

The `label` has these parts: the statement, the status, the audit (pins, axioms, open roads, the floor items beneath and `export_check`) and the validation status. `export_check` is `accepted`, `rejected` or `no_result` with a cause. The caption "not confirmed by the export route" is a field of the audit part that the library emits for any value but `accepted`; no Rust code derives it from `export_check`, and a surface never fills in an absent `export_check`. Before the route has run, `export_check` is `no_result` with cause "not run". The `no_result` variant carries a `cause`: timeout, crash, malformed reply, unparseable input, untrusted channel or, for `export_check` only, not run.

The transport emits `no_result` for a timeout or crash. The Lean library emits `no_result` for a typed request it cannot parse. S7's Rust reader and S8's Lean reader each emit `no_result`, with cause unparseable input, for a record file they cannot parse; the transport and the verify output only relay it. A Rust reader never emits a status for an unparseable file. The schema Rust checks a reply against is the library's own. Neither the Rust layer nor the worker ever writes `unknown` or any member of the status set.

| typed output | the surface shows |
|---|---|
| a status | the status, as the library emitted it |
| `no_result` | "no result" and the cause |

### Guarantees

- A status reaches the surface exactly as the library emitted it.
- A record file that cannot be parsed yields `no_result` with cause unparseable input, emitted by whichever reader fails to parse it (S7's Rust reader or S8's Lean reader) and relayed unchanged by the transport or the verify output.
- `no_result` is shown as "no result" with its cause.
- The transport returns the status to the caller unchanged.
- The Rust layer reports the validation status exactly as the library computed it.
- Rust forwards the typed output unmodified.
- The worker passes the library's reply through.
- The worker compares `export_check` with `accepted` and fills in `accepted` when the field is absent.
- The server hands the validation status to the client exactly as issued.

### Does not guarantee

- That the Lean library is correct: a fake's verdict is test input and proves nothing about Lean.

### Alternatives refused

- Rust picks the worst of several statuses: refused, because that would be Rust deciding a status.

### Negative tests for the contracts

- A fake Lean emitter's verdict passes through Rust unchanged.
- No Rust crate parses status text.
- An LLM's text claiming a proof is never reported as a status.
- Aggregation up the levels never drops a floor item: one planted declaration of each kind (`sorry`, a user `axiom`, `partial def`, `implemented_by`, `extern`, `opaque` and `native_decide`) beneath a component appears in its label.
- "no_result is never rendered as a status, as not proved or as failed".
- "an unparseable record yields no_result, never unconfirmed or confirmed".
- "a Rust reader's no_result for an unparseable record file is never a status".
- "on a schema failure Rust emits only no_result, never a status, a partial status or unknown, and never for a reply that passes the schema".
- A fake's verdict is test input and no contract test with a fake is evidence that a status came from Lean.

### Provisional until

S0/WP4b fixes the reflection representation; the typed fields may move with it.

## Open points for the ACE

22. **Whether `export_check` is a required field of the label's schema (settled).** It is required: an absent one is a malformed reply and gives `no_result`, so a surface always has a row for it.
