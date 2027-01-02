-- plant `initialize_block`: an `initialize` block. The library never runs it (it reads the built artefact and loads no initializer).
initialize counter : IO.Ref Nat ← IO.mkRef 0
theorem plant_initialize : (1 : Nat) = 1 := rfl
