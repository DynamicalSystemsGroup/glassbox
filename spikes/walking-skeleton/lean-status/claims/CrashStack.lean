-- THROWAWAY SPIKE (S0/WP7-U4, round 2, review claim A4): the elaboration process overflows its stack (exit 134, no message).
theorem a4 : (1 : Nat) = 1 := rfl
partial def f (n : Nat) : Nat := f (n + 1) + 1
#eval f 0
