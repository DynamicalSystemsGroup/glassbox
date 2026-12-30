"""Experimentation: run each reflected statement on samples; show the junk value."""
import json
from reflections.their import STATEMENTS, ATTACHED_TO

res = {
  "Their.half_le": all(STATEMENTS["Their.half_le"][1](a) for a in range(200)),
  "Their.avg_le_max": all(STATEMENTS["Their.avg_le_max"][1](a, b) for a in range(60) for b in range(60)),
  "Their.mean_of_none": all(STATEMENTS["Their.mean_of_none"][1](t) for t in range(-50, 50)),
  "Their.div_two_neg": STATEMENTS["Their.div_two_neg"][1](),
}
try:
    (10 / 0)
    py = "no error"
except ZeroDivisionError:
    py = "ZeroDivisionError"
print(json.dumps({"holds_on_samples": res, "mean_of_none_in_plain_python": py,
                  "attached_to": ATTACHED_TO}))
