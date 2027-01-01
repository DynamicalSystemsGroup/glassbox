-- THROWAWAY SPIKE (S0/WP7-U4): extra plant, a definition replaced by `implemented_by` (invisible to #print axioms).
def slowImpl (n : Nat) : Nat := n + 1
def fastImpl (n : Nat) : Nat := n + 1
attribute [implemented_by fastImpl] slowImpl
theorem plant_implby : slowImpl 0 = slowImpl 0 := rfl
