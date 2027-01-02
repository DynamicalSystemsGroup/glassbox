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
two runs in one process, after another claim, and in fresh worker processes under `PYTHONHASHSEED` 0 and 12345. Only the `real-claim` command (and, in `unconfirmed-walk`, the walk commands) run under `sandbox-exec (deny network*)`; the interpreter check, the copy-out unpack and the plant commands do NOT. The denial is shown by a probe that connects to a listener it starts (unsandboxed: connects; sandboxed: `PermissionError`). The container mounts the repository READ-ONLY (`:ro`; the export writes only under `/tmp`), each build's exit status is asserted (`build.exit` = 0), and the copy-out plants must be refused FOR THE PRINTED REASON (a docker failure is not a refusal). `checks plants` adds 12 tar-level plants (absolute name, `..` (two forms), symlink, hardlink, fifo, device node, duplicate name, file used as a parent, case collision, file then directory, a directory that becomes a symlink): each is refused with its reason, nothing is written in the destination, a sentinel outside it is untouched, a clean control unpacks.
**`b9-separation`**: no import path leads from `reflection.py` or the package `__init__.py` to `projection` (written imports, relative imports, the package root, star imports), no `projection` token on the reflection side outside docstrings, and none of the routes the scan cannot read (`getattr`, `vars`, `globals`, `sys.modules`, `import_module`, `__import__`, `exec`, `eval`, `compile`, ...). 17 planted reflection modules each fail FOR THE REASON in their `expect.txt` (fewer than 17 found, an empty expected text, a missing `expect.txt` or a refusal for another reason fails the step); a control passes. HOLES, not certified: data flow (the two modules share one process), a module file read as text and run some other way, a string assembled to name a module and used by a route not in the list. A scan is not a boundary.
**`no-model`**: no import (written or by constant import string), declared dependency or locked package of the worker is outside the standard library; no `exec`/`eval`/`compile`/dynamic loading; no standard-library module that can reach the network or start a program (`socket`, `ssl`, `http`, `urllib`, `subprocess`, `ctypes`, `asyncio`, `os`, ... a list of MODULE names, not vendor names). The stdlib-only rule is the check for a client: no list of client names is kept (the product documents name no model vendor). 8 planted workers (including `exec` imported as an alias) (client import, client import string, client dependency and lock entry, an unlisted third-party import, `exec` of an import, `urllib.request`, `socket`; stand-in names) each fail FOR THE REASON in their `expect.txt` (fewer than 8 fails the step). HOLES: what a permitted module does at run time, a model reached through a file or pipe by some other route.
**Every step** first records the interpreter it runs on (path, real path, version, uv's managed-python directory), refuses an interpreter whose real path is outside uv's managed-python directory, and shows that check refusing planted non-managed interpreters (`/usr/bin/python3`, a scratch symlink to it, a symlink to the host's `python3`; paths only, never executed).
**`unconfirmed-walk`**: the worker is driven (under the network-denying sandbox, with the probe) over the 14 claims and 4 bad requests. EVERY frame the worker writes, of any id or type, is read: each request must get exactly one final frame of its own id, of the expected kind (a reply for each claim, an error for each bad request), nothing else before it, and nothing in the 0.3 s after it; a reply body carries `unconfirmed`, an error frame no meaning. Reply bodies are checked for: field omitted, no `meaning`, a `confirmation` other than `unconfirmed`, a truthy field named `confirmed`, a control character in any string (a forged line); a binder NAMED `confirmed` is legitimate data and passes (control). Planted workers, each refused FOR ITS REASON: one omitting the field after its first reply, one that errors on every claim, one that replies once then errors, one that writes a stray `confirmed` frame for another id before each correct reply. A missing reply file is reported as `REPLY-FILE-MISSING`, distinguishable from a refusal. The worker's `serve` catches every exception and sends an `internal-error` error frame, so each request gets a frame. It does not walk the server's envelope (the REPL's reply text beside the worker's body): there is no Python in the image to run the chain.

### Red before green (each planted input shown failing before the code that passes it)

- Commit `0683221` held the steps, checks, table and planted inputs with NO worker code. Its runs: `b9-separation` failed (`gb_worker/reflection.py is missing`) while the 7 planted reflection modules were each refused and the control passed;
  `no-model` failed (`no worker source`) while the 4 planted workers were each refused; `unconfirmed-walk` failed (the worker module did not exist; `BrokenPipeError`, then fixed in the checker) while the planted worker and the 4 planted replies were refused;
  `real-claim` failed at `ModuleNotFoundError: No module named 'gb_worker'` after the exports had been built.
- The two trust-review plants (symlink escape; statement rewrite) were added afterwards, expectations first. Red for the symlink: with a plain `tar -x` as the copy-out, `real-claim` printed
  `FAIL: the copy-out accepted a planted symlink (exit 0)`, and the same for the fifo and the hardlink; the listing showed `export.ndjson -> /etc/passwd`. Green: `checks/safe_untar.py` (no `tar`, members written by the code, only regular files and directories, no absolute or `..` name, an lstat walk afterwards)
  refused all three (`copy-out: refused symlink: './CastTwin/export.ndjson'`, `fifo`, `hardlink`), exit non-zero.
- Mutants run against the steps (then reverted): M2 `reflection.py` gained `from . import projection` (a real-module mutation): `b9-separation` failed on the worker's own reflection side; M3 the worker's reply lost the `confirmation` field: `unconfirmed-walk` failed with 10 failures on the 10 replies.

## The derivative claim, read by a reader who is not a Lean expert (`validated_by`)

`theorem real_deriv_sq (a : ℝ) : HasDerivAt (fun x : ℝ => x ^ 2) (2 * a) a`. The reflection (its `readable` lines, produced by `reflection.py` from the export; id `refl-3fc07d3a93c9a15d` for the export of hash `607c6e5b…`; the id changed from `refl-160c09e79854ae74` when the input legend was reworded in the second fix pass):

```
Statement, as Lean checked it: ∀ a : ℝ, HasDerivAt (fun x : ℝ => x ^ 2) (2 * a) a
Inputs (the leading binders; a hypothesis is an input that reads as a proposition and whose value the rest does not use; an unused input is any other input the rest does not use): a : ℝ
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
(byte-identical, 1490 bytes, whole reflection). The planted claims: `two_casts` lists 4 casts (n, m, m, n); `real_sum_casts` 3 casts and division flagged; `swapped` `∀ x : ℝ, ∃ M : ℝ` and `swapped_intended` `∃ M : ℝ, ∀ x : ℝ`;
`real_pow_junk` flags the real power (exponent ℝ); `div_zero_junk` flags division.

## Trust-review plants

**Statement rewrite.** `claims/PlantMacroRewrite.lean` carries a global `macro_rules | `($_a ≤ $_b) => `(True)` and then `theorem rewritten (x : ℝ) : x ≤ x - 1 := trivial`. Lean accepted it (exit 0). The reflection of the
artefact reads `ℝ → True`, `Quantifiers: none`, no `LE.le` among the constants, and the flag `trivial-conclusion`; a reflection re-parsed from the text would have read `∀ x : ℝ, x ≤ x - 1`. The table row checks the exact printed statement (a mismatch with the expected type refuses the step), the absence of the constant the text wrote, and the flag.
**My expectation was wrong once** (recorded, not hidden): I had written the expected type as `∀ x : ℝ, True`; the first run said `FAIL rewritten: statement: expected [∀ x : ℝ, True], got [ℝ → True]`. The artefact was right (with a `True` conclusion the bound variable is unused, so the binder is non-dependent). I changed only that expectation and added the `no_quantifiers` row.
**For U7:** a drafter-written quantifier can vanish from the artefact; the reflection shows it as "no quantifier, an unused input"; the flag catches only a `True` conclusion, not a rewrite to another wrong type, which only a comparison with an expected type or with the drafter's intent can catch (the ACE's round-trip proposal). The step proves the reflection follows the artefact, not that it is the drafter's meaning.
**Symlink escape.** Anything the steps copy out of a container passes through `checks/safe_untar.py`, which refuses a symlink, hardlink, fifo or any special member and unsafe names, and never follows one (red and green above). A copy with `tar -x` followed by reading the path would have read a host file as an export.

## Second fix pass (both reviewers RETURNED the first delivery): what changed, with red before green

Evidence of red: the new planted inputs and the new pytest suite were written BEFORE the code; run against the code of commit `20c1474` the suite gave `21 failed, 32 passed` (`checks.cli` had no `walk`; the reply checker accepted the forged newline and refused a binder named `confirmed`; 7 b9 plants (`init-import`, `package-attr`, `sys-modules`, `getattr-builtins`, `alias-import-module`, `vars-dict`, `star-import`) and 3 no-model plants (`exec-code`, `network-urllib`, `network-socket`) were accepted; `test_all_plants_give_their_required_outcome` (the tar and hand-built-export plants) failed as a whole; I did not record which single plant broke first, so the cause of each (the hidden `Int.toNat` cast inside `Finset.range`, skipped because `inst_like` matched `to` + uppercase; the shadowed `claim.main` name; the unescaped newline in a binder; the tar-level cases) is by construction of the old code, not separately observed). Green after the code: `53 passed`.
The vacuous pass (reviewer A) shown red: a copy of the worker with two b9 plants removed, then all of them, then all no-model plants, gave `FAIL: only 12 planted b9 cases found, at least 14 required`, `only 0 ...`, `only 0 planted no-model cases found, at least 7 required`, rc=1 each.

- **Reflection, instances and type names** (reviewer D; the table rows were written first). `inst_like` now recognises only `inst`-prefixed names; instance arguments are walked QUIETLY (casts, operations, numerals inside are recorded, their constants and types are not listed), and everything else is walked, so `Finset.range (Int.toNat k)` lists the ℤ to ℕ cast and the `int-to-nat` junk (`hid_int_to_nat`, MATCH) and a division inside `Real.toNNReal (↑n / 0)` is found (hand-built). `ℝ/ℕ/ℤ/ℚ/ℂ` are printed only for constants that are inductive types in the export; a drafter's own `axiom Real : Type` is printed `Real` with the flag `shadowed-type-name` (`fake_real`, MATCH, a real Lean build).
- **KNOWN BLIND SPOT, shown wrong by design (`local_mul`).** A drafter's own instance under another name: `noncomputable def weirdMul : Mul ℝ := ⟨fun _ _ => 0⟩` and a statement `@HMul.hMul ℝ ℝ ℝ (@instHMul ℝ weirdMul) x y = 0`. The reflection prints `x * y = 0` and lists `mul ℝ`, with no flag: the instance argument is not printed and not recognised as a replacement for the library's multiplication. The table row says so. A reader of the reflection would be misled; only a comparison of the instance argument with the library's (out of this unit) catches it. Finding for U7: instances are part of meaning.
- **Names are the drafter's text.** A binder or constant name can contain anything. Lookups compare name components (a declaration given as a list of components matches exactly one name; a dotted string matching two distinct names, `«claim.main»` and `claim.main`, is refused as `ambiguous`), and every printed name has control and separator characters escaped as `\u{xxxx}` (the newline-binder plant lists no forged line or FLAG). A name is still data the drafter chose and is carried through, escaped, not judged.
- **Request fields are forgeable.** `export_path` and `olean_sha256` in the request are taken as given; the worker does not check the export against the olean (that is the server's and U7's to pin). Shown by nothing here.
- **Input labels.** A binder the rest does not use is `hypothesis` only if its type reads as a proposition; otherwise `unused input` (the legend says so).
- **The emitter on the statement rewrite** (reviewer: what does U4's emitter say?). Run unchanged in the container on `claims/PlantMacroRewrite.lean`, `rewritten`: exit 0, `"status":{"value":"proved"}` and `"floor_items":[]`. **Finding for U7: the emitter says `proved` for the claim whose statement a macro rewrote to `True`; the reflection is what shows the rewrite (`ℝ → True`, flag `trivial-conclusion`).** The step prints the emitter's lines; it neither reads nor decides the status.
- **Tests for the mutation tool.** `worker/tests/` (`conftest.py`, `test_u5_scans.py`, `test_u5_plants.py`, `test_u5_reply.py`, `test_u5_walk.py`, `test_u5_managed_python.py`) holds 53 host-runnable tests (75 after the third round, with `test_u5_must_refuse.py` added): no docker, no network, no `uv` inside them, the repository's own pytest (the worker stays standard-library only and gains no dependency; its `uv.lock` is unchanged). They cover the two scans on every planted tree with the expected texts and counts, `safe_untar` through the tar plants, the reader and reflection on hand-built exports, the walk against the planted workers, the reply checker, and `managed_python` with a stubbed `uv`. Run: `UV_PYTHON_PREFERENCE=only-managed uv run pytest spikes/walking-skeleton/worker/tests -n 2 -q`; for `org/tools/mutate.py` the `org` profile (repo root environment) with those paths.
- **Hand-built exports** test the reader and reflection's behaviour on such names; they do not prove Lean emits them.

## Third round (the last breadth round): what changed, with red before green

Red (each plant or test written first): against the code of `344019a` the suite gave `13 failed, 62 passed`: the late and the EOF stray frames passed the walk, the subpackage-directory and the two `from X import name as alias` plants were accepted, an empty expected text passed `must_refuse`, and U+202E, U+200B, U+00AD passed `reply_findings`; the hand-built plants failed as a whole on the new string-literal, instance and `range` cases. The Lean plant `hid_inst` with its table row written first: the code of `344019a` on the new export printed `(Nat.succ _) = 1` and did not list `instSecret` (`FAIL hid_inst: constant instSecret missing`); the `hid_int_to_nat` statement row also failed there (`Finset.card ℕ range (Int.toNat k)`: an application printed as an argument without parentheses, fixed). Green after the code: `75 passed` in the suite, all four steps rc=0.
- **Walk.** After the last request the worker's input is closed and its output read to EOF or 2 s of quiet; a frame read then is a `stray frame`. Planted workers with expected reasons: a reply 1 s after each answer, a frame at EOF, a duplicate final frame. The step headers no longer state a count of requests (the count is printed: 18 requests, 14 replies, 4 errors).
- **B9 subpackages.** A module is a file or a package directory; importing `a.b.c` runs `a`, `a.b`, `a.b.c`; relative imports resolve against the file's own package (`from .. import projection` in `sub/__init__.py`). Plant `subpackage-dir`.
- **`must_refuse`** fails on an empty or blank expected text (also in the steps' read of `expect.txt`, and `assert want` in the pytest); `test_u5_must_refuse.py` sources `lib.sh` and shows it passing on the right reason and failing on an accepted plant, a wrong reason and an empty or blank pattern.
- **Aliased loaders.** `from importlib import import_module as im` and `from builtins import exec as run_it` are findings whatever the alias (`uses import_module (imported as im)`); plants `from-alias` in b9 and in no-model. Plant `mentions-projection` (a string naming the other side) has its own expected text.
- **Instance arguments are decided by the export**: an argument is elided (`_`, walked quietly) only if the callee's own type in the export has an instance-implicit binder at that position; a callee absent from the export elides nothing. `def instSecret` is now printed and listed (`hid_inst`, table row first). The `hid_int_to_nat` row now also checks the exact statement and the constant `Int.toNat`. These two checks pass on `344019a` too (they exist to kill a mutant, not to fail on it).
- **Host tests on hand-built exports**: quantifier order (`∀ x, ∃ M` versus `∃ M, ∀ x`), real power flagged with exponent ℝ and a natural power not flagged, natural subtraction flagged.
- **Non-printable characters.** A string literal is escaped in `pp` (U+2028, U+202E, U+200B shown as `\u{xxxx}`); `reply_findings` flags every non-printable character.

### Named blind spots and limits (recorded, not coded)
- A user-defined `inductive Real` (not an axiom) is an inductive type in the export, so it prints as ℝ with no flag. (An `axiom Real` is flagged.)
- An `abbrev` alias carrier (`abbrev N := ℕ`) hides the carrier: the nat-subtraction flag is lost and the alias is named, not seen through.
- An `axiom` claim, or a theorem that cites one, reads as an ordinary statement: the reflection does not carry the declaration's kind (theorem, axiom, def, opaque).
- Claim code runs at elaboration: `#eval` in a claim file wrote its marker. `initialize` did not run under `lean -o` or `leanexport`. The container (network none, repository read-only) is the containment, not the reflection.
- Binders with the same name print ambiguously (`∀ x : ℝ, ∀ x : ℝ, x = x` does not say which `x`).
- Direct calls of `Nat.sub` or `Real.rpow` bypass the operator table (no junk flag); `Nat.floor`, `Real.toNNReal`, `NNReal` coercions and `Int.natAbs` appear only as constants, not as casts.
- The no-model wording is narrowed: none of the 25 listed modules (`socket`, `ssl`, `http`, `urllib`, `ftplib`, `smtplib`, `poplib`, `imaplib`, `nntplib`, `telnetlib`, `xmlrpc`, `asyncio`, `socketserver`, `selectors`, `select`, `webbrowser`, `wsgiref`, `asyncore`, `asynchat`, `smtpd`, `subprocess`, `ctypes`, `multiprocessing`, `pty`, `os`). Holes: `_socket`, `posix`, `_posixsubprocess`, `pickle`, and `getattr(builtins, 'ex' + 'ec')`.
- `safe_untar` has no size cap (a 10 KB sparse tar unpacked to 200 MiB) and does not normalise Unicode names (two names equal after normalisation are not seen as colliding).
- The floor of 12 tar plants is asserted only in the pytest suite, not in the step.
- `sitecustomize` and `.pth` files are not reachable by either scan.
- `request.export_path` and `olean_sha256` are taken as given and are forgeable; nothing here binds an export to an olean.
- The pretty-printer adds parentheses around every application used as an argument (`(Finset.card ℕ (range (Int.toNat k)))`): readable but not Lean syntax.

## Round-3 delta review: one blocker fixed, survivors covered, more limits recorded

- **Blocker (walk passes by timing after EOF).** Red first: `worker_late_after_eof.py` (a confirmed reply 2.5 s after its input ends, then exit) and the timer-thread variant gave no failure on `381b5d5` (2 of 14 walk tests failed: `worker_late_after_eof.py`, `worker_late_after_eof_thread.py`). Fix: after the quiet period the walk closes the worker, waits for it to exit (killed after 5 s), joins the output pump (it ends at EOF) and reads everything the worker wrote meanwhile; each frame is `after the last request: stray frame`. Green: `82 passed`; both planted workers refused for "stray frame" in the step. A worker that never exits is a bounded blind spot (killed after 5 s; what it wrote is still read, but a frame it would write later is not).
- **Cheap plants for the surviving mutants** (they pass the code as it is; they exist to kill the mutants): b4 `mentions-name` (`mentions projection (projection)`) and `mentions-attribute` (`(projection_input)`); b8 `dotted-prefix-init` (`import gb_worker.sub.inner` runs `sub/__init__.py`, which imports projection); n4 `lock-only` (`dependency modelclientlib2` declared only in `uv.lock`); n5 `nested-import` (a third-party import two directories down, found by `rglob`). Floors: b9 20, no-model 10.
- **Decoy name collision (no code).** `inst_positions` (export_reader) keys on the printed name and the first declaration wins: a one-component `«f.g»` declared before the real `f.g` makes `f.g n (succ n)` print as `f.g n _`. It needs a malicious drafter; same family as the shadow case (`claim.main`).
- **`reply_findings` and `projection_input`.** It refuses a reply whose `projection_input.source_text` holds a newline (a false refusal: wrong polarity, though on the refusing side). The walk never sends `source_text`, so the `projection_input` path is never walked; U7 will hit it.
- **no-model does not see** computed names (`from builtins import __dict__` with `d['ex' + 'ec']`), `_socket`, `pickle`, `code`, `posix`, `importlib.machinery.SourceFileLoader`. **b9 does not see** `find_spec`, `pkgutil`, `__globals__`, `__module__`, `inspect`.
- **`must_refuse`** refuses an empty or blank text but does not guard a non-empty text that occurs in every output (for example a text that is part of the step's own banner).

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
