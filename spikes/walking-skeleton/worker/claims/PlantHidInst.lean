-- THROWAWAY SPIKE (S0/WP7-U5): plant of the third review (an ordinary function whose NAME starts with `inst`). `instSecret` is a definition the drafter wrote; it is an explicit argument
-- of `Nat.succ`, not an instance argument. A reflection that hides an argument because of its name alone prints `Nat.succ _ = 1` and never lists `instSecret`.
def instSecret (n : Nat) : Nat := 0

theorem hid_inst (n : Nat) : Nat.succ (instSecret n) = 1 := rfl
