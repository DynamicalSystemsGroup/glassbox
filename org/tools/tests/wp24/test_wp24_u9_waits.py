"""No test waits a fixed time without the wait being named and given a reason (S0/WP24-R9 (a), the light form).

The scan reads every Python file under `org/tools/tests` and `org/tools/scheduled/tests` and finds each line that calls a
sleep with a number written in it (also inside the source text of a child script a test starts). A wait
computed from a variable (`time.sleep(every)` in the bounded polling helper `wait_for`, `time.sleep(hold)` of a lock hold)
is not a fixed wait and is not found. Each finding must be listed in `fixed_waits_allowed.json` beside this file, with the
file, the call as written, and the reason it is legitimate; a finding not listed fails the test with its file and line, and a
listed wait that no longer exists fails it too, so the list cannot rot. A test that needs to wait for an event uses
`wait_for(predicate, timeout, every)` (`org/tools/tests/wp22/queuehelpers.py`) instead.
"""

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
TESTS = HERE.parent
SCHEDULED_TESTS = TESTS.parent / "scheduled" / "tests"
ROOTS = (TESTS, SCHEDULED_TESTS)
ALLOWED = HERE / "fixed_waits_allowed.json"

# a sleep call with a number in it; `\bsleep\(` also matches `time.sleep(` and `clock.sleep(`
FIXED = re.compile(r"\bsleep\(\s*[0-9][0-9._]*\s*\)")


def find_fixed_waits(roots):
    """Every (file relative to its root's tests directory's parent, line number, call as written) in the roots."""
    found = []
    for root in roots:
        for path in sorted(root.rglob("*.py")):
            rel = path.relative_to(root.parent).as_posix()
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if line.lstrip().startswith("#"):
                    continue
                for m in FIXED.finditer(line):
                    found.append((rel, n, re.sub(r"\s+", "", m.group(0))))
    return found


def load_allowed():
    entries = json.loads(ALLOWED.read_text(encoding="utf-8"))
    for e in entries:
        assert e.get("reason", "").strip(), f"an allowed wait has no reason: {e}"
    return {(e["file"], e["call"]): e for e in entries}


def unlisted(found, allowed):
    return [f for f in found if (f[0], f[2]) not in allowed]


def test_every_fixed_wait_in_the_tests_is_named_with_a_reason():
    """A pass certifies: each fixed-number sleep in the test trees is listed, with a reason, in the allow-list."""
    bad = unlisted(find_fixed_waits(ROOTS), load_allowed())
    assert not bad, (
        "fixed waits with no entry in fixed_waits_allowed.json (use wait_for, or list with a reason):\n"
        + "\n".join(f"  {f}:{n}: {call}" for f, n, call in bad)
    )


def test_every_allowed_wait_still_exists():
    """A pass certifies: the allow-list names only waits that are in the tree (no stale entry hides a future one)."""
    present = {(f, call) for f, _n, call in find_fixed_waits(ROOTS)}
    stale = sorted(k for k in load_allowed() if k not in present)
    assert not stale, f"allowed waits that are no longer in the tests: {stale}"


def test_a_planted_fixed_wait_is_found_with_its_file_and_line(tmp_path):
    """A pass certifies: the scan turns red on a bare fixed wait, and names the file and the line."""
    root = tmp_path / "tests"
    root.mkdir()
    planted = root / "test_planted.py"
    call = (
        "time.sle" + "ep(1)"
    )  # written in two parts so this file does not itself contain the wait
    planted.write_text(
        f"import time\n\n\ndef test_x():\n    {call}\n", encoding="utf-8"
    )
    bad = unlisted(find_fixed_waits([root]), load_allowed())
    assert bad == [("tests/test_planted.py", 5, "sle" + "ep(1)")], bad
