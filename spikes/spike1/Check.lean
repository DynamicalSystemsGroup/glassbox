-- truth table over Bools via decide
example : ∀ p q : Bool, (p && q) = (q && p) := by decide
-- decide on Prop variables (expected to fail)
example (p q : Prop) : p ∧ q → q ∧ p := by decide
-- exact? in core
example (a b : Nat) : a + b = b + a := by exact?
-- by_contra in core
example (n : Nat) : n = n := by
  by_contra h
  exact h rfl
-- rcases in core
example (p q : Prop) (h : p ∧ q) : q := by
  rcases h with ⟨_, hq⟩
  exact hq
