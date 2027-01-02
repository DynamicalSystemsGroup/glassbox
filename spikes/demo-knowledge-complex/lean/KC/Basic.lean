/- THROWAWAY SPIKE (S0/WP25-U2). Hand-written once, the same for every complex; never generated.
   Imports: Mathlib.Data.ZMod.Basic (ZMod 2), Mathlib.Algebra.BigOperators.Fin (sums over Fin), and, through KC.Cx,
   Mathlib.Data.Fin.VecNotation. Nothing else from Mathlib.

   The complex is unoriented, so the boundary operators are over the integers mod 2: orientation (a sign) is not in the
   model. In words: applying the boundary operator twice gives zero, mod 2. -/
import KC.Cx
import Mathlib.Data.ZMod.Basic
import Mathlib.Algebra.BigOperators.Fin

namespace KC

/-- The boundary operator ∂₁: the matrix (edge, vertex) with a 1 at each endpoint slot that hits the vertex. When the
two endpoints coincide the entry is 1 + 1 = 0 mod 2, which is why `Distinct` asks for distinct endpoints. -/
def d1 (c : Cx) (e : Fin c.E) (v : Fin c.V) : ZMod 2 :=
  (if c.ends e 0 = v then 1 else 0) + (if c.ends e 1 = v then 1 else 0)

/-- The boundary operator ∂₂: the matrix (face, edge), one 1 for each of the face's three edge slots that hits the edge. -/
def d2 (c : Cx) (f : Fin c.F) (e : Fin c.E) : ZMod 2 :=
  (if c.faces f 0 = e then 1 else 0) + (if c.faces f 1 = e then 1 else 0) + (if c.faces f 2 = e then 1 else 0)

/-- (∂₁ ∘ ∂₂) f v: the vertex v's entry in the boundary operator of the boundary operator of the face f. -/
def d12 (c : Cx) (f : Fin c.F) (v : Fin c.V) : ZMod 2 :=
  ∑ e : Fin c.E, d2 c f e * d1 c e v

/-- Boundary closure, as a checked property of the data: every endpoint index is below the vertex count and every face's
edge index is below the edge count. The `Fin` types give it by construction. -/
def BoundaryClosed (c : Cx) : Prop :=
  (∀ e i, (c.ends e i).val < c.V) ∧ (∀ f j, (c.faces f j).val < c.E)

/-- Each edge has two distinct endpoints and each face three distinct edges. -/
def Distinct (c : Cx) : Prop :=
  (∀ e, c.ends e 0 ≠ c.ends e 1) ∧
  (∀ f, c.faces f 0 ≠ c.faces f 1 ∧ c.faces f 0 ≠ c.faces f 2 ∧ c.faces f 1 ≠ c.faces f 2)

/-- (∂₁ ∘ ∂₂) f v = 0 for every face f and vertex v. -/
def BoundarySqZero (c : Cx) : Prop :=
  ∀ f v, d12 c f v = 0

/-- The first claim: distinct endpoints, three distinct edges per face, and the boundary operator applied twice is zero
mod 2. -/
def WellFormed (c : Cx) : Prop := Distinct c ∧ BoundarySqZero c

/-- The second claim's counts, for the disk: V = 4, E = 5, F = 2. -/
def Counts (c : Cx) : Prop := c.V = 4 ∧ c.E = 5 ∧ c.F = 2

/-- The Euler characteristic V - E + F, over ℤ. -/
def euler (c : Cx) : Int := (c.V : Int) - (c.E : Int) + (c.F : Int)

instance (c : Cx) : Decidable (BoundaryClosed c) := by unfold BoundaryClosed; infer_instance
instance (c : Cx) : Decidable (Distinct c) := by unfold Distinct; infer_instance
instance (c : Cx) : Decidable (BoundarySqZero c) := by unfold BoundarySqZero; infer_instance
instance (c : Cx) : Decidable (WellFormed c) := by unfold WellFormed; infer_instance
instance (c : Cx) : Decidable (Counts c) := by unfold Counts; infer_instance

/-- Closure holds for every complex, by the index types. -/
theorem boundaryClosed (c : Cx) : BoundaryClosed c :=
  ⟨fun _ _ => Fin.isLt _, fun _ _ => Fin.isLt _⟩

end KC
