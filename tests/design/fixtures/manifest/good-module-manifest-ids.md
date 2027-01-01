# Module manifest (test fixture: a good document)

## Lifecycle

| step | what happens | failure mode | what the user sees |
|---|---|---|---|
| discover | the core lists the manifests under the modules directory | none found, or an unreadable file | "no module found at <path>" |
| validate | each manifest is validated against the schema | a schema error, with its path | the module is named with the schema error, and is not loaded |
| resolve pins | each pinned dependency is matched to the published lock | a pin the lock does not hold | the module is named with the missing pin, and is not loaded |
| load | the module's Lean is loaded after the namespace check: no declaration may redefine or shadow a core or Mathlib name | a shadowing name; the load is refused and a module that fails to load leaves the core unchanged | the module is named with the name it shadows |
| activate | the module's hooks are registered with the core | a hook that fails to register | the module is named with the hook, and is unloaded |
| unload | the hooks are removed and the module's Lean is dropped | a hook that cannot be removed | the session is marked and the user is told to restart |

## What the schema guarantees

The schema guarantees the declaration only. It does not guarantee that the module's Lean holds no `axiom`, `sorry`, `implemented_by`, `extern` or `partial def`: that is caught by LD1's audit over the module's declarations.

That audit rests on the export route (`lake check --paranoid` or the comparator), where the library alone judges the outcome (LD1), and not on `#print axioms` or the exit status of the checked file.

## Negative tests for the module contract

- MM-NEG-axiom: A module whose Lean holds an `axiom`: it loads and its label shows the floor item, or the load is refused.
- MM-NEG-shadow: A module whose Lean redefines or shadows a core or Mathlib name, or changes notation the core's reflection relies on: refused at the load step, which has a namespace check.
