"""THROWAWAY SPIKE (S0/WP25-U3, R7): print the lists of the ELABORATED Lean constant `KC.Data.<Name>.cx`, in the container.

The data module is compiled and a small harness (`harness/Print.lean.tmpl`, which imports only that data module) evaluates
the constant and prints its counts, edge endpoints and face edges. The lists are never parsed from the .lean text.

Isolation, as U2's (`lean/steps/lib.sh`): `--rm --pull never --network none`, the Mathlib volume, the sources and the
host-written inputs read-only, one writable mount (this container's own scratch, under the checkout, gitignored), a
`glassbox-` name, a host-side time bound, and a `finally` that removes exactly the container this run named. The host reads
the scratch only after the container has exited, and only after every entry in it has been checked to be a regular file or a
directory (a symlink, a fifo, a socket or a device rejects the whole output, before anything is read).

A result is one of: ok | missing | crashed | timeout | unsafe_output | malformed | refused. Only "ok" carries lists.
"""

import hashlib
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
MOUNT_POLICY = BRIDGE_DIR.parent / "hygiene" / "mountpolicy.py"  # R10: the one mount policy, run as a program (no import)
IMAGE = "glassbox-skeleton"
CACHE_VOLUME = "glassbox-skeleton-mathlib"
MODULE_RE = re.compile(r"[A-Z][A-Za-z0-9]*")  # used with fullmatch: `$` would accept a trailing newline
INT_RE = re.compile(r"(?:0|[1-9][0-9]*)")  # ASCII digits only, no leading zero
MAX_READ = 1_000_000

# The Lean inputs that stand behind the print, bound by SHA-256 (of the bytes that are staged into the container). The
# hand-written definitions (KC/Cx.lean, reviewed in U2) and the harness (template and inside script, reviewed in U3) are
# pinned; the data module is the emitter's output, whose hash is recorded and whose text must match the closed grammar.
PINS = {
    "KC/Cx.lean": "a116c28f1b8331f45a525b180139cfe8c468351f8ed10c641fde24520824ebfa",
    "harness/Print.lean.tmpl": "af242da29cbb72d82f34b9aa44031bc4a0b3aed0c83d24af7a68397dca32f4b8",
    "harness/print_inside.sh": "29561a871d13250a25206528dd4976c4d6c20bacf177b72805d51739f953434b",
}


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
    inputs: dict = field(default_factory=dict)  # file -> sha256 of the bytes staged into the container


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def read_inputs(name, lean_dir):
    """{file: bytes} of every Lean input behind the print, each read once from a regular file (no symlink), or a string
    naming the file that is not one."""
    lean_dir = Path(lean_dir)
    files = {
        "KC/Cx.lean": lean_dir / "KC" / "Cx.lean",
        f"KC/Data/{name}.lean": lean_dir / "KC" / "Data" / f"{name}.lean",
        "harness/Print.lean.tmpl": BRIDGE_DIR / "harness" / "Print.lean.tmpl",
        "harness/print_inside.sh": BRIDGE_DIR / "harness" / "print_inside.sh",
    }
    out = {}
    for rel, p in files.items():
        if p.is_symlink() or not p.is_file():
            return rel
        out[rel] = _read_regular(p)
    return out


def input_problems(name, hashes):
    """Why the inputs are not the ones the check was written for: each pinned file whose hash differs, naming the file; and
    the data module, which must be present. [] when every pinned input is as pinned."""
    out = []
    for rel, pin in PINS.items():
        got = hashes.get(rel)
        if got != pin:
            out.append(f"{rel}: sha256 {got} is not the pinned {pin}")
    if f"KC/Data/{name}.lean" not in hashes:
        out.append(f"KC/Data/{name}.lean: no hash recorded")
    return out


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


def launch_request(container, in_dir, out_dir, lean_dir, limit, module="Clean", scratch_id=None):
    """The structured launch request (R10): what this step wants in the container. It holds no docker flags and no scratch path:
    the scratch is named by the id the policy gave (`policy_scratch_new`); the launch policy (hygiene/mountpolicy.py) writes the
    only argument list it knows from this, or refuses."""
    return {
        "scratch_id": scratch_id,
        "name": container,
        "image": IMAGE,
        "mounts": [
            (CACHE_VOLUME, "/cache", "ro"),
            (str(lean_dir), "/work/lean", "ro"),
            (str(in_dir), "/in", "ro"),
            (str(out_dir), "/out", "scratch-rw"),
        ],
        "env": {"KC_LEAN_TIMEOUT": str(limit), "KC_MODULE": module},
        "workdir": "/work",
        "command": ["sh", "/in/print.sh"],
    }


def docker_argv(container, in_dir, out_dir, lean_dir, limit, module="Clean", scratch_id=None):
    """The full `docker run ...` the policy writes for this launch; RuntimeError if it refuses."""
    argv, problems = policy_argv(launch_request(container, in_dir, out_dir, lean_dir, limit, module, scratch_id))
    if argv is None:
        raise RuntimeError("; ".join(problems))
    return ["docker", *argv]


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
        if len(parts) == 2 and INT_RE.fullmatch(parts[1]):
            rows[parts[0]] = int(parts[1])
    return rows


def _parse(lines):
    """The closed format: V, E, F, E rows `end i a b`, F rows `face i a b c`, END, and nothing else. None if it is not."""
    it = iter(lines)
    try:
        counts = []
        for tag in ("V", "E", "F"):
            t, n = next(it).split(" ")
            if t != tag or not INT_RE.fullmatch(n):
                return None
            counts.append(int(n))
        V, E, F = counts
        ends = []
        for i in range(E):
            t, *xs = next(it).split(" ")
            if t != "end" or len(xs) != 3 or not all(INT_RE.fullmatch(x) for x in xs) or int(xs[0]) != i:
                return None
            ends.append((int(xs[1]), int(xs[2])))
        faces = []
        for i in range(F):
            t, *xs = next(it).split(" ")
            if t != "face" or len(xs) != 4 or not all(INT_RE.fullmatch(x) for x in xs) or int(xs[0]) != i:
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


REMOVE_BOUND = 120  # seconds cleanup waits for a timed-out container to be really gone (a loaded host is slow to remove)
REMOVE_INTERVAL = 1.0
KILL_BOUND = 30  # seconds the killed `docker run` client gets to exit before that is itself a loud cause
REMOVE_SETTLE = 3  # consecutive clear `ps -a` polls that count as gone (a container still being created may appear late)


class ContainerNotRemoved(RuntimeError):
    """Cleanup after a timeout could not show the container gone: the print is not established, never a quiet pass."""


def containers_named(name):
    """Ids of the containers (any state) whose name is exactly `name`: the one run's fixed `--name`, and no other session's
    `glassbox-kc-` container. RuntimeError if docker fails (an error is not an empty answer)."""
    ps = subprocess.run(["docker", "ps", "-a", "-q", "--filter", f"name=^{name}$"], capture_output=True, text=True)
    if ps.returncode != 0:
        raise RuntimeError(f"docker ps failed: {ps.stderr.strip()}")
    return ps.stdout.split()


def remove_container(name, bound=None, interval=None, settle=None):
    """`docker rm -f` the named container, then poll `docker ps -a` (every state: Created and Exited as well as running)
    until it has been unlisted for `settle` polls in a row, up to `bound` seconds.

    None when it is gone; otherwise the loud cause "container not removed: <name>" (with docker's own words when docker
    failed). A docker error is never read as "removed": only successful `ps -a` polls that list nothing are. `rm -f` is
    repeated on every poll, because the host time bound can fire while `docker run` is still creating the container: it then
    appears (Created, never started) after the first removal, and a single clear poll would miss it. A `rm` that only says
    the container does not exist is not an error once `ps -a` confirms nothing is listed."""
    bound = REMOVE_BOUND if bound is None else bound
    interval = REMOVE_INTERVAL if interval is None else interval
    settle = REMOVE_SETTLE if settle is None else settle
    deadline = time.monotonic() + bound
    clear = 0
    while True:
        rm = subprocess.run(["docker", "rm", "-f", name], capture_output=True, text=True)
        if rm.returncode != 0 and "no such container" not in rm.stderr.lower():
            return f"container not removed: {name} (docker rm failed: {rm.stderr.strip()})"
        ps = subprocess.run(["docker", "ps", "-a", "-q", "--filter", f"name=^{name}$"], capture_output=True, text=True)
        if ps.returncode != 0:
            return f"container not removed: {name} (docker ps failed: {ps.stderr.strip()})"
        clear = 0 if ps.stdout.strip() else clear + 1
        if clear >= settle:
            return None
        if time.monotonic() >= deadline:
            return f"container not removed: {name}"
        time.sleep(interval)


def default_runner(ctx):
    """Run the container under a time bound; exit code, or None on timeout. Removes exactly the container it named, and on a
    timeout waits until it is really gone (ContainerNotRemoved if it is not)."""
    p = subprocess.Popen(ctx.argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def _term(signum, frame):
        raise SystemExit(128 + signum)

    old = signal.signal(signal.SIGTERM, _term)
    try:
        try:
            return p.wait(timeout=ctx.hard)
        except subprocess.TimeoutExpired:
            # The client goes first: while it lives it can still be creating the container (at a load of 100 the bound fires
            # mid-create), so removal before its exit can finish and leave a container that appears after it. Then remove by
            # the fixed --name, and check once more just before returning.
            p.kill()
            try:
                p.wait(timeout=KILL_BOUND)
                client_gone = True
            except subprocess.TimeoutExpired:
                client_gone = False
            cause = remove_container(ctx.container) or remove_container(ctx.container, settle=1)
            if cause is None and not client_gone:
                cause = f"container not removed: {ctx.container} (the docker run client did not exit within {KILL_BOUND} s)"
            if cause is not None:
                raise ContainerNotRemoved(cause)
            return None
    finally:
        subprocess.run(["docker", "rm", "-f", ctx.container], capture_output=True)
        if p.poll() is None:
            p.kill()
            try:
                p.wait(timeout=KILL_BOUND)
            except subprocess.TimeoutExpired:
                pass
        signal.signal(signal.SIGTERM, old)


def policy_scratch_new(place):
    """(id, path) of a fresh scratch directory made by the launch policy (`scratch-new PLACE`); no caller names a scratch path.
    RuntimeError (a `MOUNT-REFUSED ...` message) if the policy did not make one: an empty, missing or silent program refuses."""
    p = subprocess.run([sys.executable, "-I", str(MOUNT_POLICY), "scratch-new", place], capture_output=True, text=True)
    lines = p.stdout.split("\n")
    if p.returncode == 0 and len(lines) == 3 and lines[2] == "" and lines[0].startswith(place + ".") and os.path.isdir(lines[1]):
        return lines[0], lines[1]
    why = [ln for ln in p.stderr.splitlines() if ln.startswith("MOUNT-REFUSED")]
    raise RuntimeError("; ".join(why) or f"MOUNT-REFUSED no-verdict: the policy (exit {p.returncode}) made no scratch")


def policy_argv(request):
    """(argv, problems): the docker arguments (after `docker`) the launch policy writes for this request, or None and why not.

    The policy (hygiene/mountpolicy.py, the same program the shell steps run) is run as a program, not imported. Fails closed:
    the answer is used only if the program exited 0 and wrote a NUL-terminated, non-empty list starting `run`; an empty,
    missing, crashing or silent policy program is a refusal (`MOUNT-REFUSED no-verdict`)."""
    cmd = [sys.executable, "-I", str(MOUNT_POLICY), "--name", request["name"], "--image", request["image"]]
    if request.get("scratch_id") is not None:
        cmd += ["--scratch-id", request["scratch_id"]]
    for src, dst, mode in request["mounts"]:
        cmd += ["--mount", str(src), str(dst), str(mode)]
    for k, v in request["env"].items():
        cmd += ["--env", f"{k}={v}"]
    if request.get("workdir"):
        cmd += ["--workdir", request["workdir"]]
    cmd += list(request.get("raw", [])) + ["--"] + list(request["command"])
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode == 0 and p.stdout.endswith("\0"):
        args = p.stdout.split("\0")[:-1]
        if args and args[0] == "run":
            return args, []
    lines = [ln for ln in p.stderr.splitlines() if ln.startswith("MOUNT-REFUSED")]
    if not lines:
        lines = [f"MOUNT-REFUSED no-verdict: the policy (exit {p.returncode}) did not give a launch to run"]
    return None, lines


_COUNTER = [0]


def print_cx(name, lean_dir, *, runner=None, wait_load=True, hard_seconds=None, scratch_root=None):
    """Print the lists of KC.Data.<name>.cx from Lean in the container.

    Every Lean input is read once, hashed, checked against PINS (KC/Cx.lean and the harness), and the very bytes hashed are
    staged into this run's scratch and mounted (a later edit of lean_dir cannot change what runs). A pinned input that is
    not as pinned gives "input_mismatch" naming the file, and no container is started."""
    if not isinstance(name, str) or not MODULE_RE.fullmatch(name):
        raise ValueError(f"module name {name!r} is outside the closed alphabet")
    got = read_inputs(name, lean_dir)
    if isinstance(got, str):
        return PrintResult("missing", f"{got} is not a regular file: there is nothing to print", None)
    hashes = {rel: _sha(b) for rel, b in got.items()}
    bad = input_problems(name, hashes)
    if bad:
        return PrintResult("input_mismatch", "; ".join(bad), None, hashes)
    limit = limit_seconds()
    hard = hard_seconds if hard_seconds is not None else limit * 3 + 60
    if wait_load:
        wait_for_load()
    try:
        scratch_id, scratch_path = policy_scratch_new("bridge")  # made by the policy, in its own place (scratch_root is unused)
    except RuntimeError as e:
        return PrintResult("refused", str(e), None, hashes)
    scratch = Path(scratch_path)
    try:
        in_dir, out_dir, lean_stage = scratch / "in", scratch / "out", scratch / "lean"
        (lean_stage / "KC" / "Data").mkdir(parents=True)
        in_dir.mkdir()
        out_dir.mkdir()
        (lean_stage / "KC" / "Cx.lean").write_bytes(got["KC/Cx.lean"])
        (lean_stage / "KC" / "Data" / f"{name}.lean").write_bytes(got[f"KC/Data/{name}.lean"])
        tmpl = got["harness/Print.lean.tmpl"].decode("utf-8")
        (in_dir / "Print.lean").write_text(tmpl.replace("@NAME@", name), encoding="utf-8")
        (in_dir / "print.sh").write_bytes(got["harness/print_inside.sh"])
        _COUNTER[0] += 1
        container = f"glassbox-kc-print-{os.getpid()}-{_COUNTER[0]}"
        argv, refused = policy_argv(launch_request(container, in_dir, out_dir, lean_stage, limit, name, scratch_id))
        if argv is None:
            return PrintResult("refused", "; ".join(refused), None, hashes)
        ctx = RunCtx(["docker", *argv], container, in_dir, out_dir, sorted(os.listdir(in_dir)), hard)
        try:
            rc = (runner or default_runner)(ctx)
        except ContainerNotRemoved as e:
            return PrintResult("not_removed", str(e), None, hashes)
        if rc is None:
            return PrintResult("timeout", f"the container hit the host time bound ({hard} s) and was removed", None, hashes)
        if rc != 0:
            return PrintResult("crashed", f"the container exited {rc}", None, hashes)
        r = collect(out_dir)
        return PrintResult(r.status, r.cause, r.lists, hashes)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


if __name__ == "__main__":
    r = print_cx(sys.argv[1], sys.argv[2])
    print(json.dumps({"status": r.status, "cause": r.cause}))
    sys.exit(0 if r.status == "ok" else 1)
