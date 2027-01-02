"""Helpers for the S0/WP24 tests: a throwaway repository with a bare origin, unit branches and stub checks.

The gate runs as a subprocess on the throwaway repository with `--checks-file` naming stub checks. The real repository
and its merge lock are never touched. `GLASSBOX_SPOOL_DIR` is pointed at a fresh place by the suite's conftest, and the
drain finds no `watchdog.py` in the throwaway tree, so nothing outside the temporary directory is written.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
TOOLS = ROOT / "org" / "tools"
for extra in (TOOLS, TOOLS / "tests" / "wp2b", TOOLS / "tests" / "wp22"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

import merge_gate as mg  # noqa: F401 - the module under test, for the test files
from queuehelpers import wait_for  # noqa: F401 - the suite's wait on an event (S0/WP22)
from wp2bhelpers import Result, clean_env, dead_pid, git, plant_lock  # noqa: F401

MG = TOOLS / "merge_gate.py"
MSG = "S0/WP24-U2: test the gate's environment"

# Every stub check runs this: it writes one JSON line about the process it is in, to the file named by argv[1].
ENVDUMP = """\
import json
import os
import subprocess
import sys

g = subprocess.run(
    ["git", "config", "--global", "--get", "user.name"], capture_output=True, text=True
)
home = os.environ.get("HOME")
doc = {
    "name": sys.argv[2],
    "env": dict(os.environ),
    "cwd": os.getcwd(),
    "home_listing": sorted(os.listdir(home)) if home and os.path.isdir(home) else None,
    "global_user_name": g.stdout.strip(),
}
with open(sys.argv[1], "a") as f:
    f.write(json.dumps(doc) + "\\n")
"""


class Gate:
    """A bare origin, a clone on `dev`, and the means to run the gate in it."""

    def __init__(self, base):
        self.base = Path(base)
        self.origin = self.base / "origin.git"
        self.work = self.base / "work"
        self.log = self.base / "checks.log"
        self.log.write_text("", encoding="utf-8")
        self.dump = self.base / "envdump.jsonl"
        (self.base / "envdump.py").write_text(ENVDUMP, encoding="utf-8")
        subprocess.run(
            ["git", "init", "-q", "--bare", "-b", "dev", str(self.origin)],
            check=True,
            env=clean_env(),
        )
        self.work.mkdir()
        git(self.work, "init", "-q", "-b", "dev")
        git(self.work, "config", "user.name", "t")
        git(self.work, "config", "user.email", "t@example.invalid")
        git(self.work, "config", "commit.gpgsign", "false")
        (self.work / "README").write_text("planted\n", encoding="utf-8")
        git(self.work, "add", "-A")
        git(self.work, "commit", "-q", "-m", "base")
        git(self.work, "remote", "add", "origin", str(self.origin))
        git(self.work, "push", "-q", "-u", "origin", "dev")

    @property
    def repo(self):
        from wp2bhelpers import Repo

        return Repo(self.work, self.work, self.work, self.work / ".git")

    @property
    def lock_file(self):
        return self.work / ".git" / "glassbox-merge.lock"

    def branch(self, name, files):
        git(self.work, "checkout", "-q", "-b", name, "dev")
        for f, text in files.items():
            p = self.work / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        git(self.work, "add", "-A")
        git(self.work, "commit", "-q", "-m", f"work on {name}")
        git(self.work, "checkout", "-q", "dev")

    def origin_dev(self):
        return git(self.origin, "rev-parse", "dev")

    def stub(self, name, code=0, say=""):
        """A check that logs its name, prints `say` and exits `code`."""
        src = (
            "import sys; open(sys.argv[1], 'a').write(sys.argv[2] + '\\n'); "
            "print(sys.argv[3]); sys.exit(int(sys.argv[4]))"
        )
        return {
            "name": name,
            "argv": [sys.executable, "-c", src, str(self.log), name, say, str(code)],
        }

    def envdump(self, name="envdump"):
        return {
            "name": name,
            "argv": [
                sys.executable,
                str(self.base / "envdump.py"),
                str(self.dump),
                name,
            ],
        }

    def script(self, name, source, *args):
        """A check that runs `source` (python, with the repository as cwd) with `args` as argv[1:]."""
        return {"name": name, "argv": [sys.executable, "-c", source, *map(str, args)]}

    def write_checks(self, checks):
        p = self.base / "checks.json"
        p.write_text(json.dumps(checks), encoding="utf-8")
        return p

    def logged(self):
        return self.log.read_text(encoding="utf-8").split()

    def dumped(self):
        if not self.dump.exists():
            return []
        return [
            json.loads(line)
            for line in self.dump.read_text(encoding="utf-8").splitlines()
        ]

    def run(self, checks, *branches, extra=(), env=None, timeout=120, message=MSG):
        path = self.write_checks(checks)
        return self.raw(
            "--checks-file",
            str(path),
            "--message",
            message,
            *extra,
            *branches,
            env=env,
            timeout=timeout,
        )

    def raw(self, *argv, env=None, timeout=120):
        r = subprocess.run(
            [sys.executable, str(MG), *argv],
            cwd=str(self.work),
            env=clean_env() if env is None else env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return Result(r.returncode, r.stdout, r.stderr)
