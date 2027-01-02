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

CERTIFIES="Route (a): in one container (no network, the Mathlib volume read-only) Lean compiled the modules in order, KC/Claims.lean last, each with exit 0 and no error message; a second Lean process, which does not import the claim file (it loads the compiled KC.Claims as data and runs none of its code), compared the declared type of each claim, structurally, with an Expr the harness built with mkConst and mkApp, so the declaration has the statement the harness owns; and, because structural equality compares constant names only, it also checked provenance with Lean's own environment API: the claim module's own import list is exactly the expected one (Init and the KC modules; no prelude), no unexpected module under KC. is loaded (the rest of the loaded modules is Mathlib's closure, from the read-only volume, and is not listed), and every constant in the harness's Expr and in the declared type resolves (getModuleIdxFor?) to Init, Mathlib, KC.Cx, KC.Basic or KC.Data.*, never to KC.Claims, so the names mean the library's definitions and not a claim file's own; the host hash-pinned the hand-written definition files KC/Cx.lean and KC/Basic.lean before the container started (and again after it exited); Lean's own axiom collection for the declaration lists only axioms from {propext, Classical.choice, Quot.sound}; the container's output held nothing but regular files and directories. Not certified: the emitter, the library, SHACL, or that the complex means what its domain meant."
CAVEAT="P2: a claim file is code. Elaborator code in it could forge this process's outputs (for example skipping the kernel check, or writing a forged .olean, or the gate's own output); the gate, the provenance check, the axiom query and this verdict are read from the same container. The provenance check closes the forging of a statement by a claim file that declares its own Eq, Int, KC.WellFormed and so on under the harness's names; it does not close a claim file that forges the container's output. Only independent kernel replay of an export (route b, a later unit) closes this. The host hashes lean/ before and after the run, and lean/ is bind-mounted live, so a transient host-side swap-and-restore during the run is not caught: that needs a host writer, and the host is trusted. U3's bridge stages its inputs into a scratch folder, and a same-user process could rewrite that scratch between staging and docker run: the same trust boundary. The data modules (KC/Data/*.lean) are not hash-pinned (the emitter writes them): they are checked only by their import list (exactly Init and KC.Cx) and by what the claims say of them. declarations.txt and axioms.txt are plain captures for a reader, produced by files that import KC.Claims: they are not verdicts."
ALLOWED_AXIOMS="propext Classical.choice Quot.sound"
# The host hash-pins the hand-written definition files before the container starts. PIN_CX is the value the WP25 PM gave
# for KC/Cx.lean (to be cross-checked against U3's bridge/leanprint.py after U3 is on dev). KC_PIN_BASIC overrides the Basic
# pin only when KC_LEAN_DIR is a test scratch copy (its path holds /.scratch.): the test edits Basic.lean on purpose. Anywhere
# else it is ignored, and where it is honoured the run says "pin overridden" and results.json records it.
PIN_CX=a116c28f1b8331f45a525b180139cfe8c468351f8ed10c641fde24520824ebfa
PIN_BASIC=3d7761d70591a15415c38f6aceae80d8543b366b609587d17336062daadc2c41
PIN_OVERRIDDEN=false
case "${KC_LEAN_DIR:-}" in
  */.scratch.*) if [ -n "${KC_PIN_BASIC:-}" ]; then PIN_BASIC=$KC_PIN_BASIC; PIN_OVERRIDDEN=true; fi ;;
esac
# The claim module's own import list, exactly (`Init` is there unless the file says `prelude`, which is then refused).
CLAIM_IMPORTS="Init KC.Basic KC.Data.Clean KC.Data.OpenTriangle KC.Data.Degenerate"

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
  printf 'import Lean\nopen Lean\n\nabbrev EnvM := StateM Environment\ninstance : MonadEnv EnvM where\n  getEnv := get\n  modifyEnv f := modify f\n\n'
  printf 'def wantImports : List Name := [%s]\n' "$(for i in $CLAIM_IMPORTS; do printf '`%s, ' "$i"; done | sed 's/, $//')"
  cat <<'LEAN'
-- provenance: the modules a constant of a statement may come from. Never KC.Claims. (The Mathlib modules are only those
-- the pinned imports load: the claim module's import list is checked below.)
def allowedModule (m : Name) : Bool :=
  (`Init).isPrefixOf m || (`Mathlib).isPrefixOf m || m == `KC.Cx || m == `KC.Basic || (`KC.Data).isPrefixOf m

def homeOf (env : Environment) (c : Name) : Option Name :=
  (env.getModuleIdxFor? c).bind fun i => env.header.moduleNames[i.toNat]?

def badConsts (env : Environment) (e : Expr) : List String :=
  e.getUsedConstants.toList.filterMap fun c =>
    match homeOf env c with
    | some m => if allowedModule m then none else some s!"{c}@{m}"
    | none => some s!"{c}@none"

def headerProblems (env : Environment) : List String := Id.run do
  let mut ps : List String := []
  match env.getModuleIdx? `KC.Claims with
  | none => ps := "no module KC.Claims" :: ps
  | some i =>
    let imps := (env.header.moduleData[i.toNat]!.imports.toList.map (fun (x : Import) => x.module))
    -- as sets: Lean lists `Init` twice (two import flags); a `prelude` file lists it not at all
    if !(imps.all wantImports.contains && wantImports.all imps.contains) then
      ps := s!"claim module imports {imps}" :: ps
  for h : j in [0:env.header.moduleNames.size] do
    let m := env.header.moduleNames[j]
    -- Mathlib's own closure (Batteries, Lean, Aesop, ...) comes from the read-only volume; a module under KC that is not
    -- an expected one is not
    if (`KC).isPrefixOf m && !allowedModule m && m != `KC.Claims then ps := s!"unexpected module {m}" :: ps
    if (`KC.Data).isPrefixOf m then
      let ims := env.header.moduleData[j]!.imports.toList.map (fun (x : Import) => x.module)
      -- exactly {Init, KC.Cx}, as sets: a `prelude` data module lists no Init
      if !((ims.all fun x => x == `Init || x == `KC.Cx) && ims.contains `Init && ims.contains `KC.Cx) then ps := s!"data module {m} imports {ims}" :: ps
  return ps

LEAN
  printf 'def expected : List (Name × Expr) := [\n'
  first=1
  while IFS='|' read -r n _ _ e; do
    if [ $first -eq 1 ]; then first=0; else printf ',\n'; fi
    printf '  (`%s, %s)' "$n" "$e"
  done <<< "$CLAIM_TABLE"
  printf '\n]\n\n#eval show IO Unit from do\n'
  printf '  let env ← importModules #[{ module := `KC.Claims }] {}\n'
  printf '  let hp := headerProblems env\n'
  printf '  IO.println (if hp.isEmpty then "HEADER ok" else s!"HEADER bad {hp}")\n'
  printf '  for (n, ty) in expected do\n'
  printf '    match env.find? n with\n'
  printf '    | none => IO.println s!"GATE {n} missing"\n'
  printf '    | some ci =>\n'
  printf '      IO.println s!"GATE {n} {if ci.type == ty then "match" else "mismatch"}"\n'
  printf '      let bad := badConsts env ty ++ badConsts env ci.type\n'
  printf '      IO.println s!"PROV {n} {if bad.isEmpty then "ok" else "bad " ++ " ".intercalate bad}"\n'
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
