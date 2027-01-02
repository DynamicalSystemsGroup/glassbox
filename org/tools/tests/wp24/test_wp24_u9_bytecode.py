"""No test's result depends on the shell's bytecode setting (S0/WP24-R9 (b)).

A shell that sets `PYTHONDONTWRITEBYTECODE=1` hid a defect that CI showed. Each suite's `conftest.py` has an autouse fixture
that removes the variable from the test's environment, so a test process and the processes it starts do not have it. Each
test here copies one suite's `conftest.py` beside a probe test in a throwaway directory and runs pytest there with the
variable set in the caller's environment; the probe asserts that neither it nor a child it starts sees the variable.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
TESTS = HERE.parent
CONFTESTS = {
    "tests": TESTS / "conftest.py",
    "scheduled": TESTS.parent / "scheduled" / "tests" / "conftest.py",
}

PROBE = """\
import os
import subprocess
import sys

VAR = "PYTHONDONTWRITEBYTECODE"


def test_the_variable_is_absent_here_and_in_a_child():
    assert VAR not in os.environ
    child = subprocess.run(
        [sys.executable, "-c", f"import os, sys; sys.exit(int({VAR!r} in os.environ))"]
    )
    assert child.returncode == 0, "a process the test starts inherits the variable"
"""


@pytest.mark.parametrize("suite", sorted(CONFTESTS))
def test_the_suites_conftest_removes_the_bytecode_variable(suite, tmp_path):
    """A pass certifies: with the variable set in the caller's shell, a test and its child processes do not see it."""
    (tmp_path / "conftest.py").write_text(
        CONFTESTS[suite].read_text(encoding="utf-8"), encoding="utf-8"
    )
    (tmp_path / "test_probe.py").write_text(PROBE, encoding="utf-8")
    env = dict(os.environ) | {"PYTHONDONTWRITEBYTECODE": "1"}
    r = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            "test_probe.py",
        ],
        check=False,
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert r.returncode == 0 and "1 passed" in r.stdout, r.stdout + r.stderr
