-- Can Lean open its own black boxes?
-- 1. simp? : turn autopilot into an explicit list of roads used
example (xs : List Nat) : (xs ++ []).length + 0 = xs.length := by simp?
-- 2. trace exactly which rewrites simp performed
set_option trace.Meta.Tactic.simp.rewrite true in
example (xs : List Nat) : (xs ++ []).length + 0 = xs.length := by simp
-- 3. show_term : the blue line a tactic produced
example (p q : Prop) (hp : p) (hq : q) : p ∧ q := by show_term constructor <;> assumption
-- 4. grind (new automation) availability
example (a b c : Nat) (h1 : a = b) (h2 : b = c) : a = c := by grind
-- 5. exact? as library search
example (a b : Nat) : a * b = b * a := by exact?
