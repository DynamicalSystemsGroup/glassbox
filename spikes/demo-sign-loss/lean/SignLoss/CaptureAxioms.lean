import SignLoss.Claims
import SignLoss.Refutation

-- `#print axioms` for the five names: a DISPLAY capture. No verdict reads it (the gate in inside/check.sh reads
-- Lean.collectAxioms as JSON). No metaprogramming. Caveat (P2): a claim module that runs elaborator code can still forge a
-- result (e.g. debug.skipKernelTC, a forged .olean). The statement gate, the axiom allowlist and the records in .lake/gen are
-- computed in the claim's own container and are still forgeable by claim code; only the structural comparison and the exports
-- run outside it, and only the independent kernel replay (U7, route b) closes this.
#print axioms Real.sqrt_sq_eq_abs
#print axioms magnitude
#print axioms negative_counterexample
#print axioms cancellation
#print axioms unrestricted_false
