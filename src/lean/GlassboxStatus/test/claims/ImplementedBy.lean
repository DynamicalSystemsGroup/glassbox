-- plant `implemented_by`: a definition whose compiled code is replaced (invisible to `#print axioms`).
def f_impl (n : Nat) : Nat := n
def f (n : Nat) : Nat := n
attribute [implemented_by f_impl] f
theorem plant_implemented_by : f 1 = 1 := rfl
