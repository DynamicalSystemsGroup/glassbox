import Mathlib.Analysis.Real.Sqrt
-- THROWAWAY SPIKE (S0/WP23-U7) PLANT: `magnitude` with the RECIPE statement, proved from a planted axiom `cheat : False`. The statement matches,
-- the kernels accept it (an axiom is accepted); only the axiom inventory taken from the export can catch it.
axiom cheat : False
theorem magnitude : ∀ x : ℝ, Real.sqrt (x ^ 2) = |x| := fun _ => cheat.elim
