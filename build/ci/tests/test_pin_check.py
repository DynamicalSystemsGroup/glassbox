"""Tests of build/ci/pin_check.py (S0/WP15-R4, R5, R6).

Every fixture tree is built in a temporary directory from one clean base; a case plants one defect in it
(red: the checker must name the file and the rule) and has a clean twin that differs only by a near miss that
is allowed (green: the checker must be silent). Nothing here reads the real repository's pins.
"""

import importlib.util
import re
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "pin_check.py"
_spec = importlib.util.spec_from_file_location("pin_check", SCRIPT)
pin_check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pin_check)

SHA_A = "11bd71901bbe5b1630ceea73d27597364c9af683"
SHA_B = "f0e1d2c3b4a5968778695a4b3c2d1e0f12345678"
DIGEST = "sha256:" + "ab" * 32

WORKFLOW = f"""\
name: ci
on:
  push:
    branches: [dev]
permissions:
  contents: read
jobs:
  check:
    strategy:
      matrix:
        os: [ubuntu-24.04, ubuntu-24.04-arm]
    runs-on: ${{{{ matrix.os }}}}
    steps:
      - uses: actions/checkout@{SHA_A} # v4.2.2
        with:
          fetch-depth: 0
      - uses: astral-sh/setup-uv@{SHA_B} # v6.0.1
        with:
          version: "==0.9.5"
      - run: uv lock --check
      - run: uv run build/ci/pin_check.py
"""

BASE = {
    "lean-toolchain": "leanprover/lean4:v4.37.0\n",
    ".python-version": "3.12.8\n",
    "pyproject.toml": (
        '[project]\nname = "root"\nversion = "0"\nrequires-python = ">=3.12"\n\n'
        '[tool.uv]\nrequired-version = "==0.9.5"\n\n'
        '[tool.uv.workspace]\nmembers = ["org/tools"]\n'
    ),
    "org/tools/pyproject.toml": '[project]\nname = "m"\nversion = "0"\nrequires-python = ">=3.12"\n',
    "uv.lock": "version = 1\n",
    "build/pins.md": (
        "# Pins\n\n"
        "| file | fixes | bumped | phase |\n|---|---|---|---|\n"
        "| `lean-toolchain` | Lean | by hand | 0 |\n"
        "| `.python-version` | Python | by hand | 0 |\n"
        "| `pyproject.toml` | uv, Python | by hand | 0 |\n"
        "| `uv.lock` | locks | uv lock | 0 |\n"
        "| `.github/workflows/ci.yml` | actions | by hand | 0 |\n"
        "| `Cargo.lock` | crates | cargo | M1 |\n"
        "| `lake-manifest.json` | Lake | lake | M1 |\n"
    ),
    ".github/workflows/ci.yml": WORKFLOW,
}

CI = ".github/workflows/ci.yml"


def build(tmp_path: Path, files: dict[str, str]) -> Path:
    for rel, text in files.items():
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
    return tmp_path


def check(root: Path, capsys) -> tuple[int, list[str]]:
    code = pin_check.main([str(root)])
    out = capsys.readouterr().out
    return code, [ln for ln in out.splitlines() if ln.strip()]


def edit(path: str, old: str, new: str):
    """A mutation replacing `old` by `new` in one file of the tree (old must be present)."""

    def apply(files: dict[str, str]) -> None:
        assert old in files[path], f"fixture drift: {old!r} not in {path}"
        files[path] = files[path].replace(old, new)

    return apply


def put(path: str, text: str):
    def apply(files: dict[str, str]) -> None:
        files[path] = text

    return apply


def drop(path: str):
    def apply(files: dict[str, str]) -> None:
        del files[path]

    return apply


def both(*steps):
    def apply(files: dict[str, str]) -> None:
        for step in steps:
            step(files)

    return apply


def no_top_permissions(files: dict[str, str]) -> None:
    files[CI] = files[CI].replace("permissions:\n  contents: read\n", "")


def job_permissions(files: dict[str, str]) -> None:
    files[CI] = (
        files[CI]
        .replace("permissions:\n  contents: read\n", "")
        .replace("  check:\n", "  check:\n    permissions:\n      contents: read\n")
    )


UNPINNED = f"actions/checkout@{SHA_A} # v4.2.2"
PY_STEP = "      - run: uv run build/ci/pin_check.py\n"


def add_step(text: str):
    return edit(CI, PY_STEP, PY_STEP + text)


# (id, rule, file named in the finding, mutation that plants the defect, mutation of the clean twin)
CASES = [
    # R4: lean-toolchain
    (
        "lean-absent",
        "R4",
        "lean-toolchain",
        drop("lean-toolchain"),
        put("lean-toolchain", "leanprover/lean4:v4.38.2\n"),
    ),
    (
        "lean-two-parts",
        "R4",
        "lean-toolchain",
        put("lean-toolchain", "leanprover/lean4:v4.37\n"),
        put("lean-toolchain", "leanprover/lean4:v4.37.10\n"),
    ),
    (
        "lean-stable",
        "R4",
        "lean-toolchain",
        put("lean-toolchain", "leanprover/lean4:stable\n"),
        put("lean-toolchain", "leanprover/lean4:v4.37.0"),
    ),
    (
        "lean-no-v",
        "R4",
        "lean-toolchain",
        put("lean-toolchain", "leanprover/lean4:4.37.0\n"),
        put("lean-toolchain", "leanprover/lean4:v4.37.0\n"),
    ),
    # R4: Python
    (
        "python-version-contradicts",
        "R4",
        ".python-version",
        put(".python-version", "3.11.9\n"),
        put(".python-version", "3.12\n"),
    ),
    (
        "python-version-above-upper-bound",
        "R4",
        ".python-version",
        both(
            edit("pyproject.toml", '">=3.12"', '">=3.12,<3.13"'),
            edit("org/tools/pyproject.toml", '">=3.12"', '">=3.12,<3.13"'),
            put(".python-version", "3.13.1\n"),
        ),
        both(
            edit("pyproject.toml", '">=3.12"', '">=3.12,<3.13"'),
            edit("org/tools/pyproject.toml", '">=3.12"', '">=3.12,<3.13"'),
            put(".python-version", "3.12.9\n"),
        ),
    ),
    (
        "python-version-absent",
        "R4",
        ".python-version",
        drop(".python-version"),
        put(".python-version", "3.13.0\n"),
    ),
    (
        "root-requires-python-absent",
        "R4",
        "pyproject.toml",
        edit("pyproject.toml", 'requires-python = ">=3.12"\n', ""),
        edit(
            "pyproject.toml", 'requires-python = ">=3.12"', "requires-python = '>=3.12'"
        ),
    ),
    (
        "member-requires-python-differs",
        "R4",
        "org/tools/pyproject.toml",
        edit("org/tools/pyproject.toml", '">=3.12"', '">=3.11"'),
        edit("org/tools/pyproject.toml", '">=3.12"', "'>=3.12'"),
    ),
    (
        "member-requires-python-absent",
        "R4",
        "org/tools/pyproject.toml",
        edit("org/tools/pyproject.toml", 'requires-python = ">=3.12"\n', ""),
        edit(
            "org/tools/pyproject.toml",
            'requires-python = ">=3.12"',
            'requires-python = ">=3.12"',
        ),
    ),
    (
        "non-member-pyproject-differs",
        "R4",
        "tools/extra/pyproject.toml",
        put("tools/extra/pyproject.toml", '[project]\nrequires-python = ">=3.10"\n'),
        put("spikes/demo/pyproject.toml", '[project]\nrequires-python = ">=3.10"\n'),
    ),
    (
        "member-required-version-differs",
        "R4",
        "org/tools/pyproject.toml",
        edit(
            "org/tools/pyproject.toml",
            '">=3.12"\n',
            '">=3.12"\n\n[tool.uv]\nrequired-version = ">=0.8"\n',
        ),
        edit(
            "org/tools/pyproject.toml",
            '">=3.12"\n',
            '">=3.12"\n\n[tool.uv]\nrequired-version = "==0.9.5"\n',
        ),
    ),
    # R4: one root uv.lock
    (
        "second-uv-lock",
        "R4",
        "org/tools/uv.lock",
        put("org/tools/uv.lock", "version = 1\n"),
        put("spikes/demo/uv.lock", "version = 1\n"),
    ),
    (
        "nested-python-version-differs",
        "R4",
        "org/tools/.python-version",
        put("org/tools/.python-version", "3.11.2\n"),
        put("org/tools/.python-version", "3.12.8\n"),
    ),
    # R4: uv version
    (
        "required-version-absent",
        "R4",
        "pyproject.toml",
        edit("pyproject.toml", 'required-version = "==0.9.5"\n', ""),
        edit(
            "pyproject.toml",
            'required-version = "==0.9.5"',
            "required-version = '==0.9.5'",
        ),
    ),
    (
        "ci-uv-version-differs",
        "R4",
        CI,
        edit(CI, 'version: "==0.9.5"', 'version: "==0.9.6"'),
        edit(CI, 'version: "==0.9.5"', "version: '==0.9.5'"),
    ),
    (
        "ci-uv-version-bare-differs",
        "R4",
        CI,
        edit(CI, 'version: "==0.9.5"', 'version: "0.9.6"'),
        edit(CI, 'version: "==0.9.5"', 'version: "0.9.5"'),
    ),
    (
        "ci-uv-version-range",
        "R4",
        CI,
        edit(CI, 'version: "==0.9.5"', 'version: ">=0.9.5"'),
        edit(CI, 'version: "==0.9.5"', "version: 0.9.5"),
    ),
    (
        "required-version-range",
        "R4",
        "pyproject.toml",
        edit(
            "pyproject.toml",
            'required-version = "==0.9.5"',
            'required-version = ">=0.9"',
        ),
        both(
            edit(
                "pyproject.toml",
                'required-version = "==0.9.5"',
                'required-version = "0.9.5"',
            ),
            edit(CI, 'version: "==0.9.5"', 'version: "==0.9.5"'),
        ),
    ),
    (
        "required-version-range-with-matching-ci",
        "R4",
        "pyproject.toml",
        both(
            edit(
                "pyproject.toml",
                'required-version = "==0.9.5"',
                'required-version = ">=0.9"',
            ),
            edit(CI, 'version: "==0.9.5"', 'version: ">=0.9"'),
        ),
        edit(CI, 'version: "==0.9.5"', 'version: "0.9.5"'),
    ),
    (
        "ci-uv-version-unset",
        "R4",
        CI,
        edit(CI, '        with:\n          version: "==0.9.5"\n', ""),
        edit(
            CI, 'version: "==0.9.5"', 'version: "==0.9.5" # the required-version value'
        ),
    ),
    ("workflow-absent", "R4", CI, drop(CI), edit(CI, "name: ci", "name: ci-renamed")),
    # R5: actions by full SHA with the version in a comment
    (
        "tag-pinned-action",
        "R5",
        CI,
        edit(CI, UNPINNED, "actions/checkout@v4"),
        edit(CI, UNPINNED, f"actions/checkout@{SHA_B} # v4.2.3"),
    ),
    (
        "branch-pinned-action",
        "R5",
        CI,
        edit(CI, UNPINNED, "actions/checkout@main"),
        edit(CI, UNPINNED, f"actions/checkout@{SHA_A} # v4.2.2"),
    ),
    (
        "short-sha-action",
        "R5",
        CI,
        edit(CI, UNPINNED, "actions/checkout@11bd719 # v4.2.2"),
        edit(CI, UNPINNED, f"actions/checkout@{SHA_A} # v4"),
    ),
    (
        "sha-without-comment",
        "R5",
        CI,
        edit(CI, UNPINNED, f"actions/checkout@{SHA_A}"),
        edit(CI, UNPINNED, f"actions/checkout@{SHA_A}   #   v4.2.2"),
    ),
    (
        "unpinned-action-in-subpath",
        "R5",
        CI,
        add_step("      - uses: owner/repo/sub@v1\n"),
        add_step(f"      - uses: owner/repo/sub@{SHA_A} # v1.0.0\n"),
    ),
    (
        "docker-uses-without-digest",
        "R5",
        CI,
        add_step("      - uses: docker://alpine:3.20\n"),
        add_step(f"      - uses: docker://alpine@{DIGEST}\n"),
    ),
    # R5: runner labels
    (
        "latest-runner-in-matrix",
        "R5",
        CI,
        edit(
            CI, "[ubuntu-24.04, ubuntu-24.04-arm]", "[ubuntu-latest, ubuntu-24.04-arm]"
        ),
        edit(
            CI, "[ubuntu-24.04, ubuntu-24.04-arm]", "[ubuntu-22.04, ubuntu-22.04-arm]"
        ),
    ),
    (
        "latest-runner-literal",
        "R5",
        CI,
        edit(CI, "runs-on: ${{ matrix.os }}", "runs-on: macos-latest"),
        edit(CI, "runs-on: ${{ matrix.os }}", "runs-on: macos-14"),
    ),
    (
        "latest-runner-in-list",
        "R5",
        CI,
        edit(CI, "runs-on: ${{ matrix.os }}", "runs-on: [self-hosted, ubuntu-latest]"),
        edit(CI, "runs-on: ${{ matrix.os }}", "runs-on: [self-hosted, ubuntu-24.04]"),
    ),
    # R5: container images by digest
    (
        "job-container-without-digest",
        "R5",
        CI,
        edit(CI, "    runs-on:", "    container: ubuntu:24.04\n    runs-on:"),
        edit(CI, "    runs-on:", f"    container: ubuntu@{DIGEST}\n    runs-on:"),
    ),
    (
        "job-container-mapping-without-digest",
        "R5",
        CI,
        edit(
            CI,
            "    runs-on:",
            "    container:\n      image: ubuntu:24.04\n    runs-on:",
        ),
        edit(
            CI,
            "    runs-on:",
            f"    container:\n      image: ubuntu@{DIGEST}\n    runs-on:",
        ),
    ),
    (
        "service-image-without-digest",
        "R5",
        CI,
        edit(
            CI,
            "    runs-on:",
            "    services:\n      db:\n        image: postgres:16\n    runs-on:",
        ),
        edit(
            CI,
            "    runs-on:",
            f"    services:\n      db:\n        image: postgres@{DIGEST}\n    runs-on:",
        ),
    ),
    # R5: read-only token
    ("permissions-missing", "R5", CI, no_top_permissions, job_permissions),
    (
        "permissions-write",
        "R5",
        CI,
        edit(CI, "contents: read", "contents: write"),
        edit(CI, "contents: read", "contents: none"),
    ),
    (
        "permissions-write-all",
        "R5",
        CI,
        edit(CI, "permissions:\n  contents: read", "permissions: write-all"),
        edit(CI, "permissions:\n  contents: read", "permissions: read-all"),
    ),
    (
        "permissions-job-level-write",
        "R5",
        CI,
        edit(CI, "  check:\n", "  check:\n    permissions:\n      packages: write\n"),
        edit(CI, "  check:\n", "  check:\n    permissions:\n      packages: read\n"),
    ),
    (
        "job-without-permissions-when-top-absent",
        "R5",
        CI,
        both(
            no_top_permissions,
            edit(
                CI,
                "jobs:\n",
                "jobs:\n  other:\n    runs-on: ubuntu-24.04\n    steps:\n      - run: uv run pytest\n",
            ),
        ),
        job_permissions,
    ),
    # R5: no secrets
    (
        "secrets-reference",
        "R5",
        CI,
        edit(
            CI,
            "      - run: uv lock --check\n",
            "      - run: uv lock --check\n        env:\n          TOKEN: ${{ secrets.GITHUB_TOKEN }}\n",
        ),
        edit(
            CI,
            "      - run: uv lock --check\n",
            "      - run: uv lock --check\n        env:\n          TOKEN: none # reads no secrets.\n",
        ),
    ),
    (
        "secrets-in-run-script",
        "R5",
        CI,
        add_step(
            "      - run: |\n          echo start\n          echo ${{ secrets.KEY }}\n"
        ),
        add_step(
            "      - run: |\n          echo start\n          echo ${{ github.sha }}\n"
        ),
    ),
    (
        "secrets-inherit",
        "R5",
        CI,
        edit(CI, "    steps:", "    secrets: inherit\n    steps:"),
        edit(CI, "    steps:", "    timeout-minutes: 10\n    steps:"),
    ),
    # R5: nothing published or pushed
    (
        "docker-push",
        "R5",
        CI,
        add_step("      - run: docker push ghcr.io/x/y:1\n"),
        add_step("      - run: echo docker push is not run\n"),
    ),
    (
        "buildx-push-flag",
        "R5",
        CI,
        add_step("      - run: docker buildx build --push -t x .\n"),
        add_step("      - run: docker buildx build -t x .\n"),
    ),
    (
        "git-push",
        "R5",
        CI,
        add_step("      - run: git push origin HEAD:refs/heads/x\n"),
        add_step("      - run: git status\n"),
    ),
    (
        "twine-upload",
        "R5",
        CI,
        add_step("      - run: twine upload dist/*\n"),
        add_step("      - run: twine check dist/*\n"),
    ),
    (
        "twine-verbose-upload",
        "R5",
        CI,
        add_step("      - run: twine --verbose upload dist/*\n"),
        add_step("      - run: twine --version\n"),
    ),
    (
        "twine-repository-upload",
        "R5",
        CI,
        add_step("      - run: twine -r testpypi upload dist/*\n"),
        add_step("      - run: twine -r testpypi check dist/*\n"),
    ),
    (
        "twine-register",
        "R5",
        CI,
        add_step("      - run: twine register x\n"),
        add_step("      - run: twine check x\n"),
    ),
    (
        "uv-publish",
        "R5",
        CI,
        add_step("      - run: uv publish\n"),
        add_step("      - run: uv build\n"),
    ),
    (
        "gh-release",
        "R5",
        CI,
        add_step("      - run: gh release create v1\n"),
        add_step("      - run: gh --version\n"),
    ),
    (
        "build-push-action",
        "R5",
        CI,
        add_step(f"      - uses: docker/build-push-action@{SHA_A} # v6.0.0\n"),
        add_step(f"      - uses: docker/setup-buildx-action@{SHA_A} # v3.0.0\n"),
    ),
    # R5: Python only through uv
    (
        "pip-install",
        "R5",
        CI,
        add_step("      - run: pip install pytest\n"),
        add_step("      - run: uv pip install pytest\n"),
    ),
    (
        "python-m-pip",
        "R5",
        CI,
        add_step("      - run: python -m pip install pytest\n"),
        add_step("      - run: uv run python -m pytest\n"),
    ),
    (
        "bare-python3",
        "R5",
        CI,
        add_step("      - run: python3 script.py\n"),
        add_step("      - run: uv run script.py\n"),
    ),
    (
        "python-after-and",
        "R5",
        CI,
        add_step("      - run: uv sync && python -c pass\n"),
        add_step("      - run: uv sync && uv run python -c pass\n"),
    ),
    (
        "python-in-block-script",
        "R5",
        CI,
        add_step("      - run: |\n          set -e\n          python x.py\n"),
        add_step("      - run: |\n          set -e\n          uv run x.py\n"),
    ),
    (
        "sudo-pip",
        "R5",
        CI,
        add_step("      - run: sudo pip3 install x\n"),
        add_step("      - run: sudo apt-get --version\n"),
    ),
    (
        "pipx-install",
        "R5",
        CI,
        add_step("      - run: pipx install x\n"),
        add_step("      - run: uv tool install x\n"),
    ),
    (
        "setup-python",
        "R5",
        CI,
        add_step(f"      - uses: actions/setup-python@{SHA_A} # v5.0.0\n"),
        add_step(f"      - uses: actions/cache@{SHA_A} # v4.0.0\n"),
    ),
    (
        "shell-python",
        "R5",
        CI,
        add_step("      - shell: python\n        run: print(1)\n"),
        add_step("      - shell: bash\n        run: echo 1\n"),
    ),
    # R6: every pin file the checker knows is listed in build/pins.md
    (
        "pins-md-lacks-uv-lock",
        "R6",
        "build/pins.md",
        edit("build/pins.md", "| `uv.lock` | locks | uv lock | 0 |\n", ""),
        edit(
            "build/pins.md",
            "| `uv.lock` | locks | uv lock | 0 |",
            "| uv.lock | locks | uv lock | 0 |",
        ),
    ),
    (
        "pins-md-lacks-lean-toolchain",
        "R6",
        "build/pins.md",
        edit("build/pins.md", "lean-toolchain", "lean"),
        edit("build/pins.md", "`lean-toolchain`", "lean-toolchain"),
    ),
    (
        "pins-md-lacks-ci-yml",
        "R6",
        "build/pins.md",
        edit("build/pins.md", ".github/workflows/ci.yml", "ci"),
        edit("build/pins.md", "`.github/workflows/ci.yml`", ".github/workflows/ci.yml"),
    ),
    (
        "pins-md-lacks-cargo-lock",
        "R6",
        "build/pins.md",
        edit("build/pins.md", "| `Cargo.lock` | crates | cargo | M1 |\n", ""),
        edit("build/pins.md", "M1", "due by M1"),
    ),
    (
        "pins-md-lacks-lake-manifest",
        "R6",
        "build/pins.md",
        edit("build/pins.md", "lake-manifest.json", "lake manifest"),
        edit("build/pins.md", "`lake-manifest.json`", "lake-manifest.json"),
    ),
    (
        "pins-md-lacks-python-version",
        "R6",
        "build/pins.md",
        edit("build/pins.md", ".python-version", "python"),
        edit("build/pins.md", "`.python-version`", ".python-version"),
    ),
    (
        "pins-md-lacks-pyproject",
        "R6",
        "build/pins.md",
        edit("build/pins.md", "pyproject.toml", "project"),
        edit("build/pins.md", "`pyproject.toml`", "pyproject.toml"),
    ),
    (
        "pins-md-absent",
        "R6",
        "build/pins.md",
        drop("build/pins.md"),
        edit("build/pins.md", "# Pins", "# What is pinned"),
    ),
]
IDS = [c[0] for c in CASES]


def tree(tmp_path: Path, mutation) -> Path:
    files = dict(BASE)
    mutation(files)
    return build(tmp_path, files)


def test_the_base_tree_is_clean(tmp_path, capsys):
    code, lines = check(build(tmp_path, dict(BASE)), capsys)
    assert (code, lines) == (0, [])


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_planted_defect_is_named(case, tmp_path, capsys):
    _, rule, filename, bad, _ = case
    code, lines = check(tree(tmp_path, bad), capsys)
    assert code == 1, lines
    mine = [ln for ln in lines if ln.startswith(filename + ":")]
    assert any(f": {rule}/" in ln for ln in mine), lines


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_clean_twin_passes(case, tmp_path, capsys):
    _, _, _, _, twin = case
    code, lines = check(tree(tmp_path, twin), capsys)
    assert (code, lines) == (0, [])


def test_one_finding_per_line_with_file_line_and_rule(tmp_path, capsys):
    def many(files):
        files["lean-toolchain"] = "nope\n"
        files[".python-version"] = "3.11.0\n"
        files[CI] = files[CI].replace(UNPINNED, "actions/checkout@v4")

    code, lines = check(tree(tmp_path, many), capsys)
    assert code == 1
    assert len(lines) >= 3
    assert all(
        re.match(r"^[^\s:][^:]*(:\d+)?: R[456]/[a-z-]+: \S", ln) for ln in lines
    ), lines


def test_workflow_findings_carry_the_line(tmp_path, capsys):
    bad = edit(CI, UNPINNED, "actions/checkout@v4")
    lineno = next(
        i for i, ln in enumerate(BASE[CI].splitlines(), 1) if "actions/checkout" in ln
    )
    code, lines = check(tree(tmp_path, bad), capsys)
    assert code == 1
    assert any(ln.startswith(f"{CI}:{lineno}: R5/") for ln in lines), lines


def test_block_script_finding_names_the_script_line(tmp_path, capsys):
    bad = add_step("      - run: |\n          set -e\n          python x.py\n")
    start = next(
        i for i, ln in enumerate(BASE[CI].splitlines(), 1) if "pin_check.py" in ln
    )
    code, lines = check(tree(tmp_path, bad), capsys)
    assert code == 1
    assert any(ln.startswith(f"{CI}:{start + 3}: R5/") for ln in lines), lines


def test_default_root_is_the_current_directory(tmp_path, monkeypatch, capsys):
    build(tmp_path, dict(BASE))
    monkeypatch.chdir(tmp_path)
    assert pin_check.main([]) == 0
    capsys.readouterr()
    (tmp_path / "lean-toolchain").write_text("x\n")
    assert pin_check.main([]) == 1


def test_a_missing_root_is_a_usage_error(tmp_path, capsys):
    assert pin_check.main([str(tmp_path / "nowhere")]) == 2


def test_two_roots_are_a_usage_error(tmp_path):
    with pytest.raises(SystemExit) as exc:
        pin_check.main([str(tmp_path), str(tmp_path)])
    assert exc.value.code == 2


def test_an_unknown_option_is_a_usage_error(tmp_path):
    with pytest.raises(SystemExit) as exc:
        pin_check.main(["--frobnicate"])
    assert exc.value.code == 2


def test_a_workflow_that_is_not_yaml_is_a_finding_not_a_crash(tmp_path, capsys):
    code, lines = check(tree(tmp_path, put(CI, "a: [unclosed\n")), capsys)
    assert code == 1
    assert any(ln.startswith(f"{CI}") for ln in lines)


def test_the_script_runs_as_a_program(tmp_path):
    build(tmp_path, dict(BASE))
    ok = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert (ok.returncode, ok.stdout) == (0, "")
    (tmp_path / "lean-toolchain").write_text("x\n")
    red = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert red.returncode == 1 and red.stdout.startswith("lean-toolchain:1: R4/")
    usage = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path / "nowhere")],
        check=False,
        capture_output=True,
        text=True,
    )
    assert usage.returncode == 2


def test_a_folded_permissions_value_stays_on_one_line(tmp_path, capsys):
    bad = edit(CI, "permissions:\n  contents: read", "permissions: >\n  write-all")
    code, lines = check(tree(tmp_path, bad), capsys)
    assert code == 1
    assert any(": R5/permissions: " in ln for ln in lines), lines
    assert all(
        re.match(r"^[^\s:][^:]*(:\d+)?: R[456]/[a-z-]+: \S", ln) for ln in lines
    ), lines

    bad = edit(CI, "contents: read", "contents: >\n    write")
    code, lines = check(tree(tmp_path / "m", bad), capsys)
    assert code == 1
    assert all(
        re.match(r"^[^\s:][^:]*(:\d+)?: R[456]/[a-z-]+: \S", ln) for ln in lines
    ), lines
