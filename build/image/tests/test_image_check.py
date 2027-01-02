"""Tests of build/image/check.sh (S0/WP26-U6): the run-time properties of the product image.

Each property is shown red first: a fixture image that breaks exactly that property, or a run that relaxes exactly
one run flag, must make the check print `FAIL <name>` and exit 1; the good fixture must print `PASS <name>` for
every property and exit 0. The fixtures are built with no network from a local image (the skeleton's) and are
STAND-INS, not the product image: the product image needs a fetch that the chief engineer has not approved.

These tests need Docker, the local stand-in base image `glassbox-skeleton` and its cache volume
`glassbox-skeleton-mathlib`; without them every test is skipped, and CI (which has neither) skips them.
Every object they create is named `glassbox-u6-<pid>-*` and is removed at the end. They do not depend on how they are
invoked: the pid suffix keeps the names of two xdist workers (separate processes) apart, and a file lock in the system
temporary directory lets only one test (and one setup that copies the cache volume) run containers at a time, across
workers and across separate invocations. A worker that waits for the lock waits; nothing times out or deadlocks,
because no fixture takes the lock while a test holds it.
"""

import contextlib
import fcntl
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

CHECK = Path(__file__).resolve().parents[1] / "check.sh"
BASE = "glassbox-skeleton"
CACHE = "glassbox-skeleton-mathlib"
RUN = f"{os.getpid()}"
COPY = f"glassbox-u6-{RUN}-cache"
EMPTY = f"glassbox-u6-{RUN}-empty-cache"
LOCK = Path(tempfile.gettempdir()) / "glassbox-u6-image-tests.lock"
PROPERTIES = [
    "non-root",
    "no-network",
    "read-only-root",
    "cache-read-only",
    "toolchain-version",
    "no-python",
    "no-bwrap",
    "no-git",
    "no-tools-on-path",
    "no-packages",
    "mathlib-probe",
]

GOOD = """\
FROM glassbox-skeleton
RUN set -e; t=$(ls -d /opt/elan/toolchains/*); ln -s "$t" /opt/lean; \\
    dpkg --purge --force-depends git git-man; \\
    rm -rf /opt/cargo /opt/rustup /opt/repl /usr/local/bin/uv /usr/local/bin/uvx /usr/bin/git /usr/lib/git-core /usr/local/bin/rustup-init; \\
    useradd --uid 10001 --create-home glassbox
ENV PATH=/opt/lean/bin:/usr/local/bin:/usr/bin:/bin
USER glassbox
WORKDIR /work
"""


def stanza(package):
    """A dpkg status entry with no files: the package database lists the package, the filesystem does not."""
    return (
        "USER root\n"
        f"RUN printf 'Package: {package}\\nStatus: install ok installed\\nArchitecture: all\\nVersion: 1\\n"
        "Maintainer: x\\nDescription: x\\n\\n' >> /var/lib/dpkg/status\n"
        "USER glassbox\n"
    )


def fake(path):
    return f"USER root\nRUN printf '#!/bin/sh\\n' > {path} && chmod +x {path}\nUSER glassbox\n"


# variant name -> (lines added to GOOD, the properties that must fail and the only ones that may)
BAD = {
    "root": ("USER root\n", {"non-root"}),
    "python": (fake("/usr/local/bin/python3"), {"no-python", "no-tools-on-path"}),
    "uv": (fake("/usr/local/bin/uv"), {"no-python", "no-tools-on-path"}),
    "bwrap": (fake("/usr/bin/bwrap"), {"no-bwrap", "no-tools-on-path"}),
    "git": (fake("/usr/bin/git"), {"no-git", "no-tools-on-path"}),
    "python-package": (stanza("python3-minimal"), {"no-packages"}),
    "git-package": (stanza("git-core"), {"no-packages"}),
    "no-lean": (
        "USER root\nRUN rm /opt/lean\nUSER glassbox\n",
        {"toolchain-version"},
    ),
}

pytestmark = pytest.mark.skipif(shutil.which("docker") is None, reason="no docker")


def docker(*args, input=None, check=True):
    return subprocess.run(
        ["docker", *args],
        input=input,
        text=True,
        capture_output=True,
        check=check,
        timeout=600,
    )


@contextlib.contextmanager
def locked():
    with open(LOCK, "w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


@pytest.fixture(autouse=True)
def one_container_at_a_time():
    """Every test runs under the cross-process lock. (Session fixtures that run containers take it themselves, and
    are set up before this one, so the two never nest.)"""
    with locked():
        yield


@pytest.fixture(scope="session", autouse=True)
def prerequisites():
    if docker("image", "inspect", BASE, check=False).returncode != 0:
        pytest.skip(f"no local image {BASE}")
    if docker("volume", "inspect", CACHE, check=False).returncode != 0:
        pytest.skip(f"no local volume {CACHE}")


@pytest.fixture(scope="session")
def images(prerequisites, cache_volume):
    built = []

    def build(name, extra):
        tag = f"glassbox-u6-{RUN}-{name}"
        docker("build", "-q", "-t", tag, "-", input=GOOD + extra)
        built.append(tag)
        return tag

    yield build
    for tag in built:
        docker("rmi", tag, check=False)


@pytest.fixture(scope="session")
def empty_volume(prerequisites):
    docker("volume", "create", EMPTY)
    yield EMPTY
    docker("volume", "rm", EMPTY, check=False)


@pytest.fixture(scope="session")
def cache_volume(prerequisites):
    """A local copy of the skeleton's cache with the fill procedure's last step applied (chmod a+rX): the cache
    files are unpacked mode 0600, which a non-root user cannot read."""
    with locked():
        docker("volume", "create", COPY)
        docker(
            "run", "--rm", "--name", f"glassbox-u6-{RUN}-copy", "--network", "none",
            "-v", f"{CACHE}:/src:ro", "-v", f"{COPY}:/dst", BASE,
            "sh", "-c", "cp -a /src/. /dst/ && chmod -R a+rX /dst",
        )  # fmt: skip
    yield COPY
    docker("volume", "rm", COPY, check=False)


def run_check(image, volume=COPY, env=None):
    import os

    return subprocess.run(
        ["bash", str(CHECK), image, volume],
        check=False,
        text=True,
        capture_output=True,
        timeout=900,
        env={**os.environ, **(env or {})},
    )


def verdicts(out):
    result = {}
    for line in out.splitlines():
        head, _, rest = line.partition(" ")
        if head in ("PASS", "FAIL"):
            result[rest.split(":")[0].strip()] = head
    return result


def test_good_image_passes_every_property(images):
    tag = images("good", "")
    done = run_check(tag)
    print(done.stdout, done.stderr)
    assert done.returncode == 0
    assert verdicts(done.stdout) == {p: "PASS" for p in PROPERTIES}


@pytest.mark.parametrize("variant", sorted(BAD))
def test_a_wrong_image_fails_its_property(images, variant):
    extra, props = BAD[variant]
    tag = images(variant, extra)
    done = run_check(tag)
    print(done.stdout, done.stderr)
    assert done.returncode == 1
    seen = verdicts(done.stdout)
    failed = {p for p, v in seen.items() if v == "FAIL"}
    assert failed & props, seen
    assert failed <= props | {"mathlib-probe"}, seen


@pytest.mark.parametrize(
    "sabotage,prop",
    [
        ("network", "no-network"),
        ("rw-root", "read-only-root"),
        ("rw-cache", "cache-read-only"),
    ],
)
def test_a_relaxed_run_flag_fails_its_property(images, sabotage, prop):
    tag = images("good", "")
    done = run_check(tag, env={"GLASSBOX_CHECK_SABOTAGE": sabotage})
    print(done.stdout, done.stderr)
    assert done.returncode == 1
    assert verdicts(done.stdout)[prop] == "FAIL"


def test_an_empty_cache_fails_the_probe(images, empty_volume):
    tag = images("good", "")
    done = run_check(tag, volume=empty_volume)
    print(done.stdout, done.stderr)
    assert done.returncode == 1
    assert verdicts(done.stdout)["mathlib-probe"] == "FAIL"
