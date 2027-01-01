# Logical decisions (planted: LD2 with a Guarantees item that rests on client behaviour)

## LD2 What B3 and B5 can guarantee over plain MCP

### Decision

A Confirm is a tool call that carries four inputs: the reflection id, the hash of the Lean artefact it was derived from, the level, and the responsible agent designated by the user. It is refused for an unknown reflection id, for a hash that no longer matches the artefact, for a reflection of an earlier revision of the claim, for a second Confirm of the same id (replay), for a responsible agent that the user's designation step did not name, and when the call is a commit.

B3 is split: the server-side half (derivation deterministic and LLM-free, an id, a hash, the issued copy) is stated apart from the presentation half.

### Guarantees

- Issued once: the server records only a Confirm that cites a reflection it issued for that hash and revision, once.
- Stored as issued: the server stores the reflection as issued beside the Confirm.
- Unaltered view: the reflection is displayed unaltered to the responsible agent.

### Does not guarantee

- Client presentation: that the client displayed the structured content unaltered. Against a client that alters a reflection, glassbox detects nothing at run time: the id and hash are intact and the stored copy is the issued one. Residual check: the client matrix's rendering check (S0/WP7b), then a human comparison of the stored copy with what the client showed.
- Responsible agent read it: that the responsible agent read the reflection. Residual check: the user's review of the record.
- Caller identity: plain MCP does not authenticate who calls `confirm`, so the drafting model in the same session can call it. Residual check: a human review of who confirmed.
- Designation provenance: the server can check the named agent is in the designated set, not who put it there. Residual check: git history of the designation.
- Relay through an assistant: a model between glassbox and the human can paraphrase or omit the reflection, and the server cannot see it. Residual check: the human comparison of the stored copy.

### Alternatives refused

- Trusting the client's report of what it displayed: refused, the server cannot verify it.

### Negative tests for the contracts

- A replayed Confirm is refused.
- A Confirm with a stale hash is refused.
- A Confirm naming an undesignated agent is refused.

### Provisional until

S0/WP7b measures how clients render structured content; until it has run, the presentation rows read "not measured".
