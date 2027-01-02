# U4 delivery: the exact exploration (R9, R10)

THROWAWAY SPIKE (S0/WP23). Written by the PM from the builder's and reviewer's reports.

## What it shows

`run.sh explore` regenerates `explore/out/`: `rows.json`, `curve.svg`, `curve.json`, `gap-histogram.svg`,
`gap-histogram.json`. The rows come from the guarded reflection record (`reflect/loader.py` `load_file`), by type, at
the 33 exact rationals k/2, k = -16..16. Every value is a SymPy `Rational` or a bool. An integer-only recomputation
(`independent.py`, `Fraction` and `math.isqrt`) must equal the rows before anything is written.

- 33 rows satisfy the magnitude equality; 16 negative inputs fail cancellation; 17 nonnegative inputs satisfy it.
- x = -3: left side 3, right side 3, gap 6; theorem agreement true, expectation agreement false.
- Each row, each sidecar and each SVG's metadata carries the five provenance fields (expression, theorem, source pin,
  reflection id, version and hash, sample population) and a `links` block (record path, pin file, declaration link,
  source path, source link), all validated against the current record and the committed pin file.
- The histogram caption: "this grid of 33 points, not a probability law over the real numbers".

Label: sample agreement is evidence about this grid of points, never a proof.

## Isolation

Host only; no container. Outputs are written through `safeio` (directory opened `O_NOFOLLOW|O_DIRECTORY`, temp file
`O_EXCL|O_NOFOLLOW`, rename; a symlink, hard link or directory at an output name is refused). The reviewer planted
a symlink, a hard link and a directory at each of the five outputs (15 plants): all refused, victims intact. A
tampered regular file is caught by validation, which regenerates all five outputs and requires a byte match. Stated
paths from outputs are opened only when equal to the trusted value, and only through `read_spike_file` (no absolute
path, no `..`, inside the spike after `resolve()`, regular file, size cap).

## Reviews

- Fresh review: PASS with three push-backs (a weak no-float scan; a DOCTYPE refusal bypassed by UTF-16; provenance
  links stopping at names). All three fixed.
- Recheck 1: items 1 and 2 PASS; new push-back: stated link paths unconfined (the validator opened `/etc/hosts`).
  Fixed.
- Recheck 2: PASS.

## Test-first evidence

First build: red at collection (`ModuleNotFoundError: No module named 'explore'`); the planted-validation tests red
against a stub validator (`24 failed, 38 passed`); green `63 passed`.

No-float scan, nine planted snippets against the old scan: `10 failed, 1 passed`; green `11 passed`.

SVG refusal, the final plant tests against a copy with `refusal = ""` in place of `_svg_refusal(raw[name])`
(run by the reviewer, because the builder's own red used an earlier fixture):

```
FAILED ...refused_before_parsing[utf-16 with BOM-data0]
FAILED ...refused_before_parsing[utf-16-le without BOM-data1]
FAILED ...refused_before_parsing[utf-16-be without BOM-data2]
FAILED ...refused_before_parsing[utf-8 BOM-data3]
FAILED ...refused_before_parsing[declared utf-16-data4]
FAILED ...refused_before_parsing[declared latin-1-data5]
FAILED ...refused_before_parsing[plain utf-8 doctype-data6]
FAILED ...refused_before_parsing[lower-case doctype and entity-data7]
8 failed, 62 deselected in 11.02s
```

Links: the planted wrong links red (35 failures across the SVG and links items), green after.

Path confinement. The builder's red for the four escape tests was confounded by its own setup, so the reviewer
produced reds with one-line mutants in a scratch copy:

- Mutant A, `if parts.is_absolute() or ... or ".." in parts.parts:` to `if False:`:
  `FAILED ...test_read_spike_file_refuses_fifos_absolute_dotdot_oversize_and_reads_a_plain_file`, `1 failed, 6 passed`.
- Mutant A2, A plus `if not target.resolve().is_relative_to(base):` to `if False:`: the symlink test and the unit
  test fail, `2 failed, 5 passed`.
- Mutant B, the mismatch guard removed at both sites: `FAILED ...test_a_mismatched_link_is_not_read_at_all`,
  `1 failed, 6 passed`.
- All three layers removed: the four escape tests fail, `4 failed`.

The four escape tests stay green under any single mutant because the layers overlap (defence in depth); each layer
alone is caught by its own test.

Green: `116 passed` (`tests/test_explore.py`, `tests/test_provenance.py`).

## Deviations

- The loader returns neither the version nor the record hash, so `load_reflection` reads the same file a second
  time for id, version, hash and pin, and requires the hash valid and the id equal to the guarded load's; the relation
  comes only from the guarded load.
- `explore/` is a package (`__init__.py`). Verdict modules avoid `/` (paths use `joinpath`).
- SVG is stdlib, parsed by stdlib ElementTree only after the byte refusal; no new dependency.
- Links paths are relative to the spike directory.
