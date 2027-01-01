# Module manifest

The contract a domain module meets (S9 owns it; `docs/interpretation-loop.md` section 4 says why modules exist). A module
is a directory with a manifest, validated against [`module-manifest.schema.yaml`](module-manifest.schema.yaml). Two
examples that validate are in [`module-manifest-examples/`](module-manifest-examples/): the basic-maths test module and a
second stub with a different hook set.

## The manifest

The fields are `name`, `version`, `core_version` (required: a PEP 440 version specifier for the range of core versions the
module accepts, checked by the loader at resolve pins; the schema only requires a non-empty string), `dependencies` (package
name to a pin, which the published lock must hold) and `hooks`. A `dependencies` value is a dotted numeric pin: `2` and
`2.1` pass the schema's pattern, and the loader decides whether the pin is exact. `hooks` is a mapping with at most one
entry per hook kind: `narration_vocabulary`, `ingest_readers`, `drafter_context`, `lean_definitions` (with a
`lean_namespace` field whose pattern refuses a closed list of reserved prefixes (Lean, Mathlib, Init, Std, Lake,
Batteries, Core, Qq, Aesop; the core's own root namespace is S5's rule and is added to it then)), `reflection_entries`
and `experiment_checks`. Every object is closed: a key the schema does not name is refused, and the refusal names the key.

The schema has no field for an `axiom`, for skipping a Confirm, or for a status, a label or a validation status, and none
for any effect on one (B1, B13). A reflection hook has no field that declares a network or model dependency. The schema
does not stop a module pinning a network or model package in `dependencies` or naming one in a `python` string: that is
S9's loader and S6's sandbox, and the manifest does not decide it (B3). An experiment check has no field by
which it declares a verdict that feeds a status.

Residual risk, S9's loader contract: the load step's closed list (notation, syntax, macro, instance, attribute, simp) does
not name `elab`, `elab_rules`, `initialize`, `run_cmd` or `unsafe`, which can run code in the worker a module shares with
the library (LD1 open point 19); and the schema's reserved-prefix list lacks the core's own root namespace until S5 fixes
it, so until then the load-time shadow check carries it.

The list of reserved prefixes is closed: a reserved prefix not on it is caught only by the load step's namespace check. The
schema also accepts `hooks: {}` (a module with no hook) and `../` inside a `path` string; a load-step check by S9 names the
path rule and refuses a path that leaves the module's directory.

Requirement on S9's loader: it reads the manifest with a strict YAML loader that refuses duplicate keys. The default loader
keeps the last of two equal keys, so "at most one entry per hook kind" holds only with a strict one.

## Lifecycle

The actors: S9's loader performs every step below. The Lean library (S2, LD1) alone computes status, label and
`export_check`. The label a user sees is the library's, never the loader's, and the loader writes no status.

| step | what happens | failure mode | what the user sees |
|---|---|---|---|
| discover | the core lists the manifests under the modules directory | none found, or an unreadable file | "no module found at <path>", or the unreadable file named |
| validate | each manifest is validated against the schema | a schema error, with its path | the module is named with the schema error, and is not loaded |
| resolve pins | each pinned dependency is matched to the published lock, and `core_version` is checked against the core | a pin the lock does not hold, or a core version outside the range | the module is named with the missing pin or the range, and is not loaded |
| load | the module's Lean is loaded after the namespace check: no declaration may redefine or shadow a core or Mathlib name, every declaration lies under the module's `lean_namespace`, and no declaration adds or changes notation, syntax, macros, global instances or attributes (`simp`, `instance`, `notation`, `macro`, `syntax`, `attribute`) that touch a core or Mathlib name or that the core's reflection relies on | a shadowing name, a name outside the namespace, or a notation or instance change; the load is refused and a module that fails to load leaves the core unchanged | the module is named with the name or notation it changes |
| activate | the module's hooks are registered with the core | a hook that fails to register | the module is named with the hook, and is unloaded |
| unload | the hooks are removed and the module's Lean is dropped | a hook that cannot be removed | the session is marked (the loader records it, and it never writes a status) and the user is told to restart |

A module that fails at any step before activate is not loaded, and the session goes on without it. The exception to
"leaves the core unchanged" is unload: a hook that cannot be removed leaves the core changed, which is why the session is
marked and the user is told to restart.

## What the schema guarantees

The schema guarantees the declaration only. It does not guarantee that the module's Lean holds no `axiom`, `sorry`, `implemented_by`, `extern` or `partial def`: that is caught by LD1's audit over the module's declarations.

That audit rests on the export route (`lake check --paranoid` or the comparator), where the library alone judges the outcome
(LD1), and not on `#print axioms` or the exit status of the checked file. A floor item in a module's declarations reaches
the label of every component that rests on it (B13).

## Negative tests for the module contract

- MM-NEG-axiom: A module whose Lean holds an `axiom`: it loads and its label shows the floor item, or the load is refused.
- MM-NEG-shadow: A module whose Lean redefines or shadows a core or Mathlib name, or changes notation the core's reflection relies on: refused at the load step, which has a namespace check.
- A manifest with a key the schema does not name (an `axiom`, a status, a label, a network or model entry on a reflection hook, a verdict on an experiment check): refused at validate, with the key named.
- A `lean_namespace` on the closed list of reserved prefixes (or a name under one): refused at validate, by the pattern.

S9's loader contract test must also cover "a module that fails to load leaves the core unchanged".
