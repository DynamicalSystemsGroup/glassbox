-- THROWAWAY SPIKE (S0/WP7-U5): plant of the trust review (statement rewrite). The claim FILE carries a global `macro_rules` that rewrites every `≤` to `True`, so the
-- statement the drafter wrote (`x ≤ x - 1`, false for every real x) is elaborated as `True` and is proved by `trivial`. The text says one thing, the checked
-- constant's TYPE another. A reflection derived from the artefact must list the type actually checked (`∀ x : ℝ, True`) and flag that its conclusion is `True`;
-- a reflection re-parsed from this text would show the statement the drafter wrote.
import Mathlib.Basic.Real.Basic

macro_rules
  | `($_a ≤ $_b) => `(True)

theorem rewritten (x : ℝ) : x ≤ x - 1 := trivial
