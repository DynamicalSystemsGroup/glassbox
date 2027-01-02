"""No test waits a fixed time without the wait being named and given a reason (S0/WP24-R9 (a), the light form).

The scan reads every Python file under `org/tools/tests` and `org/tools/scheduled/tests` and finds each line that calls a
sleep with a number written in it (also inside the source text of a child script a test starts). Each finding must be
listed in `fixed_waits_allowed.json` beside this file, with the file (relative to `org/tools`), the call as written, how
many such sites the file has (`count`) and the reason they are legitimate. A site not listed, or more sites than counted,
fails the test with the file and line; a listed wait that is no longer there fails too, so the list cannot rot. A scan
that finds no Python file in one of its roots fails (a root that moved would otherwise pass for nothing). A test that
needs to wait for an event uses `wait_for(predicate, timeout, every)` (`org/tools/tests/wp22/queuehelpers.py`).

KNOWN LIMITS. This is a text scan for a literal number, so R9 (a)'s "inside wait_for or listed" is met for literal waits
only. It does not see a sleep whose argument is a variable or an expression (`time.sleep(every)`, `time.sleep(hold)`),
`Event().wait(N)`, `Popen().wait(N)`, or a shell `sleep N` inside a string (the stub `exec sleep 30` of the scheduled
conftest); a wait of those kinds is not reported and is not in the list.
"""

import json
import re
from collections import Counter
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
TESTS = HERE.parent
TOOLS = TESTS.parent  # the files are named relative to org/tools, so two conftest.py files cannot share a key
SCHEDULED_TESTS = TOOLS / "scheduled" / "tests"
ROOTS = (TESTS, SCHEDULED_TESTS)
ALLOWED = HERE / "fixed_waits_allowed.json"

# a sleep call with a number in it, `.5` and `3.` included; `\bsleep\(` also matches `time.sleep(` and `clock.sleep(`
FIXED = re.compile(r"\bsleep\(\s*(?:[0-9][0-9._]*|\.[0-9][0-9_]*)\s*\)")


def find_fixed_waits(roots, base, walked=None):
    """Every (file relative to `base`, line number, call as written) in the roots; a root with no .py file is an error.

    If `walked` is a dict, it is filled with the number of Python files read under each root."""
    found = []
    for root in roots:
        files = sorted(root.rglob("*.py"))
        assert files, (
            f"the scan found no Python file under {root}: the root moved or is empty"
        )
        if walked is not None:
            walked[root] = len(files)
        for path in files:
            rel = path.relative_to(base).as_posix()
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if line.lstrip().startswith("#"):
                    continue
                for m in FIXED.finditer(line):
                    found.append((rel, n, re.sub(r"\s+", "", m.group(0))))
    return found


def load_allowed(path=ALLOWED):
    entries = json.loads(path.read_text(encoding="utf-8"))
    allowed = {}
    for e in entries:
        assert e.get("reason", "").strip(), f"an allowed wait has no reason: {e}"
        assert type(e.get("count")) is int and e["count"] >= 1, (
            f"an allowed wait has no count (a whole number of at least 1): {e}"
        )
        key = (e["file"], e["call"])
        assert key not in allowed, f"an allowed wait is listed twice: {key}"
        allowed[key] = e["count"]
    return allowed


def unlisted(found, allowed):
    """The sites beyond what the list counts: all of an unlisted call, the later ones of a call listed fewer times."""
    seen = Counter()
    extra = []
    for f, n, call in found:
        seen[(f, call)] += 1
        if seen[(f, call)] > allowed.get((f, call), 0):
            extra.append((f, n, call))
    return extra


def stale(found, allowed):
    have = Counter((f, call) for f, _n, call in found)
    return sorted(k for k, count in allowed.items() if have[k] < count)


def test_every_fixed_wait_in_the_tests_is_named_with_a_reason():
    """A pass certifies: each fixed-number sleep in the test trees is listed, with a reason and a count, in the allow-list."""
    bad = unlisted(find_fixed_waits(ROOTS, TOOLS), load_allowed())
    assert not bad, (
        "fixed waits with no entry (or beyond the count) in fixed_waits_allowed.json (use wait_for, or list with a reason):\n"
        + "\n".join(f"  {f}:{n}: {call}" for f, n, call in bad)
    )


def test_every_allowed_wait_still_exists():
    """A pass certifies: the allow-list counts no wait that is missing from the tree (no stale entry hides a future one)."""
    gone = stale(find_fixed_waits(ROOTS, TOOLS), load_allowed())
    assert not gone, (
        f"allowed waits that are no longer in the tests (or fewer than counted): {gone}"
    )


def plant(root, name, *lines):
    """A scratch test file whose body has the given waits; the word is built in parts so this file has none itself."""
    root.mkdir(parents=True, exist_ok=True)
    body = "".join("    time.sle" + f"ep({a})\n" for a in lines)
    (root / name).write_text(
        f"import time\n\n\ndef test_x():\n{body}", encoding="utf-8"
    )


@pytest.mark.parametrize("arg", ["1", "0.5", ".5", "3."])
def test_a_planted_fixed_wait_is_found_with_its_file_and_line(arg, tmp_path):
    """A pass certifies: the scan turns red on a bare fixed wait, whatever the number's spelling, and names file and line."""
    root = tmp_path / "tests"
    plant(root, "test_planted.py", arg)
    bad = unlisted(find_fixed_waits([root], tmp_path), load_allowed())
    assert bad == [("tests/test_planted.py", 5, "sle" + f"ep({arg})")], bad


def test_a_second_site_of_an_allowed_call_in_the_same_file_is_found(tmp_path):
    """A pass certifies: a listed call's extra site in the same file turns the scan red, and the extra one is named."""
    root = tmp_path / "tests"
    src = (TESTS / "wp22" / "test_wp22_drain.py").read_text(encoding="utf-8")
    assert len(FIXED.findall(src)) == 1, (
        "the premise: the drain test has one fixed wait, listed once"
    )
    (root / "wp22").mkdir(parents=True)
    extra = "\n\ndef test_extra():\n    __import__('time')." + "sle" + "ep(60)\n"
    (root / "wp22" / "test_wp22_drain.py").write_text(src + extra, encoding="utf-8")
    found = find_fixed_waits([root], tmp_path)
    bad = unlisted(found, {("tests/wp22/test_wp22_drain.py", "sle" + "ep(60)"): 1})
    assert len(bad) == 1 and bad[0][0] == "tests/wp22/test_wp22_drain.py", bad
    assert bad[0][1] > len(src.splitlines()), "the extra site is the later one"


def test_a_site_fewer_than_counted_is_stale(tmp_path):
    """A pass certifies: an entry that counts more sites than the tree has is reported as stale."""
    root = tmp_path / "tests"
    plant(root, "test_one.py", "60")
    found = find_fixed_waits([root], tmp_path)
    assert stale(found, {("tests/test_one.py", "sle" + "ep(60)"): 2}) == [
        ("tests/test_one.py", "sle" + "ep(60)")
    ]


def test_the_two_conftest_files_have_different_keys():
    """A pass certifies: files of the same name in the two roots are named apart."""
    names = {
        p.relative_to(TOOLS).as_posix()
        for root in ROOTS
        for p in root.rglob("conftest.py")
    }
    assert {"tests/conftest.py", "scheduled/tests/conftest.py"} <= names


def test_a_root_with_no_python_file_fails_the_scan(tmp_path):
    """A pass certifies: a root that is empty or missing turns the scan red instead of passing for nothing."""
    empty = tmp_path / "empty"
    empty.mkdir()
    for bad_root in (empty, tmp_path / "missing"):
        for roots in (
            [bad_root, TESTS],
            [TESTS, bad_root],
            [SCHEDULED_TESTS, bad_root],
        ):
            with pytest.raises(AssertionError, match="found no Python file"):
                find_fixed_waits(roots, TOOLS)


def test_the_real_scan_walks_files_of_both_real_roots():
    """A pass certifies: the real scan read at least one Python file under each of its two roots."""
    walked = {}
    find_fixed_waits(ROOTS, TOOLS, walked)
    assert set(walked) == set(ROOTS) and all(n >= 1 for n in walked.values()), walked


@pytest.mark.parametrize(
    "count", ["missing", 0, -1, "3", 1.0, True, None], ids=lambda c: f"count-{c!r}"
)
def test_an_allowed_wait_without_a_whole_positive_count_is_refused(count, tmp_path):
    """A pass certifies: an allow-list entry whose count is missing, zero, negative or not a whole number is refused."""
    entry = {"file": "tests/x.py", "call": "sle" + "ep(1)", "reason": "a reason"}
    if count != "missing":
        entry["count"] = count
    path = tmp_path / "allowed.json"
    path.write_text(json.dumps([entry]), encoding="utf-8")
    with pytest.raises(AssertionError, match="no count"):
        load_allowed(path)


def test_an_allowed_wait_with_a_count_is_read(tmp_path):
    """A pass certifies: a well-formed entry is read with its count as written."""
    entry = {"file": "tests/x.py", "call": "sle" + "ep(1)", "reason": "r", "count": 2}
    path = tmp_path / "allowed.json"
    path.write_text(json.dumps([entry]), encoding="utf-8")
    assert load_allowed(path) == {("tests/x.py", "sle" + "ep(1)"): 2}
