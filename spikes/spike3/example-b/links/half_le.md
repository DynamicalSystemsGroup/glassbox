---
id: half_le
kind: element
level: element
lean:
  decl: Their.half_le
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
`∀ a : Nat, a / 2 ≤ a`. Floor division by two never exceeds the number.
