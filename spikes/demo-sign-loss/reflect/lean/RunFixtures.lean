/-
THROWAWAY SPIKE (S0/WP23-U2): the reflector's refusal fixtures (unsupported constructs, explicit non-standard instances,
binders). Loads Fixtures, so these records say they share the process with code that is not pinned.
-/
import Reflect
import Fixtures

#glassbox_reflect Fixtures.sqrt_shift => "unsupported-sqrt-shift"
#glassbox_reflect Fixtures.exp_refl => "unsupported-exp"
#glassbox_reflect Fixtures.exists_refl => "unsupported-exists"
#glassbox_reflect Fixtures.nat_refl => "unsupported-nat"
#glassbox_reflect Fixtures.bad_mul => "unsupported-bad-mul"
#glassbox_reflect Fixtures.bad_pow_sqrt => "unsupported-bad-pow-sqrt"
#glassbox_reflect Fixtures.bad_abs => "unsupported-bad-abs"
#glassbox_reflect Fixtures.bad_le => "unsupported-bad-le"
#glassbox_reflect Fixtures.shadow => "unsupported-shadow"
#glassbox_reflect Fixtures.subscript => "unsupported-subscript"
