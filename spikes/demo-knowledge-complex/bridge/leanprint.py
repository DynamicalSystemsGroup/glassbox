"""THROWAWAY SPIKE (S0/WP25-U3, R7): print the lists of the ELABORATED Lean constant `KC.Data.<Name>.cx`, in the container.

The data module is compiled and a small harness (`harness/Print.lean.tmpl`, which imports only that data module) evaluates
the constant and prints its counts, edge endpoints and face edges. The lists are never parsed from the .lean text.

Isolation, as U2's (`lean/steps/lib.sh`): `--rm --pull never --network none`, the Mathlib volume, the sources and the
host-written inputs read-only, one writable mount (this container's own scratch, under the checkout, gitignored), a
`glassbox-` name, a host-side time bound, and a `finally` that removes exactly the container this run named. The host reads
the scratch only after the container has exited, and only after every entry in it has been checked to be a regular file or a
directory (a symlink, a fifo, a socket or a device rejects the whole output, before anything is read).

A result is one of: ok | missing | crashed | timeout | unsafe_output | malformed. Only "ok" carries lists.
"""

import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

BRIDGE_DIR = Path(__file__).resolve().parent
IMAGE = "glassbox-skeleton"
CACHE_VOLUME = "glassbox-skeleton-mathlib"
MODULE_RE = re.compile(r"^[A-Z][A-Za-z0-9]*$")
MAX_READ = 1_000_000


@dataclass(frozen=True)
class LeanLists:
    V: int
    E: int
    F: int
    ends: tuple
    faces: tuple


@dataclass(frozen=True)
class PrintResult:
    status: str
    cause: str
    lists: object


@dataclass
class RunCtx:
    argv: list
    container: str
    in_dir: Path
    out_dir: Path
    in_names: list = field(default_factory=list)
    hard: int = 0


def limit_seconds():
    return int(os.environ.get("KC_BRIDGE_LIMIT", "300"))


def docker_argv(container, in_dir, out_dir, lean_dir, limit, module="Clean"):
    return [
        "docker", "run", "--rm", "--name", container, "--pull", "never", "--network", "none",
        "-e", f"KC_LEAN_TIMEOUT={limit}", "-e", f"KC_MODULE={module}",
        "-v", f"{CACHE_VOLUME}:/cache:ro",
        "-v", f"{lean_dir}:/work/lean:ro",
        "-v", f"{in_dir}:/in:ro",
        "-v", f"{out_dir}:/out",
        "-w", "/work", IMAGE, "sh", "/in/print.sh",
    ]  # fmt: skip


# ---- reading the container's output


def _unsafe(out_dir):
    """The relative path of the first entry that is not a regular file or a directory, else None. Never follows a link."""
    out_dir = Path(out_dir)
    st = os.lstat(out_dir)
    if not stat.S_ISDIR(st.st_mode):
        return "."
    for root, dirs, files in os.walk(out_dir, followlinks=False):
        for n in sorted(dirs + files):
            p = os.path.join(root, n)
            mode = os.lstat(p).st_mode
            if not (stat.S_ISREG(mode) or stat.S_ISDIR(mode)):
                return os.path.relpath(p, out_dir)
    return None


def _read_regular(path):
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(fd, "rb") as f:
        return f.read(MAX_READ + 1)


def _steps(text):
    rows = {}
    for ln in text.splitlines():
        parts = ln.split("\t")
        if len(parts) == 2 and parts[1].isdigit():
            rows[parts[0]] = int(parts[1])
    return rows


def _parse(lines):
    """The closed format: V, E, F, E rows `end i a b`, F rows `face i a b c`, END, and nothing else. None if it is not."""
    it = iter(lines)
    try:
        counts = []
        for tag in ("V", "E", "F"):
            t, n = next(it).split(" ")
            if t != tag or not n.isdigit():
                return None
            counts.append(int(n))
        V, E, F = counts
        ends = []
        for i in range(E):
            t, *xs = next(it).split(" ")
            if t != "end" or len(xs) != 3 or not all(x.isdigit() for x in xs) or int(xs[0]) != i:
                return None
            ends.append((int(xs[1]), int(xs[2])))
        faces = []
        for i in range(F):
            t, *xs = next(it).split(" ")
            if t != "face" or len(xs) != 4 or not all(x.isdigit() for x in xs) or int(xs[0]) != i:
                return None
            faces.append((int(xs[1]), int(xs[2]), int(xs[3])))
        if next(it) != "END" or list(it):
            return None
    except (StopIteration, ValueError):
        return None
    return LeanLists(V, E, F, tuple(ends), tuple(faces))


def collect(out_dir):
    """PrintResult from a container's scratch output directory (already exited). Structured output and step exit codes only."""
    out_dir = Path(out_dir)
    bad = _unsafe(out_dir)
    if bad is not None:
        return PrintResult("unsafe_output", f"non-regular file in the container output: {bad}", None)
    try:
        status = _steps(_read_regular(out_dir / "status.tsv").decode("utf-8", "replace"))
    except OSError:
        status = {}
    for step in ("lean", "print"):
        if step in status and status[step] == 124:
            return PrintResult("timeout", f"the {step} step hit its time limit inside the container", None)
    if status.get("lean") != 0 or status.get("print") != 0:
        return PrintResult("crashed", f"a step failed or did not run (step exit codes: {status})", None)
    try:
        raw = _read_regular(out_dir / "print.jsonl")
    except OSError:
        return PrintResult("missing", "the Lean print is missing", None)
    if len(raw) > MAX_READ:
        return PrintResult("malformed", "the Lean print is larger than the read limit", None)
    data = []
    for ln in raw.decode("utf-8", "replace").splitlines():
        if not ln.strip():
            continue
        try:
            msg = json.loads(ln)
            sev = msg["severity"]
            text = msg["data"]
        except (ValueError, KeyError, TypeError):
            return PrintResult("malformed", "a Lean output line is not a JSON message", None)
        if sev != "information":
            return PrintResult("crashed", f"Lean reported a message of severity {sev}", None)
        data.append(str(text))
    lists = _parse("".join(data).splitlines())
    if lists is None:
        return PrintResult("malformed", "the Lean print is incomplete or not in the closed format", None)
    return PrintResult("ok", "", lists)


# ---- running the container


def wait_for_load():
    waited = 0
    while os.getloadavg()[0] > 40:
        if waited >= 1800:
            raise RuntimeError("load average still above 40 after 30 minutes: not starting Lean")
        time.sleep(30)
        waited += 30


def default_runner(ctx):
    """Run the container under a time bound; exit code, or None on timeout. Removes exactly the container it named."""
    p = subprocess.Popen(ctx.argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def _term(signum, frame):
        raise SystemExit(128 + signum)

    old = signal.signal(signal.SIGTERM, _term)
    try:
        try:
            return p.wait(timeout=ctx.hard)
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "rm", "-f", ctx.container], capture_output=True)
            p.kill()
            p.wait()
            return None
    finally:
        subprocess.run(["docker", "rm", "-f", ctx.container], capture_output=True)
        if p.poll() is None:
            p.kill()
            p.wait()
        signal.signal(signal.SIGTERM, old)


_COUNTER = [0]


def print_cx(name, lean_dir, *, runner=None, wait_load=True, hard_seconds=None):
    """Print the lists of KC.Data.<name>.cx from Lean in the container."""
    if not isinstance(name, str) or not MODULE_RE.match(name):
        raise ValueError(f"module name {name!r} is outside the closed alphabet")
    lean_dir = Path(lean_dir).resolve()
    for rel in ("KC/Cx.lean", f"KC/Data/{name}.lean"):
        p = lean_dir / rel
        if p.is_symlink() or not p.is_file():
            return PrintResult("missing", f"{rel} is not a regular file: there is no data module to print", None)
    limit = limit_seconds()
    hard = hard_seconds if hard_seconds is not None else limit * 3 + 60
    if wait_load:
        wait_for_load()
    scratch = Path(tempfile.mkdtemp(prefix=".scratch.print.", dir=BRIDGE_DIR))
    try:
        in_dir, out_dir = scratch / "in", scratch / "out"
        in_dir.mkdir()
        out_dir.mkdir()
        tmpl = (BRIDGE_DIR / "harness" / "Print.lean.tmpl").read_text()
        (in_dir / "Print.lean").write_text(tmpl.replace("@NAME@", name))
        shutil.copyfile(BRIDGE_DIR / "harness" / "print_inside.sh", in_dir / "print.sh")
        _COUNTER[0] += 1
        container = f"glassbox-kc-print-{os.getpid()}-{_COUNTER[0]}"
        ctx = RunCtx(
            docker_argv(container, in_dir, out_dir, lean_dir, limit, name),
            container, in_dir, out_dir, sorted(os.listdir(in_dir)), hard,
        )  # fmt: skip
        rc = (runner or default_runner)(ctx)
        if rc is None:
            return PrintResult("timeout", f"the container hit the host time bound ({hard} s) and was removed", None)
        if rc != 0:
            return PrintResult("crashed", f"the container exited {rc}", None)
        return collect(out_dir)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


if __name__ == "__main__":
    r = print_cx(sys.argv[1], sys.argv[2])
    print(json.dumps({"status": r.status, "cause": r.cause}))
    sys.exit(0 if r.status == "ok" else 1)
