"""Redaction: no machine-local fact becomes text in a committed record.

The repository is public. Text that enters a record from a local source (a tool's error, a lock holder's description, a
unit brief) goes through `redact` first. It rewrites

- an absolute path inside the repository's checkout to a repository-relative path, and one inside another worktree of it to
  `<worktree>/<relative path>`;
- any other absolute path under /Users/, /home/, /private/tmp/, /private/var/folders/, /var/folders/ or /tmp/ to `<local-path>`;
- this machine's host name (`socket.gethostname()`) and any `*.lan` or `*.local` name to `<host>`.

`redact_json` applies it to every string of a JSON value. Both are idempotent. The lock record inside .git is never
committed and keeps its host and paths; this is for the text that is.
"""

import re
import socket
import subprocess
from pathlib import Path

LOCAL = "<local-path>"
HOST = "<host>"
WORKTREE = "<worktree>"

ROOTS = ("Users", "home", "private/tmp", "private/var/folders", "var/folders", "tmp")
_END = "\\s'\"`<>,;:()\\[\\]{}"
# a path that starts at a local root, as a word of its own: not the tail of a longer path such as `docs/tmp/x`
PATH = re.compile(rf"(?<![\w./~-])/(?:{'|'.join(ROOTS)})(?:/[^{_END}]*)?")
# `*.lan` and `*.local` names: a DNS-style label, then the suffix, as a word of its own
DOMAIN = re.compile(
    r"(?<![\w.-])[A-Za-z0-9][A-Za-z0-9_-]*(?:\.[A-Za-z0-9_-]+)*\.(?:lan|local)(?![\w-])"
)


def _roots(root) -> list[tuple[str, str | None]]:
    """(prefix, replacement for it) for the checkout and every worktree of it, longest prefix first."""
    root = Path(root)
    found = {}
    for r in {str(root), str(root.resolve())}:
        found[r.rstrip("/")] = ""
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "worktree", "list", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        out = ""
    for line in out.splitlines():
        if line.startswith("worktree "):
            p = line[len("worktree ") :].rstrip("/")
            found.setdefault(p, WORKTREE)
    return sorted(((p, r) for p, r in found.items() if p), key=lambda t: -len(t[0]))


def _host_pattern():
    name = socket.gethostname()
    return re.compile(rf"(?<![\w.-]){re.escape(name)}(?![\w-])") if name else None


def redact(text, root=None) -> str:
    """`text` with the paths and host names this machine gave it rewritten; `root` is the repository's checkout."""
    text = str(text)
    if root is not None:
        for prefix, label in _roots(root):
            rx = re.compile(
                r"(?<![\w.-])" + re.escape(prefix) + r"(/|(?=$|[" + _END + "]))"
            )
            if label == "":  # the checkout: `<root>/x` is `x`, the bare root is `.`
                text = rx.sub(lambda m: "" if m.group(1) else ".", text)
            else:
                text = rx.sub(lambda m, label=label: label + m.group(1), text)
    text = PATH.sub(_local, text)
    host = _host_pattern()
    if host is not None:
        text = host.sub(HOST, text)
    return DOMAIN.sub(HOST, text)


def _local(m) -> str:
    tail = re.search(
        r"\.+$", m.group(0)
    )  # a sentence's full stop is not part of the path
    return LOCAL + (tail.group(0) if tail else "")


def redact_json(value, root=None):
    """`value` (parsed JSON) with `redact` applied to every string in it, keys included."""
    if isinstance(value, str):
        return redact(value, root)
    if isinstance(value, list):
        return [redact_json(v, root) for v in value]
    if isinstance(value, dict):
        return {redact(k, root): redact_json(v, root) for k, v in value.items()}
    return value
