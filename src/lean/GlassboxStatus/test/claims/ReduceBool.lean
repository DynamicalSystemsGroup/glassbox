-- plant `lean_of_reduce_bool`: Lean 4.37 no longer has `Lean.ofReduceBool` (native_decide now adds a generated axiom), so the file
-- declares an axiom of that name, which is what older toolchains used. The library reports the name wherever it occurs.
def b : Bool := true
namespace Lean
axiom ofReduceBool (a b : Bool) : a = b
end Lean
theorem plant_reduce_bool : b = true := Lean.ofReduceBool b true
