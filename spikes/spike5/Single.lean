-- 1. theorem: a component used by name; is its proof openable to the reader?
theorem two_add (n : Nat) : 2 + n = n + 2 := Nat.add_comm 2 n
#print two_add
#print Nat.add_comm          -- a library theorem, opened from the compiled library
-- proof irrelevance: any two proofs of a proposition are the same to Lean
example (P : Prop) (p q : P) : p = q := rfl

-- 2. @[irreducible] def: packaged against automation, not against the reader
@[irreducible] def f (n : Nat) : Nat := n + 1
#print f
example : f 1 = 2 := rfl                      -- expect: fails (elaborator will not unfold)
example : f 1 = 2 := by unfold f; rfl         -- expect: works (opened on request)
unseal f in example : f 1 = 2 := rfl          -- expect: works
example : f 1 = 2 := by with_unfolding_all rfl
example : f 1 = 2 := by decide                -- kernel ignores reducibility?

-- 3. opaque: a value exists but Lean will never unfold it
opaque h : Nat := 5
#print h
example : h = 5 := rfl                        -- expect: fails
example : h = 5 := by unfold h                -- expect: fails
example : h = 5 := by with_unfolding_all rfl  -- expect: fails
opaque k : Nat → Nat                          -- no value given at all

-- 4. axiom: nothing inside
axiom A : 1 = 2
theorem uses_A : 1 = 2 := A
#print axioms uses_A

-- 5. native_decide: trusts compiled code
theorem big : 2^20 = 1048576 := by native_decide
#print axioms big

-- 6. implemented_by: the logic sees one body, compiled code runs another
def slow (n : Nat) : Nat := n
def fast (n : Nat) : Nat := n + 0
attribute [implemented_by fast] slow
#print slow
#print axioms slow

-- 7. sorry
theorem gap : 3 = 3 := sorry
#print axioms gap

-- 8. assembly of definitions: structures built from structures
structure Plant where a : Int
structure Controller where k : Int
structure Loop extends Plant, Controller
def closed (L : Loop) : Int := L.a - L.k
#print Loop
#print axioms closed
