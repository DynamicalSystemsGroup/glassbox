/- THROWAWAY SPIKE (S0/WP25-U2). Hand-written once, the same for every complex. The generated data modules import only this.

   A finite complex of dimension two, as counts and data over `Fin` indices:
     V, E, F   the numbers of vertices, edges and faces
     ends      the two endpoints of each edge (vertex indices)
     faces     the three edges of each face (edge indices)
   Boundary closure holds by construction: an endpoint is a `Fin V`, a face's edge is a `Fin E`, so none can name an
   element that does not exist (`KC.BoundaryClosed` in Basic.lean states it as a checked property of the data).
   The structure is not called `Complex`: Mathlib owns that name. -/
import Mathlib.Data.Fin.VecNotation

namespace KC

structure Cx where
  V : Nat
  E : Nat
  F : Nat
  ends : Fin E → Fin 2 → Fin V
  faces : Fin F → Fin 3 → Fin E

end KC
