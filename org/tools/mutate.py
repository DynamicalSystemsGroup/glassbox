"""Run a reviewer's mutants where the harness can allow them by name: `uv run --quiet org/tools/mutate.py`.

Mutation is how a reviewer shows a test guards what it claims: break the code one way, and the test must go red. Done by
hand, that means copying code to a scratch place and editing strings in a script, which the harness rightly treats as
suspect. This tool is the one reviewed way to do it, and `.claude/settings.json` allows its exact command (no arguments,
so no wildcard):

    UV_PYTHON_PREFERENCE=only-managed uv run --quiet org/tools/mutate.py

Run it from the worktree under review, after writing `.mutants/plan.json` there with the Write tool (`.mutants/` is
ignored):

    {"profile": "org" | "scheduled" | "project",  the environment: the org suite's, the scheduled suite's, or
                                               a named project's
     "project": "spikes/x",                   project profile only: a folder with its own pyproject.toml and
                                               uv.lock (e.g. a spike's), built --locked
     "tests": ["org/tools/tests/x", "-q"],    pytest's arguments (see below), run from the copy's top
     "mutants": [{"id": "m1", "path": "org/tools/x.py", "old": "a > 0", "new": "a >= 0"}],
     "timeout": 900}                           seconds per pytest run (optional, default 900)

A mutant is arbitrary code, so the allowance is safe only because every test run is confined: it runs under macOS's
sandbox-exec with no network and no write outside the run's own temporary directory, from a minimal environment. Where
there is no sandbox the tool refuses (exit 2); it never runs a mutant unconfined. The test environment is built by uv
before any mutant exists, outside the sandbox (uv needs its cache and the network); the runs then use its python
directly, so a test that itself starts uv fails in the sandbox and shows as a red baseline. That build is the one
unconfined step: it follows the commit's own dependency declarations (its pyproject and lock), exactly as any test run
of that commit does; the plan cannot change it. A mutant's path must reach its file through no symlink. pytest's arguments are
limited to -q -x -v, -k and -n with a value, and test paths inside the worktree.

It clones the worktree's committed HEAD (not its uncommitted edits) into a new temporary directory outside every
repository, runs the tests there unmutated (they must pass, or it stops with exit 2), then for each mutant replaces `old`
by `new` in `path` (which must hold `old` exactly once), runs the tests, and puts the file back. A mutant is `killed` when
the tests fail or time out, `survived` when they pass, `not-applied` when `old` is absent or not unique. It prints one
line per mutant, writes `.mutants/result.json` (the commit, and each mutant's status), removes the temporary directory,
and exits 0 when every mutant was killed, 1 otherwise, 2 on a bad plan or a red baseline. It writes nothing else in the
worktree. Standard library only.
"""

import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

PROFILES = ("org", "scheduled", "project")
PLAN_KEYS = {"profile", "project", "tests", "mutants", "timeout"}
MUTANT_KEYS = {"id", "path", "old", "new"}
DEFAULT_TIMEOUT = 900
FLAGS = {"-q", "-x", "-v"}
FLAGS_WITH_VALUE = {"-k", "-n"}
SANDBOX_EXEC = "/usr/bin/sandbox-exec"
# Every mutated run is confined. A mutant is arbitrary code, and this is what makes it safe to run one without a person
# approving it: no network of any kind (unix sockets included), no lookup of system services, no new launchd job, no
# launching apps or sending Apple Events, no exec of launchctl, osascript or open, no reading the credential folders,
# and no write anywhere but the run's own tmp directory (not the copy, which the unconfined tool writes mutants into).
CREDENTIALS = (
    ".ssh",
    ".config/gh",
    "Library/Keychains",
    ".aws",
    ".gnupg",
    ".netrc",
    ".docker",
    ".kube",
)
SANDBOX_PROFILE = """(version 1)
(allow default)
(deny network*)
(deny mach-lookup)
(deny lsopen)
(deny appleevent-send)
(deny job-creation)
(deny process-exec (literal "/bin/launchctl") (literal "/usr/bin/osascript") (literal "/usr/bin/open"))
(deny file-read* {credentials})
(deny file-write*)
(allow file-write* (subpath "{writable}") (literal "/dev/null") (literal "/dev/tty") (regex #"^/dev/fd/"))
"""


class PlanError(Exception):
    pass


def git(*args: str, cwd: Path) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, check=True
    ).stdout.strip()


def load_plan(root: Path) -> dict:
    path = root / ".mutants" / "plan.json"
    try:
        plan = json.loads(path.read_text())
    except FileNotFoundError:
        raise PlanError(f"no plan: write {path.relative_to(root)} first") from None
    except (OSError, ValueError) as e:
        raise PlanError(f"the plan is not readable JSON: {e}") from None
    if not isinstance(plan, dict) or set(plan) - PLAN_KEYS:
        raise PlanError(
            f"the plan must be an object with only the keys {sorted(PLAN_KEYS)}"
        )
    if plan.get("profile") not in PROFILES:
        raise PlanError(f"profile must be one of {sorted(PROFILES)}")
    project = check_project(root, plan)
    tests = plan.get("tests")
    if (
        not isinstance(tests, list)
        or not tests
        or not all(isinstance(t, str) and "\0" not in t for t in tests)
    ):
        raise PlanError(
            "tests must be a non-empty list of strings (pytest's arguments)"
        )
    check_tests(root, tests)
    timeout = plan.get("timeout", DEFAULT_TIMEOUT)
    if type(timeout) is not int or timeout < 1:
        raise PlanError("timeout must be a whole number of seconds, at least 1")
    mutants = plan.get("mutants")
    if not isinstance(mutants, list) or not mutants:
        raise PlanError("mutants must be a non-empty list")
    seen = set()
    for m in mutants:
        if (
            not isinstance(m, dict)
            or set(m) != MUTANT_KEYS
            or not all(isinstance(m[k], str) for k in MUTANT_KEYS)
        ):
            raise PlanError(
                f"each mutant must be an object of strings with exactly the keys {sorted(MUTANT_KEYS)}"
            )
        if not m["id"] or m["id"] in seen:
            raise PlanError(f"mutant id {m['id']!r} is empty or used twice")
        seen.add(m["id"])
        rel = PurePosixPath(m["path"])
        if (
            rel.is_absolute()
            or ".." in rel.parts
            or not m["path"]
            or not (root / rel).is_file()
            or not no_symlink_on_the_way(root, rel)
        ):
            raise PlanError(
                f"mutant {m['id']}: path {m['path']!r} must name a file inside the worktree, reached through no symlink"
            )
        if not m["old"]:
            raise PlanError(f"mutant {m['id']}: old must not be empty")
    return {
        "profile": plan["profile"],
        "project": project,
        "tests": tests,
        "mutants": mutants,
        "timeout": timeout,
    }


def check_project(root: Path, plan: dict) -> str | None:
    """The `project` profile names a folder of the worktree holding its own pyproject.toml and uv.lock; no other
    profile takes one."""
    if plan["profile"] != "project":
        if "project" in plan:
            raise PlanError("project is given only with the project profile")
        return None
    project = plan.get("project")
    if not isinstance(project, str) or not project:
        raise PlanError("the project profile needs project: a folder of the worktree")
    rel = PurePosixPath(project)
    if (
        rel.is_absolute()
        or ".." in rel.parts
        or rel == PurePosixPath(".")
        or not (root / rel).is_dir()
        or not no_symlink_on_the_way(root, rel)
        or not (root / rel / "pyproject.toml").is_file()
    ):
        raise PlanError(
            f"project {project!r} must be a folder inside the worktree, below its top, reached through no symlink,"
            " holding a pyproject.toml"
        )
    if not (root / rel / "uv.lock").is_file():
        raise PlanError(
            f"project {project!r} has no uv.lock: its environment is built --locked"
        )
    return str(rel)


def check_tests(root: Path, tests: list[str]) -> None:
    """pytest's arguments: the flags -q -x -v, -k and -n with a value, and test paths inside the worktree."""
    i = 0
    while i < len(tests):
        t = tests[i]
        if t in FLAGS:
            i += 1
            continue
        if t in FLAGS_WITH_VALUE:
            if i + 1 >= len(tests):
                raise PlanError(f"tests: {t} needs a value")
            i += 2
            continue
        rel = PurePosixPath(t.split("::", 1)[0])
        if (
            t.startswith(("-", "@"))
            or rel.is_absolute()
            or ".." in rel.parts
            or not (root / rel).exists()
        ):
            raise PlanError(
                f"tests: {t!r} is neither an allowed flag (-q -x -v -k -n) nor a test path in the worktree"
            )
        i += 1


def prepare(
    copy: Path, scratch: Path, profile: str, project: str | None = None
) -> Path:
    """Build the test environment before any mutant exists, outside the sandbox (uv needs its cache and the network);
    return its python. The mutated runs then use that python directly, inside the sandbox."""
    quiet = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if profile in ("org", "project"):
        env = {**os.environ, "UV_PYTHON_PREFERENCE": "only-managed"}
        where = ["--locked", "--project", str(copy / project)] if project else []
        out = subprocess.run(
            [
                "uv",
                "run",
                "--quiet",
                *where,
                "python",
                "-c",
                "import sys; print(sys.executable)",
            ],
            cwd=copy,
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        return Path(out.stdout.strip())
    env = {k: v for k, v in os.environ.items() if k != "UV_PYTHON_PREFERENCE"}
    venv = scratch / "venv"
    subprocess.run(
        ["uv", "venv", "--quiet", "--managed-python", str(venv)],
        env=env,
        check=True,
        **quiet,
    )
    subprocess.run(
        [
            "uv",
            "pip",
            "install",
            "--quiet",
            "--python",
            str(venv / "bin" / "python"),
            "pytest",
            "pyyaml",
            "jsonschema",
        ],
        env=env,
        check=True,
        **quiet,
    )
    return venv / "bin" / "python"


def run_tests(copy: Path, scratch: Path, python: Path, plan: dict) -> str:
    """'pass', 'fail' or 'timeout' for one sandboxed pytest run in the copy."""
    tmp = scratch / "tmp"
    tmp.mkdir(exist_ok=True)
    env = {
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        "HOME": os.environ.get("HOME", "/"),
        "TMPDIR": str(tmp),
        "LANG": "en_US.UTF-8",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    home = Path(env["HOME"]).resolve()
    profile = SANDBOX_PROFILE.format(
        writable=tmp,
        credentials=" ".join(f'(subpath "{home / c}")' for c in CREDENTIALS),
    )
    argv = [
        SANDBOX_EXEC,
        "-p",
        profile,
        str(python),
        "-m",
        "pytest",
        "-p",
        "no:cacheprovider",
        *plan["tests"],
    ]
    try:
        done = subprocess.run(
            argv,
            cwd=copy,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=plan["timeout"],
            check=False,
            start_new_session=True,
        )
    except subprocess.TimeoutExpired:
        return "timeout"
    return "pass" if done.returncode == 0 else "fail"


def no_symlink_on_the_way(top: Path, rel: PurePosixPath) -> bool:
    """True when `top/rel` resolves to exactly itself inside `top`: no component of it is a symlink."""
    top = top.resolve()
    target = top.joinpath(*rel.parts)
    return target.resolve() == target and target.is_relative_to(top)


def write_no_follow(target: Path, text: str) -> None:
    """Write a file of the copy without following a symlink (the sandbox cannot write the copy; this is the backstop)."""
    fd = os.open(target, os.O_WRONLY | os.O_TRUNC | os.O_NOFOLLOW)
    with os.fdopen(fd, "w") as f:
        f.write(text)


def clone(root: Path, into: Path) -> str:
    """Clone the worktree's committed HEAD into `into`; return the commit."""
    head = git("rev-parse", "HEAD", cwd=root)
    subprocess.run(
        [
            "git",
            "clone",
            "--quiet",
            "--no-local",
            "--no-checkout",
            str(root),
            str(into),
        ],
        check=True,
    )
    subprocess.run(
        ["git", "-C", str(into), "fetch", "--quiet", str(root), head], check=True
    )
    subprocess.run(
        ["git", "-C", str(into), "checkout", "--quiet", "--detach", head], check=True
    )
    return head


def mutate(root: Path) -> int:
    try:
        plan = load_plan(root)
    except PlanError as e:
        print(f"mutate: {e}", file=sys.stderr)
        return 2
    if sys.platform != "darwin" or not os.access(SANDBOX_EXEC, os.X_OK):
        print(
            f"mutate: no sandbox ({SANDBOX_EXEC}): mutants are never run unconfined",
            file=sys.stderr,
        )
        return 2
    scratch = Path(tempfile.mkdtemp(prefix="glassbox-mutate-")).resolve()
    if any(c in str(scratch) + str(Path.home()) for c in '"\\\n'):
        shutil.rmtree(scratch, ignore_errors=True)
        print(
            "mutate: the temporary directory's path cannot go in a sandbox profile",
            file=sys.stderr,
        )
        return 2

    def stop(signum, _frame):
        shutil.rmtree(scratch, ignore_errors=True)
        sys.exit(128 + signum)

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        copy = scratch / "repo"
        commit = clone(root, copy)
        python = prepare(copy, scratch, plan["profile"], plan["project"])
        if run_tests(copy, scratch, python, plan) != "pass":
            print(
                f"mutate: the baseline is red at {commit[:12]}: the tests must pass unmutated",
                file=sys.stderr,
            )
            return 2
        results = []
        for m in plan["mutants"]:
            target = copy / m["path"]
            if not no_symlink_on_the_way(copy, PurePosixPath(m["path"])):
                status = "not-applied"  # a path through a symlink is never written
                results.append({"id": m["id"], "status": status})
                print(f"{m['id']} {status}", flush=True)
                continue
            original = target.read_text()
            if original.count(m["old"]) != 1:
                status = "not-applied"
            else:
                write_no_follow(target, original.replace(m["old"], m["new"], 1))
                try:
                    status = (
                        "survived"
                        if run_tests(copy, scratch, python, plan) == "pass"
                        else "killed"
                    )
                finally:
                    write_no_follow(target, original)
            results.append({"id": m["id"], "status": status})
            print(f"{m['id']} {status}", flush=True)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    (root / ".mutants" / "result.json").write_text(
        json.dumps(
            {
                "commit": commit,
                "profile": plan["profile"],
                "tests": plan["tests"],
                "mutants": results,
            },
            indent=1,
        )
        + "\n"
    )
    killed = sum(r["status"] == "killed" for r in results)
    print(f"mutate: {killed} of {len(results)} killed at {commit[:12]}")
    return 0 if killed == len(results) else 1


def main() -> int:
    try:
        root = Path(git("rev-parse", "--show-toplevel", cwd=Path.cwd()))
    except subprocess.CalledProcessError:
        print("mutate: run it inside the worktree under review", file=sys.stderr)
        return 2
    return mutate(root)


if __name__ == "__main__":
    sys.exit(main())
