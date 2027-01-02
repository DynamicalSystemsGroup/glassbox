"""THROWAWAY SPIKE (S0/WP25-U9, R10): the one launch policy every container in the package is started through.

Closed by construction, not by parsing docker's flags. A launch site does not pass docker arguments; it passes a structured
request: a name (`glassbox-...`), an image, mounts `(source, target, mode)` with mode `ro` or `scratch-rw`, environment
variables, a working directory and a command. `build_argv(request)` returns the ONLY docker argument list this
policy knows how to write, or the reasons it refused:

    run --rm --pull never --network none --read-only --cap-drop ALL --security-opt no-new-privileges --tmpfs /tmp
        --name N  --label glassbox.package=demo-knowledge-complex  --label glassbox.run=<run id>
        --mount type=bind,src=<real path>,dst=T[,readonly]  (or type=volume for the Mathlib volume, readonly)
        -e K=V ...  -w DIR  IMAGE  COMMAND...

Refused: a raw docker flag from a caller (there is no way to pass one); a source outside the allowed roots (the package
tree, the run's scratch; a named volume only if it is the Mathlib volume, and only `ro`); a source that is not a regular
file or a directory (a socket, a device); a source whose real path differs from its absolute path (a symlink anywhere on
it, a trailing slash on one included); a `scratch-rw` source whose real path is not inside the run's scratch; a comma,
quote, newline or NUL in any value that reaches a `--mount` (it would add options); an unknown mode; a name, image, variable
name or target outside a closed alphabet. Nothing from the caller reaches the output except as a value in one of those places.

The scratch is made by the policy, never named by a caller: `mountpolicy.py scratch-new PLACE` (PLACE is `lean` or `bridge`) makes
a fresh `.scratch.policy.XXXXXXXX` directory in the policy's own place for it, with a marker, and prints its id and path. A
request names the scratch only by that id (`--scratch-id`); the policy rebuilds the path from its place and the id, and accepts
it only if it is there, is not a symlink, has the right name and holds the marker. `--scratch PATH` is a raw flag, refused.

CLI (what the shell steps run): `mountpolicy.py [--scratch-id ID] --name N --image I [--workdir W] [--mount SRC DST MODE]...
[--env K=V]... -- COMMAND...`. Exit 0 with the arguments, NUL-separated, on stdout; exit 1 with each
`MOUNT-REFUSED <code>: ...` on stderr and nothing on stdout. Any other option is a raw flag and is refused. Launchers run docker
only if the exit was 0 and the output was a non-empty argument list starting `run`; anything else is a refusal.
Standard library only.
"""

import os
import re
import stat
import sys
from pathlib import Path

PREFIX = "MOUNT-REFUSED"
MATHLIB_VOLUME = "glassbox-skeleton-mathlib"
SPIKE_ROOT = Path(__file__).resolve().parents[1]
MODES = ("ro", "scratch-rw")
FIXED = [
    "run", "--rm", "--pull", "never", "--network", "none", "--read-only", "--cap-drop", "ALL",
    "--security-opt", "no-new-privileges", "--tmpfs", "/tmp",
]  # fmt: skip
NAME_RE = re.compile(r"glassbox-[A-Za-z0-9_.-]+")
IMAGE_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/@-]*")
TARGET_RE = re.compile(r"/[A-Za-z0-9_./-]*")
VOLNAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
ENVNAME_RE =re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
BAD_IN_MOUNT = set(',"\'\n\r\0=')


def _p(code, detail):
    return f"{PREFIX} {code}: {detail}"


def _check_mount(src, dst, mode, scratch_real, roots_real):
    """(mount option list for --mount, problems) for one requested mount."""
    bad = []
    if mode not in MODES:
        return None, [_p("mode", f"mount mode {mode!r} is not one of {MODES}")]
    if not isinstance(dst, str) or not TARGET_RE.fullmatch(dst) or ".." in dst.split("/"):
        bad.append(_p("target", f"mount target {dst!r} is outside the closed alphabet"))
    if not isinstance(src, str) or not src:
        return None, bad + [_p("source", "a mount source is missing")]
    if not src.startswith("/"):  # a named volume
        if not VOLNAME_RE.fullmatch(src):
            return None, bad + [_p("source", f"{src!r} is neither an absolute path nor a plain volume name")]
        if src != MATHLIB_VOLUME:
            bad.append(_p("volume", f"named volume {src!r} is not the Mathlib volume {MATHLIB_VOLUME}"))
        elif mode != "ro":
            bad.append(_p("writable-mount", f"the Mathlib volume {src} must be ro, not {mode}"))
        if bad:
            return None, bad
        return ["type=volume", f"src={src}", f"dst={dst}", "readonly"], []
    if any(c in BAD_IN_MOUNT for c in src):
        return None, bad + [_p("source", f"{src!r} holds a character that would add --mount options")]
    absol = os.path.abspath(src)
    real = os.path.realpath(src)
    if real != absol:
        bad.append(_p("symlink-source", f"{src} is not its own real path (resolves to {real}): a symlink is on the path"))
        return None, bad
    try:
        mode_bits = os.lstat(real).st_mode
    except OSError as e:
        return None, bad + [_p("source", f"{src} cannot be read: {e.strerror}")]
    if not (stat.S_ISDIR(mode_bits) or stat.S_ISREG(mode_bits)):
        bad.append(_p("source-type", f"{src} is not a regular file or a directory (a socket, device or pipe)"))
    inside_root = any(real == r or real.startswith(r + os.sep) for r in roots_real)
    if not inside_root:
        bad.append(_p("source-root", f"{src} is outside the allowed roots (the package tree and the run's scratch)"))
    if mode == "scratch-rw":
        inside = scratch_real is not None and (real == scratch_real or real.startswith(scratch_real + os.sep))
        if not inside:
            bad.append(_p("writable-mount", f"{src} (real path {real}) is requested writable and is not inside the run's scratch"))
    if bad:
        return None, bad
    opts = ["type=bind", f"src={real}", f"dst={dst}"]
    if mode == "ro":
        opts.append("readonly")
    return opts, []


PACKAGE_LABEL = "demo-knowledge-complex"
RUN_ID_RE = re.compile(r"run\.[A-Za-z0-9_]{8}")


def run_new():
    """A fresh run id, made by the policy (`mountpolicy.py run-new` prints it). A launch names its run only by an id of this
    form; a launch that names none gets its own, so every container the policy starts is labelled."""
    import secrets

    alphabet = "abcdefghijklmnopqrstuvwxyz0123456789"
    return "run." + "".join(secrets.choice(alphabet) for _ in range(8))


PLACE_NAMES = ("lean", "bridge")  # the only places a scratch can be made: gitignored `.scratch.*` parents in the package
SCRATCH_PREFIX = ".scratch.policy."
MARKER = ".policy-scratch-id"
ID_RE = re.compile(r"(lean|bridge)\.([A-Za-z0-9_]{8})")


def default_places():
    """place name -> directory. KC_POLICY_PLACES_ROOT redirects all places (tests); a scratch is always a NEW directory the
    policy makes there, so redirecting cannot make an existing trusted directory a scratch."""
    root = os.environ.get("KC_POLICY_PLACES_ROOT")
    base = Path(root) if root else SPIKE_ROOT
    return {n: base / n for n in PLACE_NAMES}


def scratch_new(place, places=None):
    """(id, path): a fresh `.scratch.policy.XXXXXXXX` directory (mode 700, with a marker holding its id) made by the policy in
    a place it knows. The only way a scratch comes into being; no caller names a scratch path. ValueError if refused."""
    import tempfile

    places = places if places is not None else default_places()
    if place not in PLACE_NAMES or place not in places:
        raise ValueError(_p("place", f"{place!r} is not a scratch place the policy knows ({', '.join(PLACE_NAMES)})"))
    parent = str(places[place])
    if os.path.abspath(parent) != os.path.realpath(parent) or not os.path.isdir(parent):
        raise ValueError(_p("place", f"the place {parent} is not a real directory"))
    try:
        path = tempfile.mkdtemp(prefix=SCRATCH_PREFIX, dir=parent)
    except OSError as e:
        raise ValueError(_p("place", f"no scratch could be made in {parent}: {e.strerror}"))
    sid = f"{place}.{os.path.basename(path)[len(SCRATCH_PREFIX):]}"
    with open(os.path.join(path, MARKER), "w") as f:
        f.write(sid)
    return sid, path


def _resolve_scratch(sid, places):
    """(real path, None) for an id the policy made and can still find, else (None, problem)."""
    m = ID_RE.fullmatch(sid) if isinstance(sid, str) else None
    if not m or m.group(1) not in places:
        return None, _p("bad-scratch", f"scratch id {sid!r} is not of the form place.XXXXXXXX")
    parent = str(places[m.group(1)])
    d = os.path.join(parent, SCRATCH_PREFIX + m.group(2))
    if os.path.abspath(parent) != os.path.realpath(parent) or os.path.islink(d) or os.path.abspath(d) != os.path.realpath(d):
        return None, _p("bad-scratch", f"scratch {sid} is, or sits under, a symlink")
    marker = os.path.join(d, MARKER)
    try:
        ok = os.path.isdir(d) and not os.path.islink(marker) and open(marker).read() == sid
    except OSError:
        ok = False
    if not ok:
        return None, _p("bad-scratch", f"scratch {sid} does not exist or was not made by the policy")
    return os.path.realpath(d), None


def build_argv(request, roots=None, places=None):
    """(argv, problems). argv is the docker argument list (after `docker`), or None when anything was refused.

    request: {"name", "image", "mounts": [(src, dst, mode)], "env": {name: value}, "workdir": str|None, "command": [str],
    "scratch_id": the id `scratch_new` returned, or None (no writable mount), "raw": [flags a caller tried to pass, always
    refused]}. No request field holds a scratch path. roots: allowed source roots (default: the package tree); the scratch
    the id resolves to is always one."""
    problems = []
    for flag in request.get("raw", []):
        problems.append(_p("raw-flag", f"{flag!r}: a caller cannot pass docker flags; the policy writes the only form it knows"))
    name, image = request.get("name", ""), request.get("image", "")
    if not isinstance(name, str) or not NAME_RE.fullmatch(name):
        problems.append(_p("name", f"container name {name!r} must be glassbox- and a closed alphabet"))
    if not isinstance(image, str) or not IMAGE_RE.fullmatch(image):
        problems.append(_p("image", f"image {image!r} is outside the closed alphabet"))
    run_id = request.get("run_id")
    if run_id is None:
        run_id = run_new()
    elif not isinstance(run_id, str) or not RUN_ID_RE.fullmatch(run_id):
        problems.append(_p("bad-run-id", f"run id {run_id!r} is not of the form run.XXXXXXXX"))
    scratch_real = None
    if request.get("scratch_id") is not None:
        scratch_real, bad_scratch = _resolve_scratch(request["scratch_id"], places if places is not None else default_places())
        if bad_scratch:
            problems.append(bad_scratch)
    roots_real = [os.path.realpath(str(r)) for r in (roots if roots is not None else [SPIKE_ROOT])]
    if scratch_real is not None:
        roots_real.append(scratch_real)
    mount_args = []
    for m in request.get("mounts", []):
        try:
            src, dst, mode = m
        except (TypeError, ValueError):
            problems.append(_p("mount", f"{m!r} is not (source, target, mode)"))
            continue
        opts, bad = _check_mount(src, dst, mode, scratch_real, roots_real)
        problems += bad
        if opts:
            mount_args += ["--mount", ",".join(opts)]
    env_args = []
    for k, v in request.get("env", {}).items():
        if not isinstance(k, str) or not ENVNAME_RE.fullmatch(k) or not isinstance(v, str) or "\0" in v:
            problems.append(_p("env", f"environment variable {k!r} is outside the closed form"))
        else:
            env_args += ["-e", f"{k}={v}"]
    workdir = request.get("workdir")
    wd_args = []
    if workdir:
        if not TARGET_RE.fullmatch(workdir):
            problems.append(_p("workdir", f"working directory {workdir!r} is outside the closed alphabet"))
        else:
            wd_args = ["-w", workdir]
    command = request.get("command", [])
    if any(not isinstance(c, str) or "\0" in c for c in command):
        problems.append(_p("command", "the command holds a non-string or a NUL"))
    if problems:
        return None, problems
    labels = ["--label", f"glassbox.package={PACKAGE_LABEL}", "--label", f"glassbox.run={run_id}"]
    return FIXED + ["--name", name] + labels + mount_args + env_args + wd_args + [image] + list(command), []


def _parse_cli(argv):
    """The request from the CLI arguments, with any option it does not know (`--scratch PATH` included) recorded as a raw flag."""
    req = {"name": "", "image": "", "mounts": [], "env": {}, "workdir": None, "command": [], "raw": [], "scratch_id": None, "run_id": None}
    i = 0
    n = len(argv)
    while i < n:
        a = argv[i]
        if a == "--":
            req["command"] = argv[i + 1:]
            break
        if a == "--scratch-id" and i + 1 < n:
            req["scratch_id"] = argv[i + 1]
            i += 2
        elif a == "--run-id" and i + 1 < n:
            req["run_id"] = argv[i + 1]
            i += 2
        elif a == "--name" and i + 1 < n:
            req["name"] = argv[i + 1]
            i += 2
        elif a == "--image" and i + 1 < n:
            req["image"] = argv[i + 1]
            i += 2
        elif a == "--workdir" and i + 1 < n:
            req["workdir"] = argv[i + 1]
            i += 2
        elif a == "--mount" and i + 3 < n:
            req["mounts"].append((argv[i + 1], argv[i + 2], argv[i + 3]))
            i += 4
        elif a == "--env" and i + 1 < n and "=" in argv[i + 1]:
            k, v = argv[i + 1].split("=", 1)
            req["env"][k] = v
            i += 2
        else:
            req["raw"].append(a)
            i += 1
    return req


def main(argv):
    if argv[:1] == ["scratch-new"]:
        try:
            sid, path = scratch_new(argv[1] if len(argv) == 2 else "")
        except ValueError as e:
            print(e, file=sys.stderr)
            return 1
        sys.stdout.write(f"{sid}\n{path}\n")
        return 0
    if argv[:1] == ["run-new"]:
        if len(argv) != 1:
            print(_p("run-new", "run-new takes no argument"), file=sys.stderr)
            return 1
        sys.stdout.write(run_new() + "\n")
        return 0
    args, problems = build_argv(_parse_cli(list(argv)))
    if problems:
        for p in problems:
            print(p, file=sys.stderr)
        return 1
    sys.stdout.write("\0".join(args) + "\0")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
