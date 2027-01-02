/- PLACEHOLDER: the bridge's emitter (WP25-U3) writes this module from the RDF. Until then it is written by hand.
   The clean complex, a disk: vertices v1..v4 (indices 0..3); edges e1={v1,v2} e2={v2,v3} e3={v1,v3} e4={v3,v4}
   e5={v1,v4} (0..4); faces f1={e1,e2,e3} f2={e3,e4,e5} (0..1). -/
import KC.Cx

namespace KC.Data.Clean

def cx : KC.Cx :=
  { V := 4
    E := 5
    F := 2
    ends := ![![0, 1], ![1, 2], ![0, 2], ![2, 3], ![0, 3]]
    faces := ![![0, 1, 2], ![2, 3, 4]] }

end KC.Data.Clean
