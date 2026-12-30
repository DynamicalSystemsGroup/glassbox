import Lean
-- partial def
partial def loop (n : Nat) : Nat := if n = 0 then 0 else loop (n - 1)
#print loop
example : loop 0 = 0 := rfl
example : loop 0 = 0 := by unfold loop; rfl
#print axioms loop
#eval loop 3

-- reducibility settings
@[reducible] def r (n : Nat) : Nat := n + 1
def d (n : Nat) : Nat := n + 1
example : r 1 = 2 := rfl
example : d 1 = 2 := rfl
example : r 1 = 2 := by simp           -- simp sees through reducible?
example : d 1 = 2 := by simp           -- default: simp does not unfold d
example : d 1 = 2 := by simp [d]
-- query reducibility programmatically
open Lean Meta in
#eval show MetaM Unit from do
  for n in [``r, ``d, ``Nat.add_comm] do
    let s ← getReducibilityStatus n
    IO.println s!"{n}: {repr s}"
-- irreducible queried the same way
@[irreducible] def f (n : Nat) : Nat := n + 1
open Lean Meta in
#eval show MetaM Unit from do
  IO.println s!"f: {repr (← getReducibilityStatus ``f)}"
-- local change of reducibility
attribute [local irreducible] d in
example : d 1 = 2 := rfl

-- query kind of constant (theorem / def / opaque / axiom)
opaque h : Nat := 5
axiom A : 1 = 2
open Lean in
#eval show CoreM Unit from do
  let env ← getEnv
  for n in [``h, ``A, ``f, ``loop, ``Nat.add_comm] do
    match env.find? n with
    | some (.opaqueInfo _) => IO.println s!"{n}: opaque"
    | some (.axiomInfo _) => IO.println s!"{n}: axiom"
    | some (.defnInfo _) => IO.println s!"{n}: def"
    | some (.thmInfo _) => IO.println s!"{n}: theorem"
    | _ => IO.println s!"{n}: other"

-- detect implemented_by / extern
def slow (n : Nat) : Nat := n
def fast (n : Nat) : Nat := n + 0
attribute [implemented_by fast] slow
open Lean Compiler in
#eval show CoreM Unit from do
  let env ← getEnv
  for n in [``slow, ``fast, ``Nat.add, ``loop] do
    let ib := implementedByAttr.getParam? env n
    let ex := isExtern env n
    IO.println (toString n ++ ": implemented_by=" ++ toString (repr ib) ++ " extern=" ++ toString ex)
