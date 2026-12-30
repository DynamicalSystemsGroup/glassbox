import Lean
-- Spike examples: small proofs whose structure we take apart.

/-- (1) Pure chaining: premises are explicit hypotheses. -/
theorem chain (p q r : Prop) (hpq : p → q) (hqr : q → r) (hp : p) : r := by
  have hq : q := hpq hp
  exact hqr hq

/-- A recursively defined quantity. -/
def sumTo : Nat → Nat
  | 0 => 0
  | n + 1 => sumTo n + (n + 1)

/-- (2) A helper lemma, so there is a lemma-level edge inside our own file. -/
theorem sumTo_succ (n : Nat) : sumTo (n + 1) = sumTo n + (n + 1) := rfl

/-- (3) Induction: Gauss's formula, 2·(0+1+…+n) = n·(n+1). -/
theorem gauss (n : Nat) : 2 * sumTo n = n * (n + 1) := by
  induction n with
  | zero => rfl
  | succ k ih =>
    rw [sumTo_succ, Nat.mul_add, ih]
    rw [Nat.mul_succ (k + 1), Nat.succ_mul k (k + 1)]
    omega

-- ===== Spike extractor (appended after Proofs.lean) =====
open Lean Meta Elab Command

structure PNode where
  id : Nat
  kind : String      -- "premise" | "step" | "intro"
  rule : String      -- lemma/constructor applied, or hypothesis name
  claim : String     -- the proposition this node establishes
  deriving ToJson

structure PGraph where
  nodes : Array PNode := #[]
  edges : Array (Nat × Nat) := #[]   -- (from, to): "from is used to establish to"
  fvarNode : Std.HashMap FVarId Nat := {}

abbrev GM := StateRefT PGraph MetaM

def addNode (kind rule : String) (prop : Expr) : GM Nat := do
  let claim := toString (← ppExpr prop)
  let g ← get
  let id := g.nodes.size
  set { g with nodes := g.nodes.push { id, kind, rule, claim } }
  return id

def addEdge (a b : Nat) : GM Unit := modify fun g => { g with edges := g.edges.push (a, b) }

def ruleName (f : Expr) : GM String := do
  match f with
  | .const n _ => return n.toString
  | .fvar id => return "hyp:" ++ (← id.getUserName).toString
  | .lam .. => return "λ(local proof)"
  | _ => return "⟨" ++ toString (← ppExpr f) ++ "⟩"

/-- Visit a proof term; return the node id establishing its proposition. -/
partial def visit (e : Expr) : GM Nat := do
  let e := e.consumeMData
  match e with
  | .fvar id =>
    match (← get).fvarNode.get? id with
    | some n => return n
    | none =>
      let n ← addNode "premise" ("hyp:" ++ (← id.getUserName).toString) (← inferType e)
      modify fun g => { g with fvarNode := g.fvarNode.insert id n }
      return n
  | .lam .. =>
    -- a proof of an implication/∀: introduce binders, prove body
    lambdaTelescope e fun xs body => do
      let mut hyps := #[]
      for x in xs do
        if ← isProof x then
          let n ← addNode "premise" ("hyp:" ++ (← x.fvarId!.getUserName).toString) (← inferType x)
          modify fun g => { g with fvarNode := g.fvarNode.insert x.fvarId! n }
          hyps := hyps.push n
      let b ← visit body
      let n ← addNode "intro" "λ-intro (discharge hypotheses)" (← inferType e)
      addEdge b n
      return n
  | .letE nm ty v body _ =>
    withLetDecl nm ty v fun x => do
      if ← isProof x then
        let vn ← visit v
        modify fun g => { g with fvarNode := g.fvarNode.insert x.fvarId! vn }
      visit (body.instantiate1 x)
  | _ =>
    let f := e.getAppFn
    let args := e.getAppArgs
    let n ← addNode "step" (← ruleName f) (← inferType e)
    if f.isLambda || f.isFVar then
      let fn ← visit f; addEdge fn n
    for a in args do
      if ← isProof a then
        let an ← visit a
        addEdge an n
    return n

/-- Raw kernel-term size: total nodes and distinct (shared) subterms. -/
partial def termSize (e : Expr) : StateM (Std.HashSet Expr × Nat) Unit := do
  modify fun (s, c) => (s, c + 1)
  if (← get).1.contains e then return
  modify fun (s, c) => (s.insert e, c)
  match e with
  | .app f a => termSize f; termSize a
  | .lam _ t b _ | .forallE _ t b _ => termSize t; termSize b
  | .letE _ t v b _ => termSize t; termSize v; termSize b
  | .mdata _ b | .proj _ _ b => termSize b
  | _ => pure ()

def dumpOne (nm : Name) : TermElabM Unit := do
  let some ci := (← getEnv).find? nm | throwError "unknown {nm}"
  let some v := ci.value? (allowOpaque := true) | throwError "no value"
  -- the theorem statement's hypotheses become premises: telescope the TYPE and the VALUE together
  let ((root, g)) ← (visit v).run {}
  let ((), (uniq, total)) := (termSize v).run ({}, 0)
  let used := (v.getUsedConstants).map toString
  let axs ← collectAxioms nm
  let out := Json.mkObj [
    ("name", toJson nm.toString),
    ("statement", toJson (toString (← ppExpr ci.type))),
    ("root", toJson root),
    ("nodes", toJson g.nodes),
    ("edges", toJson g.edges),
    ("usedConstants", toJson used),
    ("axioms", toJson (axs.map toString)),
    ("kernelTermNodes", toJson total),
    ("kernelTermDistinct", toJson uniq.size)]
  IO.println s!"GLASSBOX_JSON {out.compress}"

elab "#glassbox_dump" ids:ident* : command => liftTermElabM do
  for id in ids do dumpOne id.getId

#glassbox_dump chain sumTo_succ gauss
