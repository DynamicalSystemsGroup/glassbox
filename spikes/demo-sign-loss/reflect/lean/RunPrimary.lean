/-
THROWAWAY SPIKE (S0/WP23-U2): the PRIMARY reflection. This file imports ONLY the reflector (which imports Mathlib's
Mathlib.Analysis.Real.Sqrt), never SignLoss.* or a fixture: no claim file is loaded in this process, so no instance a claim
registered can exist here. (Import scan: test_reflect.sh.)
-/
import Reflect

#glassbox_reflect Real.sqrt_sq_eq_abs => "reflection" with_modules
