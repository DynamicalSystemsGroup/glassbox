"""THROWAWAY SPIKE (S0/WP23-U5): `confirm.py`, the designated user's way to confirm a claim without writing Python.

    uv run --project spikes/demo-sign-loss python -I spikes/demo-sign-loss/intent/confirm.py --store <directory>

It is run by a person, at a terminal, and by nothing else: there is no run.sh target for it, no CI job, and its tests use a
temporary store. It offers no flag that skips the prompt and no way to read the words from a file. What it does:

- `--store` is required. There is no default store, and nothing here names the delivered one.
- The claim is derived from the current records (`choices.current_claim`), never from an argument.
- It shows the claim, the reflection id and version, the assumptions, the five statuses and the identity-check label.
- It refuses unless standard input is a terminal. Words are typed at the prompt (an empty line ends them); the identity is
  the `--identity` argument or what is typed at its prompt, never the environment, a login name or version-control settings.
- Nothing is written until the user types `yes`. The write is `store.confirm`, which writes through `safeio.write_new`
  (a new file, never a replacement).
- Any refusal prints the reason on standard error and exits non-zero.

The identity check compares the asserted identity with the configured role. It does not authenticate a person.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

_SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (_SPIKE, _SPIKE.joinpath("reflect")):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from intent import choices, labels, status, store  # noqa: E402


def _ask(stdin, stdout, prompt: str) -> str:
    stdout.write(prompt)
    stdout.flush()
    line = stdin.readline()
    if line == "":
        raise EOFError("standard input ended")
    return line.rstrip("\n")


def _show(claim: dict, statuses: list[dict], stdout) -> None:
    w = stdout.write
    w("Claim to confirm (derived from the current records)\n")
    w(f"  claim id:          {claim['claim_id']}\n  claim version:     {claim['claim_version']}\n")
    w(f"  reflection id:     {claim['reflection']['id']}\n  reflection version: {claim['reflection']['version']}\n")
    w(f"  expression:        {claim['expression']}\n  domain:            {claim['domain']}\n")
    w(f"  hypotheses:        {', '.join(claim['hypotheses']) or '(none)'}\n")
    w(f"  assumptions:       {', '.join(claim['assumptions']) or '(none)'}\n\nThe five statuses\n")
    for s in statuses:
        w(f"  {s['title']:<38} {s['state']}\n")
        if s.get("cause"):
            w(f"      cause: {s['cause']}\n")
    w(f"\nIdentity check: {labels.IDENTITY_CHECK}\n{labels.CONFIRM_ACTION}\n\n")


def run(argv, stdin, stdout, stderr) -> int:
    parser = argparse.ArgumentParser(prog="confirm.py", description="confirm the current claim (designated user only)", allow_abbrev=False)
    parser.add_argument("--store", required=True, help="the store directory to write to (required; there is no default)")
    parser.add_argument("--root", default=str(_SPIKE), help="the spike root whose records are shown (default: this spike)")
    parser.add_argument("--identity", default=None, help="the asserted identity; if absent it is typed at a prompt")
    args = parser.parse_args(argv)

    def refuse(reason: str) -> int:
        stderr.write(f"confirm: refused: {reason}\n")
        return 1

    if not stdin.isatty():
        return refuse("standard input is not a terminal; a confirmation is typed by the user, never piped or scripted")
    store_dir = pathlib.Path(args.store)
    paths = status.Paths.under(pathlib.Path(args.root).resolve(), store_dir)
    try:
        claim = choices.current_claim(paths, store_dir)
    except Exception as err:
        return refuse(f"the current claim cannot be derived from the records: {type(err).__name__}: {err}")
    statuses = status.compute_all(paths)
    _show(claim, statuses, stdout)
    try:
        identity = args.identity if args.identity is not None else _ask(stdin, stdout, "Your identity (the configured role): ")
        stdout.write("Type your own words confirming this claim, then an empty line:\n")
        lines = []
        while True:
            line = _ask(stdin, stdout, "> ")
            if line == "":
                break
            lines.append(line)
        words = "\n".join(lines)
        if not words.strip():
            return refuse("no words were typed")
        answer = _ask(stdin, stdout, "Type yes to write this confirmation to the store: ")
    except EOFError:
        return refuse("input ended before the confirmation was complete")
    if answer != "yes":
        return refuse("not confirmed by the user: nothing was written")
    shown = [f for s in statuses for f in s["evidence_files"]] + [claim["record"]]
    rels = [r for r in dict.fromkeys(shown) if (paths.root / r).is_file()]
    try:
        record = store.confirm(store_dir, paths, identity=identity, words=words, evidence=store.evidence_links(paths.root, rels))
    except store.ConfirmationRefused as err:
        return refuse(str(err))
    stdout.write(f"\nWritten: {store_dir / record['_file']}\nIdentity check: {labels.IDENTITY_CHECK}\n{labels.CONFIRM_ACTION}\n")
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:], sys.stdin, sys.stdout, sys.stderr))
