/- THROWAWAY SPIKE (S0/WP7-U4, round 2): a MUTANT of test/WeakEmit.lean that merely crashes (no reply, exit 1). The planted-claims step
   requires its swap check to FAIL on this mutant: a swap check that a crashing emitter satisfies would be vacuous. -/
def main (_ : List String) : IO UInt32 := pure 1
