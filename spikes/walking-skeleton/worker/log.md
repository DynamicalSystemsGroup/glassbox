# Worker log (S0/WP7-U5)

Throwaway spike log for R4: the Python worker, the reflection read from the Lean artefact, and the separation of projection input from reflection (B9).
Unit U7 assembles the spike's LOG.md from the units' logs; the findings for U7's rows are marked **For U7**. This unit writes no rows file.

What a reader must take first: **the reflection is a reading of what Lean checked, not a statement of what the claim means; every reply carries the meaning as
unconfirmed; the figures are one host, a few runs, not a benchmark; the static scans are checks of written imports, not boundaries.**

## Built (all under `spikes/walking-skeleton/worker/`)

| path | what |
|---|---|
| `pyproject.toml`, `uv.lock`, `.python-version` | its own uv project; NO dependency (standard library only); `uv lock --check` passes |
| `gb_worker/export_reader.py` | reads Lean's own export (`leanexport`, lean4export 3.1.0, NDJSON) and builds the expression tree of one declaration's TYPE. The only input of the reflection |
| `gb_worker/reflection.py` | the throwaway reflection: deterministic, no model, id and artefact hash; imports `export_reader` and the standard library only |
| `gb_worker/projection.py` | the projection side (B9): the drafter's text carried beside the reflection, never an input of it |
| `gb_worker/worker.py` | the supervised worker: the server's frames (request, cancel; reply, error) on stdin/stdout; every reply body carries `meaning.confirmation = "unconfirmed"` |
| `checks/` (`cli.py`, `scans.py`, `safe_untar.py`) | the checks behind the four steps; `test/` the hand-written table, the planted inputs; `claims/PlantMacroRewrite.lean` a claim of this unit's own |
| `inside/export-claims.sh`, `lib.sh`, `steps/*.sh` | the container part (network disabled), the helpers, the four steps found by `run.sh`'s glob |

No file outside `worker/` was edited. No fetch, no Mathlib build, no host Python (the worker runs on uv's managed 3.12.12).

## Decisions

1. **The artefact the worker reads is Lean's export of the declaration** (`lake env leanexport Claim -- decl ...` on the `Claim.olean` that `lean -o` built: U4's route, restricted to the
   declaration as U6 found). Python cannot read an `.olean`; the export is the structured form Lean itself writes, and it holds the TYPE of the constant as elaborated
   (instances, coercions, the macros already expanded). The reflection never sees the claim text. The export is large (15 to 78 MB for one declaration, because it carries the closure of the
   proof's lemmas); the worker indexes it in one pass (about 1 s for the 78 MB derivative export), builds only the statement's tree.
2. **The form of the request** (the server sends the worker an opaque text): a JSON object `{declaration, export_path | export, olean_sha256?, source_text?}`. The worker hashes the bytes it read
   (`artefact_sha256`, inside the reflection) and echoes the `olean_sha256` it was GIVEN as `provenance.olean_sha256_as_given` (it cannot verify it: it cannot read an `.olean`). **For U7:** the reflection
   can vouch for the export's bytes only; linking export to artefact is a route property (the emitter's hash of the `.olean`, U6's tamper check), not the reflection's.
3. **The reflection's id** is `refl-` plus 16 hex of sha256(export hash, a newline, the canonical bytes of the content). The declaration NAME is in the reply envelope, not in the reflection, so the
   explicit-cast twin and the implicit coercion (two declarations of ONE export, hence ONE artefact) give byte-identical whole reflections, id and hash included. Canonical bytes: sorted keys, UTF-8, no spaces.
4. **Every cast is listed, and the artefact cannot say which were written.** A cast is `Nat.cast`, `Int.cast`, `Rat.cast` (and `Int.toNat`, flagged too); each occurrence is a row with the operand. The text says so in its
   own line. A numeral (`OfNat.ofNat`) is listed with the type it is read in (`2 * a` reads 2 in ℝ).
5. **Junk-prone operations are a small table** (`WHY` in `reflection.py`): division (any type), a power whose exponent is not ℕ (real power; integer power), ℕ subtraction, inverse, modulus, `sqrt`, `log`, `deriv`, `Int.toNat`. A natural power is listed
   as an operation and not flagged. The table is throwaway and deliberately short: what it does not know it lists in `constants` (everything the statement uses) without a flag.
6. **Projection and reflection** are `projection.py` and `reflection.py`; `run.sh b9-separation` scans the reflection side (the module and every module of the package it reaches) by AST.
7. **Unconfirmed**: `meaning.confirmation = "unconfirmed"` in every reply; an error frame carries a fixed cause label and no meaning, and the walk refuses an error that carries one.
8. **The Python side runs on the host, under the host's network sandbox** (see Surprise 1): the image has no Python, and giving it one is a fetch nobody approved. Lean runs in the container with `--network none`.

## Environment of every run below

One macOS host (arm64), Docker runtime (colima VM): **6 CPUs, 20,928,319,488 bytes (about 19.5 GiB)** (`docker info`), the same runtime as U6's post-restart figures. Image `glassbox-skeleton` id
`sha256:8fc5b4987fc606086f2856c4b803e3698ae45fdd648a46eedbdac8748e4482a6` (base `debian:bookworm-slim@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c`), Lean 4.37.0
(`aarch64-unknown-linux-gnu`, commit 8ace68f13a4e75a6379035dc8cb6366221ca8c1d), Mathlib `b19a33db3379b26e9dd8e640ee93c4f0548fca0a` from the volume `glassbox-skeleton-mathlib` (read-only), container arch `aarch64`, network none.
Host Python: uv-managed CPython 3.12.12, uv 0.9.18. The export container (pid of the docker client printed by every step) is `glassbox-worker-export-<pid>`; a watchdog kills the pid and the container at `EXPORT_BOUND` (900 s).

## What each step certifies (a pass means exactly this), and its planted inputs

**`real-claim`** (about 2 minutes): the claims of U6's plant table and the statement-rewrite claim are built and exported in the container; the copy-out refuses a planted symlink, fifo or hardlink (below); the reflection of
every claim equals the hand-written table `test/expected-reflection.txt` (types, casts, numerals, quantifier order, operations, junk flags, flags); the twin's two reflections are byte-identical; the derivative's reflection is byte-identical across
two runs in one process, after another claim, and in fresh worker processes under `PYTHONHASHSEED` 0 and 12345; the whole runs inside `sandbox-exec (deny network*)`, whose denial is shown by a probe that connects to a listener it starts (unsandboxed: connects; sandboxed: `PermissionError`).
**`b9-separation`**: no import path in the package leads from `reflection.py` to `projection`; 7 planted reflection modules (direct, `from gb_worker import`, `from . import`, `from .projection import`, transitive through a helper, `importlib` with a constant, `__import__` with a computed name) each fail; a control passes.
**`no-model`**: no import (written or by import string), declared dependency or locked package of the worker is outside the standard library. That ONE rule is the check: no list of client names is kept (the product documents name no model vendor), so a client is refused because it is not the standard library, whatever it is called. 4 planted workers (a client import, a client import string, a client dependency and lock entry, an unlisted third-party import; stand-in names) each fail.
**Every step** first records the interpreter it runs on (path, real path, version, uv's managed-python directory), requires `UV_PYTHON_PREFERENCE=only-managed`, refuses an interpreter whose real path is outside uv's managed-python directory, and shows that check refusing planted non-managed interpreters (`/usr/bin/python3`, a scratch symlink to it, a symlink to the host's `python3`; paths only, never executed).
**`unconfirmed-walk`**: the worker is driven over the 10 claims and 4 bad requests, every frame is read, every reply body carries `unconfirmed`, no error frame carries a meaning; 4 planted reply bodies (field omitted, no `meaning`, says `confirmed`, a hidden `"confirmed": true`) and a planted worker that carries the field on its first reply only each fail. It does not walk the server's envelope (the REPL's reply text beside the worker's body): there is no Python in the image to run the chain.

### Red before green (each planted input shown failing before the code that passes it)

- Commit `0683221` held the steps, checks, table and planted inputs with NO worker code. Its runs: `b9-separation` failed (`gb_worker/reflection.py is missing`) while the 7 planted reflection modules were each refused and the control passed;
  `no-model` failed (`no worker source`) while the 4 planted workers were each refused; `unconfirmed-walk` failed (the worker module did not exist; `BrokenPipeError`, then fixed in the checker) while the planted worker and the 4 planted replies were refused;
  `real-claim` failed at `ModuleNotFoundError: No module named 'gb_worker'` after the exports had been built.
- The two trust-review plants (symlink escape; statement rewrite) were added afterwards, expectations first. Red for the symlink: with a plain `tar -x` as the copy-out, `real-claim` printed
  `FAIL: the copy-out accepted a planted symlink (exit 0)`, and the same for the fifo and the hardlink; the listing showed `export.ndjson -> /etc/passwd`. Green: `checks/safe_untar.py` (no `tar`, members written by the code, only regular files and directories, no absolute or `..` name, an lstat walk afterwards)
  refused all three (`copy-out: refused symlink: './CastTwin/export.ndjson'`, `fifo`, `hardlink`), exit non-zero.
- Mutants run against the steps (then reverted): M2 `reflection.py` gained `from . import projection` (a real-module mutation): `b9-separation` failed on the worker's own reflection side; M3 the worker's reply lost the `confirmation` field: `unconfirmed-walk` failed with 10 failures on the 10 replies.

## The derivative claim, read by a reader who is not a Lean expert (`validated_by`)

`theorem real_deriv_sq (a : ℝ) : HasDerivAt (fun x : ℝ => x ^ 2) (2 * a) a`. The reflection (its `readable` lines, produced by `reflection.py` from the export; id `refl-160c09e79854ae74` for the export of hash `607c6e5b…`):

```
Statement, as Lean checked it: ∀ a : ℝ, HasDerivAt (fun x : ℝ => x ^ 2) (2 * a) a
Inputs (the leading binders; a hypothesis is an input whose value the rest does not use): a : ℝ
Quantifiers, outermost first: ∀ a : ℝ
Types in play: ℕ, ℝ
Casts between number types (every one, written or inserted; the artefact does not say which): none
Numerals and the type each is read in: 2 in ℕ (x1); 2 in ℝ (x1)
Operations: derivative-at ℝ ℝ (x1); power ℝ ℕ (x1); mul ℝ (x1)
Junk-prone (they have a value where a reader may expect none): none
```

What was chosen for the reader: the variable `a` and every real it ranges over (ℝ, not ℕ); that the exponent 2 is a NATURAL number (a natural power, so no junk value), while the 2 in `2 * a` is a REAL; that "derivative" is the relation
`HasDerivAt` (the derivative at the point a, a statement about that point), which is not the `deriv` function (which returns 0 where there is no derivative, and would be flagged); and that there is no cast, no division, no real power.
(The unit's author read this as a non-expert would; the validated_by reading belongs to the reviewer, who is not the author.)

The explicit-cast twin `(n : ℝ) + x = x + (n : ℝ)` and the implicit `n + x = x + n` both read:
```
Statement, as Lean checked it: ∀ n : ℕ, ∀ x : ℝ, ↑n + x = x + ↑n
Casts between number types (every one, written or inserted; the artefact does not say which): ℕ to ℝ of n; ℕ to ℝ of n
Operations: equality ℝ (x1); add ℝ (x2)
```
(byte-identical, 1400 bytes, whole reflection). The planted claims: `two_casts` lists 4 casts (n, m, m, n); `real_sum_casts` 3 casts and division flagged; `swapped` `∀ x : ℝ, ∃ M : ℝ` and `swapped_intended` `∃ M : ℝ, ∀ x : ℝ`;
`real_pow_junk` flags the real power (exponent ℝ); `div_zero_junk` flags division.

## Trust-review plants

**Statement rewrite.** `claims/PlantMacroRewrite.lean` carries a global `macro_rules | `($_a ≤ $_b) => `(True)` and then `theorem rewritten (x : ℝ) : x ≤ x - 1 := trivial`. Lean accepted it (exit 0). The reflection of the
artefact reads `ℝ → True`, `Quantifiers: none`, no `LE.le` among the constants, and the flag `trivial-conclusion`; a reflection re-parsed from the text would have read `∀ x : ℝ, x ≤ x - 1`. The table row checks the exact printed statement (a mismatch with the expected type refuses the step), the absence of the constant the text wrote, and the flag.
**My expectation was wrong once** (recorded, not hidden): I had written the expected type as `∀ x : ℝ, True`; the first run said `FAIL rewritten: statement: expected [∀ x : ℝ, True], got [ℝ → True]`. The artefact was right (with a `True` conclusion the bound variable is unused, so the binder is non-dependent). I changed only that expectation and added the `no_quantifiers` row.
**For U7:** a drafter-written quantifier can vanish from the artefact; the reflection shows it as "no quantifier, an unused input"; the flag catches only a `True` conclusion, not a rewrite to another wrong type, which only a comparison with an expected type or with the drafter's intent can catch (the ACE's round-trip proposal). The step proves the reflection follows the artefact, not that it is the drafter's meaning.
**Symlink escape.** Anything the steps copy out of a container passes through `checks/safe_untar.py`, which refuses a symlink, hardlink, fifo or any special member and unsafe names, and never follows one (red and green above). A copy with `tar -x` followed by reading the path would have read a host file as an export.

## Findings for U7's rows

1. **What the reflection needed from Lean that the logical decisions did not list:** (a) the declaration's TYPE as elaborated, in a structured form (the export), not pretty-printed text: U4's printed statement hides the exponent's type in `x ^ (0 : ℝ)` and has no notation, so it could not tell a real power from a natural one; (b) the
   instance-free operator forms `HAdd.hAdd α β γ _ a b` (the carrier types are arguments, which is how a cast or a real power is visible); (c) the binder's dependence (a quantifier versus a hypothesis or an unused input); (d) for the twin, that the export is of the declaration's TYPE and nothing in it says whether a coercion was written.
   The logical decisions (statuses, floor items, presence) do not need any of these; the reflection needs all of them.
2. **Written versus implicit is not recoverable from the artefact,** so the reflection lists every cast and makes the twin byte-identical by construction. Whether a reader should be told which were typed is a question the artefact cannot answer; only the source can, and the source is forbidden input.
3. **Size and cost.** The declaration-scoped export is 15 to 78 MB for these claims (it holds the closure of the proof's lemmas, not only the statement); reading it takes about 1 s for the largest; the step's whole run is about 2 minutes, of which Lean's builds are seconds and the Python reading of ten exports plus the fresh processes is the rest. A statement-only export would be much smaller: `leanexport` has no flag for it that I found; a finding for the reflection-engine contract.
4. **B6 (a reflected object feeding back into a proof): `not exercised`.** Nothing in this unit turns a reflection into Lean text or a proof.
5. **Reflection round trip (the ACE's candidate, not built here).** The reflection's `statement` is pretty-printed text with elided instances; it is not a rebuildable form. A round trip would need the reflection to carry a form from which an independent rebuild (defined from the Python objects' own semantics, not from this table) can be made; the structure here (`binders`, `quantifiers`, `casts`, `operations`) is a reading, not that form.
6. **The reflection decides no status and reads no status**: the request has no status field and the worker never looks at one.

## Surprises (every one)

1. **There is no Python in the image and none could be fetched** (see the deviation and the image requirement below).
2. `leanexport` accepts several declarations after `--`, so the two theorems of the twin are one artefact: the same export bytes.
3. **Mathlib's `HasDerivAt` has ten arguments** in this revision (two instance arguments beyond the eight I assumed); my first reflection printed instance terms. Fixed by reading the last three arguments; the lesson for U7 is that a statement printer written against one Mathlib revision is a revision-dependent artefact.
4. My `rewritten` expectation was wrong (above).
5. The shell-write guard does not resolve `$VAR` in a redirect target (U6 had found it); literal paths were used. macOS has no `timeout`, so the watchdog pattern of U6 is used.
6. The step's output has the repository's absolute path in a few lines (from `uv`); the log omits them.
7. The first version of `no-model` kept a list of client package names; the delivery PM had it dropped (no vendor names). Red first: with the list removed and the standard-library rule switched off, `run.sh no-model` printed `FAIL: the planted worker dynamic-import passed`, `imports-client passed`, `third-party passed` (3 failures; only the dependency plant was refused, by the dependency rule). Green with the rule on: all four planted workers refused (`imports modelclient_b, which is not the standard library`, `modelclient_a`, `somenewmodelclient`, and the dependency), the real worker passes, rc=0.
8. The interpreter check, red first: with `managed_python` accepting everything, each step printed `FAIL: the planted non-managed interpreter /usr/bin/python3 was accepted` (and the two scratch symlinks), `b9-separation: 1 failure(s)`. Green after the check was written (real path must lie inside `uv python dir`): the worker's interpreter was recorded (`.venv/bin/python3`, real path inside uv's managed `cpython-3.12.12-macos-aarch64-none`, version 3.12.12) and the three planted interpreters refused, rc=0.

## Deviation and IMAGE REQUIREMENT (for U7's rows and for S0/WP10)

**Deviation (accepted by the delivery PM and the ACE, on two conditions kept above: uv-managed Python only, recorded and checked in every step).**
- The scope said: the reflection runs with the container's network disabled (R4 verified_by).
- What was done: Lean (build and export) runs in the skeleton image's container with `--network none`; the Python worker and reflection run on the host, on uv-managed CPython 3.12.12, inside a network-denying sandbox (`sandbox-exec (deny network*)` on macOS, `unshare -rn` on Linux), with a probe that connects to a listener it starts (connects unsandboxed; `PermissionError` sandboxed). Every step prints this as its `SUBSTITUTION` line.
- What it certifies: the Python side of THIS run on THIS host made no network use and could not have. What it does not certify: that the worker runs in a container, that it runs on Linux/arm64 (it ran on macOS arm64), that the product image can run it, or anything about the image's Python. The result is evidence about the reflection's code, not about the deployment.

**IMAGE REQUIREMENT for S0/WP10 (worded for U7 to carry into its rows).** 0.1.0's scope is one container holding Lean, Python and Rust, with the network disabled for the checked-code and reflection paths. The skeleton image (`glassbox-skeleton`) has Lean, Rust and `uv` but NO Python interpreter (`uv python list` inside it shows only `download available`): the reflection worker cannot run in it. The product image must therefore (a) contain a pinned, uv-managed (or otherwise pinned) Python at build time, fetched at image build and not at run time, so that the worker runs offline inside the container; (b) keep `uv` with a locked worker project (`uv lock --check` passing, no dependency beyond the standard library is needed for this reflection); and (c) let the network-disabled run be exercised on linux/arm64 in the container, which this unit could not do. Until S0/WP10 supplies it, any row that says "the reflection runs in the container with the network disabled" is `not exercised` here; what was exercised is the substitution above.
