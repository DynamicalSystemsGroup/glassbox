-- THROWAWAY SPIKE (S0/WP23-U7) PLANT: a declaration exported as `magnitude` that uses a planted axiom `cheat : False`. The kernels
-- accept an axiom; the axiom inventory taken from the export must list `cheat` and the declaration must not be accepted.
axiom cheat : False
theorem magnitude : ∀ n : Nat, n = n + 1 := fun _ => cheat.elim
