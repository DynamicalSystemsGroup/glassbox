"""THROWAWAY SPIKE (S0/WP7-U5): unpack a tar stream that came out of a container into a host directory, REFUSING anything that is not a plain file or a plain directory.
A symlink, hardlink, fifo, device or any special member, an absolute name or a `..` in a name, makes the whole unpack fail (exit 1) with nothing followed; members are
written by this code (never by `tar`), files are created exclusively, and the result is walked with lstat afterwards. usage: python -m checks.safe_untar TAR DEST
"""

from __future__ import annotations

import os
import shutil
import stat
import sys
import tarfile
from pathlib import Path


def unpack(tar_path: Path, dest: Path) -> list[str]:
    problems: list[str] = []
    dest.mkdir(parents=True, exist_ok=True)
    root = dest.resolve()
    with tarfile.open(tar_path) as tf:
        members = tf.getmembers()
        for m in members:
            parts = Path(m.name).parts
            if Path(m.name).is_absolute() or ".." in parts:
                problems.append(f"copy-out: refused member with an unsafe name: {m.name!r}")
            elif not (m.isreg() or m.isdir()):
                kind = "symlink" if m.issym() else "hardlink" if m.islnk() else "fifo" if m.isfifo() else "special file"
                problems.append(f"copy-out: refused {kind}: {m.name!r}")
        if problems:
            return problems
        for m in members:
            target = root / m.name
            if m.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            src = tf.extractfile(m)
            with open(target, "xb") as out:
                shutil.copyfileobj(src, out)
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
