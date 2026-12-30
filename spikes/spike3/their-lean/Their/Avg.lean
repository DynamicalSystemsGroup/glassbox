/-! Someone else's small library of averaging facts (spike 3 stand-in). -/
namespace Their

theorem half_le (a : Nat) : a / 2 ≤ a := by omega

theorem avg_le_max (a b : Nat) : (a + b) / 2 ≤ max a b := by
  simp only [Nat.max_def]; split <;> omega

/-- "The mean of no samples is zero." True in Lean only because `a / 0 = 0`. -/
theorem mean_of_none (total : Int) : total / 0 = 0 := Int.ediv_zero total

theorem div_two_neg : (-3 : Int) / 2 = -2 := by decide

end Their
