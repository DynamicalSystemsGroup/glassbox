---
id: div_two_neg
kind: element
level: element
lean:
  decl: Their.div_two_neg
  file: lean/Their/Avg.lean
python:
  reflection: python/reflections/their.py
  checks: [python/checks/experiment_their.py]
status:
  lean: proved
  validation: not-yet
  by: user:example
  pass: record/0001.md
---
`(-3 : Int) / 2 = -2`. Euclidean division rounds -1.5 to -2 here; not yet judged.
