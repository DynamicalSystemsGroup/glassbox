-- THROWAWAY SPIKE (S0/WP7-U4): the smoke claim without the hypothesis. False at n = 0; Plausible finds the counterexample.
import Plausible
theorem smoke_gap (n : Nat) : n - 1 + 1 = n := by plausible
