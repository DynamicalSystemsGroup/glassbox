"""THROWAWAY SPIKE (S0/WP23-U8): the runner's trusted outputs and what may be copied out of scratch.

`failures/out/` holds three files, all written only by host code: `results.json` (the runner's own table) and two files copied
out of the runner's scratch directory by name (`row1-injected-Roundtrip.lean`, the generated file of the mutated compiler, and
`row4-injected-results.json`, the results record of the Lean run on the copy with the hypothesis dropped). A container that runs
artefact code writes only inside scratch, never here: nothing in `failures/out/` is ever mounted.

Copying out: `read_regular` opens the scratch directory without following a symlink, takes one NAMED file, refuses a symlink, a
directory, a hard link (more than one link), a path with a separator and a file over the cap, and opens the file with O_NOFOLLOW.
Writing: U4's `explore/safeio` (directory opened O_NOFOLLOW|O_DIRECTORY; an existing entry that is a symlink, a directory or has
another hard link is refused; the data goes to a fresh O_EXCL temporary file and is renamed over the name).
"""

from __future__ import annotations

import os
import pathlib
import stat
import sys

_SPIKE = pathlib.Path(__file__).resolve().parents[1]
if str(_SPIKE) not in sys.path:
    sys.path.insert(0, str(_SPIKE))

from explore import safeio  # noqa: E402  (the pattern, reused: not copied)

OUTPUT_NAMES = ("results.json", "row1-injected-Roundtrip.lean", "row4-injected-results.json")
READ_CAP = 16 * 1024 * 1024


class Unsafe(Exception):
    """A name, a scratch directory or a scratch file is not what host code may read or publish."""


def read_regular(dir_path, name: str, cap: int = READ_CAP) -> bytes:
    """The bytes of one named regular file with one link inside `dir_path`, read without following any symlink."""
    if not name or "/" in name or name in (".", "..") or "\x00" in name:
        raise Unsafe(f"not a plain file name: {name!r}")
    try:
        dir_fd = os.open(os.fspath(dir_path), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError as err:
        raise Unsafe(f"cannot open {dir_path} as a real directory (symlink?): {err}") from err
    try:
        try:
            st = os.lstat(name, dir_fd=dir_fd)
        except OSError as err:
            raise Unsafe(f"{name}: cannot be read: {err}") from err
        if stat.S_ISLNK(st.st_mode):
            raise Unsafe(f"{name} is a symlink: refused")
        if not stat.S_ISREG(st.st_mode):
            raise Unsafe(f"{name} is not a regular file: refused")
        if st.st_nlink > 1:
            raise Unsafe(f"{name} has {st.st_nlink} links (a hard link to another file?): refused")
        try:
            fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=dir_fd)
        except OSError as err:
            raise Unsafe(f"{name}: cannot be opened without following a link: {err}") from err
        with os.fdopen(fd, "rb") as handle:
            opened = os.fstat(handle.fileno())
            if not stat.S_ISREG(opened.st_mode) or opened.st_nlink > 1 or (opened.st_ino, opened.st_dev) != (st.st_ino, st.st_dev):
                raise Unsafe(f"{name} changed while it was opened: refused")
            if opened.st_size > cap:
                raise Unsafe(f"{name} is {opened.st_size} bytes, over the {cap} byte cap: refused")
            data = handle.read(cap + 1)
        if len(data) > cap:
            raise Unsafe(f"{name} is over the {cap} byte cap: refused")
        return data
    finally:
        os.close(dir_fd)


def publish(out_dir, files: dict) -> None:
    """Write the named outputs into `out_dir` through safeio. Only the three output names are accepted."""
    for name in files:
        if name not in OUTPUT_NAMES:
            raise Unsafe(f"{name!r} is not one of the runner's outputs {OUTPUT_NAMES}")
    for name in OUTPUT_NAMES:
        if name in files:
            data = files[name]
            if not isinstance(data, (bytes, bytearray)):
                raise Unsafe(f"{name}: the data must be bytes")
            safeio.write_file(out_dir, name, bytes(data))
