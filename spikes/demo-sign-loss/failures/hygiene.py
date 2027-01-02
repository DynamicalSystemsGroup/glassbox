"""THROWAWAY SPIKE (S0/WP23-U8): `run.sh hygiene` (R20). The package stays inside its zone and the rules of the repository.

Checks (each prints PASS or FAIL; exit 0 only if every one passes):
  1. diff scope. `git diff --name-only 119cbdb^..HEAD` also lists every path that arrived from main through the branch's merge of
     origin/main, so it cannot be read as "what this branch changed". The paths are therefore taken commit by commit along the
     FIRST PARENTS from 119cbdb^ to HEAD: a one-parent commit by its own diff; a merge commit by its COMBINED diff (`git diff-tree -c`),
     which lists only what differs from every parent (the merge's own resolution), so what main brought is excluded and a file
     smuggled into a merge is not. Every merge's second parent must be an ancestor of origin/main (a clean merge of a side branch
     has an empty combined diff and equals its own second parent, so only this finds it). The exclusion is then cross-checked: outside the zone, HEAD must equal the merge's second parent
     (the main side) byte for byte (`git diff --name-only <second parent> HEAD -- . ':(exclude)<zone>'` is empty). All of the branch's
     own paths must be under spikes/demo-sign-loss/, none under src/, and so must every modified or untracked path in the working tree.
  2. no file over 1 MB, and no .ndjson or .gz (R1), among the files git lists under the zone.
  3. no secret, host path, personal name, email address or AI-attribution line in a file under the zone (line and kind only are printed).
  4. no container of this spike left (any state; the spike names every container `glassbox-wp23-*` and runs it `--rm`); every image and
     volume named `glassbox*` is an excepted one: the image `glassbox-skeleton` and the volume `glassbox-skeleton-mathlib`, both made
     before this package and only ever used (the volume read-only). They are listed.
  5. every `docker run` in the spike's scripts carries `--rm` and a `glassbox-` name; no script creates a volume, network, image or
     container under another name or pulls anything.
  6. no scratch left: no `.glassbox-failures-*` directory, no `failures/.build`, `lean/.planted.*`, `reconstruct/.build/stage-*`.
"""

from __future__ import annotations

import os
import pathlib
import re
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[3]
START = "119cbdb^"
MAIN_REF = "origin/main"
# the checker and its own tests hold planted docker commands as data, so the static docker check does not read them
SELF_TESTING = ("spikes/demo-sign-loss/failures/hygiene.py", "spikes/demo-sign-loss/tests/test_hygiene.py")
ZONE = "spikes/demo-sign-loss/"
EXCEPTIONS = {"images": ("glassbox-skeleton",), "volumes": ("glassbox-skeleton-mathlib",)}
MAX_BYTES = 1024 * 1024


class HygieneError(Exception):
    """A check could not be made (not the same as a check that found something)."""


def _git(repo, *args, check=True) -> str:
    proc = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=False)
    if check and proc.returncode != 0:
        raise HygieneError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout


def _lines(text: str) -> list[str]:
    return [ln for ln in text.splitlines() if ln]


def _in_zone(path: str, zone: str) -> bool:
    return path.startswith(zone.rstrip("/") + "/")  # `spikes/demo-sign-loss-x/...` is not inside `spikes/demo-sign-loss`


def _is_ancestor(repo, commit, ref) -> bool:
    proc = subprocess.run(["git", "merge-base", "--is-ancestor", commit, ref], cwd=repo, capture_output=True, text=True, check=False)
    if proc.returncode not in (0, 1):
        raise HygieneError(f"git merge-base --is-ancestor {commit} {ref} failed: {proc.stderr.strip()}")
    return proc.returncode == 0


def scope_problems(got: dict) -> list[str]:
    """What the scope result says is wrong, one line each (empty when nothing is)."""
    problems = []
    if got["outside_zone"]:
        problems.append("branch paths outside the zone: " + ", ".join(got["outside_zone"][:10]))
    if got["foreign_merges"]:
        problems.append("a merge whose second parent is not in main: " + ", ".join(f"{m['merge'][:7]} (second parent {m['second_parent'][:7]})" for m in got["foreign_merges"]))
    if got["outside_incoming"]:
        problems.append("outside the zone, HEAD differs from the main side: " + ", ".join(got["outside_incoming"][:10]))
    if got["src_paths"] or any(p.startswith("src/") for p in got["outside_incoming"]):
        problems.append("a src/ path: " + ", ".join(got["src_paths"][:10]))
    if got["worktree_outside_zone"]:
        problems.append("working-tree paths outside the zone: " + ", ".join(got["worktree_outside_zone"][:10]))
    return problems


def scope(repo, start, zone=ZONE, head="HEAD", main_ref="origin/main") -> dict:
    """The branch's own paths (first parents, merges by combined diff), what each merge brought, and the cross-checks.

    Every merge's second parent must be an ancestor of `main_ref`: a clean merge of a side branch has an empty combined diff, and
    HEAD equals its second parent outside the zone, so without this the two checks would pass a merged side branch carrying src/.
    """
    repo = pathlib.Path(repo)
    try:
        _git(repo, "rev-parse", "--verify", "--quiet", f"{main_ref}^{{commit}}")
    except HygieneError as err:
        raise HygieneError(f"the main ref {main_ref!r} does not resolve: {err}") from err
    try:
        base = _git(repo, "rev-parse", "--verify", "--quiet", f"{start}^{{commit}}").strip()
    except HygieneError as err:
        raise HygieneError(f"the start commit {start!r} does not resolve: {err}") from err
    if not base:
        raise HygieneError(f"the start commit {start!r} does not resolve")
    commits = _lines(_git(repo, "rev-list", "--first-parent", "--reverse", f"{base}..{head}"))
    own: set[str] = set()
    merges = []
    for sha in commits:
        parents = _git(repo, "rev-list", "--parents", "-n", "1", sha).split()[1:]
        if len(parents) <= 1:
            own.update(_lines(_git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "--root", sha)))
            continue
        own.update(_lines(_git(repo, "diff-tree", "-c", "--no-commit-id", "--name-only", "-r", sha)))
        incoming = sorted(_lines(_git(repo, "diff", "--name-only", parents[0], sha)))
        in_main = all(_is_ancestor(repo, p, main_ref) for p in parents[1:])
        merges.append({"merge": sha, "first_parent": parents[0], "second_parent": parents[1], "incoming_paths": incoming, "in_main": in_main})
    branch_paths = sorted(own)
    cross_base = merges[-1]["second_parent"] if merges else base
    outside_incoming = sorted(_lines(_git(repo, "diff", "--name-only", cross_base, head, "--", ".", f":(exclude){zone.rstrip('/')}")))
    status = _git(repo, "status", "--porcelain=v1", "-z", "--untracked-files=all")
    worktree: set[str] = set()
    fields = status.split("\0")
    i = 0
    while i < len(fields):
        entry = fields[i]
        i += 1
        if len(entry) < 4:
            continue
        code, path = entry[:2], entry[3:]
        worktree.add(path)
        if "R" in code or "C" in code:  # a rename or copy carries its source as the next NUL field
            if i < len(fields) and fields[i]:
                worktree.add(fields[i])
            i += 1
    return {
        "start": base,
        "commits": len(commits),
        "branch_paths": branch_paths,
        "outside_zone": [p for p in branch_paths if not _in_zone(p, zone)],
        "src_paths": [p for p in branch_paths if p == "src" or p.startswith("src/")],
        "merges": merges,
        "foreign_merges": [m for m in merges if not m["in_main"]],
        "outside_incoming": outside_incoming,
        "worktree_paths": sorted(worktree),
        "worktree_outside_zone": sorted(p for p in worktree if not _in_zone(p, zone)),
    }


def zone_files(repo, zone=ZONE) -> list[str]:
    """Files git lists under the zone: tracked and untracked, not ignored, and still present."""
    repo = pathlib.Path(repo)
    names = _lines(_git(repo, "ls-files", "-co", "--exclude-standard", "--", zone))
    return sorted(n for n in set(names) if os.path.lexists(repo / n))


# ---- scanners ------------------------------------------------------------------------------------------------------------------

_PATTERNS = (
    (
        "host path",
        re.compile(
            r"/Users/[A-Za-z0-9._-]+|/private/[A-Za-z]|/home/[A-Za-z0-9._-]+/|/var/folders/[A-Za-z0-9_]{2}"
            r"|(?i:\b[a-z]:[\\/]users[\\/])|(?<![\w.$}-])/ro" r"ot/"  # split: this file must not match its own scanner
        ),
    ),
    (
        "secret",
        re.compile(
            r"AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}|xox[baprs]-[A-Za-z0-9-]{10,}|sk-[A-Za-z0-9]{20,}"
            r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
            # an assignment of a literal: a quoted string, or an unquoted token with a digit in it (`secret = tmp_path / ...` is code, not a secret)
            r"|(?i:\b(?:password|passwd|api[_-]?key|secret|token)\b\s*[:=]\s*(?:['\"][^\s'\"]{4,}|(?=[^\s'\"]*\d)[^\s'\"]{6,}))"
            # env style `KEY=value` or `key: value`: the key names a secret, the value is ONE unquoted token of 12 or more characters that ends
            # the line (or a comment): a value with spaces, operators, attribute access or a call is code, not a secret
            r"|(?i:(?<![\w.])[a-z0-9_.-]*(?:secret|token|password|passwd|api[_-]?key)\s*[:=]\s*[A-Za-z0-9_-]{12,}(?=\s*(?:$|\#)))"
        ),
    ),
    ("personal name", re.compile("(?i)" + "zarg" + "ham")),
    ("email address", re.compile(r"\b[A-Za-z0-9._%+-]+@(?!example\.invalid\b)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}\b")),
    ("AI attribution", re.compile(r"(?i)co-authored-by\s*:|generated (?:with|by) (?:claude|chatgpt|an? ai\b)|\bGenerated with\b")),
)


def scan_text(name: str, text: str) -> list[dict]:
    """Hits as {file, line, kind}. The matched text is never repeated, so a report cannot leak what it found."""
    hits = []
    for number, line in enumerate(text.splitlines(), 1):
        for kind, pattern in _PATTERNS:
            if pattern.search(line):
                hits.append({"file": name, "line": number, "kind": kind})
    return hits


def scan_commit_messages(repo, start, head="HEAD") -> list[dict]:
    """The same scanners over the messages of the branch's own commits (first parents from `start`; what main brought is not ours)."""
    repo = pathlib.Path(repo)
    base = _git(repo, "rev-parse", "--verify", "--quiet", f"{start}^{{commit}}").strip()
    hits = []
    for sha in _lines(_git(repo, "rev-list", "--first-parent", f"{base}..{head}")):
        message = _git(repo, "log", "-n", "1", "--format=%B", sha)
        hits.extend(scan_text(f"commit {sha[:7]}", message))
    return hits


def scan_files(root, files) -> list[dict]:
    root = pathlib.Path(root)
    hits = []
    for rel in files:
        path = root / rel
        if path.is_symlink():
            hits.append({"file": rel, "line": 0, "kind": "symlink in the tree"})
            continue
        if not path.is_file():
            continue
        data = path.read_bytes()
        if b"\x00" in data[:8192]:
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            continue
        hits.extend(scan_text(rel, text))
    return hits


# ---- docker ---------------------------------------------------------------------------------------------------------------------


def docker_problems(containers, images, volumes) -> list[str]:
    problems = []
    for name in containers:
        if name.startswith("glassbox-wp23-"):
            problems.append(f"container {name} exists (a container this spike created was not removed)")
    for image in images:
        repo = image.rsplit(":", 1)[0] if ":" in image.rsplit("/", 1)[-1] else image
        if repo.startswith("glassbox") and repo not in EXCEPTIONS["images"]:
            problems.append(f"image {image} is named glassbox but is not an excepted one {EXCEPTIONS['images']}")
    for volume in volumes:
        if volume.startswith("glassbox") and volume not in EXCEPTIONS["volumes"]:
            problems.append(f"volume {volume} is named glassbox but is not an excepted one {EXCEPTIONS['volumes']}")
    return problems


# A command, not prose or a quoted example: the two words (any options, any spacing), not directly after a quote or backtick and not
# on a comment line; or the Python list form (the two words as separate strings). Compose, in either spelling, is refused outright.
# A docker object is made or fetched by the volume-create verb and its like.
_RUN = re.compile(r"(?<![\w'\"`.-])docker\s+run\b|\"docker\",\s*\"run\"")
_COMPOSE = re.compile(r"(?<![\w'\"`.])docker(?:-compose|\s+compose)\b|\"docker-compose\"|\"docker\",\s*\"compose\"")


def _commented(text: str, offset: int) -> bool:
    start = text.rfind("\n", 0, offset) + 1
    return text[start:offset].lstrip().startswith("#")
_CREATE = re.compile(r"(?<![\w'\"`.])docker\s+(?:volume\s+create|network\s+create|build|tag|commit|create|import|load|pull)\b")


def static_docker_problems(texts: dict) -> list[str]:
    problems = []
    for name, text in sorted(texts.items()):
        has_name = "glassbox-" in text
        for m in _COMPOSE.finditer(text):
            if not _commented(text, m.start()):
                problems.append(f"{name}: docker compose near offset {m.start()} (a compose file creates containers, networks and volumes under other names)")
        starts = [m.start() for m in _RUN.finditer(text)]
        for m in _RUN.finditer(text):
            if _commented(text, m.start()):
                continue
            later = [s for s in starts if s > m.start()]
            window = text[m.start(): min([m.start() + 500] + later[:1])].split("\n\n", 1)[0]  # this command only, not the next one
            if not re.search(r"(?<![\w-])--rm\b", window):
                problems.append(f"{name}: a docker run without --rm near offset {m.start()}")
            found = re.search(r"--name(?:[\s\"',=]+)([^\s\"',]+)", window)
            if not found:
                problems.append(f"{name}: a docker run without --name near offset {m.start()}")
                continue
            value = found.group(1).strip("\"'")
            variable = value[:1] in ("$", "{") or value.isidentifier()
            if not (value.startswith("glassbox-") or (variable and has_name)):
                problems.append(f"{name}: a docker run named {value!r}, which is not a glassbox- name (or a variable in a file holding none)")
        for m in _CREATE.finditer(text):
            line_end = text.find("\n", m.start())
            statement = text[m.start(): line_end if line_end != -1 else len(text)]
            if "docker pull" in statement or "glassbox-" not in statement:
                problems.append(f"{name}: `{statement.strip()[:80]}` creates or fetches a docker object outside the glassbox- names")
    return problems


def _docker_list(*args) -> list[str]:
    proc = subprocess.run(["docker", *args], capture_output=True, text=True, check=False, timeout=60)
    if proc.returncode != 0:
        raise HygieneError(f"docker {' '.join(args)} failed (exit {proc.returncode}): {proc.stderr.strip()[-200:]}")
    return proc.stdout.split()


# ---- the run ---------------------------------------------------------------------------------------------------------------------


def _report(results, name, ok, detail=""):
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))


def main(argv=None, repo=None, start=None, main_ref=None) -> int:
    """The CLI. `repo`, `start` and `main_ref` default to this repository's; the tests pass a planted temporary repository."""
    results: list[bool] = []
    repo = pathlib.Path(repo) if repo is not None else REPO
    START_, MAIN_ = start or START, main_ref or MAIN_REF
    try:
        got = scope(repo, START_, main_ref=MAIN_)
    except HygieneError as err:
        _report(results, "diff scope", False, f"no result: {err}")
        got = None
    if got is not None:
        m = got["merges"]
        _report(results, f"diff scope: {len(got['branch_paths'])} paths over {got['commits']} commits ({START_}..HEAD, first parents), all under {ZONE}",
                not got["outside_zone"], ", ".join(got["outside_zone"][:10]))
        for item in m:
            print(f"     excluded: merge {item['merge'][:7]} brought {len(item['incoming_paths'])} main-side paths from {item['second_parent'][:7]} "
                  f"(a merge counts by its combined diff only, which is empty when it only merges)")
        _report(results, f"every merge's second parent is in {MAIN_} ({len(m)} merge(s))", not got["foreign_merges"],
                "; ".join(f"merge {x['merge'][:7]}, second parent {x['second_parent'][:7]}" for x in got["foreign_merges"]))
        _report(results, "merge cross-check: outside the zone, HEAD equals what the merge brought (the second parent)" if m else "merge cross-check: no merge, so outside the zone HEAD equals the start",
                not got["outside_incoming"], ", ".join(got["outside_incoming"][:10]))
        _report(results, "no src/ path among the branch's paths, and none differs from the main side", not got["src_paths"] and not any(p.startswith("src/") for p in got["outside_incoming"]),
                ", ".join(got["src_paths"][:10]))
        _report(results, f"working tree: {len(got['worktree_paths'])} modified or untracked paths, all under {ZONE}", not got["worktree_outside_zone"], ", ".join(got["worktree_outside_zone"][:10]))
    try:
        files = zone_files(repo)
    except HygieneError as err:
        files = []
        _report(results, "files under the spike", False, f"no result: {err}")
    big = [f for f in files if (repo / f).is_file() and (os.lstat(repo / f).st_size > MAX_BYTES)]
    bad_ext = [f for f in files if f.endswith((".ndjson", ".gz"))]
    _report(results, f"no file over 1 MB and no .ndjson or .gz among {len(files)} files", not big and not bad_ext, ", ".join(big + bad_ext))
    hits = scan_files(repo, files)
    _report(results, f"no secret, host path, personal name, email address or AI attribution in {len(files)} files", not hits,
            "; ".join(f"{h['file']}:{h['line']} {h['kind']}" for h in hits[:10]))
    try:
        msg_hits = scan_commit_messages(repo, START_)
        _report(results, "no secret, host path, personal name, email address or AI attribution in the commit messages of the range (first parents)", not msg_hits,
                "; ".join(f"{h['file']}:{h['line']} {h['kind']}" for h in msg_hits[:10]))
    except HygieneError as err:
        _report(results, "commit messages", False, f"no result: {err}")
    try:
        containers = _docker_list("ps", "-a", "--format", "{{.Names}}")
        images = _docker_list("images", "--format", "{{.Repository}}:{{.Tag}}")
        volumes = _docker_list("volume", "ls", "--format", "{{.Name}}")
        problems = docker_problems(containers, images, volumes)
        _report(results, "no container of this spike left; every glassbox image and volume is an excepted one", not problems, "; ".join(problems))
    except (HygieneError, subprocess.SubprocessError, OSError) as err:
        _report(results, "docker state", False, f"no result: {err}")
    print(f"     excepted and listed: image {EXCEPTIONS['images'][0]}, volume {EXCEPTIONS['volumes'][0]} (made before this package; the volume is only ever mounted read-only)")
    texts = {}
    for rel in files:
        if rel.endswith((".sh", ".py")) and (repo / rel).is_file() and rel not in SELF_TESTING:
            try:
                texts[rel] = (repo / rel).read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
    sp = static_docker_problems(texts)
    _report(results, f"every docker run in {len(texts)} scripts is --rm and named glassbox-; nothing is created under another name or pulled", not sp, "; ".join(sp[:6]))
    spike = repo / ZONE
    base = pathlib.Path(os.environ.get("FAILURES_TMP") or pathlib.Path.home())
    scratch = [str(p.relative_to(repo)) for pattern in ("failures/.build", "lean/.planted.*", "reconstruct/.build/stage-*", "audit/.trust-*", "audit/.review-*")
               for p in spike.glob(pattern)]
    scratch += [str(p) for p in base.glob(".glassbox-failures-*")]
    _report(results, "no scratch left (no .glassbox-failures-*, failures/.build, lean/.planted.*, reconstruct/.build/stage-*, audit/.trust-*, audit/.review-*)", not scratch, ", ".join(scratch[:6]))
    ok = all(results)
    print(f"\nhygiene: {sum(results)} of {len(results)} checks passed" + ("" if ok else "; FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
