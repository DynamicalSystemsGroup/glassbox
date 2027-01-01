# Logical decisions (planted: LD1 whose typed output has no no_result variant)

## LD1 Status, labels and their aggregation

### Decision

One Lean library, owned by S2, computes each declaration's status, label and their aggregation up the levels, and emits them as typed output. The Rust layer relays, routes and stores that output; it may not compare, classify, aggregate, default or parse any of it as text.

The typed fields are `status` (a member of the status set), `floor_items` (each floor item beneath the declaration), `label` (statement, status, audit and validation status) and `validation_status` (computed by the library from the record; unconfirmed when no Confirm is found). Every reply is one of the status set. The schema Rust checks a reply against is the library's own.

| typed output | the surface shows |
|---|---|
| a status | the status, as the library emitted it |

### Guarantees

- A status reaches the surface exactly as the library emitted it.
- A record file that cannot be parsed yields `no_result` with cause unparseable input, emitted by whichever reader fails to parse it (S7's Rust reader or S8's Lean reader) and relayed unchanged by the transport or the verify output.
- The Lean library emits `no_result` for a typed request it cannot parse.
- `no_result` is shown as "no result" with its cause.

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
