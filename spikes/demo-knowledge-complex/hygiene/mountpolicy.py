"""THROWAWAY SPIKE (S0/WP25-U3c, R10): the one mount policy every container launch in the package goes through.

`check_docker_args(args, scratch)` receives the intended `docker run ...` arguments BEFORE launch and returns the problems
(empty: allowed). Rule: no container that runs artefact code writes, or mounts writably, anything trusted. So a `-v` /
`--volume` / `--mount` that is writable is refused unless its source is the run's own scratch directory (or inside it, by
real path). Consequences: the Mathlib volume and the package's source directories must be `:ro`; a bind source that is a
symlink is refused in any mode (a link to a trusted directory is the way round a path check); an anonymous volume is
writable and so refused. `--privileged`, `--volumes-from` and `--device` reach trusted state another way and are refused.

Conservative by design: every token that looks like a volume flag is read as one, wherever it stands in the argument list
(so a `-v` handed to the container's own command is refused too, never skipped). Standard library only. The shell call
sites (`hygiene/policy.sh`) run this file, so there is one policy, not two.

CLI: `mountpolicy.py [--scratch DIR] -- docker run ...`; exit 0 allowed, 1 refused (each problem on stderr), 2 usage.
"""

import os
import re
import sys
from pathlib import Path

PREFIX = "MOUNT-REFUSED"
RO_WORDS = {"ro", "readonly"}
TRUE = {"", "true", "1"}


def _problem(code, detail):
    return f"{PREFIX} {code}: {detail}"


def _volume_spec(spec):
    """(source, writable, error) from a `-v` value SRC:DST[:OPTS], DST alone being an anonymous volume."""
    parts = spec.split(":")
    if len(parts) == 1:
        return None, True, None  # anonymous volume: writable, no source
    opts = parts[2].split(",") if len(parts) > 2 else []
    ro = any(o in RO_WORDS for o in opts)
    rw = "rw" in opts
    return parts[0], (rw or not ro), None


def _mount_spec(spec):
    """(source, writable, type) from a `--mount` value: comma-separated key=value."""
    kv = {}
    flags = set()
    for item in spec.split(","):
        if "=" in item:
            k, v = item.split("=", 1)
            kv[k.strip()] = v.strip()
        elif item.strip():
            flags.add(item.strip())
    typ = kv.get("type", "volume")
    src = kv.get("source", kv.get("src"))
    ro = False
    for k in ("readonly", "ro"):
        if k in flags:
            ro = True
        if k in kv and kv[k].lower() in TRUE:
            ro = True
    return src, not ro, typ


def _is_path(src):
    return src.startswith(("/", ".", "~"))


def _check_source(src, writable, scratch_real, shown):
    """Problems for one mount with a source (a named volume or a host path)."""
    out = []
    if src is not None and _is_path(src) and os.path.islink(src):
        out.append(_problem("symlink-source", f"{src} is a symlink (to {os.path.realpath(src)}); a mount source must be the directory itself ({shown})"))
        return out
    if not writable:
        return out
    if src is None or not _is_path(src):
        out.append(_problem("writable-mount", f"{src if src is not None else 'an anonymous volume'} is mounted writable and is not the run's scratch ({shown}); add :ro"))
        return out
    real = os.path.realpath(src)
    inside = scratch_real is not None and (real == scratch_real or real.startswith(scratch_real + os.sep))
    if not inside:
        out.append(_problem("writable-mount", f"{src} (real path {real}) is mounted writable and is not inside the run's scratch ({shown}); add :ro"))
    return out


def _flag_values(args):
    """Yield (kind, value) for each volume, mount and trusted-state flag in args, read conservatively."""
    i = 0
    n = len(args)
    while i < n:
        a = args[i]
        nxt = args[i + 1] if i + 1 < n else ""
        if a in ("-v", "--volume"):
            yield "volume", nxt
            i += 2
            continue
        if a == "--mount":
            yield "mount", nxt
            i += 2
            continue
        if a.startswith("--volume="):
            yield "volume", a[len("--volume="):]
        elif a.startswith("--mount="):
            yield "mount", a[len("--mount="):]
        elif a == "--privileged" or a.startswith("--privileged="):
            yield "privileged", a
        elif a == "--volumes-from":
            yield "volumes-from", nxt
            i += 2
            continue
        elif a.startswith("--volumes-from="):
            yield "volumes-from", a
        elif a == "--device":
            yield "device", nxt
            i += 2
            continue
        elif a.startswith("--device="):
            yield "device", a
        elif re.fullmatch(r"-[A-Za-z]+", a) and "v" in a[1:]:
            # a short-flag cluster holding -v (-itv SRC:DST, -vSRC:DST): the value is the rest of the token, else the next one
            rest = a[a.index("v", 1) + 1:]
            if rest:
                yield "volume", rest
            else:
                yield "volume", nxt
                i += 2
                continue
        elif a.startswith("-v") and not a.startswith("--"):
            yield "volume", a[2:].lstrip("=")  # -v/path:/dst and -v=/path:/dst
        i += 1


def check_docker_args(args, scratch=None):
    """Problems (strings starting `MOUNT-REFUSED <code>:`) with the docker arguments, [] if the launch is allowed.

    scratch: the run's own scratch directory, the only place a writable mount may come from; None allows no writable mount.
    """
    args = [str(a) for a in args]
    problems = []
    scratch_real = None
    if scratch is not None:
        s = str(scratch)
        if os.path.islink(s):
            problems.append(_problem("bad-scratch", f"the scratch {s} is a symlink"))
        elif not os.path.isdir(s):
            problems.append(_problem("bad-scratch", f"the scratch {s} is not a directory"))
        else:
            scratch_real = os.path.realpath(s)
    for kind, value in _flag_values(args):
        if kind in ("privileged", "volumes-from", "device"):
            problems.append(_problem(kind, f"{value or kind} reaches trusted state without a mount"))
        elif kind == "volume":
            src, writable, _ = _volume_spec(value)
            problems += _check_source(src, writable, scratch_real, f"-v {value}")
        else:
            src, writable, typ = _mount_spec(value)
            if typ == "tmpfs":
                continue
            if typ not in ("bind", "volume"):
                problems.append(_problem("mount-type", f"--mount type={typ} is not one of bind, volume, tmpfs ({value})"))
                continue
            problems += _check_source(src, writable, scratch_real, f"--mount {value}")
    return problems


def main(argv):
    scratch = None
    a = list(argv)
    if a[:1] == ["--scratch"] and len(a) >= 2:
        scratch, a = a[1], a[2:]
    if a[:1] != ["--"]:
        print("usage: mountpolicy.py [--scratch DIR] -- docker run ...", file=sys.stderr)
        return 2
    problems = check_docker_args(a[1:], Path(scratch) if scratch else None)
    for p in problems:
        print(p, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
