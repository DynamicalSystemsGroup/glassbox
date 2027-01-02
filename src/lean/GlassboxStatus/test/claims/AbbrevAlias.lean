-- plant `abbrev_alias`: an `abbrev` that aliases a theorem is a definition, not a claim.
theorem smoke (n : Nat) (h : 0 < n) : n - 1 + 1 = n := by omega
abbrev plant_alias := @smoke
