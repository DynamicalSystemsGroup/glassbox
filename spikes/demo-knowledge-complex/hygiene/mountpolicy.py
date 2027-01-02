"""THROWAWAY SPIKE (S0/WP25-U9, R10): the one launch policy every container in the package is started through.

Closed by construction, not by parsing docker's flags. A launch site does not pass docker arguments; it passes a structured
request: a name (`glassbox-...`), an image, mounts `(source, target, mode)` with mode `ro` or `scratch-rw`, environment
variables, a working directory and a command. `build_argv(request, scratch)` returns the ONLY docker argument list this
policy knows how to write, or the reasons it refused:

    run --rm --pull never --network none --read-only --cap-drop ALL --security-opt no-new-privileges --tmpfs /tmp
        --name N  --mount type=bind,src=<real path>,dst=T[,readonly]  (or type=volume for the Mathlib volume, readonly)
        -e K=V ...  -w DIR  IMAGE  COMMAND...

Refused: a raw docker flag from a caller (there is no way to pass one); a source outside the allowed roots (the package
tree, the run's scratch; a named volume only if it is the Mathlib volume, and only `ro`); a source that is not a regular
file or a directory (a socket, a device); a source whose real path differs from its absolute path (a symlink anywhere on
it, a trailing slash on one included); a `scratch-rw` source whose real path is not inside the run's scratch; a comma,
quote, newline or NUL in any value that reaches a `--mount` (it would add options); an unknown mode; a name, image, variable
name or target outside a closed alphabet. Nothing from the caller reaches the output except as a value in one of those places.

CLI (what the shell steps run): `mountpolicy.py --scratch DIR --name N --image I [--workdir W] [--mount SRC DST MODE]...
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


def build_argv(request, scratch=None, roots=None):
    """(argv, problems). argv is the docker argument list (after `docker`), or None when anything was refused.

    request: {"name", "image", "mounts": [(src, dst, mode)], "env": {name: value}, "workdir": str|None, "command": [str],
    "raw": [flags a caller tried to pass, always refused]}. scratch: the run's own scratch directory, or None (no writable
    mount). roots: allowed source roots (default: the package tree); the scratch is always one."""
    problems = []
    for flag in request.get("raw", []):
        problems.append(_p("raw-flag", f"{flag!r}: a caller cannot pass docker flags; the policy writes the only form it knows"))
    name, image = request.get("name", ""), request.get("image", "")
    if not isinstance(name, str) or not NAME_RE.fullmatch(name):
        problems.append(_p("name", f"container name {name!r} must be glassbox- and a closed alphabet"))
    if not isinstance(image, str) or not IMAGE_RE.fullmatch(image):
        problems.append(_p("image", f"image {image!r} is outside the closed alphabet"))
    scratch_real = None
    if scratch is not None and str(scratch) != "":
        s = str(scratch)
        if os.path.islink(s) or os.path.abspath(s) != os.path.realpath(s):
            problems.append(_p("bad-scratch", f"the scratch {s} is a symlink or has a symlink on its path"))
        elif not os.path.isdir(s):
            problems.append(_p("bad-scratch", f"the scratch {s} is not a directory"))
        else:
            scratch_real = os.path.realpath(s)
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
    return FIXED + ["--name", name] + mount_args + env_args + wd_args + [image] + list(command), []


def _parse_cli(argv):
    """(request, scratch) from the CLI arguments, with any option it does not know recorded as a raw flag."""
    req = {"name": "", "image": "", "mounts": [], "env": {}, "workdir": None, "command": [], "raw": []}
    scratch = None
    i = 0
    n = len(argv)
    while i < n:
        a = argv[i]
        if a == "--":
            req["command"] = argv[i + 1:]
            break
        if a == "--scratch" and i + 1 < n:
            scratch = argv[i + 1]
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
    return req, scratch


def main(argv):
    req, scratch = _parse_cli(list(argv))
    args, problems = build_argv(req, Path(scratch) if scratch else None)
    if problems:
        for p in problems:
            print(p, file=sys.stderr)
        return 1
    sys.stdout.write("\0".join(args) + "\0")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
