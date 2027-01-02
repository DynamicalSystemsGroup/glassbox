"""THROWAWAY SPIKE (S0/WP23-U4): writes into explore/out/, a trusted output, and refuses anything planted there.

Only host code writes here, from the guarded record. The output directory is opened without following a symlink; an
existing entry at an output name must be a regular file with one link (a symlink, a directory or a hard link to some other
file is refused, so a planted overwrite cannot reach its target). The data goes to a fresh temporary file (O_EXCL,
O_NOFOLLOW) in the same directory and is renamed over the name, which replaces the entry itself and never writes through it.
"""

from __future__ import annotations

import os
import stat


class UnsafeWrite(Exception):
    """The output directory or an output name is not what host code may write to."""


def ensure_dir(out_dir) -> None:
    path = os.fspath(out_dir)
    if os.path.islink(path):
        raise UnsafeWrite(f"{path} is a symlink: refused")
    os.makedirs(path, exist_ok=True)


def write_file(out_dir, name: str, data: bytes) -> None:
    if not name or "/" in name or name in (".", "..") or name.startswith("."):
        raise UnsafeWrite(f"not a plain output name: {name!r}")
    ensure_dir(out_dir)
    try:
        dir_fd = os.open(os.fspath(out_dir), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError as err:
        raise UnsafeWrite(f"cannot open {out_dir} as a real directory (symlink?): {err}") from err
    try:
        try:
            st = os.lstat(name, dir_fd=dir_fd)
        except FileNotFoundError:
            st = None
        if st is not None:
            if stat.S_ISLNK(st.st_mode):
                raise UnsafeWrite(f"{name} is a symlink: refused")
            if not stat.S_ISREG(st.st_mode):
                raise UnsafeWrite(f"{name} is not a regular file: refused")
            if st.st_nlink > 1:
                raise UnsafeWrite(f"{name} has {st.st_nlink} links (a hard link to another file?): refused")
        tmp = f".{name}.tmp{os.getpid()}"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644, dir_fd=dir_fd)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp, name, src_dir_fd=dir_fd, dst_dir_fd=dir_fd)
        except BaseException:
            try:
                os.unlink(tmp, dir_fd=dir_fd)
            except FileNotFoundError:
                pass
            raise
    finally:
        os.close(dir_fd)
