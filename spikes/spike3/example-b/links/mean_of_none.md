---
id: mean_of_none
kind: element
level: element
lean:
  decl: Their.mean_of_none
  file: lean/Their/Avg.lean
python:
  reflection: python/reflections/their.py
  checks: [python/checks/experiment_their.py]
status:
  lean: proved
  validation: refused
  by: user:example
  pass: record/0001.md
---
`∀ total : Int, total / 0 = 0`. Proved only by Lean's junk value; in Python this raises ZeroDivisionError. Not what "mean of no samples" means.
