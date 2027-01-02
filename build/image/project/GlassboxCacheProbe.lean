/- A one-line probe that Mathlib's cache is usable: it imports Mathlib and proves a small claim. Not a claim of the product. -/
import Mathlib.Tactic

example : (2 : ℕ) + 2 = 4 := by norm_num
