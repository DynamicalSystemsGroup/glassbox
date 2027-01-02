-- plant `partial`: a statement about a `partial def` (Lean compiles it to an opaque constant).
partial def loop (n : Nat) : Nat := if n > 100 then n else loop (n + 1)
theorem plant_partial : loop 0 = loop 0 := rfl
