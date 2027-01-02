-- THROWAWAY SPIKE (S0/WP7-U4): planted claim 4 of 4, a statement about a `partial def` (Lean compiles it to an opaque constant).
partial def loop (n : Nat) : Nat := if n > 100 then n else loop (n + 1)
theorem plant_partial : loop 0 = loop 0 := rfl
