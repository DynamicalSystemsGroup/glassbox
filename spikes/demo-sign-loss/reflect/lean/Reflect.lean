/-
THROWAWAY SPIKE (S0/WP23-U2): `#glassbox_reflect`, a deterministic reflector with no language model.

It reads a named declaration's ELABORATED type from the environment and writes ONE structured JSON record:
the variables with their domains, the quantification, the hypotheses, the relation as a TREE, a SymPy string for the
loader, the semantic attachments (R8), a reflection id and version, and the SHA-256 of the captured type text.
A constant or binder outside the supported fragment gives `{"unsupported": "<construct>", ...}`, never a guess.

TRUST (P2 hole 2): this is elaborator code, run in-process by `lake env lean`. It has the same authority as any
file in the process, and the record says so (the `trust` field). The record is a computed view, not a checked result: it
carries no proof status, and reflecting does not mean proved. `record_sha256` is an unkeyed self-hash of a canonical dump:
integrity between the record's parts, not authenticity (anyone who can write the record can recompute it).

What the instance check compares against: every operator's instance argument (the operation's own instance, the order, the
numerals' OfNat, the lattice and group of abs) must be defeq, at instances transparency, to a FIXED, NAMED instance of the
pinned Mathlib or Lean core (`instHAdd Real Real.instAdd`, `instHMul Real Real.instMul`, `instHPow Real Nat (NPow.toPow Real
(Monoid.toNPow Real Real.instMonoid))`, `Real.instLE`, `Real.instLT`, `Real.lattice`, `Real.instAddGroup`, the numerals' `Zero.toOfNat0`, `One.toOfNat1`,
`instOfNatAtLeastTwo` over `Real.instNatCast`), never to whatever instance synthesis returns (a claim file's own instance would win
synthesis). As a second line, every constant in an instance term must come from Lean core or the pinned Mathlib, by module
and .olean location. Anything else is `unsupported "non-standard instance <head>"`.

The primary record (Real.sqrt_sq_eq_abs) is made in a process whose Lean file imports only the reflector and Mathlib (no
claim file loaded); the trust string says "loaded no claim file" only when every imported module is core, the pinned Mathlib
or its dependencies. Claim-file records say they share the process with the claim file's code. `origin` is by exact module
identity ("pinned Mathlib" needs a `Mathlib.` module whose .olean is in the pinned package; the claim and fixture modules
are matched by name; anything else is "unknown module (code)").
Inputs of the reflection: every record carries `loaded_modules_sha256` (SHA-256 of the newline-joined, sorted list of the
modules the environment loaded), `loaded_modules_count`, and `loaded_modules_outside_core_mathlib`: every loaded module not
under the roots Init, Std, Lean, Lake, Mathlib, Batteries, Aesop, Qq, ProofWidgets, Plausible, ImportGraph, LeanSearchClient
(the toolchain and the pinned Mathlib with its dependencies) AND located in the toolchain or the pinned packages, so a name
that only looks like one of them is listed. For the primary record it is exactly ["Reflect"]. The full list goes in a
sidecar (`<out>.modules.txt`, written for a command marked `with_modules`); `record_sha256` covers all three fields.
Binder names must be distinct plain ASCII identifiers (else `unsupported`), so two variables cannot merge on load.

Inputs it reads, never invents: the Mathlib revision from the environment variable GLASSBOX_MATHLIB_REV (the step sets
it from the volume's checkout; the reflector stops if it is unset) and the output directory from GLASSBOX_REFLECT_OUT.
No timestamp, path or process id goes into a record, so two runs give identical bytes.

The supported fragment (anything else is `unsupported`, naming the head): binders of type Real; Prop binders are
hypotheses; Eq, Ne, <=, <, >=, > on Real; + - * and unary minus on Real; `^` with a numeral Nat exponent; Real.sqrt;
abs; numerals. Not supported on purpose: division (Lean's x / 0 = 0), Real.exp and the rest of analysis, casts.
`Real.sqrt` is supported only on a radicand that a fixed SYNTACTIC rule shows nonnegative (`nonneg` below): an even
numeral power, a product of an expression with itself, a numeral, abs or sqrt, and sums and products of those.
-/
import Lean
import Mathlib.Analysis.Real.Sqrt

open Lean Meta Elab Command

namespace GlassboxReflect

def reflectorVersion : String := "glassbox-reflect/0.1"

def trustNote (claimFree : Bool) : String :=
  "computed view; reflector is in-process elaborator code (P2); instance arguments checked by defeq at instances transparency against fixed named Mathlib or Lean core instances (instHAdd Real Real.instAdd, Real.instLE, Real.lattice, ...), not whatever instance synthesis finds, and every constant of an instance term must come from Lean core or the pinned Mathlib; record_sha256 is an unkeyed self-hash (integrity, not authenticity); this record carries no proof status (reflecting does not mean proved); "
  ++ (if claimFree then "made in a process that loaded no claim file (only Lean core, the pinned Mathlib and its dependencies, and the reflector)"
      else "made in a process that shares the process with the claim file's code (P2)")

/-! ### SHA-256 (Lean core has none; checked against `sha256sum` by the test) -/

def sha256K : Array UInt32 := #[
  0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
  0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
  0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
  0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
  0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
  0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
  0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
  0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2]

def rotr (x : UInt32) (n : UInt32) : UInt32 := (x >>> n) ||| (x <<< (32 - n))

def sha256Bytes (msg : ByteArray) : Array UInt32 := Id.run do
  let bitLen : UInt64 := msg.size.toUInt64 * 8
  let mut data := msg.push 0x80
  while data.size % 64 != 56 do
    data := data.push 0
  for i in [0:8] do
    data := data.push ((bitLen >>> (UInt64.ofNat ((7 - i) * 8))) &&& 0xff).toUInt8
  let mut h : Array UInt32 :=
    #[0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]
  for blk in [0:data.size / 64] do
    let mut w : Array UInt32 := Array.replicate 64 0
    for t in [0:16] do
      let b := blk * 64 + t * 4
      w := w.set! t ((data[b]!.toUInt32 <<< 24) ||| (data[b+1]!.toUInt32 <<< 16) |||
                     (data[b+2]!.toUInt32 <<< 8) ||| data[b+3]!.toUInt32)
    for t in [16:64] do
      let s0 := rotr w[t-15]! 7 ^^^ rotr w[t-15]! 18 ^^^ (w[t-15]! >>> 3)
      let s1 := rotr w[t-2]! 17 ^^^ rotr w[t-2]! 19 ^^^ (w[t-2]! >>> 10)
      w := w.set! t (w[t-16]! + s0 + w[t-7]! + s1)
    let mut a := h[0]!; let mut b := h[1]!; let mut c := h[2]!; let mut d := h[3]!
    let mut e := h[4]!; let mut f := h[5]!; let mut g := h[6]!; let mut hh := h[7]!
    for t in [0:64] do
      let S1 := rotr e 6 ^^^ rotr e 11 ^^^ rotr e 25
      let ch := (e &&& f) ^^^ ((~~~e) &&& g)
      let t1 := hh + S1 + ch + sha256K[t]! + w[t]!
      let S0 := rotr a 2 ^^^ rotr a 13 ^^^ rotr a 22
      let maj := (a &&& b) ^^^ (a &&& c) ^^^ (b &&& c)
      let t2 := S0 + maj
      hh := g; g := f; f := e; e := d + t1; d := c; c := b; b := a; a := t1 + t2
    h := #[h[0]! + a, h[1]! + b, h[2]! + c, h[3]! + d, h[4]! + e, h[5]! + f, h[6]! + g, h[7]! + hh]
  return h

def hex32 (x : UInt32) : String := Id.run do
  let digits := "0123456789abcdef".toList.toArray
  let mut s := ""
  for i in [0:8] do
    s := s.push digits[((x >>> (UInt32.ofNat ((7 - i) * 4))) &&& 0xf).toNat]!
  return s

def sha256Hex (s : String) : String :=
  String.join ((sha256Bytes s.toUTF8).toList.map hex32)

/-! ### The unsupported result -/

structure Unsup where
  construct : String
  reason : String

abbrev RM := ExceptT Unsup MetaM

def unsup {α : Type} (construct reason : String) : RM α := throwThe Unsup ⟨construct, reason⟩

/-! ### The tree -/

/-- A JSON object (the key order is Lean's own, a function of the keys only, so it is the same on every run). -/
def obj (fields : List (String × Json)) : Json := Json.mkObj fields

def node (op : String) (args : List Json) : Json :=
  obj [("op", Json.str op), ("args", Json.arr args.toArray)]

def numNode (n : Nat) : Json := obj [("op", Json.str "num"), ("value", toJson n)]

def varNode (s : String) : Json := obj [("op", Json.str "var"), ("name", Json.str s)]

def opOf (j : Json) : String := (j.getObjValAs? String "op").toOption.getD ""

def argsOf (j : Json) : Array Json := (j.getObjVal? "args").toOption.bind (·.getArr?.toOption) |>.getD #[]

partial def hasOp (j : Json) (op : String) : Bool :=
  opOf j == op || (argsOf j).any (hasOp · op)

/-- The fixed syntactic rule under which `Real.sqrt`'s radicand is known nonnegative. It is purely syntactic over the tree, so it is
sound only because every operator in the tree was already checked to be the standard Real operation (`checkFixed`): with a
bogus Mul or Pow instance, `x * x` or `x ^ 2` would not be a square. It relies on that instance check. -/
partial def nonneg (j : Json) : Bool :=
  match opOf j with
  | "num" | "abs" | "sqrt" => true
  | "pow" =>
    match (argsOf j)[1]? with
    | some e => (e.getObjValAs? Nat "value").toOption.any (· % 2 == 0)
    | none => false
  | "mul" =>
    let a := argsOf j
    (a[0]! == a[1]!) || (nonneg a[0]! && nonneg a[1]!)
  | "add" => (argsOf j).all nonneg
  | _ => false

def isReal (t : Expr) : Bool := t.isConstOf ``Real

def headName (e : Expr) : String :=
  match e.getAppFn with
  | .const n _ => n.toString
  | .lam .. => "lambda"
  | .forallE .. => "forall (nested binder or implication)"
  | .bvar _ => "bound variable"
  | .sort _ => "sort"
  | .proj .. => "projection"
  | .lit _ => "literal"
  | .mvar _ => "metavariable"
  | .fvar _ => "applied local"
  | _ => "expression"

def notSupported {α : Type} (construct : String) : RM α :=
  unsup construct s!"{construct} is not in the supported fragment of the reflector (see the header of Reflect.lean); nothing is guessed"

def needReal {α : Type} (head : String) (t : Expr) (k : RM α) : RM α := do
  if isReal t then k else notSupported s!"{head} on {headName t}"



/-! ### Where a module comes from (by exact identity, not by the look of its name) -/

structure Pins where
  sysLib : String      -- the toolchain's lib/lean: where Init, Std and Lean live
  mathlibLib : String  -- the volume's pinned Mathlib package build directory
  packages : String    -- the volume's packages directory (Mathlib and its dependencies)

/-- Read, never typed in: the step sets GLASSBOX_PACKAGES_DIR from the volume. -/
def getPins : IO Pins := do
  let some pk ← IO.getEnv "GLASSBOX_PACKAGES_DIR"
    | throw (IO.userError "GLASSBOX_PACKAGES_DIR is not set: the pinned package directory is read, never typed in")
  let app ← IO.appDir
  return { sysLib := ((app.parent.getD app) / "lib" / "lean").toString ++ "/",
           mathlibLib := pk ++ "/mathlib/.lake/build/lib/lean/", packages := pk ++ "/" }

inductive Kind | core | mathlib | dep | other deriving BEq

/-- core: a module of Init, Std, Lean (or Lake, which Mathlib imports) whose .olean is in the toolchain; mathlib: a module whose name starts with `Mathlib.`
(root `Mathlib`) AND whose .olean is in the pinned Mathlib package directory; dep: another package of the pinned volume;
everything else (a name that merely looks like Mathlib, a module compiled elsewhere) is `other`. -/
def moduleKind (p : Pins) (m : Name) : IO Kind := do
  let some path ← (try pure (some (← findOLean m).toString) catch _ => pure none) | return .other
  let root := m.getRoot
  if (root == `Init || root == `Std || root == `Lean || root == `Lake) && path.startsWith p.sysLib then return .core
  if root == `Mathlib && path.startsWith p.mathlibLib then return .mathlib
  if path.startsWith p.packages then return .dep
  return .other

/-- The name roots of the pinned Mathlib and its dependencies (the volume's packages) and of the toolchain. -/
def coreMathlibRoots : List Name :=
  [`Init, `Std, `Lean, `Lake, `Mathlib, `Batteries, `Aesop, `Qq, `ProofWidgets, `Plausible, `ImportGraph, `LeanSearchClient]

/-- Every loaded module NOT (under one of those roots AND located in the toolchain or the pinned packages): the reflector
itself, a claim file, a fixture, a look-alike. Sorted. -/
def outsideModules (p : Pins) (env : Environment) : IO (Array String) := do
  let mut out : Array String := #[]
  for m in env.header.moduleNames do
    if coreMathlibRoots.contains m.getRoot && (← moduleKind p m) != .other then continue
    out := out.push m.toString
  return out.qsort (· < ·)

/-- True when the only loaded module outside core, the pinned Mathlib and its dependencies is the reflector itself. -/
def claimFree (outside : Array String) : Bool := outside.all (· == "Reflect")

/-! ### Fixed reference instances (named constants at this pin; never what synthesis returns) -/

def realE : Expr := mkConst ``Real
def natE : Expr := mkConst ``Nat
def refLE : Expr := mkConst ``Real.instLE
def refLT : Expr := mkConst ``Real.instLT
def refNeg : Expr := mkConst ``Real.instNeg
def refLattice : Expr := mkConst ``Real.lattice
def refAddGroup : Expr := mkConst ``Real.instAddGroup
def refHAdd : Expr := mkApp2 (mkConst ``instHAdd [Level.zero]) realE (mkConst ``Real.instAdd)
def refHSub : Expr := mkApp2 (mkConst ``instHSub [Level.zero]) realE (mkConst ``Real.instSub)
def refHMul : Expr := mkApp2 (mkConst ``instHMul [Level.zero]) realE (mkConst ``Real.instMul)
def refHPow : Expr :=
  mkApp3 (mkConst ``instHPow [Level.zero, Level.zero]) realE natE
    (mkApp2 (mkConst ``NPow.toPow [Level.zero]) realE
      (mkApp2 (mkConst ``Monoid.toNPow [Level.zero]) realE (mkConst ``Real.instMonoid)))
/-- the Real numeral instance: `Zero.toOfNat0`, `One.toOfNat1`, and `instOfNatAtLeastTwo` over `Real.instNatCast` from 2 on -/
def refOfNat (k : Nat) : MetaM Expr := do
  if k == 0 then return mkApp2 (mkConst ``Zero.toOfNat0 [Level.zero]) realE (mkConst ``Real.instZero)
  else if k == 1 then return mkApp2 (mkConst ``One.toOfNat1 [Level.zero]) realE (mkConst ``Real.instOne)
  else
    -- the AtLeastTwo argument is a proof (Nat.AtLeastTwo is a Prop): a metavariable, assigned by proof irrelevance
    let pf ← mkFreshExprMVar (mkApp (mkConst ``Nat.AtLeastTwo) (mkRawNatLit k))
    return mkApp4 (mkConst ``instOfNatAtLeastTwo [Level.zero]) realE (mkRawNatLit k) (mkConst ``Real.instNatCast)
        pf

/-- `inst` must be defeq, at instances transparency, to the FIXED named instance `ref`; and, as a second line, every constant in
the instance term must come from Lean core or the pinned Mathlib (by module and .olean location). A definition that is not an
instance is not unfolded at instances transparency. -/
def checkFixed (head refName : String) (ref inst : Expr) : RM Unit := do
  let ok ← (withReducibleAndInstances (isDefEq inst ref) : MetaM Bool)
  unless ok do
    unsup s!"non-standard instance {head}"
      s!"the instance argument of {head} is not defeq (at instances transparency) to the fixed named instance {refName} from the pinned Mathlib or Lean core, so it is not read as the standard real operation; nothing is guessed"
  let p ← getPins
  let env ← getEnv
  for c in inst.getUsedConstants do
    let ok ← match env.getModuleIdxFor? c with
      | none => pure false
      | some idx =>
        let k ← moduleKind p env.header.moduleNames[idx.toNat]!
        pure (k == .core || k == .mathlib)
    unless ok do
      unsup s!"non-standard instance {head}"
        s!"the instance argument of {head} mentions {c}, which is not declared in Lean core or the pinned Mathlib; the module check backs up the comparison with the fixed named instance {refName}"

partial def tree (e : Expr) : RM Json := do
  let e := (← instantiateMVars e).consumeMData
  let bin (op : String) (a b : Expr) : RM Json := return node op [← tree a, ← tree b]
  match e.getAppFnArgs with
  | (``Eq, #[t, a, b]) => needReal "Eq" t (bin "Eq" a b)
  | (``Ne, #[t, a, b]) => needReal "Ne" t (bin "Ne" a b)
  | (``LE.le, #[t, i, a, b]) =>
      needReal "LE.le" t (do checkFixed "LE.le" "Real.instLE" refLE i; bin "Le" a b)
  | (``LT.lt, #[t, i, a, b]) =>
      needReal "LT.lt" t (do checkFixed "LT.lt" "Real.instLT" refLT i; bin "Lt" a b)
  | (``GE.ge, #[t, i, a, b]) =>
      needReal "GE.ge" t (do checkFixed "GE.ge" "Real.instLE" refLE i; bin "Ge" a b)
  | (``GT.gt, #[t, i, a, b]) =>
      needReal "GT.gt" t (do checkFixed "GT.gt" "Real.instLT" refLT i; bin "Gt" a b)
  | (``HAdd.hAdd, #[t, u, v, i, a, b]) =>
      needReal "HAdd.hAdd" t (needReal "HAdd.hAdd" u (needReal "HAdd.hAdd" v
        (do checkFixed "HAdd.hAdd" "instHAdd Real Real.instAdd" refHAdd i; bin "add" a b)))
  | (``HSub.hSub, #[t, u, v, i, a, b]) =>
      needReal "HSub.hSub" t (needReal "HSub.hSub" u (needReal "HSub.hSub" v
        (do checkFixed "HSub.hSub" "instHSub Real Real.instSub" refHSub i; bin "sub" a b)))
  | (``HMul.hMul, #[t, u, v, i, a, b]) =>
      needReal "HMul.hMul" t (needReal "HMul.hMul" u (needReal "HMul.hMul" v
        (do checkFixed "HMul.hMul" "instHMul Real Real.instMul" refHMul i; bin "mul" a b)))
  | (``HDiv.hDiv, _) =>
      unsup "HDiv.hDiv" "division is not in the supported fragment: Lean's x / 0 = 0 differs from SymPy, so it is not reflected"
  | (``Neg.neg, #[t, i, a]) =>
      needReal "Neg.neg" t (do checkFixed "Neg.neg" "Real.instNeg" refNeg i; return node "neg" [← tree a])
  | (``HPow.hPow, #[t, u, v, i, a, n]) =>
      needReal "HPow.hPow" t (needReal "HPow.hPow" v do
        match u, n.getAppFnArgs with
        | .const ``Nat _, (``OfNat.ofNat, #[nt, .lit (.natVal k), ni]) =>
            unless nt.isConstOf ``Nat do notSupported "OfNat.ofNat exponent type"
            checkFixed "HPow.hPow" "instHPow Real Nat (NPow.toPow Real (Monoid.toNPow Real Real.instMonoid))" refHPow i
            checkFixed "OfNat.ofNat" "instOfNatNat" (mkApp (mkConst ``instOfNatNat) (mkRawNatLit k)) ni
            return node "pow" [← tree a, numNode k]
        | _, _ => unsup "HPow.hPow" "only a numeral natural-number exponent is supported")
  | (``Real.sqrt, #[a]) => do
      let r ← tree a
      if nonneg r then return node "sqrt" [r]
      else
        let why := "the radicand is not syntactically a square or otherwise provably nonnegative; Mathlib's Real.sqrt is 0 on negative arguments, so mapping it to a library sqrt would be a guess, and none is made"
        unsup "Real.sqrt" why
  | (``abs, #[t, lat, grp, a]) =>
      needReal "abs" t (do
        checkFixed "abs" "Real.lattice" refLattice lat
        checkFixed "abs" "Real.instAddGroup" refAddGroup grp
        return node "abs" [← tree a])
  | (``OfNat.ofNat, #[t, .lit (.natVal k), i]) =>
      needReal "OfNat.ofNat" t (do checkFixed "OfNat.ofNat" "the fixed Real numeral instance (Zero.toOfNat0, One.toOfNat1, or instOfNat over Real.instNatCast)" (← refOfNat k) i; return numNode k)
  | _ =>
    match e with
    | .fvar id => return varNode (← id.getUserName).toString
    | _ => notSupported (headName e)

/-- canonical dump (sorted keys, no spaces, standard escapes) that Python's
`json.dumps(sort_keys=True, separators=(",", ":"), ensure_ascii=False)` reproduces byte for byte -/
def escapeStr (s : String) : String := Id.run do
  let mut r := "\""
  for c in s.toList do
    if c == '"' then r := r ++ "\\\""
    else if c == '\\' then r := r ++ "\\\\"
    else if c == '\n' then r := r ++ "\\n"
    else if c == '\r' then r := r ++ "\\r"
    else if c == '\t' then r := r ++ "\\t"
    else if c.toNat == 8 then r := r ++ "\\b"
    else if c.toNat == 12 then r := r ++ "\\f"
    else if c.toNat < 32 then
      let h := Nat.toDigits 16 c.toNat
      r := r ++ "\\u" ++ String.ofList (List.replicate (4 - h.length) '0' ++ h)
    else r := r.push c
  return r ++ "\""

partial def canon : Json → String
  | .null => "null"
  | .bool b => toString b
  | .num n => n.toString
  | .str s => escapeStr s
  | .arr a => "[" ++ ",".intercalate (a.toList.map canon) ++ "]"
  | .obj kvs =>
    let arr := (kvs.toList.toArray).qsort (fun a b => a.1 < b.1)
    "{" ++ ",".intercalate (arr.toList.map fun (k, v) => escapeStr k ++ ":" ++ canon v) ++ "}"

def plainName (n : Name) : Bool :=
  match n with
  | .str .anonymous s => s.length > 0 && s.front.isAlpha && s.all (fun c => c.isAlphanum || c == '_')
  | _ => false

/-! ### The SymPy string (printed from the tree, for the loader's human reader) -/

partial def sympy (j : Json) : String :=
  let a := argsOf j
  let wrap (x : Json) : String :=
    if ["var", "num", "sqrt", "abs"].contains (opOf x) then sympy x else "(" ++ sympy x ++ ")"
  match opOf j with
  | "var" => (j.getObjValAs? String "name").toOption.getD "?"
  | "num" => toString ((j.getObjValAs? Nat "value").toOption.getD 0)
  | "add" => s!"{wrap a[0]!} + {wrap a[1]!}"
  | "sub" => s!"{wrap a[0]!} - {wrap a[1]!}"
  | "mul" => s!"{wrap a[0]!}*{wrap a[1]!}"
  | "neg" => s!"-{wrap a[0]!}"
  | "pow" => s!"{wrap a[0]!}**{wrap a[1]!}"
  | "sqrt" => s!"sqrt({sympy a[0]!})"
  | "abs" => s!"Abs({sympy a[0]!})"
  | op => s!"{op}({sympy a[0]!}, {sympy a[1]!})"

/-! ### The semantic attachments (R8) -/

def attachment (id title text : String) : Json :=
  obj [("id", Json.str id), ("title", Json.str title), ("text", Json.str text)]

def attachmentsFor (vars : Array Json) (rel : Json) : List Json :=
  let dom := if vars.isEmpty then [] else
    [attachment "real-domain" "domain: the real numbers"
      "Every variable ranges over the Real numbers (Lean's type Real, Mathlib's completion of the rationals), all of them: negative, zero and positive. No nonnegativity assumption is added; a hypothesis appears only if the declaration states one."]
  let sq := if !hasOp rel "sqrt" then [] else
    [attachment "nonneg-root-convention" "Real.sqrt is the nonnegative root"
      "Real.sqrt is the nonnegative root: Real.sqrt y is the nonnegative square root of y (for y >= 0 the unique r >= 0 with r^2 = y). It is never the negative root, so Real.sqrt (x ^ 2) is |x|, not x.",
     attachment "radicand-scope" "Real.sqrt on a radicand that may be negative: a Lean convention"
      "This record's radicands are syntactically nonnegative (such as x ^ 2), so reading Real.sqrt as the sqrt of a library is sound here and only here. Mathlib's Real.sqrt is 0 on negative arguments (Real.sqrt y = 0 for y < 0), while Python libraries differ (SymPy's sqrt of a negative is complex or an unevaluated root), so the mapping is not justified in general; the reflector returns unsupported for a radicand it cannot show nonnegative."]
  dom ++ sq

/-! ### The record -/

def moduleOf (env : Environment) (n : Name) : Option Name :=
  (env.getModuleIdxFor? n).map fun idx => env.header.moduleNames[idx.toNat]!

/-- Where the declaration comes from, by exact module identity. "pinned Mathlib" needs a module named `Mathlib.…` whose
.olean is in the pinned Mathlib package (`MathlibEvil`, or a `Mathlib.Evil` compiled elsewhere, is not). The claim file's
modules and the reflector's fixture modules are matched exactly. Anything else is an unknown module (code). -/
def originOf (p : Pins) (m? : Option Name) : IO String := do
  let some m := m? | return "unknown module (code)"
  if m == `SignLoss.Claims || m == `SignLoss.Refutation then return "claim file (code)"
  if m == `Fixtures || m == `PoisonFixtures then return "reflector fixture (code)"
  match ← moduleKind p m with
  | .mathlib => return "pinned Mathlib"
  | .core => return "pinned Lean core"
  | _ => return "unknown module (code)"

def sourcePin (origin modName : String) (rev : String) : Json :=
  if origin == "pinned Mathlib" then
    obj [
      ("repository", Json.str "https://github.com/leanprover-community/mathlib4"),
      ("mathlib_rev", Json.str rev),
      ("module", Json.str modName),
      ("lean_version", Json.str Lean.versionString)]
  else
    obj [
      ("environment_mathlib_rev", Json.str rev),
      ("module", Json.str modName),
      ("lean_version", Json.str Lean.versionString)]

def reflectDecl (n : Name) (rev : String) : MetaM (Json × String) := do
  let env ← getEnv
  let some ci := env.find? n | throwError "unknown declaration {n}"
  let pins ← getPins
  let modName := (moduleOf env n).map (·.toString) |>.getD "(declared in the file being elaborated)"
  let origin ← originOf pins (moduleOf env n)
  let outside ← outsideModules pins env
  let free := claimFree outside
  let mods := (env.header.moduleNames.map (·.toString)).qsort (· < ·)
  let modsText := "\n".intercalate mods.toList
  let typeText ← withOptions (fun o => ((o.setBool `pp.explicit true).setBool `pp.fullNames true).setBool `pp.universes true) do
    return toString (← ppExpr ci.type)
  let sha := sha256Hex typeText
  let common : List (String × Json) := [
    ("record_type", Json.str "glassbox.reflection"),
    ("reflection_id", Json.str s!"reflect:{n}:{(sha.take 16)}"),
    ("reflection_version", Json.str reflectorVersion),
    ("declaration", Json.str n.toString),
    ("origin", Json.str origin),
    ("source_pin", sourcePin origin modName rev),
    ("type_text", Json.str typeText),
    ("type_sha256", Json.str sha),
    ("trust", Json.str (trustNote free)),
    ("loaded_modules_sha256", Json.str (sha256Hex modsText)),
    ("loaded_modules_count", toJson mods.size),
    ("loaded_modules_outside_core_mathlib", Json.arr (outside.map Json.str))]
  let result : Except Unsup (List (String × Json)) ← (do
    forallTelescope ci.type fun xs body => do
      let mut vars : Array Json := #[]
      let mut names : Array Name := #[]
      let mut hyps : Array Json := #[]
      for x in xs do
        let t ← inferType x
        let un ← x.fvarId!.getUserName
        if (← isProp t) then
          let tr ← tree t
          hyps := hyps.push (obj [("tree", tr), ("sympy", Json.str (sympy tr))])
        else if isReal t then
          unless plainName un do
            unsup "non-plain binder name"
              s!"the binder name {un} is not a plain identifier (ASCII letter, then letters, digits or underscores, no macro scopes), so it cannot be carried as a variable without risk of confusion"
          if names.contains un then
            unsup "shadowed binder"
              s!"two binders are named {un}: the inner one shadows the outer, and reading them as one variable would change the claim; nothing is guessed"
          names := names.push un
          vars := vars.push (obj [("name", Json.str un.toString), ("domain", Json.str "Real")])
        else
          notSupported s!"domain {headName t}"
      let rel ← tree body
      return [
        ("variables", Json.arr vars),
        ("quantification", Json.str "forall"),
        ("hypotheses", Json.arr hyps),
        ("relation", rel),
        ("sympy", Json.str (sympy rel)),
        ("attachments", Json.arr (attachmentsFor vars rel).toArray)] : RM _).run
  let fields := match result with
    | .ok fs => common ++ fs
    | .error u => common ++ [("unsupported", Json.str u.construct), ("reason", Json.str u.reason)]
  -- the binding: the hash of a canonical dump of everything above, which the loader recomputes
  return (obj (fields ++ [("record_sha256", Json.str (sha256Hex (canon (obj fields))))]), modsText ++ "\n")

syntax (name := glassboxReflect) "#glassbox_reflect " ident " => " str (" with_modules")? : command

elab_rules : command
  | `(#glassbox_reflect $id:ident => $out:str $[with_modules%$wm]?) => do
    let n := id.getId
    let some rev ← (IO.getEnv "GLASSBOX_MATHLIB_REV" : IO (Option String))
      | throwError "GLASSBOX_MATHLIB_REV is not set: the source pin is read, never typed in"
    let (json, modsText) ← liftTermElabM (reflectDecl n rev)
    let text := json.pretty ++ "\n"
    match ← (IO.getEnv "GLASSBOX_REFLECT_OUT" : IO (Option String)) with
    | some dir =>
      IO.FS.createDirAll dir
      IO.FS.writeFile (System.FilePath.mk dir / (out.getString ++ ".json")) text
      if wm.isSome then IO.FS.writeFile (System.FilePath.mk dir / (out.getString ++ ".modules.txt")) modsText
    | none => pure ()
    logInfo m!"GLASSBOX-REFLECT {n} -> {out.getString}.json"

end GlassboxReflect
