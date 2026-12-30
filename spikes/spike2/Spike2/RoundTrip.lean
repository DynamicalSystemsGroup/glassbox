-- E5b: reflection with a Lean-checked round trip.
-- The reflection of `∀ n : Nat, n - 1 + 1 = n` was `Eq(Max(n - 1, 0) + 1, n)` with n a
-- nonnegative integer. Project that sympy back to Lean over Int and ask Lean to prove
-- the two statements equivalent.
theorem rt_s3 : (∀ n : Nat, n - 1 + 1 = n) ↔ (∀ n : Int, 0 ≤ n → max (n - 1) 0 + 1 = n) := by
  constructor
  · intro h n hn; have := h n.toNat; omega
  · intro h n; have := h n (by omega); omega

-- And the practitioner's *intended* claim (ordinary subtraction) is NOT equivalent:
-- Lean proves the negation of the equivalence.
theorem rt_gap : ¬ ((∀ n : Nat, n - 1 + 1 = n) ↔ (∀ n : Int, 0 ≤ n → n - 1 + 1 = n)) := by
  intro h; have := (h.mpr (by omega)) 0; omega

-- Division: the reflection's Piecewise, projected back as `if`.
theorem rt_s5 : (∀ a : Int, a / a = 1) ↔ (∀ a : Int, (if a = 0 then 0 else a / a) = 1) := by
  constructor
  · intro h; have := h 0; simp at this
  · intro h; have := h 0; simp at this
