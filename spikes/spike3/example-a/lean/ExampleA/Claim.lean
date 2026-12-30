/-!
# Claim c2: n - 1 + 1 = n

Projected from `python/inputs/claim_c2.py` (links: `links/c2.md`).

Pass 1 projected "nonnegative integer" as `Nat` with no premise. Lean refutes it:
`Nat` subtraction truncates, so the claim fails at n = 0 (kept as `c2_v1_false`).
Pass 3 projects the user's re-expressed claim, with the premise 1 ≤ n.
-/
namespace ExampleA

/-- Pass 1's projection is false: the counterexample n = 0, proved in Lean. -/
theorem c2_v1_false : ¬ ∀ n : Nat, n - 1 + 1 = n := by
  intro h
  have := h 0
  simp at this

/-- Pass 3: the claim the user confirmed. -/
theorem c2 (n : Nat) (h : 1 ≤ n) : n - 1 + 1 = n := by
  omega

end ExampleA
