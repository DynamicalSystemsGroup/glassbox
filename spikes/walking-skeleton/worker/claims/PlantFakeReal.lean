-- THROWAWAY SPIKE (S0/WP7-U5): plant of the trust review (a user-defined `Real`). The file declares its OWN type called `Real` (an axiom, no Mathlib). A reflection that maps the
-- string "Real" to ℝ would tell the reader this is about the real numbers. The export shows `Real` is not an inductive type of Mathlib's kind: the reflection prints the raw name and flags it.
axiom Real : Type

theorem fake_real (x : Real) : x = x := rfl
