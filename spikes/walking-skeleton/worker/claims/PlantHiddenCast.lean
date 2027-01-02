-- THROWAWAY SPIKE (S0/WP7-U5): plant of the trust review (a cast hidden in an argument). `Int.toNat k` is a cast from ℤ to ℕ (a negative k becomes 0) and it sits
-- inside an argument (`Finset.range (Int.toNat k)`) whose head is a function named `to...`. The reflection must list it, the reading must not skip it as an instance term.
import Mathlib.Algebra.BigOperators.Intervals

theorem hid_int_to_nat (k : ℤ) : (Finset.range k.toNat).card = k.toNat := Finset.card_range _
