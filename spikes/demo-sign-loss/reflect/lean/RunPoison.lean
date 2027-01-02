/-
THROWAWAY SPIKE (S0/WP23-U2): instance poisoning. PoisonFixtures registers REAL instances (priority 2000, order-dual lattice,
a later default-priority one, a local one), so instance synthesis in this process returns the bogus instance. The reflector
compares with fixed named instances, so each record must be `unsupported "non-standard instance ..."`.
-/
import Reflect
import PoisonFixtures

#glassbox_reflect PoisonFixtures.t1 => "unsupported-poison-t1"
#glassbox_reflect PoisonFixtures.t2 => "unsupported-poison-t2"
#glassbox_reflect PoisonFixtures.t3 => "unsupported-poison-t3"
#glassbox_reflect PoisonFixtures.t5 => "unsupported-poison-t5"
#glassbox_reflect PoisonFixtures.loc1 => "unsupported-poison-loc1"
