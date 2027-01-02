/- The floor walk: which floor items lie beneath a declaration. Plain Lean over Lean's own environment API (no `syntax`, `macro`,
   `elab` or tactic). It reads the built artefact's environment; it never elaborates the claim and runs none of its code.

   GENERATED-NAME PINS (R3): the names Lean gives to the axioms of `native_decide` and `decide +native` are not an interface.
   They are pinned to Lean 4.37.0: `<decl>._native.native_decide.<n>` and `<decl>._native.decide.<n>`. `checkPin` fails loudly
   (the entry point exits 3 with a message and prints no reply) when the running Lean is not the pinned one. -/
import Lean
open Lean

namespace GlassboxStatus

/-- The Lean version the generated-name patterns below were read from. -/
def pinnedLean : String := "4.37.0"

def checkPin (actual : String := Lean.versionString) : Except String Unit :=
  if actual == pinnedLean then .ok ()
  else .error s!"glassbox-status: the generated-name pins (native_decide, decide +native) are for Lean {pinnedLean}; this is Lean {actual}. Re-read the names and change the pin before use."

/-- Modules whose constants are Lean's own runtime and not walked for floor items (F19, a known hole stated in the README). -/
def coreRoots : List Name := [`Init, `Std, `Lean]

structure Floor where
  kind : String
  decl : Name
  detail : Option String := none

def moduleOf? (env : Environment) (n : Name) : Option Name :=
  (env.getModuleIdxFor? n).map fun idx => env.header.moduleNames[idx.toNat]!

/-- A core declaration: its module is under `Init`, `Std` or `Lean`. -/
def isCore (env : Environment) (n : Name) : Bool :=
  match moduleOf? env n with
  | some m => coreRoots.contains m.getRoot
  | none => false

/-- The claim's own declaration: the module index names the built `Claim` module exactly (the declaration-origin guard). -/
def ownDecl (env : Environment) (n : Name) : Bool := moduleOf? env n == some `Claim

/-- The constants a declaration mentions. An inductive type also reaches its constructors, and a recursor its rules; a constant
    with an `implemented_by` target reaches the target, so an unsafe implementation is seen (an `unsafe` floor item). -/
def usedConsts (env : Environment) (ci : ConstantInfo) : List Name :=
  let base := ci.type.getUsedConstants.toList ++ ((ci.value? (allowOpaque := true)).map (·.getUsedConstants.toList)).getD []
  let impl := match Lean.Compiler.getImplementedBy? env ci.name with
    | some t => if t == Name.mkStr ci.name "_unsafe_rec" then [] else [t]
    | none => []
  match ci with
  | .inductInfo v => base ++ v.ctors ++ v.all ++ impl
  | .recInfo v => base ++ v.rules.flatMap (fun r => r.rhs.getUsedConstants.toList) ++ impl
  | _ => base ++ impl

/-- Every constant the declaration depends on, itself included. -/
partial def closure (env : Environment) : List Name → NameSet → NameSet
  | [], seen => seen
  | n :: rest, seen =>
    if seen.contains n then closure env rest seen
    else match env.find? n with
      | none => closure env rest (seen.insert n)
      | some ci => closure env (usedConsts env ci ++ rest) (seen.insert n)

/-- `native_decide` or `decide +native` (by the pinned generated name), with the declaration that holds the axiom. -/
def nativeKind? (n : Name) : Option (String × Name) :=
  let rec holder : Name → Name
    | .str p "_native" => p
    | .str p _ => holder p
    | .num p _ => holder p
    | .anonymous => .anonymous
  let rec after : List String → Option String
    | "_native" :: k :: _ => some k
    | _ :: r => after r
    | [] => none
  match after (n.components.map (·.toString)) with
  | some "native_decide" => some ("native_decide", holder n)
  | some "decide" => some ("decide_native", holder n)
  | _ => none

def isOfReduceBool (n : Name) : Bool := n == `Lean.ofReduceBool

/-- Whether an axiom was introduced by a macro: a user-written `axiom` has a declaration range that starts on the keyword (or a
    modifier); one from a macro has the range of the macro's call, or none. `src` is the claim's text, split into lines. -/
def macroIntroduced (env : Environment) (src : Array String) (n : Name) : Bool :=
  match declRangeExt.find? env n with
  | none => true
  | some r =>
    let line := src[r.range.pos.line - 1]?.getD ""
    let rest := String.ofList (line.toList.drop r.range.pos.column)
    -- the call site must READ as an axiom command: its first word is a keyword of the axiom command (a macro whose keyword only
    -- starts with those letters, like `axiomatic`, is a macro)
    let word := String.ofList (rest.toList.takeWhile fun c => !(c == ' ' || c == '\t'))
    !(["axiom", "private", "protected", "unsafe", "noncomputable"].contains word || rest.startsWith "@[" || rest.startsWith "/--")

def addFloor (out : Array Floor) (f : Floor) : Array Floor :=
  if out.any (fun g => g.kind == f.kind && g.decl == f.decl) then out else out.push f

def floorItems (env : Environment) (src : Array String) (names : List Name) : Array Floor := Id.run do
  let mut out : Array Floor := #[]
  for c in names do
    let some ci := env.find? c | continue
    if isCore env c then continue
    let uses := usedConsts env ci
    if uses.contains `sorryAx then out := addFloor out { kind := "sorry", decl := c }
    for u in uses do
      if let some (k, h) := nativeKind? u then out := addFloor out { kind := k, decl := if h.isAnonymous then c else h }
      if isOfReduceBool u then out := addFloor out { kind := "lean_of_reduce_bool", decl := c }
    let unsafeRec := Name.mkStr c "_unsafe_rec"
    let impl := Lean.Compiler.getImplementedBy? env c
    match ci with
    | .axiomInfo _ =>
      if (nativeKind? c).isNone && !isOfReduceBool c then
        if macroIntroduced env src c then out := addFloor out { kind := "macro_introduced_axiom", decl := c }
        else out := addFloor out { kind := "axiom", decl := c }
    | .opaqueInfo _ =>
      if env.contains unsafeRec || impl == some unsafeRec then out := addFloor out { kind := "partial", decl := c }
      else out := addFloor out { kind := "opaque", decl := c }
    | _ => pure ()
    if let some t := impl then
      if t != unsafeRec then out := addFloor out { kind := "implemented_by", decl := c, detail := some t.toString }
    if isExtern env c then out := addFloor out { kind := "extern", decl := c }
    if ci.isUnsafe && !(c.toString.endsWith "_unsafe_rec") then out := addFloor out { kind := "unsafe", decl := c }
  return out

/-- The axioms `collectAxioms` reports that the walk did not account for become floor items too, so a walk that misses a holder
    cannot clear a `sorry` or an axiom. Not a source of any status on its own (LD1). -/
def reconcile (decl : Name) (floors : Array Floor) (axs : Array Name) : Array Floor := Id.run do
  let mut out := floors
  for a in axs do
    if [`propext, `Classical.choice, `Quot.sound].contains a then continue
    let why := some "reported by collectAxioms; the walk found no holder"
    if a == `sorryAx then
      unless out.any (·.kind == "sorry") do out := out.push { kind := "sorry", decl := decl, detail := why }
    else if let some (k, _) := nativeKind? a then
      unless out.any (fun f => f.kind == "native_decide" || f.kind == "decide_native") do
        out := out.push { kind := k, decl := decl, detail := why }
    else if isOfReduceBool a then
      unless out.any (·.kind == "lean_of_reduce_bool") do out := out.push { kind := "lean_of_reduce_bool", decl := decl, detail := why }
    else
      unless out.any (fun f => (f.kind == "axiom" || f.kind == "macro_introduced_axiom") && f.decl == a) do
        out := out.push { kind := "axiom", decl := a, detail := why }
  return out

def Floor.toJson (f : Floor) : Json :=
  Json.mkObj ([("kind", Json.str f.kind), ("declaration", Json.str f.decl.toString)] ++
    (match f.detail with | some d => [("detail", Json.str d)] | none => []))

end GlassboxStatus
