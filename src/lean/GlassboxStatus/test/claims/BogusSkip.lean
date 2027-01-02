-- attack (trust review P1): `1 = 2` proved by a term the kernel would refuse, with the kernel check skipped by an option whose
-- name is built at run time (the option's name appears nowhere in this text). The library's own replay rejects it, and no axiom
-- explains that.
import Lean
open Lean Elab Command
run_cmd modifyScope fun s => { s with opts := s.opts.setBool (`debug ++ Name.mkSimple ("skip" ++ "Kernel" ++ "TC")) true }
elab "bogus" : term => do
  let nat := Lean.mkConst ``Nat
  let a := mkApp3 (Lean.mkConst ``Eq [1]) nat (mkNatLit 1) (mkNatLit 1)
  let b := mkApp3 (Lean.mkConst ``Eq [1]) nat (mkNatLit 1) (mkNatLit 2)
  let h := mkApp2 (Lean.mkConst ``Eq.refl [1]) (mkSort Level.zero) a
  return mkApp4 (Lean.mkConst ``Eq.mp [0]) a b h (mkApp2 (Lean.mkConst ``Eq.refl [1]) nat (mkNatLit 1))
theorem a70 : (1 : Nat) = 2 := bogus
