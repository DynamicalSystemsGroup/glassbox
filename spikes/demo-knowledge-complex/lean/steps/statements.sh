#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U2): sourced by lean.sh. The statements the HARNESS owns: each claim name is bound to the type it
# must have. Each row carries the statement twice: as Lean source, for a reader (results.json), and as Lean code that builds
# the `Expr` directly with mkConst/mkApp (the last field), which is what the gate compares with the declared type. The gate
# never parses the statement source and never reads it from the claim file: a theorem under the right name with another type
# is a mismatch, and a claim file cannot change what the harness's statement means, because that statement is an Expr and
# not text that the claim file's macros and notations could reinterpret. This file lives in steps/, which no container mounts
# writably and which the test never copies into a plant.
# Row format: name|what it says, aloud|statement (for a reader)|Expr-building code (no `|` inside)
CLAIM_TABLE='KC.Claims.clean_boundaryClosed|every endpoint and every face edge of the clean complex names an element that exists (boundary closure)|KC.BoundaryClosed KC.Data.Clean.cx|mkApp (mkConst `KC.BoundaryClosed) (mkConst `KC.Data.Clean.cx)
KC.Claims.clean_wellFormed|the clean complex has distinct endpoints, three distinct edges per face, and the boundary operator applied twice gives zero, mod 2|KC.WellFormed KC.Data.Clean.cx|mkApp (mkConst `KC.WellFormed) (mkConst `KC.Data.Clean.cx)
KC.Claims.clean_counts|the clean complex has 4 vertices, 5 edges and 2 faces|KC.Counts KC.Data.Clean.cx|mkApp (mkConst `KC.Counts) (mkConst `KC.Data.Clean.cx)
KC.Claims.clean_euler|the clean complex has Euler characteristic V - E + F = 1|KC.euler KC.Data.Clean.cx = 1|mkApp3 (mkConst `Eq [Level.one]) (mkConst `Int) (mkApp (mkConst `KC.euler) (mkConst `KC.Data.Clean.cx)) (mkApp3 (mkConst `OfNat.ofNat [Level.zero]) (mkConst `Int) (mkRawNatLit 1) (mkApp (mkConst `instOfNat) (mkRawNatLit 1)))
KC.Claims.open_triangle_not_wellFormed|the open-triangle complex is not well formed (negation proved)|¬ KC.WellFormed KC.Data.OpenTriangle.cx|mkApp (mkConst `Not) (mkApp (mkConst `KC.WellFormed) (mkConst `KC.Data.OpenTriangle.cx))
KC.Claims.degenerate_not_wellFormed|the degenerate-triangle complex is not well formed (negation proved)|¬ KC.WellFormed KC.Data.Degenerate.cx|mkApp (mkConst `Not) (mkApp (mkConst `KC.WellFormed) (mkConst `KC.Data.Degenerate.cx))
KC.Claims.degenerate_shape_ok_but_boundary_sq_ne_zero|in the degenerate-triangle complex every edge and face has distinct endpoints and edges, yet the boundary operator applied twice is not zero, mod 2|KC.Distinct KC.Data.Degenerate.cx ∧ ¬ KC.BoundarySqZero KC.Data.Degenerate.cx|mkApp2 (mkConst `And) (mkApp (mkConst `KC.Distinct) (mkConst `KC.Data.Degenerate.cx)) (mkApp (mkConst `Not) (mkApp (mkConst `KC.BoundarySqZero) (mkConst `KC.Data.Degenerate.cx)))'

CERTIFIES="Route (a): in one container (no network, the Mathlib volume read-only) Lean compiled the modules in order, KC/Claims.lean last, each with exit 0 and no error message; a second Lean process, which does not import the claim file (it loads the compiled KC.Claims as data and runs none of its code), compared the declared type of each claim, structurally, with an Expr the harness built with mkConst and mkApp, so the declaration has the statement the harness owns; Lean's own axiom collection for it lists only axioms from {propext, Classical.choice, Quot.sound}; the container's output held nothing but regular files and directories. Not certified: the emitter, the library, SHACL, or that the complex means what its domain meant."
CAVEAT="P2: a claim file is code. Elaborator code in it could forge this process's outputs (for example skipping the kernel check, or writing a forged .olean); the gate, the axiom query and this verdict are read from the same container. Only independent kernel replay of an export (route b, a later unit) closes this. declarations.txt and axioms.txt are plain captures for a reader, produced by files that import KC.Claims: they are not verdicts."
ALLOWED_AXIOMS="propext Classical.choice Quot.sound"

claim_names() { while IFS='|' read -r n _ _ _; do printf '%s\n' "$n"; done <<< "$CLAIM_TABLE"; }

# The gate: imports only `Lean`, not the claim file, so no macro, notation, syntax or instance declared by a claim file is in
# force when it is parsed and elaborated (they live in the claim file's environment extensions, which a plain `import Lean`
# does not load). The code below parses no statement text: the expected types are built by mkConst/mkApp. KC.Claims is then
# loaded at run time with importModules, as data (loadExts defaults to false: no extension state, no initializer of the claim
# file runs). Per claim: the declared type must equal the harness's Expr (structural equality; the type is stored fully
# elaborated, with no metavariables), and Lean's own axiom collection is printed. `collectAxioms` is Lean's own; it consults
# the per-module axiom lists that the claim file's compilation wrote into its .olean only if the extension state was loaded,
# and importModules does not load it here (loadExts := false), so the axioms are recomputed from the declarations.
gen_gate() {
  printf 'import Lean\nopen Lean\n\nabbrev EnvM := StateM Environment\ninstance : MonadEnv EnvM where\n  getEnv := get\n  modifyEnv f := modify f\n\ndef expected : List (Name × Expr) := [\n'
  first=1
  while IFS='|' read -r n _ _ e; do
    if [ $first -eq 1 ]; then first=0; else printf ',\n'; fi
    printf '  (`%s, %s)' "$n" "$e"
  done <<< "$CLAIM_TABLE"
  printf '\n]\n\n#eval show IO Unit from do\n'
  printf '  let env ← importModules #[{ module := `KC.Claims }] {}\n'
  printf '  for (n, ty) in expected do\n'
  printf '    match env.find? n with\n'
  printf '    | none => IO.println s!"GATE {n} missing"\n'
  printf '    | some ci =>\n'
  printf '      IO.println s!"GATE {n} {if ci.type == ty then "match" else "mismatch"}"\n'
  printf '      let axs := (collectAxioms n : EnvM (Array Name)).run'"'"' env\n'
  printf '      IO.println s!"AXIOMS {n} {" ".intercalate (axs.toList.map toString)}"\n'
}
# capture files (plain Lean output, for a reader)
gen_decls() {
  printf 'import KC.Claims\n\n'
  while IFS='|' read -r n _ _ _; do printf '#check @%s\n' "$n"; done <<< "$CLAIM_TABLE"
}
gen_axioms() {
  printf 'import KC.Claims\n\n'
  while IFS='|' read -r n _ _ _; do printf '#print axioms %s\n' "$n"; done <<< "$CLAIM_TABLE"
}
