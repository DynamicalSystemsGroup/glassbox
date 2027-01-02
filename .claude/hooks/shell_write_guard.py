"""PreToolUse guard: refuse a Bash command that writes a file in a repository.

Agents write files in a repository with the Edit and Write tools, which show the change and keep it reviewable; a
shell redirect or a scripted in-place edit does neither (S0/WP23 logged three such slips despite a brief line against
them). Run by the project hook in .claude/settings.json, through uv, after host_python_guard.py, with the hook's JSON on
stdin. For the Bash tool it reads `tool_input.command` and `cwd`, splits the command with host_python_guard's
tokenizer, and refuses (exit 2, the message on stderr, which the harness shows to the agent) when any simple command
writes a path that lies in a git work tree and is not ignored there (a tracked file, or an untracked one that could be
committed).

What counts as a write:
- a file redirection: >, >>, >|, &>, &>>, <> and N> (not >&N, not input redirections, not heredocs);
- tee's file arguments; sed with -i or --in-place; perl with -i; cp, mv and install onto a path (into a folder: the
  folder plus the source's name); dd of=; truncate;
- the same inside the string of `bash -c`, `sh -c`, `zsh -c` and `eval`, in subshells and in $( ).
Relative paths are read against the hook's `cwd`, updated by each `cd DIR` the command runs before the write.

Allowed: /dev/*, ignored paths, paths outside any git work tree, and anything a program writes by itself (git, uv run
org/tools/..., a test suite), since only the command line is read.

Limits, stated plainly: it sees only the Bash command line. It does not expand variables, aliases or globs, does not
follow a script that writes, and a `cd` inside a subshell is taken as if it lasted. A Python one-liner run through uv
can still write a file. It is a guard against habit, not against intent.

It fails open: bad JSON, a missing field, a non-Bash tool, git missing, or any crash of this script exits 0 and blocks
nothing. A guard that breaks must not stop the work; the cost is one missed refusal.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from host_python_guard import (
    ASSIGNMENT,
    REDIRECT_MARK,
    SHELLS,
    WRAPPERS,
    split_commands,
)

DEPTH = 6
MESSAGE = (
    "Files in a repository are written with the Edit and Write tools, never by the shell "
    "(AGENTS.md; org/PROTOCOL.md). Ignored paths, /dev/null and paths outside a repository may be written by the shell."
)
WRITE_REDIRECTS = {">", ">>", ">|", "&>", "&>>", "<>", ">&"}


def _command_start(words):
    """Index of the command word, past assignments and wrapper commands (with their option arguments)."""
    i, n = 0, len(words)
    while i < n:
        w = words[i]
        base = w.rsplit("/", 1)[-1]
        if ASSIGNMENT.match(w):
            i += 1
        elif base in WRAPPERS:
            takes_arg = WRAPPERS[base]
            i += 1
            while i < n and words[i].startswith("-") and words[i] != "-":
                opt = words[i]
                i += 1
                if opt == "--":
                    break
                if opt in takes_arg:
                    i += 1
            if base == "timeout":
                i += 1
        else:
            return i
    return n


def _sed_files(args):
    inplace, files, script_given, i = False, [], False, 0
    while i < len(args):
        a = args[i]
        if a == "-i":
            inplace = True
            if i + 1 < len(args) and args[i + 1] == "":
                i += 1  # BSD: -i '' (no backup suffix)
        elif a.startswith(("-i", "--in-place")):
            inplace = True
        elif a in ("-e", "-f", "--expression", "--file"):
            script_given = True
            i += 1
        elif a.startswith("-") and a != "-":
            pass
        elif not script_given:
            script_given = True  # the first operand is the script
        else:
            files.append(a)
        i += 1
    return files if inplace else []


def _perl_files(args):
    inplace, files, code_given, i = False, [], False, 0
    while i < len(args):
        a = args[i]
        if a.startswith("-") and not a.startswith("--") and len(a) > 1:
            for k, ch in enumerate(a[1:], start=1):
                if ch == "i":
                    inplace = True
                    break  # the rest is a backup suffix
                if ch in "eE":
                    code_given = True
                    if k == len(a) - 1:
                        i += 1  # the code is the next argument
                    break
        elif not code_given:
            code_given = True  # the first operand is the script file
        else:
            files.append(a)
        i += 1
    return files if inplace else []


def _copy_targets(args, cwd):
    operands = [a for a in args if not a.startswith("-")]
    if len(operands) < 2:
        return []
    *sources, dest = operands
    dest_path = _resolve(dest, cwd)
    if dest.endswith("/") or dest_path.is_dir():
        return [str(dest_path / Path(s.rstrip("/")).name) for s in sources]
    return [dest]


def _targets(words, cwd, depth):
    """Paths one simple command writes, and the nested command strings it runs."""
    redirects = [w for w in words if w.startswith(REDIRECT_MARK)]
    plain = [w for w in words if not w.startswith(REDIRECT_MARK)]
    found = []
    for r in redirects:
        _, op, target = r.split(REDIRECT_MARK, 2)
        if op not in WRITE_REDIRECTS:
            continue
        if op == ">&" and (target.isdigit() or target == "-"):
            continue
        found.append(target)
    start = _command_start(plain)
    if start >= len(plain):
        return found, []
    base = plain[start].rsplit("/", 1)[-1]
    args = plain[start + 1 :]
    nested = []
    if base == "tee":
        found += [a for a in args if not a.startswith("-")]
    elif base in ("sed", "gsed"):
        found += _sed_files(args)
    elif base == "perl":
        found += _perl_files(args)
    elif base in ("cp", "mv", "install", "gcp", "gmv"):
        found += _copy_targets(args, cwd)
    elif base == "dd":
        found += [a[3:] for a in args if a.startswith("of=")]
    elif base == "truncate":
        skip = False
        for a in args:
            if skip:
                skip = False
            elif a in ("-s", "-r", "--size", "--reference"):
                skip = True
            elif not a.startswith("-"):
                found.append(a)
    elif base in SHELLS and depth < DEPTH:
        for j, a in enumerate(args):
            if (
                a.startswith("-")
                and not a.startswith("--")
                and "c" in a[1:]
                and j + 1 < len(args)
            ):
                nested.append(args[j + 1])
                break
    elif base == "eval" and depth < DEPTH:
        nested.append(" ".join(args))
    return found, nested


def _resolve(path, cwd):
    return Path(os.path.abspath(os.path.join(cwd, os.path.expanduser(path))))


def _git(args, cwd):
    return subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, timeout=10, check=False
    )


def repo_path(path):
    """The path relative to its work tree when it lies in one and is not ignored; else None."""
    if str(path).startswith("/dev/"):
        return None
    parent = path.parent
    while not parent.exists():
        parent = parent.parent
    top = _git(["rev-parse", "--show-toplevel"], parent)
    if top.returncode != 0:
        return None
    root = Path(top.stdout.strip()).resolve()
    real = Path(os.path.realpath(path))
    try:
        rel = real.relative_to(root)
    except ValueError:
        return None
    if rel.parts and rel.parts[0] == ".git":
        return None
    ignored = _git(["check-ignore", "-q", "--", str(rel)], root)
    return None if ignored.returncode == 0 else str(rel)


def find_write(text, cwd, depth=0):
    """Return (relative target, words) for the first write into a repository, else None."""
    for words in split_commands(text, keep_redirects=True):
        plain = [w for w in words if not w.startswith(REDIRECT_MARK)]
        start = _command_start(plain)
        if start < len(plain) and plain[start] == "cd":
            dest = plain[start + 1] if start + 1 < len(plain) else "~"
            cwd = str(_resolve(dest, cwd))
            continue
        found, nested = _targets(words, cwd, depth)
        for target in found:
            rel = repo_path(_resolve(target, cwd))
            if rel is not None:
                return rel, plain
        for inner in nested:
            hit = find_write(inner, cwd, depth + 1)
            if hit:
                return hit
    return None


def main():
    """Exit status: 2 to refuse, 0 otherwise (and on any failure of the guard itself)."""
    try:
        data = json.load(sys.stdin)
        if data.get("tool_name") != "Bash":
            return 0
        command = data["tool_input"]["command"]
        if not isinstance(command, str):
            return 0
        cwd = data.get("cwd") or os.getcwd()
        hit = find_write(command, cwd)
        if hit is None:
            return 0
        rel, words = hit
        part = " ".join(words)
        if len(part) > 160:
            part = part[:157] + "..."
        sys.stderr.write(
            f"{MESSAGE}\nRefused target: {rel}\nIn this part of the command: {part}\n"
        )
    except Exception:  # noqa: BLE001 - fail open: a broken guard must not block work
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
