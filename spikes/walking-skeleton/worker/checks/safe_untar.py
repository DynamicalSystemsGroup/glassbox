"""THROWAWAY SPIKE (S0/WP7-U5): unpack a tar stream that came out of a container into a host directory, REFUSING anything that is not a plain file or a plain directory.
The whole tar is vetted BEFORE anything is written: a symlink, hardlink, fifo, device node or other special member, an absolute name, a `..` in a name, a duplicate or colliding name (same name
twice, a file used as a directory, names equal but for case) makes the unpack fail (exit 1) with a printed reason `copy-out: refused <why>: <name>`, nothing written and nothing followed.
Members are then written by this code (never by `tar`), files created exclusively, and the result is walked with lstat afterwards. usage: python -m checks.safe_untar TAR DEST
"""

from __future__ import annotations

import os
import shutil
import stat
import sys
import tarfile
from pathlib import Path


def _kind(m: tarfile.TarInfo) -> str:
    if m.issym():
        return "symlink"
    if m.islnk():
        return "hardlink"
    if m.isfifo():
        return "fifo"
    if m.isdev():
        return "device node"
    return "special file"


def vet(members: list[tarfile.TarInfo]) -> list[str]:
    problems: list[str] = []
    seen: dict[str, str] = {}  # casefolded path -> "file" | "dir"
    for m in members:
        raw = m.name
        parts = [p for p in raw.split("/") if p not in ("", ".")]
        if raw.startswith("/") or ".." in raw.split("/") or (not parts and not m.isdir()):
            problems.append(f"copy-out: refused member with an unsafe name: {raw!r}")
            continue
        if not (m.isreg() or m.isdir()):
            problems.append(f"copy-out: refused {_kind(m)}: {raw!r}")
            continue
        key = "/".join(parts).casefold()
        if not parts:
            continue  # the root directory member
        want = "dir" if m.isdir() else "file"
        for i in range(1, len(parts)):
            if seen.get("/".join(parts[:i]).casefold()) == "file":
                problems.append(f"copy-out: refused colliding name (a file used as a directory): {raw!r}")
        if key in seen and not (seen[key] == "dir" and want == "dir"):
            problems.append(f"copy-out: refused colliding name (duplicate or equal but for case): {raw!r}")
        seen.setdefault(key, want)
        for i in range(1, len(parts)):
            seen.setdefault("/".join(parts[:i]).casefold(), "dir")
    return problems


def unpack(tar_path: Path, dest: Path) -> list[str]:
    with tarfile.open(tar_path) as tf:
        members = tf.getmembers()
        problems = vet(members)
        if problems:
            return problems
        dest.mkdir(parents=True, exist_ok=True)
        root = dest.resolve()
        try:
            for m in members:
                parts = [p for p in m.name.split("/") if p not in ("", ".")]
                target = root.joinpath(*parts)
                if m.isdir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with open(target, "xb") as out:
                    shutil.copyfileobj(tf.extractfile(m), out)
        except OSError as e:
            return [f"copy-out: refused, the write failed: {e}"]
    for dirpath, dirnames, filenames in os.walk(root):
        for n in dirnames + filenames:
            st = os.lstat(os.path.join(dirpath, n))
            if not (stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode)):
                problems.append(f"copy-out: refused, a non-regular entry is on disk after the unpack: {n!r}")
    return problems


if __name__ == "__main__":
    found = unpack(Path(sys.argv[1]), Path(sys.argv[2]))
    for f in found:
        print(f, file=sys.stderr)
    sys.exit(1 if found else 0)
