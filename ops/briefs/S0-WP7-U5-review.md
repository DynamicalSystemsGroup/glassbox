# S0/WP7-U5 review report: four rounds, PASS

Unit U5 (the Python worker, the throwaway reflection from the Lean artefact, the B9 separation), branch `S0-WP7-U5`,
builder role python-developer. Reviewers: a fresh reviewer (mutation through `org/tools/mutate.py`) and a trust reviewer,
then one delta reviewer (trust path and mutation) for the last two rounds. The builder never approved its own work.

## Rounds

| round | head | verdict | what was found |
|---|---|---|---|
| 1 | 20c1474 | RETURN (both reviewers) | vacuous pass on an empty plant glob in three steps; the B9 scan did not read `__init__.py`; the no-model scan dropped exec/eval and allowed network-capable standard-library modules; the reflection skipped arguments of `Int.toNat`-like callees by a name prefix; the walk passed with one reply of 14 and ignored stray frames; copy-out plants passed for any cause; drafter-controlled names reached the readable text raw; declaration lookup took the first match; the substitution note was untrue in one step; no pytest suite, so `mutate.py` refused |
| 2 | 344019a | RETURN (both) | the walk read only 0.3 s after the last answer; the B9 scan missed subpackage directories; `must_refuse` accepted an empty pattern; `from X import name as alias` evaded both scans; instance elision by an `inst` name prefix; string literals unescaped; 22 of 29 mutants killed |
| 3 | 381b5d5 | RETURN (one blocker) | every round-2 fix confirmed; the walk's 2 s quiet period still let a late frame after EOF pass by timing; 41 of 46 mutants killed |
| 4 | cbc3459 | PASS | the timing fix (join the reader thread, read every leftover frame) confirmed with variants; five survivor plants; 8 of 11 delta mutants killed, the three survivors equivalent or redundant |

## What each pass now certifies

- `b9-separation` (20 plants, each refused for its own text): no import path from `reflection.py`, the package `__init__` or
  its subpackages reaches `projection` by the routes the scan reads, including aliased loaders and any use of getattr, vars,
  sys.modules, import_module, `__import__`, exec, eval, compile. It does not certify data flow or routes outside that list.
- `no-model` (10 plants): imports, declared dependencies and locked packages are standard library only, with no string run as
  code and none of the 25 listed network-capable or program-starting modules. It does not see computed names.
- `unconfirmed-walk` (sandboxed, network probe shown open then closed): 18 requests, 14 replies and 4 errors; every frame of any
  id or type is read, including frames after the last answer and at EOF; no non-printable character; a worker that never exits
  is killed after 5 s and stays a bounded blind spot.
- `real-claim`: 14 reflection rows match the hand-written table (written before the code); the twin is byte-identical; runs in
  fresh processes under two hash seeds are identical; 12 tar plants and the container plants are refused for their printed reasons.
- The worker suite (82 tests, host-side, no dependency added) runs through the org profile of `mutate.py`.

## Accepted by the ACE

The Python worker runs on the host under a network-denying sandbox, with the uv-managed interpreter (a bare host python is
refused by a plant), because the skeleton image has no Python. It is recorded as a deviation and as an image requirement for
S0/WP10. Until the image carries a pinned Python, any row saying the reflection runs in the container with the network
disabled is `not exercised`.

## Recorded, not coded (the ACE's cap: after round 4 only a vacuous or wrong-polarity pass gets code)

User-defined `inductive Real` prints as the reals with no flag; an `abbrev` carrier loses the nat-subtraction flag; an axiom
claim reads as an ordinary statement; claim code runs at elaboration (`#eval` wrote its marker; `initialize` did not run under
`lean -o` or the export); same-named binders print ambiguously; a decoy name declared first can hide an explicit argument;
`reply_findings` refuses a reply whose `source_text` holds a newline, and the walk never sends `source_text`; the no-model and
B9 scans miss computed names and several import routes; `safe_untar` has no size cap and does not normalise names; the request
fields `export_path` and `olean_sha256` are forgeable; `local_mul` (a local instance) is shown wrong by design; the linger and
`stdin.close()` in the walk are redundant now and the pump join is untested.

## Environment

Image `glassbox-skeleton` id sha256:8fc5b4987fc606086f2856c4b803e3698ae45fdd648a46eedbdac8748e4482a6; Lean 4.37.0;
Mathlib b19a33db3379b26e9dd8e640ee93c4f0548fca0a; container network none; Docker VM 6 CPUs and 20,928,319,488 bytes;
host macOS arm64, uv 0.9.18, uv-managed CPython 3.12.12.
