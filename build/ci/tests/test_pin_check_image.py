"""Tests of R7 of build/ci/pin_check.py (S0/WP26-U6): the product image definition's pins.

Each case plants one defect in a clean tree that has a good image definition (red: the checker must name the
file and the rule) and has a clean twin that differs by a near miss that is allowed (green: silence).
"""

import importlib.util
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_pin_check as base

SCRIPT = Path(__file__).resolve().parents[1] / "pin_check.py"
_spec = importlib.util.spec_from_file_location("pin_check_r7", SCRIPT)
pin_check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pin_check)

DF = "build/image/Dockerfile"
INST = "build/image/installers.txt"
HEX = "ab" * 32
DIGEST = "sha256:" + "cd" * 32

DOCKERFILE = f"""\
# comment: python, uv and git may be named in a comment
FROM debian:bookworm-slim@{DIGEST} AS base
FROM base AS toolchain
RUN apt-get install -y curl
FROM toolchain AS fill
RUN apt-get install -y git
FROM base AS product
RUN useradd --uid 10001 glassbox
COPY --from=toolchain /opt/lean /opt/lean
USER glassbox
"""
INSTALLERS = (
    f"# comment\nelan 4.5.0 aarch64 {HEX} https://example.org/elan-aarch64.tar.gz\n"
    f"elan 4.5.0 x86_64 {HEX} https://example.org/elan-x86_64.tar.gz\n"
)
MAN = "build/image/project/lake-manifest.json"
REV = "b1" * 20
MANIFEST = (
    '{"version": "1.3.0", "packages": [\n'
    f'  {{"name": "plausible", "rev": "{"c2" * 20}", "inputRev": "main"}},\n'
    f'  {{"name": "mathlib", "rev": "{REV}", "inputRev": "v4.37.0"}}\n'
    '], "name": "glassbox_cache"}\n'
)
PINS_MD = (
    base.BASE["build/pins.md"]
    + "| `build/image/Dockerfile` | base | by hand | 0 |\n| `build/image/installers.txt` | elan | by hand | 0 |\n"
    + f"| `build/image/project/lake-manifest.json` | Mathlib `{REV}` | by hand | 0 |\n"
)

GOOD = {
    **base.BASE,
    "build/pins.md": PINS_MD,
    DF: DOCKERFILE,
    INST: INSTALLERS,
    MAN: MANIFEST,
}

# (id, rule, file named in the finding, planted defect, clean twin)
CASES = [
    (
        "base-by-tag",
        "R7/image-digest",
        DF,
        base.edit(DF, f"@{DIGEST}", ""),
        base.edit(DF, "FROM base AS toolchain", "FROM   base   AS toolchain"),
    ),
    (
        "second-base-by-tag",
        "R7/image-digest",
        DF,
        base.edit(DF, "FROM base AS product", "FROM debian:bookworm-slim AS product"),
        base.edit(
            DF,
            "FROM base AS product",
            f"FROM debian:bookworm-slim@{DIGEST} AS product",
        ),
    ),
    (
        "ends-as-root",
        "R7/user",
        DF,
        base.edit(DF, "USER glassbox", "USER root"),
        base.edit(DF, "USER glassbox", "USER 10001:10001"),
    ),
    (
        "uid-zero",
        "R7/user",
        DF,
        base.edit(DF, "USER glassbox", "USER 0:0"),
        base.edit(DF, "USER glassbox", "USER 1000"),
    ),
    (
        "no-user",
        "R7/user",
        DF,
        base.edit(DF, "USER glassbox\n", ""),
        base.edit(DF, "USER glassbox", "USER glassbox\nWORKDIR /work"),
    ),
    (
        "python-installed",
        "R7/forbidden",
        DF,
        base.edit(DF, "install -y curl", "install -y curl python3"),
        base.edit(DF, "install -y curl", "install -y curl pythonic-name-is-not-python"),
    ),
    (
        "uv-copied",
        "R7/forbidden",
        DF,
        base.edit(
            DF,
            "COPY --from=toolchain /opt/lean",
            "COPY --from=toolchain /usr/local/bin/uv",
        ),
        base.edit(
            DF, "COPY --from=toolchain /opt/lean", "COPY --from=toolchain /opt/uvx-not"
        ),
    ),
    (
        "bwrap-installed",
        "R7/forbidden",
        DF,
        base.edit(DF, "install -y curl", "install -y curl bubblewrap"),
        base.edit(DF, "install -y curl", "install -y curl wrap"),
    ),
    (
        "git-in-shipped-stage",
        "R7/forbidden",
        DF,
        base.edit(DF, "RUN useradd --uid 10001 glassbox", "RUN apt-get install -y git"),
        base.edit(
            DF, "RUN useradd --uid 10001 glassbox", "RUN useradd --uid 10001 github"
        ),
    ),
    (
        "installer-hash-short",
        "R7/installer-hash",
        INST,
        base.edit(INST, f"aarch64 {HEX}", "aarch64 abab"),
        base.edit(INST, f"aarch64 {HEX}", f"aarch64 {'01' * 32}"),
    ),
    (
        "installer-url-not-https",
        "R7/installer-hash",
        INST,
        base.edit(
            INST, "https://example.org/elan-aarch64", "http://example.org/elan-aarch64"
        ),
        base.edit(
            INST, "https://example.org/elan-aarch64", "https://example.net/elan-aarch64"
        ),
    ),
    (
        "installer-line-without-hash",
        "R7/installer-hash",
        INST,
        base.edit(INST, f"elan 4.5.0 x86_64 {HEX} ", "elan 4.5.0 x86_64 "),
        base.edit(INST, "# comment", "# comment\n\n# another"),
    ),
    (
        "python3-minimal",
        "R7/forbidden",
        DF,
        base.edit(DF, "install -y curl", "install -y curl python3-minimal"),
        base.edit(DF, "install -y curl", "install -y curl pythonista"),
    ),
    (
        "python3-pip",
        "R7/forbidden",
        DF,
        base.edit(DF, "install -y curl", "install -y curl python3-pip"),
        base.edit(DF, "install -y curl", "install -y curl pip-free"),
    ),
    (
        "git-core",
        "R7/forbidden",
        DF,
        base.edit(
            DF, "RUN useradd --uid 10001 glassbox", "RUN apt-get install -y git-core"
        ),
        base.edit(
            DF,
            "RUN useradd --uid 10001 glassbox",
            "RUN apt-get install -y git-coreutils",
        ),
    ),
    (
        "git-inherited-from-the-fill-stage",
        "R7/forbidden",
        DF,
        base.edit(DF, "FROM base AS product", "FROM fill AS product"),
        base.edit(DF, "FROM base AS product", "FROM toolchain AS product"),
    ),
    (
        "git-inherited-through-two-stages",
        "R7/forbidden",
        DF,
        base.edit(DF, "FROM base AS product", "FROM fill AS mid\nFROM mid AS product"),
        base.edit(
            DF, "FROM base AS product", "FROM toolchain AS mid\nFROM mid AS product"
        ),
    ),
    (
        "manifest-rev-not-documented",
        "R7/manifest-rev",
        MAN,
        base.edit(MAN, REV, "d3" * 20),
        base.edit(
            MAN,
            '"plausible", "rev": "' + "c2" * 20,
            '"plausible", "rev": "' + "e4" * 20,
        ),
    ),
    (
        "manifest-input-rev-not-the-toolchain",
        "R7/manifest-rev",
        MAN,
        base.edit(MAN, '"inputRev": "v4.37.0"', '"inputRev": "v4.36.0"'),
        base.edit(MAN, '"inputRev": "main"', '"inputRev": "master"'),
    ),
    (
        "manifest-without-mathlib",
        "R7/manifest-rev",
        MAN,
        base.edit(MAN, '"name": "mathlib"', '"name": "mathlib-not"'),
        base.edit(MAN, '"name": "plausible"', '"name": "plausible2"'),
    ),
    (
        "manifest-rev-not-a-commit",
        "R7/manifest-rev",
        MAN,
        base.edit(MAN, REV, "v4.37.0"),
        base.edit(MAN, '"version": "1.3.0"', '"version": "1.4.0"'),
    ),
    (
        "manifest-not-json",
        "R7/manifest-rev",
        MAN,
        base.edit(
            MAN,
            '"packages": [',
            '"packages" [',
        ),
        base.edit(MAN, "\n", "\n\n"),
    ),
    (
        "pins-md-lacks-manifest",
        "R6/pins-md",
        "build/pins.md",
        base.edit(
            "build/pins.md", "`build/image/project/lake-manifest.json`", "the manifest"
        ),
        base.edit(
            "build/pins.md",
            "`build/image/project/lake-manifest.json`",
            "build/image/project/lake-manifest.json",
        ),
    ),
    (
        "pins-md-lacks-dockerfile",
        "R6/pins-md",
        "build/pins.md",
        base.edit("build/pins.md", "`build/image/Dockerfile`", "the image"),
        base.edit(
            "build/pins.md", "`build/image/Dockerfile`", "build/image/Dockerfile"
        ),
    ),
    (
        "pins-md-lacks-installers",
        "R6/pins-md",
        "build/pins.md",
        base.edit("build/pins.md", "`build/image/installers.txt`", "the installers"),
        base.edit(
            "build/pins.md",
            "`build/image/installers.txt`",
            "build/image/installers.txt",
        ),
    ),
]
IDS = [c[0] for c in CASES]


def tree(tmp_path: Path, mutation) -> Path:
    files = dict(GOOD)
    mutation(files)
    return base.build(tmp_path, files)


def run(root: Path, capsys):
    code = pin_check.main([str(root)])
    out = capsys.readouterr().out
    return code, [ln for ln in out.splitlines() if ln.strip()]


def test_the_good_image_tree_is_clean(tmp_path, capsys):
    assert run(base.build(tmp_path, dict(GOOD)), capsys) == (0, [])


def test_a_tree_without_an_image_is_clean(tmp_path, capsys):
    assert run(base.build(tmp_path, dict(base.BASE)), capsys) == (0, [])


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_planted_defect_is_named(case, tmp_path, capsys):
    _, rule, filename, bad, _ = case
    code, lines = run(tree(tmp_path, bad), capsys)
    assert code == 1, lines
    assert any(ln.startswith(filename) and f": {rule}:" in ln for ln in lines), lines


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_clean_twin_passes(case, tmp_path, capsys):
    _, _, _, _, twin = case
    assert run(tree(tmp_path, twin), capsys) == (0, [])
