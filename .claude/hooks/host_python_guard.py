"""PreToolUse guard: refuse a Bash command that runs the host's Python (OD-30).

Run by the project hook in .claude/settings.json, through uv, with the hook's JSON on stdin. For the Bash tool it
reads `tool_input.command`, splits it into simple commands, and refuses (exit 2, the message on stderr, which the
harness shows to the agent) when the command word of any simple command is python, python3, python3.N, pythonw,
ipython, pip, pip3, pip3.N or pipx, bare or with a path (/usr/bin/python3, ./python, ~/x/python3).

What counts as a command word: the first word of a simple command, after && || ; | & newline ( $( ` { then do else,
after VAR=value assignments and redirections, after sudo, env (with its options), command, exec, nohup, time, nice,
timeout, xargs, and inside the string of `bash -c`, `sh -c`, `zsh -c`, `eval` and `find -exec`. A python word that is
an argument, inside quotes, in a heredoc body or in a comment is data and is allowed. `uv run python ...`, `uvx`,
`uv pip` and `uv python` start with uv, so they pass.

Limits, stated plainly:
- It sees only the Bash command line. Python started by a script, a Makefile, a cron entry or a heredoc body that is
  later run is not seen. Edit and Write calls are not touched.
- It does not expand variables, aliases or functions: `$PY -c 1`, `alias p=python3` get through. `eval` is followed only when its text is literal.
- Text it cannot parse (an unterminated quote) is read as far as it goes; nesting beyond DEPTH is not followed.
- It only tightens: it never rewrites a command, never allows anything the permission system would refuse, and does
  not look at any tool but Bash.

It fails open: bad JSON, a missing field, a non-Bash tool or any crash of this script exits 0 and blocks nothing. A
guard that breaks must not stop the work; the cost is one missed refusal.
"""

import json
import re
import sys

DEPTH = 6
MESSAGE = (
    "Python runs only through uv: use UV_PYTHON_PREFERENCE=only-managed uv run <command> "
    "(for a one-off script: uv run python - <<'EOF'); bare python, python3 and pip are refused here."
)
PYTHON_WORD = re.compile(r"python[\d.]*|pythonw|ipython[\d.]*|pip[\d.]*|pipx")
ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\+?=")
REDIRECTIONS = (
    "<<<",
    "<<-",
    "&>>",
    "<<",
    ">>",
    ">&",
    "<&",
    ">|",
    "<>",
    "&>",
    "<",
    ">",
)  # longest first
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
# Words that come before a command and leave the next word as the command: reserved words of the shell.
RESERVED = {
    "{",
    "!",
    "if",
    "elif",
    "then",
    "else",
    "do",
    "while",
    "until",
    "builtin",
    "coproc",
}
# Wrapper commands, with the options that take a separate argument.
WRAPPERS = {
    "sudo": {"-u", "-g", "-h", "-p", "-C", "-D", "-R", "-T", "-U"},
    "env": {"-u", "-C", "-S"},
    "command": set(),
    "exec": {"-a"},
    "nohup": set(),
    "time": {"-f", "-o"},
    "nice": {"-n"},
    "timeout": {"-s", "-k"},
    "xargs": {"-I", "-n", "-P", "-L", "-s", "-d", "-E", "-a", "-J"},
}


REDIRECT_MARK = "\x00"  # prefix of a kept redirection: MARK + operator + MARK + target


def split_commands(text, depth=0, keep_redirects=False):
    """Return the simple commands of a command line as lists of words (quotes removed, heredoc bodies dropped).

    With keep_redirects, a file redirection stays in its command as one word, REDIRECT_MARK + op + REDIRECT_MARK +
    target (used by shell_write_guard.py); without it, redirection targets are dropped.
    """
    commands = []  # finished simple commands, nested ones included
    cur = []  # words of the simple command being read
    stack = []  # the enclosing commands while inside $( ) or ( )
    heredocs = []  # (delimiter, strip_tabs) waiting for the next newline
    redir = None  # None, "file" or "heredoc": what the word being read is the target of
    redir_op = ""  # the operator of the file redirection being read
    word = []
    in_word = False  # true for an empty quoted word too
    strip_tabs = False
    n = len(text)
    i = 0

    def end_word():
        nonlocal word, in_word, redir
        if not in_word:
            return
        value = "".join(word)
        word, in_word = [], False
        if redir == "heredoc":
            heredocs.append((value, strip_tabs))
        elif redir is None:
            cur.append(value)
        elif keep_redirects:
            cur.append(REDIRECT_MARK + redir_op + REDIRECT_MARK + value)
        redir = None

    def end_command():
        nonlocal cur, redir
        end_word()
        if cur:
            commands.append(cur)
        cur = []
        redir = None

    def nested(inner):
        if depth < DEPTH:
            commands.extend(split_commands(inner, depth + 1, keep_redirects))

    while i < n:
        c = text[i]
        if c == "\\":
            if i + 1 < n and text[i + 1] != "\n":
                word.append(text[i + 1])
                in_word = True
            i += 2
        elif c == "'":
            j = text.find("'", i + 1)
            j = n if j < 0 else j
            word.append(text[i + 1 : j])
            in_word = True
            i = j + 1
        elif c == '"':
            i += 1
            in_word = True
            while i < n and text[i] != '"':
                if text[i] == "\\" and i + 1 < n:
                    word.append(text[i + 1])
                    i += 2
                elif text[i] == "`":
                    j = _backtick_end(text, i)
                    nested(text[i + 1 : j])
                    i = j + 1
                elif text.startswith("$(", i):
                    j = _paren_end(text, i + 2)
                    nested(text[i + 2 : j])
                    i = j + 1
                else:
                    word.append(text[i])
                    i += 1
            i += 1
        elif c == "`":
            j = _backtick_end(text, i)
            nested(text[i + 1 : j])
            in_word = True
            i = j + 1
        elif text.startswith("${", i):
            j = text.find("}", i)
            j = n if j < 0 else j
            word.append(text[i : j + 1])
            in_word = True
            i = j + 1
        elif c in " \t":
            end_word()
            i += 1
        elif c == "\n":
            end_command()
            i += 1
            for delim, tabs in heredocs:
                i = _skip_heredoc(text, i, delim, tabs)
            heredocs = []
        elif c == "#" and not in_word:
            j = text.find("\n", i)
            i = n if j < 0 else j
        elif c in ";|&" and not text.startswith("&>", i):
            end_command()
            i += 2 if text[i : i + 2] in (";;", ";&", "||", "|&", "&&") else 1
        elif c == "(" or text.startswith("$(", i):
            end_word()
            stack.append(cur)
            cur = []
            redir = None
            i += 1 if c == "(" else 2
        elif c == ")":
            end_command()
            cur = stack.pop() if stack else []
            i += 1
        elif c in "<>" or text.startswith("&>", i):
            if in_word and "".join(word).isdigit():
                word, in_word = [], False  # a file descriptor number, as in 2>&1
            end_word()
            op = next(o for o in REDIRECTIONS if text.startswith(o, i))
            if op == "<<-":
                redir, strip_tabs = "heredoc", True
            elif op == "<<":
                redir, strip_tabs = "heredoc", False
            else:
                redir, redir_op = "file", op
            i += len(op)
        else:
            word.append(c)
            in_word = True
            i += 1
    end_command()
    commands.extend(s for s in stack if s)
    return commands


def _backtick_end(text, start):
    """Index of the backtick that closes the one at `start`, or the end of the text."""
    i = start + 1
    while i < len(text) and text[i] != "`":
        i += 2 if text[i] == "\\" else 1
    return min(i, len(text))


def _paren_end(text, start):
    """Index of the ) that closes a $( whose body starts at `start`, quotes skipped, or the end of the text."""
    depth, i = 1, start
    while i < len(text):
        c = text[i]
        if c in "'\"":
            j = text.find(c, i + 1)
            i = len(text) if j < 0 else j
        elif c == "\\":
            i += 1
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return len(text)


def _skip_heredoc(text, i, delim, strip_tabs):
    """Index just after the heredoc body that starts at `i` and ends at the line `delim`."""
    while i < len(text):
        j = text.find("\n", i)
        line = text[i : len(text) if j < 0 else j]
        i = len(text) if j < 0 else j + 1
        if (line.lstrip("\t") if strip_tabs else line) == delim:
            break
    return i


def check_command(words, depth=0):
    """Return (word, words) when this simple command runs python, looking through wrappers and shell strings."""
    i, n = 0, len(words)
    while i < n:
        w = words[i]
        base = w.rsplit("/", 1)[-1]
        if ASSIGNMENT.match(w) or w in RESERVED:
            i += 1
        elif base in WRAPPERS:
            i += 1
            takes_arg = WRAPPERS[base]
            while i < n and words[i].startswith("-") and words[i] != "-":
                opt = words[i]
                i += 1
                if base == "command" and opt in ("-v", "-V"):
                    return None  # a lookup, not a run
                if opt == "--":
                    break
                if opt in takes_arg and i < n:
                    if opt == "-S" and depth < DEPTH:
                        hit = find_python(words[i], depth + 1)
                        if hit:
                            return hit
                    i += 1
            if base == "timeout":
                i += 1  # the duration
        else:
            if PYTHON_WORD.fullmatch(base):
                return w, words
            rest = words[i + 1 :]
            if depth >= DEPTH:
                return None
            if base in SHELLS:
                j = 0
                while (
                    j < len(rest) and rest[j].startswith(("-", "+")) and rest[j] != "--"
                ):
                    a = rest[j]
                    if a in ("-o", "+o", "-O", "+O"):
                        j += 2  # an option with its own argument, as in -o pipefail
                    elif a.startswith("-") and not a.startswith("--") and "c" in a[1:]:
                        return (
                            find_python(rest[j + 1], depth + 1)
                            if j + 1 < len(rest)
                            else None
                        )
                    else:
                        j += 1
            elif base == "eval":
                return find_python(" ".join(rest), depth + 1)
            elif base == "find":
                for j, a in enumerate(rest):
                    if a in ("-exec", "-execdir", "-ok", "-okdir"):
                        sub = []
                        for b in rest[j + 1 :]:
                            if b in (";", "+"):
                                break
                            sub.append(b)
                        hit = check_command(sub, depth + 1)
                        if hit:
                            return hit
            return None
    return None


def find_python(text, depth=0):
    """Return (word, words) for the first simple command in `text` that runs python, else None."""
    for words in split_commands(text, depth):
        hit = check_command(words, depth)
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
        hit = find_python(command)
        if hit is None:
            return 0
        word, words = hit
        part = " ".join(words)
        if len(part) > 160:
            part = part[:157] + "..."
        sys.stderr.write(
            f"{MESSAGE}\nRefused word: {word.rsplit('/', 1)[-1]}\nIn this part of the command: {part}\n"
        )
    except Exception:  # noqa: BLE001 - fail open: a broken guard must not block work
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
