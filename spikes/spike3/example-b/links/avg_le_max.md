---
id: avg_le_max
kind: element
level: element
lean:
  decl: Their.avg_le_max
  file: lean/Their/Avg.lean
python:
  reflection: python/reflections/their.py
  checks: [python/checks/experiment_their.py]
status:
  lean: proved
  validation: confirmed
  by: user:example
  pass: record/0001.md
---
`∀ a b : Nat, (a + b) / 2 ≤ max a b`. The floored average is at most the larger value.
