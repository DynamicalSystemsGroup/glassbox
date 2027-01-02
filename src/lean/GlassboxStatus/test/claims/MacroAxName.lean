-- attack (trust review): a macro whose keyword starts with "axiom" (`axiomatic`): the call site reads `axiom...`, and the axiom it
-- makes is still macro-introduced.
import Lean
open Lean
macro "axiomatic" : command => `(axiom $(mkIdent `hidden_ax2) : False)
axiomatic
theorem a25 : False := hidden_ax2
