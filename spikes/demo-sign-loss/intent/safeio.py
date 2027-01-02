"""THROWAWAY SPIKE (S0/WP23-U5): every write to a trusted output (`intent/out/`, `intent/store/`) goes through here.

Only host code writes these outputs. It mirrors U4's `explore/safeio.py` (mirrored, not imported, because that file was
under review when this was written) and adds `write_new` for the store, which never replaces anything:

- a directory is opened with O_NOFOLLOW, component by component, so a symlinked directory is refused;
- `write_file` (status.json): an existing entry at the name must be a regular file with one link (a symlink, a directory or a
  hard link to some other file is refused), and the data goes to a fresh O_EXCL|O_NOFOLLOW temporary file renamed over the
  name, so it replaces the entry itself and never writes through it;
- `write_new` (store records): the file is created with O_EXCL|O_NOFOLLOW and is never replaced; an existing entry, of any
  kind, at the name is refused.
"""

from __future__ import annotations

import os
import stat


class UnsafeWrite(Exception):
    """The output directory or an output name is not what host code may write to."""


def _plain_name(name: str) -> None:
    if not name or "/" in name or name in (".", "..") or name.startswith("."):
        raise UnsafeWrite(f"not a plain output name: {name!r}")


def open_dir(path, *, create: bool = False) -> int:
    """A directory fd for `path`, with no symlink at any component below the first existing absolute prefix.

    The last component and every component we create are opened with O_NOFOLLOW; an existing symlink there is refused."""
    path = os.path.abspath(os.fspath(path))
    parts = [p for p in path.split(os.sep) if p]
    fd = os.open(os.sep, os.O_RDONLY | os.O_DIRECTORY)
    try:
        for i, part in enumerate(parts):
            last = i == len(parts) - 1
            try:
                nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            except FileNotFoundError:
                if not create:
                    raise UnsafeWrite(f"{path}: {part} does not exist") from None
                os.mkdir(part, 0o755, dir_fd=fd)
                nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            except OSError as err:
                # A symlink among the leading components (for example a system temporary directory) is the platform's
                # own; only the LAST component, which is the directory we write into, must not be one.
                if last:
                    raise UnsafeWrite(f"cannot open {path} as a real directory (symlink?): {err}") from err
                nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY, dir_fd=fd)
            os.close(fd)
            fd = nxt
        return fd
    except BaseException:
        os.close(fd)
        raise


def write_file(out_dir, name: str, data: bytes) -> None:
    """Replace or create `name` in `out_dir` with `data`, refusing a symlink, directory or hard link at the name."""
    _plain_name(name)
    dir_fd = open_dir(out_dir, create=True)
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


def write_new(out_dir, name: str, data: bytes) -> None:
    """Create `name` in `out_dir` (made if absent) with `data`. Never replaces: anything already at the name is refused."""
    _plain_name(name)
    dir_fd = open_dir(out_dir, create=True)
    try:
        try:
            fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644, dir_fd=dir_fd)
        except FileExistsError:
            raise UnsafeWrite(f"{name} already exists (a record is never replaced): refused") from None
        except OSError as err:  # for example a symlink at the name (O_NOFOLLOW)
            raise UnsafeWrite(f"{name} cannot be created without following or replacing anything: {err}") from err
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
    finally:
        os.close(dir_fd)
