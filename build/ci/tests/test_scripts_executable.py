"""Every script under build/ that the build documents tell a user to run is executable (S0/WP26-U6).

A pass certifies: each `build/.../name.sh` path written in build/README.md or build/pins.md exists, is a
regular file, carries the executable bit in the working tree AND in the git index (mode 100755), and the
scan found at least two such paths (so an empty scan cannot pass).
"""

import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DOCS = [ROOT / "build" / "README.md", ROOT / "build" / "pins.md"]
SCRIPT = re.compile(r"build/[A-Za-z0-9_./-]+\.sh")


def documented_scripts() -> list[str]:
    found: set[str] = set()
    for doc in DOCS:
        found.update(SCRIPT.findall(doc.read_text(encoding="utf-8")))
    return sorted(found)


def test_the_scan_finds_the_documented_scripts():
    assert len(documented_scripts()) >= 2, (
        "the scan of the build documents found fewer than two scripts"
    )


def test_every_documented_script_is_executable_on_disk():
    for rel in documented_scripts():
        path = ROOT / rel
        assert path.is_file(), f"{rel} is documented but missing"
        assert os.access(path, os.X_OK), f"{rel} is documented but not executable"


def test_every_documented_script_is_executable_in_the_git_index():
    for rel in documented_scripts():
        out = subprocess.run(
            ["git", "ls-files", "-s", "--", rel],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        assert out.startswith("100755 "), (
            f"{rel} is not mode 100755 in the index: {out!r}"
        )
