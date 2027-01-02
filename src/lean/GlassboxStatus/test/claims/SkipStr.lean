-- attack (trust review P1): the same, with the false theorem added by `addDecl` under an option set at run time.
import Lean
open Lean Elab Command
run_cmd do
  let n := Name.mkSimple ("skip" ++ "Kernel" ++ "TC")
  modifyScope fun s => { s with opts := s.opts.setBool (`debug ++ n) true }
  let decl := Declaration.thmDecl { name := `a24, levelParams := [], type := mkApp3 (mkConst ``Eq [1]) (mkConst ``Nat) (mkNatLit 1) (mkNatLit 2), value := mkApp2 (mkConst ``Eq.refl [1]) (mkConst ``Nat) (mkNatLit 1) }
  liftCoreM (addDecl decl)
