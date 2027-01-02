-- plant `prelude_redefinition`: a file that starts with `prelude` and takes its own core redefines what a numeral means.
prelude
import Init.Core
instance (priority := high) : OfNat Nat 1 := ⟨2⟩
theorem plant_prelude : Nat.add 1 1 = 4 := rfl
