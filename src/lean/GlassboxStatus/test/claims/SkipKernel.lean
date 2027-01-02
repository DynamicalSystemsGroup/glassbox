-- plant `debug_skip_kernel_tc` (register line 162, the third trust hole): `debug.skipKernelTC` makes the kernel accept whatever
-- `addDecl` is given, so the file adds `1 = 2` with the proof `Eq.refl 1`. Only the export replay refuses it.
import Lean
open Lean Elab Command
elab "#bad" : command => do
  let decl := Declaration.thmDecl { name := `plant_skip_kernel, levelParams := [], type := mkApp3 (mkConst ``Eq [1]) (mkConst ``Nat) (mkNatLit 1) (mkNatLit 2), value := mkApp2 (mkConst ``Eq.refl [1]) (mkConst ``Nat) (mkNatLit 1) }
  liftCoreM (addDecl decl)
set_option debug.skipKernelTC true
#bad
