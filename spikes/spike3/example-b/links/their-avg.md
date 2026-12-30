---
id: their-avg
kind: collection
level: body-of-work
members: [half_le, avg_le_max, mean_of_none, div_two_neg]
import:
  source: their-lean
  commit: 4dcab7c97447537cc123f8ff36cd6f7df914a7a2
  method: vendored, unmodified
  files: {lean/Their/Avg.lean: "sha256:138c9686e5eda1fab7614dbadc8d5dd3ccb0b69af1868be6ea3c15c61394364d"}
status:
  lean: proved            # composes: every member proved
  validation: refused     # judged on its own: one member is not what the library claims to mean
  by: user:example
  pass: record/0003.md
---
Imported library. Every theorem is proved, but the body of work is refused as a
description of averaging: `mean_of_none` holds only because Lean defines x / 0 = 0.
