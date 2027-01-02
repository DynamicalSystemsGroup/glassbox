-- THROWAWAY SPIKE (S0/WP23-U7) PLANT: the base of a well-formed edit of an export. The test rewrites the exported TYPE of `magnitude` to the
-- (earlier, well-formed) type of `false_earlier`, recomputes the hash (a resealed edit), and the replay kernels must reject it.
axiom cheat : False
theorem false_earlier : 1 = 2 := cheat.elim
theorem magnitude : 1 = 1 := rfl
