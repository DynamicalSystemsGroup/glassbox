# S0/WP4a-U5 review (the module manifest)

One fresh trust review and a narrow re-read of the fixes (`docs/design/module-manifest.md`, the schema and the two
examples). The reviewers had no write tool; their replies are summarised here by the delivery PM.

## Pass 1 (4abbc30): returned, three blockers and notes

Gates, the closed schema (one open object only, the `dependencies` pin map), the absence of any field for an `axiom`,
a skipped Confirm, a status, a label, `export_check`, a network or a model, the six hook kinds, the lifecycle rows and
the hygiene check were sound. Blockers: the `lean_namespace` pattern refused only `Lean` and `Mathlib` (it accepted
`Init`, `Std`, `Lake`, `Batteries`, `Core`, `Qq`, `Aesop`); the sentence that a reflection hook cannot declare a
network or model dependency claimed more than the schema checks (a `dependencies` key or a `python` string can name
one); the load row checked names only while the negative test required notation, syntax, macros, instances and
attributes to be refused. Notes: the `core_version` syntax, identifiers for the two negative tests, who performs each
lifecycle step and that the library alone judges `export_check`, the strict-loader requirement for duplicate hook keys,
the unload exception, and the accepted inputs (`hooks: {}`, `../` in a path).

## Fixes (345cd64) and the narrow re-read

The pattern now refuses the closed list Lean, Mathlib, Init, Std, Lake, Batteries, Core, Qq, Aesop and any string
containing a newline; the core's own root namespace is S5's rule and is added to the list then. The reflection and
experiment-check sentences say "has no field that declares"; the load row and its failure mode and user-visible message
carry notation and instance changes; the notes are in. At the ACE's ruling the trust reviewer re-read only the pattern
and the load row: the pattern was probed with `Lean`, `Lean.X`, `LeanCert`, `Mathlib` plus a newline, `Init`, `Std.Foo`,
`Core`, `Qq`, `Aesop.Y`, a Cyrillic look-alike, a zero-width space and full-width letters, under Python and ECMA regex
engines, with agreement; the load row says what the shadowing negative test requires; no sentence lets the loader
decide or derive a status, label or `export_check`. PASS.

## Carried

- The reserved list lacks the core's own root namespace until S5 fixes it; S9's loader adds it then.
- The load row does not say how the loader detects a touched name; that is S9's contract.
- The form tests have latent gaps (they skip nodes with `allOf`, count only `additionalProperties` maps, read
  `properties` keys only, check lifecycle claims by substring, and none guards the sentence that the audit rests on the
  export route); none is exploited by the real schema. They join the U2 test follow-up.
