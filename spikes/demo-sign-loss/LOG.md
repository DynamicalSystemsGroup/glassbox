# S0/WP23 LOG: where did the sign go?

T1 spike, `spikes/demo-sign-loss/`. Append-only by unit; each unit adds its own section.

**The question** (quoted from `SCOPE.md`). Can glassbox's loop (Ask, Ingest, Analysis, Reflection, Experiment,
Interpretation, Confirm) carry a user from the -3 surprise to a confirmed or refused meaning for Mathlib's
`Real.sqrt_sq_eq_abs`, `∀ x : ℝ, Real.sqrt (x ^ 2) = |x|`, with every displayed success backed by its own evidence?

**The call it informs** (quoted). What the product's reflection, reconstruction check and status separation must do. This is
input to the product trust-model work opened by the ACE's call P2 (register line 162: a claim file is code, so the guarantee
cannot rest on the claim's own process). It also serves the chief engineer's demonstrator pipeline. The package decides
nothing for the product: it shows what a faithful loop needs, in one fixture, and where it breaks.

## U0: environment

Date 2027-01-01. Host: macOS, docker. Every container was `--rm`, named `glassbox-wp23-*`, `--network none`, with
`glassbox-skeleton-mathlib` mounted `:ro`. Only version queries, `ls` and `--help`; no elaboration, no Mathlib import.
No download; the prototype bundle was read, not run.

### Commands and results

```
$ bash spikes/demo-sign-loss/env/test_env.sh          # written first; run before env.sh existed: 8 FAIL (no target 'env'), rc=1
$ bash spikes/demo-sign-loss/env/test_env.sh          # after env.sh
PASS clean run (rc=0)
PASS wrong digest (rc=1, message digest-mismatch)
PASS writable mount (rc=1, message mount-writable)
PASS network on (rc=1, message network-on)
PASS wrong arch (rc=1, message arch-mismatch)
PASS wrong lean (rc=1, message lean-version-mismatch)
PASS wrong mathlib rev (rc=1, message mathlib-rev-mismatch)
PASS file too large (rc=1, message file-too-large)
test_env: all passed                                  # rc=0

$ bash spikes/demo-sign-loss/run.sh env               # rc=0
image digest: sha256:8fc5b4987fc606086f2856c4b803e3698ae45fdd648a46eedbdac8748e4482a6
uname -m: aarch64
lean --version: Lean (version 4.37.0, aarch64-unknown-linux-gnu, commit 8ace68f13a4e75a6379035dc8cb6366221ca8c1d, Release)
mathlib rev (lake-manifest.json in the volume): b19a33db3379b26e9dd8e640ee93c4f0548fca0a
mathlib rev (git HEAD of the checkout in the volume): b19a33db3379b26e9dd8e640ee93c4f0548fca0a
volume mount: /dev/root /cache ext4 ro,relatime,discard,errors=remount-ro,commit=30 0 0
write probe on the volume: refused
network interfaces in the container: lo,
env: all checks passed
```

Notes on how each fact was read. The "image digest" is the image ID (the sha256 of the image config) from
`docker image inspect glassbox-skeleton --format '{{.Id}}'`; the image is a local build, so it has no registry digest. The Mathlib
rev is read two ways inside the container, from `/cache/project/lake-manifest.json` (the `mathlib` entry) and from `git rev-parse HEAD`
in `/cache/project/.lake/packages/mathlib`; both equal the pin. The mount is read-only by its `/proc/mounts` options and by a write
probe that was refused (the probe runs only when the mount already says `ro`, so a writable volume is never written to). The network
is off because the only interface is `lo`. The planted failures use `EXPECT_*` overrides and `ENV_PLANT_MOUNT=rw`,
`ENV_PLANT_NETWORK=on` (the test's network-on container uses the default bridge and makes no request). The size check lists
`git ls-files -co --exclude-standard spikes/demo-sign-loss` (tracked and not yet tracked), so it is meaningful before the PM commits.
Tests write their json to a scratch file; `audit/env.json` is from the clean run only.

### Tool presence (no download; `audit/env.json` has the paths and commands)

Toolchain bin: `/opt/elan/toolchains/leanprover--lean4---v4.37.0/bin/` (the elan shims in `/opt/elan/bin` are `lean lake leanchecker ...`).

| Tool | Present | Evidence |
|---|---|---|
| Lean export tool | yes: `leanexport` in the toolchain bin | `leanexport --help` printed the meta line `{"exporter":{"name":"lean4export","version":"3.1.0"},"format":{"version":"3.1.0"},"lean":{"version":"4.37.0",...}}`. No separate `lean4export` on PATH. `lean --help` has no export mode |
| `leanchecker` | yes | `leanchecker --from-export /nonexistent.ndjson` fails on the file, so the flag is accepted. A paranoid sibling `leanchecker-paranoid` is also present, same flag |
| `lean4lean` | yes | `lean4lean --import /nonexistent.ndjson` fails on the file. Run with no argument it tried to replay the toolchain's own `.olean` files and reported "incompatible header": do not run it without `--import` |
| `nanoda_bin`, `con-leche`, `con-ron` | yes | `nanoda_bin --help` first line `nanoda_bin 0.4.31`; `con-leche`/`con-ron` `--help`: "Check Lean declarations from a lean4export file or from .olean modules", with `--compare CHALLENGE SOLUTION`. Lake's `--paranoid` names all five external checkers |
| `lake check` | yes | `lake check --help`: options `--from-export`, `--paranoid`, `--inadvisably-no-sandbox`, `--json`; needs `bwrap`. Lake 5.0.0-src+8ace68f |
| `lake comparator` | yes | `lake comparator --help`: `--config`, `--challenge-from-export`, `--solution-from-export`, `--paranoid`, `--json` |
| `bwrap` | **no** | `command -v bwrap` empty in the image; the prototype's `lake check --paranoid` also stopped with "needs `bwrap`" (bundle `sqrt-export-audit.stderr`, exit 2) |

How the prototype made its export (from the bundle, read only): `sqrt-export-manifest.json` names `demo.ndjson`, 47,792,263 bytes,
sha256 `3fe1e7c5189b0756889c245e7aed4e6fa4fb51c99d762f4117f34b4c512c3566`, six declarations, axioms `propext`, `Classical.choice`,
`Quot.sound`. The report says it was checked by the default kernel and `leanchecker-paranoid` (both `--from-export`) and `lean4lean
--import` (10,924 declarations), and that the `lake check --paranoid` wrapper did not start for want of `bwrap`, so the standalone tools were
called directly. The exporter binary is therefore `leanexport`; its exact command line (arguments, module list) is not in the
bundle's status files, so U7 must work it out and record it. The bundle's numbers are claims, not results here: U7 regenerates and compares.

### Trust routes (restated from the scope's Trust section, against this image)

- **(a)** `lake env lean` on our own file in the image. Possible. Shows only that our file elaborated and the kernel accepted it
  in that process; it cannot show anything against a file that is itself code.
- **(b)** independent replay of an export: `leanchecker --from-export` (default and paranoid) and `lean4lean --import`. Possible
  without `bwrap`, by calling the standalone tools directly, provided U7 can make the export with `leanexport`. It shows the exported
  declarations and their dependencies type-check under separate kernels, and which axioms they use; not the whole library, the reflector,
  the compiler, SymPy, plots or intent; a modified artefact is re-exported. Two more replays, `con-leche` and `con-ron`
  (and `nanoda_bin`), are present and could be added as evidence; the scope lists three.
- **(c)** `lake comparator`, the Mathlib theorem as trusted statement. The command exists, but it (like `lake check`) needs `bwrap`,
  which is absent, so through Lake it cannot start (recorded as "could not run" with that cause). Its `--challenge-from-export` /
  `--solution-from-export` inputs are named in `--help`, but `--inadvisably-no-sandbox` is the only way past the missing sandbox and
  this package uses no sandbox-disabling option (the prototype also did not). Evidence only, in any case. `con-leche --compare
  CHALLENGE.ndjson SOLUTION.ndjson` is a direct statement-versus-solution checker that needs no `bwrap`; whether it may stand for
  route (c) is a question for the ACE and the trust-reviewer, not decided here.

Known P2 holes, each labelled where it applies: (1) a claim file is code: `elab` and `run_cmd` can write a forged output and exit 0, so
route (a) on its own is evidence about honest files only; (2) the reflector (`lean/Reflect.lean` here) is itself elaborator code run
in-process, so the reflection is a computed view from a trusted environment, not a checked result; (3) a text scan is never the
guarantee; (4) imported Lean runs at import (R-20): trusted here by the pin, the network being off and a read-only volume. Here the
last is checked from inside (`run.sh env`). The unrestricted cancellation claim is never labelled proved. A checker that crashes or
times out is "no result" with its cause, never proved, false or refused.

### Findings for the ACE

- Open decision 3 is answered: an export tool IS present (`leanexport`), so route (b) is not "could not run" for want of a tool.
- Route (c) through Lake cannot start without `bwrap`; a no-sandbox run is the only way and is not used here.
- `leanchecker --help` and `lean4lean` with no argument are not safe light probes (the first hung the container past two minutes and was
  killed by its container name; the second replays the toolchain). The environment probe uses a nonexistent file instead.
