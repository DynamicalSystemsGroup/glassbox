#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U2): sourced by lean.sh. The statements the HARNESS owns: each claim name is bound to the type it
# must have. lean.sh writes one `example : <statement> := <name>` per row into a gate file it generates (it never reads the
# statements from the claim file), so a theorem under the right name with another statement is rejected. This file lives in
# steps/, which no container mounts writably and which the test never copies into a plant.
# Row format: name|what it says, aloud|statement
CLAIM_TABLE='KC.Claims.clean_boundaryClosed|every endpoint and every face edge of the clean complex names an element that exists (boundary closure)|KC.BoundaryClosed KC.Data.Clean.cx
KC.Claims.clean_wellFormed|the clean complex has distinct endpoints, three distinct edges per face, and the boundary operator applied twice gives zero, mod 2|KC.WellFormed KC.Data.Clean.cx
KC.Claims.clean_counts|the clean complex has 4 vertices, 5 edges and 2 faces|KC.Counts KC.Data.Clean.cx
KC.Claims.clean_euler|the clean complex has Euler characteristic V - E + F = 1|KC.euler KC.Data.Clean.cx = 1
KC.Claims.open_triangle_not_wellFormed|the open-triangle complex is not well formed (negation proved)|¬ KC.WellFormed KC.Data.OpenTriangle.cx
KC.Claims.degenerate_not_wellFormed|the degenerate-triangle complex is not well formed (negation proved)|¬ KC.WellFormed KC.Data.Degenerate.cx
KC.Claims.degenerate_shape_ok_but_boundary_sq_ne_zero|in the degenerate-triangle complex every edge and face has distinct endpoints and edges, yet the boundary operator applied twice is not zero, mod 2|KC.Distinct KC.Data.Degenerate.cx ∧ ¬ KC.BoundarySqZero KC.Data.Degenerate.cx'

CERTIFIES="Route (a): in one container (no network, the Mathlib volume read-only) Lean compiled the modules in order, KC/Claims.lean last, each with exit 0 and no error message; a gate file written by the harness, 'example : <statement> := <name>', then elaborated, so the declaration has the statement the harness owns; Lean's own axiom collection for it lists only axioms from {propext, Classical.choice, Quot.sound}. Not certified: the emitter, the library, SHACL, or that the complex means what its domain meant."
CAVEAT="P2: a claim file is code. Elaborator code in it could forge this process's outputs (for example skipping the kernel check, or writing a forged .olean); the gate, the axiom query and this verdict are read from that same process. Only independent kernel replay of an export (route b, a later unit) closes this."
ALLOWED_AXIOMS="propext Classical.choice Quot.sound"

claim_names() { while IFS='|' read -r n _ _; do printf '%s\n' "$n"; done <<< "$CLAIM_TABLE"; }

# gate file: line 1 is the import, line 2 blank, example k is on line 2 + k; the axiom query follows.
gen_gate() {
  printf 'import KC.Claims\n\n'
  while IFS='|' read -r n _ s; do printf 'example : %s := %s\n' "$s" "$n"; done <<< "$CLAIM_TABLE"
  printf '\nopen Lean in\n#eval show CoreM Unit from do\n  for n in ['
  first=1
  while IFS='|' read -r n _ _; do
    if [ $first -eq 1 ]; then printf '`%s' "$n"; first=0; else printf ', `%s' "$n"; fi
  done <<< "$CLAIM_TABLE"
  printf '] do\n    let axs ← collectAxioms n\n    IO.println s!"AXIOMS {n} {" ".intercalate (axs.toList.map toString)}"\n'
}
# capture files (plain Lean output, for a reader)
gen_decls() {
  printf 'import KC.Claims\n\n'
  while IFS='|' read -r n _ _; do printf '#check @%s\n' "$n"; done <<< "$CLAIM_TABLE"
}
gen_axioms() {
  printf 'import KC.Claims\n\n'
  while IFS='|' read -r n _ _; do printf '#print axioms %s\n' "$n"; done <<< "$CLAIM_TABLE"
}
