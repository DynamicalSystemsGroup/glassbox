import Plausible
-- plant `falsified`: the smoke claim without the hypothesis is false at n = 0; Plausible finds it and Lean quotes it.
theorem smoke_gap (n : Nat) : n - 1 + 1 = n := by
  plausible
