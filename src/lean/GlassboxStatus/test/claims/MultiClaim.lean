-- plant `multi_claim`: two claims in one file, asked together; the messages belong to the claim whose text they sit in.
theorem smoke (n : Nat) (h : 0 < n) : n - 1 + 1 = n := by omega

theorem plant_sorry (n : Nat) : n - 1 + 1 = n := by sorry
