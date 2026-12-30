/-
Spike (throwaway): reflect a Lean statement back into sympy with Lean's *actual*
semantics (truncated Nat subtraction, division by zero = 0), and report what the
statement silently attached to (coercions, junk-prone operations), plus the axioms
and junk lemmas its proof rests on.  Output: one JSON line per declaration.
-/
import Lean
open Lean Meta Elab Command

namespace Glassbox

def tyName (t : Expr) : String :=
  if t.isConstOf ``Nat then "Nat" else if t.isConstOf ``Int then "Int"
  else if t.isConstOf ``Bool then "Bool" else toString t

partial def toSympy (e : Expr) : MetaM String := do
  let e ← instantiateMVars e
  let bin (op : String) (a b : Expr) : MetaM String :=
    return s!"({← toSympy a} {op} {← toSympy b})"
  match e.getAppFnArgs with
  | (``HAdd.hAdd, #[_, _, _, _, a, b]) => bin "+" a b
  | (``HMul.hMul, #[_, _, _, _, a, b]) => bin "*" a b
  | (``HPow.hPow, #[_, _, _, _, a, b]) => bin "**" a b
  | (``HSub.hSub, #[t, _, _, _, a, b]) =>
      if t.isConstOf ``Nat then return s!"Max({← toSympy a} - {← toSympy b}, 0)"
      else bin "-" a b
  | (``HDiv.hDiv, #[t, _, _, _, a, b]) =>
      let a ← toSympy a; let b ← toSympy b
      if t.isConstOf ``Nat then
        return s!"Piecewise((0, Eq({b}, 0)), (floor({a}/{b}), True))"
      else if t.isConstOf ``Int then
        return s!"Piecewise((0, Eq({b}, 0)), (sign({b})*floor({a}/Abs({b})), True))"
      else return s!"({a}/{b})"
  | (``OfNat.ofNat, #[_, n, _]) =>
      match n with
      | .lit (.natVal k) => return toString k
      | _ => toSympy n
  | (``Nat.cast, #[_, _, a]) => toSympy a
  | (``Int.ofNat, #[a]) => toSympy a
  | (``Eq, #[_, a, b]) => return s!"Eq({← toSympy a}, {← toSympy b})"
  | (``Ne, #[_, a, b]) => return s!"Ne({← toSympy a}, {← toSympy b})"
  | (``LE.le, #[_, _, a, b]) => bin "<=" a b
  | (``LT.lt, #[_, _, a, b]) => bin "<" a b
  | (``GE.ge, #[_, _, a, b]) => bin ">=" a b
  | (``GT.gt, #[_, _, a, b]) => bin ">" a b
  | (``And, #[a, b]) => return s!"And({← toSympy a}, {← toSympy b})"
  | (``Or, #[a, b]) => return s!"Or({← toSympy a}, {← toSympy b})"
  | (``Not, #[a]) => return s!"Not({← toSympy a})"
  | _ =>
    match e with
    | .fvar id => return (← id.getUserName).toString
    | .lit (.natVal k) => return toString k
    | .forallE _ t b _ =>
        if b.hasLooseBVars then throwError "nested quantifier unsupported"
        else return s!"Implies({← toSympy t}, {← toSympy (b.instantiate1 (mkConst ``True))})"
    | _ => throwError "unsupported in reflection: {e}"

/-- What the statement attached to: coercions and operations whose Lean meaning
differs from school maths. -/
partial def attachments (e : Expr) : List String :=
  let here : List String := match e.getAppFnArgs with
    | (``Nat.cast, _) | (``Int.ofNat, _) | (``NatCast.natCast, _) => ["coercion Nat → Int"]
    | (``HSub.hSub, #[t, _, _, _, _, _]) =>
        if t.isConstOf ``Nat then ["truncated subtraction on Nat (a - b = 0 when b > a)"] else []
    | (``HDiv.hDiv, #[t, _, _, _, _, _]) =>
        if t.isConstOf ``Nat || t.isConstOf ``Int then
          [s!"integer division on {tyName t} (rounds; x / 0 = 0)"] else []
    | _ => []
  let sub := match e with
    | .app f a => attachments f ++ attachments a
    | .forallE _ t b _ => attachments t ++ attachments b
    | .lam _ t b _ => attachments t ++ attachments b
    | _ => []
  (here ++ sub).eraseDups

def junkLemmas : List Name :=
  [``Int.ediv_zero, ``Nat.div_zero, ``Nat.zero_sub, ``Nat.sub_eq_zero_of_le,
   ``Int.emod_zero, ``Nat.mod_zero, ``Nat.sub_self]

/-- Constants a proof uses, following auxiliary `_proof`/`_aux` declarations. -/
partial def proofConsts (env : Environment) (n : Name) (seen : NameSet := {}) : NameSet := Id.run do
  let some ci := env.find? n | return seen
  let some v := ci.value? (allowOpaque := true) | return seen
  let mut s := seen
  for c in v.getUsedConstants do
    if !s.contains c then
      s := s.insert c
      let str := c.toString
      if (str.splitOn "_proof").length > 1 || (str.splitOn "_aux").length > 1 then
        s := proofConsts env c s
  return s

def quote (s : String) : String := (Json.str s).compress

elab "#glassbox_reflect " ids:ident* : command => do
  for id in ids do
    let n := id.getId
    let env ← getEnv
    let some ci := env.find? n | logError m!"unknown {n}"
    let json ← liftTermElabM do
      forallTelescope ci.type fun xs body => do
        let mut vars : Array String := #[]
        let mut hyps : Array String := #[]
        for x in xs do
          let t ← inferType x
          if (← isProp t) then hyps := hyps.push (quote (← toSympy t))
          else vars := vars.push s!"[{quote (← x.fvarId!.getUserName).toString}, {quote (tyName t)}]"
        let concl ← toSympy body
        let att := (attachments ci.type).map quote
        let axs ← collectAxioms n
        let used := proofConsts env n
        let junk := junkLemmas.filter used.contains |>.map (quote ∘ toString)
        let pp ← ppExpr ci.type
        return s!"\{\"name\": {quote n.toString}, \"lean\": {quote (toString pp)}, \"vars\": [{", ".intercalate vars.toList}], \"hyps\": [{", ".intercalate hyps.toList}], \"concl\": {quote concl}, \"attached\": [{", ".intercalate att}], \"axioms\": [{", ".intercalate (axs.toList.map (quote ∘ toString))}], \"junk_lemmas\": [{", ".intercalate junk}]}"
    logInfo m!"GLASSBOX {json}"

end Glassbox
