# Module manifest

The contract a domain module meets (S9 owns it; `docs/interpretation-loop.md` section 4 says why modules exist). A module
is a directory with a manifest, validated against [`module-manifest.schema.yaml`](module-manifest.schema.yaml). Two
examples that validate are in [`module-manifest-examples/`](module-manifest-examples/): the basic-maths test module and a
second stub with a different hook set.

## The manifest

The fields are `name`, `version`, `core_version` (the range of core versions the module accepts, required),
`dependencies` (package name to an exact pin, which the published lock must hold) and `hooks`. `hooks` is a mapping with at
most one entry per hook kind: `narration_vocabulary`, `ingest_readers`, `drafter_context`, `lean_definitions` (with a
`lean_namespace` field whose pattern refuses the reserved prefixes Lean and Mathlib), `reflection_entries` and
`experiment_checks`. Every object is closed: a key the schema does not name is refused, and the refusal names the key.

The schema has no field for an `axiom`, for skipping a Confirm, or for a status, a label or a validation status, and none
for any effect on one (B1, B13). A reflection hook cannot declare a network or model dependency (B3). An experiment check
cannot declare a verdict that feeds a status.

## Lifecycle

| step | what happens | failure mode | what the user sees |
|---|---|---|---|
| discover | the core lists the manifests under the modules directory | none found, or an unreadable file | "no module found at <path>", or the unreadable file named |
| validate | each manifest is validated against the schema | a schema error, with its path | the module is named with the schema error, and is not loaded |
| resolve pins | each pinned dependency is matched to the published lock | a pin the lock does not hold | the module is named with the missing pin, and is not loaded |
| load | the module's Lean is loaded after the namespace check: no declaration may redefine or shadow a core or Mathlib name, and every declaration lies under the module's `lean_namespace` | a shadowing name, or a name outside the namespace; the load is refused and a module that fails to load leaves the core unchanged | the module is named with the name it shadows |
| activate | the module's hooks are registered with the core | a hook that fails to register | the module is named with the hook, and is unloaded |
| unload | the hooks are removed and the module's Lean is dropped | a hook that cannot be removed | the session is marked and the user is told to restart |

A module that fails at any step before activate is not loaded, and the session goes on without it.

## What the schema guarantees

The schema guarantees the declaration only. It does not guarantee that the module's Lean holds no `axiom`, `sorry`, `implemented_by`, `extern` or `partial def`: that is caught by LD1's audit over the module's declarations.

That audit rests on the export route (`lake check --paranoid` or the comparator, run by the Lean library under LD1), and
not on `#print axioms` or the exit status of the checked file. A floor item in a module's declarations reaches the label of
every component that rests on it (B13).

## Negative tests for the module contract

- A module whose Lean holds an `axiom`: it loads and its label shows the floor item, or the load is refused.
- A module whose Lean redefines or shadows a core or Mathlib name, or changes notation the core's reflection relies on: refused at the load step, which has a namespace check.
- A manifest with a key the schema does not name (an `axiom`, a status, a label, a network or model entry on a reflection hook, a verdict on an experiment check): refused at validate, with the key named.
- A `lean_namespace` of Lean or Mathlib (or a name under either): refused at validate, by the pattern.
