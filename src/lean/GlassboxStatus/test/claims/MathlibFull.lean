-- plant for the replay's own timeouts (trust review P2): a large part of Mathlib is imported, so exporting this declaration takes
-- a few seconds and replaying the export about as long, and a one-second limit on either is missed by a wide margin. (All of
-- Mathlib would do too, but its export takes more memory than the test container has.)
import Mathlib.Analysis.SpecialFunctions.Pow.Real

theorem heavy_real : (2 : Real) < 3 := by norm_num
