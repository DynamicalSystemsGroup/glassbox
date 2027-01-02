/- THROWAWAY SPIKE (S0/WP25-U2). Hand-written once. The claims import only the definitions and the data modules; nothing
   here is generated. One theorem per line, so a reader (and the harness) can find each by name.

   First claim: WellFormed (distinct endpoints, three distinct edges per face, and the boundary operator applied twice is
   zero, mod 2). Second claim: the counts V = 4, E = 5, F = 2 and the Euler characteristic V - E + F = 1.
   The defects are refuted by proving the negation; a failed attempt to prove WellFormed refutes nothing.

   Why the degenerate face fails: its three edges e1, e6, e7 are distinct, and each has boundary v1 + v2, so the three sum
   to 3 (v1 + v2) = v1 + v2 mod 2, which is not zero; (∂₁ ∘ ∂₂) f3 v1 = 1. -/
import KC.Basic
import KC.Data.Clean
import KC.Data.OpenTriangle
import KC.Data.Degenerate

namespace KC.Claims
open KC

theorem clean_boundaryClosed : BoundaryClosed Data.Clean.cx := boundaryClosed _
theorem clean_wellFormed : WellFormed Data.Clean.cx := by decide
theorem clean_counts : Counts Data.Clean.cx := by decide
theorem clean_euler : euler Data.Clean.cx = 1 := by decide
theorem open_triangle_not_wellFormed : ¬ WellFormed Data.OpenTriangle.cx := by decide
theorem degenerate_not_wellFormed : ¬ WellFormed Data.Degenerate.cx := by decide
theorem degenerate_shape_ok_but_boundary_sq_ne_zero : Distinct Data.Degenerate.cx ∧ ¬ BoundarySqZero Data.Degenerate.cx := by decide

end KC.Claims
