"""The image tests must not depend on how they are invoked (S0/WP26-U6).

They create Docker objects, and xdist workers are separate processes that each import the module. A pass certifies,
by reading the module (no Docker needed): every object name the tests create carries a per-process suffix (so two
workers never share a name), and each test takes a cross-process file lock (so two workers, or two invocations, never
run containers at the same time).
"""

import re
from pathlib import Path

TEXT = (
    Path(__file__).resolve().parents[2] / "image" / "tests" / "test_image_check.py"
).read_text()


def test_every_docker_object_name_carries_the_per_process_suffix():
    assert re.search(r"^RUN = .*getpid", TEXT, re.MULTILINE)
    names = re.findall(r"""["']?(glassbox-u6-[^"'\s]*)""", TEXT)
    # the docstring sentence names the family `glassbox-u6-*`; every other literal must be built with RUN
    # (the lock file's name is the one fixed name: it must be shared)
    literals = [
        n
        for n in names
        if not n.startswith("glassbox-u6-<pid>") and not n.endswith(".lock")
    ]
    for n in literals:
        assert "{RUN}" in n, n
    assert '"glassbox-u6-copy"' not in TEXT and '"glassbox-u6-cache"' not in TEXT


def test_every_test_holds_the_cross_process_lock():
    assert "fcntl.flock" in TEXT
    assert re.search(
        r"@pytest\.fixture\(autouse=True\)\s+def one_container_at_a_time", TEXT
    )
    assert "LOCK_EX" in TEXT
