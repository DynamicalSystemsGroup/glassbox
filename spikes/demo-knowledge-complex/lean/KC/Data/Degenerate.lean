/- PLACEHOLDER: the bridge's emitter (WP25-U3) writes this module from the RDF. Until then it is written by hand.
   The degenerate triangle: the clean complex plus edges e6={v1,v2} and e7={v1,v2} (indices 5, 6) and a face
   f3={e1,e6,e7} (indices 0,5,6). -/
import KC.Cx

namespace KC.Data.Degenerate

def cx : KC.Cx :=
  { V := 4
    E := 7
    F := 3
    ends := ![![0, 1], ![1, 2], ![0, 2], ![2, 3], ![0, 3], ![0, 1], ![0, 1]]
    faces := ![![0, 1, 2], ![2, 3, 4], ![0, 5, 6]] }

end KC.Data.Degenerate
