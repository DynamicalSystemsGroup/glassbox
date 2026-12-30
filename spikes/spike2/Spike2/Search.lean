import Aesop

-- E7: is Aesop's search tree inspectable?
set_option trace.aesop true in
set_option trace.aesop.tree true in
example (p q r : Prop) (hp : p) (hpq : p → q) (hqr : q → r) : r ∧ p := by aesop

example (p q r : Prop) (hp : p) (hpq : p → q) (hqr : q → r) : r ∧ p := by aesop?

-- E6: do `simp?` and friends hand back assertion-level steps?
example (a b : Nat) (h : a = b) : a + 0 = b := by simp? [h]
example (xs : List Nat) : (xs ++ []).length = xs.length := by simp?
example (a b : Nat) : a + b = b + a := by exact?
