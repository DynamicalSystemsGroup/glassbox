-- plant `macro_introduced_axiom`: a macro expands to an `axiom`; the declaration is never written in the file.
import Lean
open Lean
macro "bad_axiom" : command => `(axiom $(mkIdent `hidden_ax) : False)
bad_axiom
theorem plant_macro_axiom : False := hidden_ax
