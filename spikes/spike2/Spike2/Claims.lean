import Spike2.Reflect
import Plausible

-- S1 correct identity over Int
theorem s1 : ∀ a b : Int, (a + b)^2 = a^2 + 2*a*b + b^2 := by intro a b; grind
-- S3 corrected Nat claim (needs 0 < n)
theorem s3 : ∀ n : Nat, 0 < n → n - 1 + 1 = n := by omega
-- S4 "true" only because Lean defines a / 0 = 0
theorem s4 : ∀ a : Int, a / 0 = 0 := by intro a; simp
-- S6 mixed types: Lean inserts a coercion
theorem s6 : ∀ (n : Nat) (x : Int), x + n ≥ x := by omega

#glassbox_reflect s1 s3 s4 s6

-- S2 misstated (practitioner meant ordinary subtraction)
example : ∀ n : Nat, n - 1 + 1 = n := by plausible
-- S5 misstated division
example : ∀ a : Int, a / a = 1 := by plausible
