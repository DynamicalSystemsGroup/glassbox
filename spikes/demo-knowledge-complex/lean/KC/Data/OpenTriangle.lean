/- PLACEHOLDER: the bridge's emitter (WP25-U3) writes this module from the RDF. Until then it is written by hand.
   The open triangle: the clean complex with f2's boundary edge e5 replaced by e1, so f2={e1,e3,e4} (indices 0,2,3). -/
import KC.Cx

namespace KC.Data.OpenTriangle

def cx : KC.Cx :=
  { V := 4
    E := 5
    F := 2
    ends := ![![0, 1], ![1, 2], ![0, 2], ![2, 3], ![0, 3]]
    faces := ![![0, 1, 2], ![0, 2, 3]] }

end KC.Data.OpenTriangle
