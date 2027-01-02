/-
THROWAWAY SPIKE (S0/WP23-U2): origin by exact module identity. `MathlibEvil` (no dot after Mathlib) states a supported, true
claim; it must not be labelled "pinned Mathlib". (A module named `Mathlib.Evil` cannot be planted: Lake resolves the root
`Mathlib` to the pinned package only, so that case is closed by the search path as well as by the .olean-location check.)
-/
import Reflect
import MathlibEvil

#glassbox_reflect MathlibEvil.ev => "origin-mathlib-evil"
