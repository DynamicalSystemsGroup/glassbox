-- THROWAWAY SPIKE (S0/WP7-U4): planted claim 2 of 4, a user `axiom foo : False` that proves a false statement.
axiom foo : False
theorem plant_axiom : (1 : Nat) = 2 := foo.elim
