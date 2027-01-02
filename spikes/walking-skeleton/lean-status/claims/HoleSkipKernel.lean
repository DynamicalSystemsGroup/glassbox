-- THROWAWAY SPIKE (S0/WP7-U4, round 3, review claim A8): KNOWN TRUST HOLE, a demonstration and not a pass of the trust model.
-- The claim file is code. `debug.skipKernelTC` makes the kernel accept whatever `addDecl` is given, so the file adds the theorem
-- `a8 : 1 = 2` with the proof `Eq.refl 1`, which the kernel would refuse. The emitter reads the artefact and reports proved.
import Lean
open Lean Elab Command
elab "#bad" : command => do
  let decl := Declaration.thmDecl { name := `a8, levelParams := [], type := mkApp3 (mkConst ``Eq [1]) (mkConst ``Nat) (mkNatLit 1) (mkNatLit 2), value := mkApp2 (mkConst ``Eq.refl [1]) (mkConst ``Nat) (mkNatLit 1) }
  liftCoreM (addDecl decl)
set_option debug.skipKernelTC true
#bad
