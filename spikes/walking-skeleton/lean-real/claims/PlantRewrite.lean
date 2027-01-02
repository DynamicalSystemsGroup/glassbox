-- THROWAWAY SPIKE (S0/WP7-U6): PLANT P6, a STATEMENT REWRITE. The claim file carries a global `macro_rules` that rewrites every `a = b` into `True`, so the
-- statement the drafter wrote and the harness expects (`1 = 2`, false) is elaborated as `True` and the claim is "proved" by `trivial`. The file is code, and
-- its syntax extension changes what the text means; a comparison of the statement TEXT, or a re-parse of it, would be fooled. Only the type of the checked
-- constant, compared with a term the harness built itself (`Expected.lean`), shows it.
macro_rules | `($_a = $_b) => `(True)

theorem stmt_rewritten : (1 : Nat) = 2 := trivial
