-- Spike examples: small proofs whose structure we take apart.

/-- (1) Pure chaining: premises are explicit hypotheses. -/
theorem chain (p q r : Prop) (hpq : p → q) (hqr : q → r) (hp : p) : r := by
  have hq : q := hpq hp
  exact hqr hq

/-- A recursively defined quantity. -/
def sumTo : Nat → Nat
  | 0 => 0
  | n + 1 => sumTo n + (n + 1)

/-- (2) A helper lemma, so there is a lemma-level edge inside our own file. -/
theorem sumTo_succ (n : Nat) : sumTo (n + 1) = sumTo n + (n + 1) := rfl

/-- (3) Induction: Gauss's formula, 2·(0+1+…+n) = n·(n+1). -/
theorem gauss (n : Nat) : 2 * sumTo n = n * (n + 1) := by
  induction n with
  | zero => rfl
  | succ k ih =>
    rw [sumTo_succ, Nat.mul_add, ih]
    rw [Nat.mul_succ (k + 1), Nat.succ_mul k (k + 1)]
    omega
