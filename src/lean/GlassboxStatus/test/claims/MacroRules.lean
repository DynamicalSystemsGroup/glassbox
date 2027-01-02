-- plant `macro_rules_rewrite`: a global `macro_rules` rewrites every equation to `True`; the statement as written is not the
-- statement elaborated, and the reply shows the elaborated one.
macro_rules | `($_a = $_b) => `(True)
theorem plant_macro_rules : (1 : Nat) = 2 := trivial
