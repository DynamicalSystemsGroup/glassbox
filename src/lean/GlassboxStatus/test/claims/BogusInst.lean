-- attack (trust review P4): a bogus `Add Nat` instance. `2 + 2 = 4` elaborates against it; the statement shown must differ from
-- the honest claim's (HonestInst), which a printer that hides instances cannot do.
instance : Add Nat := ⟨fun a b => Nat.mul a b⟩
theorem a31 : (2 : Nat) + 2 = 4 := rfl
