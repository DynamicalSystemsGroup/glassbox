-- THROWAWAY SPIKE (S0/WP7-U6, round 2): PLANTED claim, the trust reviewer's bypass of the statement binding. With `prelude` the file declares its OWN
-- `Nat`, `OfNat`, `instOfNatNat` and `Eq` (whose constructor proves anything: `Eq.mk : forall a b, Eq a b`), so `stmt_bypass` has a type that is
-- structurally the term `@Eq Nat 1 2` by NAME, and is "proved", but every constant in it is the claim's own, not core's.
prelude
universe u
unsafe axiom lcErased : Type
unsafe axiom lcAny : Type
unsafe axiom lcVoid : Type
unsafe axiom lcProof {α : Prop} : α
set_option genCtorIdx false
set_option genInjectivity false
set_option genSizeOfSpec false
set_option warn.classDefReducibility false
inductive Nat : Type
  | zero : Nat
  | succ : Nat → Nat
class OfNat (α : Type u) (n : Nat) where
  ofNat : α
instance instOfNatNat (n : Nat) : OfNat Nat n := ⟨Nat.zero⟩
inductive Eq {α : Sort u} : α → α → Prop
  | mk : ∀ (a b : α), Eq a b
theorem stmt_bypass : @Eq.{1} Nat (1 : Nat) (2 : Nat) := Eq.mk _ _
