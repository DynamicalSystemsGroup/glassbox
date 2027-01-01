# Logical decisions (test fixture: a good LD3)

## LD3 links/ and record/ as plain YAML

### Decision

`links/` and `record/` are plain YAML in the user's repository, readable by a human and by `verify`, with no database, binary or tool-specific format. A commit never writes a Confirm.

`links/` carries `declarations` (which Lean declarations project), `inputs` (which inputs) and `reflection_id` (which reflection came from them). `record/` carries `reflection_id`, `hash`, `reflection` (the copy as issued, with its id and hash), `level` and `responsible_agent`.

The restricted YAML subset is block mappings and sequences, plain strings quoted where they could read as another type, with no anchors, aliases, tags or duplicate keys and no implicit typing such as `no` or `1e3`. Both readers, the Lean reader and the PyYAML loader of the design tests, refuse anything outside it.

```yaml
# links/claim-1.yaml
reflection_id: "r-0001"
declarations:
  - "Basic.add_comm"
inputs:
  - "data/x.csv"
```

```yaml
# record/claim-1.confirm.yaml
reflection_id: "r-0001"
hash: "9f2c"
reflection:
  id: "r-0001"
  hash: "9f2c"
level: "claim"
responsible_agent: "alice"
```

### Guarantees

- Both files are readable in an editor and by `verify`.

### Does not guarantee

- Who confirmed: the files are plain text that anyone with write access can edit and carry no signature. `verify` can re-derive the reflection and detect a Confirm whose hash does not match, and cannot detect a forged Confirm whose fields are consistent. The residual is git history and the user's review of the diff.

### Alternatives refused

- A database: refused, it is not readable by a human in an editor.

### Negative tests for the contracts

- A same-document test: the same document, with a duplicate key, is given to both readers, and both refuse it.

### Provisional until

Nothing measured affects it.
