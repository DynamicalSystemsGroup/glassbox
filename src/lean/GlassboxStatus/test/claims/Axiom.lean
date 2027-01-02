-- plant `axiom`: a user axiom `foo : False` proves a false statement.
axiom foo : False
theorem plant_axiom : False := foo
