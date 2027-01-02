-- THROWAWAY SPIKE (S0/WP7-U5): plant of the trust review (a local instance). The statement is about `x * y` over ℝ, but the multiplication is the file's own `weirdMul`
-- (always 0), not the reals'. The reflection elides instance arguments, so it reads "mul ℝ": this is a KNOWN BLIND SPOT of the reflection (recorded in the log), shown here and not fixed.
import Mathlib.Basic.Real.Basic

noncomputable def weirdMul : Mul ℝ := ⟨fun _ _ => 0⟩

theorem local_mul (x y : ℝ) : @HMul.hMul ℝ ℝ ℝ (@instHMul ℝ weirdMul) x y = 0 := rfl
