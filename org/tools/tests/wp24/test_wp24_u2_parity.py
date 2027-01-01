"""S0/WP24-R1, the parity test (unit U2): the gate's steps against `.github/workflows/ci.yml`.

What a pass means: every `run:` command, every `uses:` action and every architecture of CI is either run by the gate (the
argv of a `CHECKS` entry) or named in `CI_ONLY` with its reason, and nothing in either table is stale; a step added to CI
turns this red until the gate runs it or lists it. The function is given the workflow as data so that the tests can plant
a changed copy; the last tests plant a changed gate.
"""

import copy
import re
import shlex
from types import SimpleNamespace

import pytest
import yaml
from wp24helpers import ROOT, mg

CI_YML = ROOT / ".github" / "workflows" / "ci.yml"
LYCHEE_ACTION = "lycheeverse/lychee-action"


def real_ci():
    return yaml.safe_load(CI_YML.read_text(encoding="utf-8"))


def gate_of(module=mg):
    return SimpleNamespace(
        CHECKS=module.CHECKS,
        CI_ONLY=module.CI_ONLY,
        CHECK_ENV_FIXED=module.CHECK_ENV_FIXED,
        LYCHEE_VERSION=module.LYCHEE_VERSION,
        LYCHEE_FLAGS=module.LYCHEE_FLAGS,
        GATE_ARCH=module.GATE_ARCH,
        LINK_CHECK=module.LINK_CHECK,
    )


def without_job_env(argv, job_env):
    """`env VAR=value ... cmd` with the variables CI sets for the whole job is `cmd`: the gate sets them itself."""
    if argv[:1] != ["env"]:
        return argv
    i = 1
    while i < len(argv) and re.fullmatch(r"\w+=.*", argv[i]):
        name, _, value = argv[i].partition("=")
        if job_env.get(name) != value:
            break
        i += 1
    return argv[i:] if i > 1 else argv


def parity_problems(ci, gate):
    """Every way `ci` and `gate` disagree; an empty list when each CI step is run by the gate or named in CI_ONLY."""
    problems = []
    seen_keys = set()
    gate_argvs = {}
    for job_name, job in ci["jobs"].items():
        job_env = {k: str(v) for k, v in (job.get("env") or {}).items()}
        for key, value in job_env.items():
            if gate.CHECK_ENV_FIXED.get(key) != value:
                problems.append(
                    f"job {job_name}: env {key}={value} is not in the gate's CHECK_ENV_FIXED"
                )
        for check in gate.CHECKS:
            gate_argvs[tuple(without_job_env(check["argv"], job_env))] = check["name"]
        commands = set()
        for step in job["steps"]:
            label = step.get("name", "?")
            if "run" in step:
                cmd = step["run"].strip()
                commands.add(tuple(shlex.split(cmd)))
                if cmd in gate.CI_ONLY:
                    seen_keys.add(cmd)
                elif tuple(shlex.split(cmd)) not in gate_argvs:
                    problems.append(
                        f"step {label!r} runs {cmd!r}: neither the argv of a CHECKS entry nor in CI_ONLY"
                    )
            elif "uses" in step:
                action = step["uses"].split("@")[0]
                if action == LYCHEE_ACTION:
                    problems.extend(lychee_problems(step, gate))
                elif f"uses:{action}" in gate.CI_ONLY:
                    seen_keys.add(f"uses:{action}")
                else:
                    problems.append(
                        f"step {label!r} uses {action}: not named in CI_ONLY as uses:{action}"
                    )
            else:
                problems.append(f"step {label!r} has neither run nor uses")
        for entry in job.get("strategy", {}).get("matrix", {}).get("include", []):
            arch = entry["arch"]
            if arch == gate.GATE_ARCH:
                continue
            if f"matrix:{arch}" in gate.CI_ONLY:
                seen_keys.add(f"matrix:{arch}")
            else:
                problems.append(
                    f"the matrix runs {arch}: not named in CI_ONLY as matrix:{arch}"
                )
        for check in gate.CHECKS:
            argv = tuple(without_job_env(check["argv"], job_env))
            if check["name"] != gate.LINK_CHECK and argv not in commands:
                problems.append(
                    f"CHECKS entry {check['name']!r} ({' '.join(argv)}) is no step of ci.yml"
                )
    for key in gate.CI_ONLY:
        if key not in seen_keys and not key.startswith("matrix:"):
            problems.append(
                f"CI_ONLY names {key!r}, which is no step of ci.yml (stale)"
            )
        if key.startswith("matrix:") and key not in seen_keys:
            problems.append(
                f"CI_ONLY names {key!r}, which is no architecture of ci.yml (stale)"
            )
    return problems


def lychee_problems(step, gate):
    problems = []
    with_ = step.get("with", {})
    if str(with_.get("lycheeVersion", "")).lstrip("v") != gate.LYCHEE_VERSION:
        problems.append(
            f"ci.yml pins lychee {with_.get('lycheeVersion')}, the gate expects {gate.LYCHEE_VERSION}"
        )
    tokens = shlex.split(str(with_.get("args", "")))
    flags = [t for t in tokens if t.startswith("--") and t != "--files-from"]
    if flags != list(gate.LYCHEE_FLAGS):
        problems.append(
            f"lychee flags differ: ci.yml {flags}, the gate {list(gate.LYCHEE_FLAGS)}"
        )
    if gate.LINK_CHECK not in [c["name"] for c in gate.CHECKS]:
        problems.append(
            "ci.yml has a link check and the gate's CHECKS has no link-check"
        )
    return problems


def ci_with(mutate):
    ci = copy.deepcopy(real_ci())
    mutate(ci)
    return ci


def steps_of(ci):
    return ci["jobs"]["check"]["steps"]


# ---------------------------------------------------------------------------------------------------- the real files


def test_the_real_ci_yml_and_the_real_gate_agree():
    assert parity_problems(real_ci(), gate_of()) == []


def test_the_parity_function_sees_every_step_of_the_real_ci_yml():
    """Guard against a parity function that passes because it looks at nothing."""
    steps = steps_of(real_ci())
    assert sum("run" in s for s in steps) >= 10 and sum("uses" in s for s in steps) == 3


# ---------------------------------------------------------------------------------------------------- a changed CI


def test_a_run_step_added_to_ci_turns_the_test_red():
    ci = ci_with(
        lambda d: steps_of(d).append(
            {"name": "New", "run": "uv run build/new_check.py"}
        )
    )
    problems = parity_problems(ci, gate_of())
    assert len(problems) == 1 and "build/new_check.py" in problems[0], problems


def test_a_step_added_and_listed_in_ci_only_is_accepted():
    ci = ci_with(lambda d: steps_of(d).append({"name": "New", "run": "echo hello"}))
    gate = gate_of()
    gate.CI_ONLY = {
        **gate.CI_ONLY,
        "echo hello": "a greeting, CI only; a made-up reason for the test",
    }
    assert parity_problems(ci, gate) == []


def test_a_flag_added_to_an_existing_step_turns_the_test_red():
    def mutate(d):
        for s in steps_of(d):
            if s.get("run") == "uv run ruff check":
                s["run"] = "uv run ruff check --select ALL"

    problems = parity_problems(ci_with(mutate), gate_of())
    assert any("--select ALL" in p for p in problems), problems
    assert any("ruff-check" in p for p in problems), (
        "and the gate's entry is then no step of CI"
    )


def test_an_action_added_to_ci_turns_the_test_red():
    ci = ci_with(
        lambda d: steps_of(d).append({"name": "Cache", "uses": "actions/cache@abc"})
    )
    problems = parity_problems(ci, gate_of())
    assert any("actions/cache" in p for p in problems), problems


def test_an_architecture_added_to_the_matrix_turns_the_test_red():
    ci = ci_with(
        lambda d: d["jobs"]["check"]["strategy"]["matrix"]["include"].append(
            {"arch": "riscv64", "runner": "x"}
        )
    )
    problems = parity_problems(ci, gate_of())
    assert any("riscv64" in p for p in problems), problems


def test_a_variable_added_to_the_job_environment_turns_the_test_red():
    ci = ci_with(lambda d: d["jobs"]["check"]["env"].update({"CI_FLAG": "1"}))
    problems = parity_problems(ci, gate_of())
    assert any("CI_FLAG" in p for p in problems), problems


def test_a_changed_lychee_pin_or_flag_turns_the_test_red():
    def pin(d):
        for s in steps_of(d):
            if "lychee" in s.get("uses", ""):
                s["with"]["lycheeVersion"] = "v9.9.9"

    def flag(d):
        for s in steps_of(d):
            if "lychee" in s.get("uses", ""):
                s["with"]["args"] = (
                    "--no-progress --offline --include-fragments --verbose --files-from x"
                )

    assert any("9.9.9" in p for p in parity_problems(ci_with(pin), gate_of()))
    assert any("--verbose" in p for p in parity_problems(ci_with(flag), gate_of()))


def test_a_ci_only_entry_whose_step_left_ci_is_stale():
    def mutate(d):
        d["jobs"]["check"]["steps"] = [
            s for s in steps_of(d) if s.get("run") != "uname -m"
        ]

    problems = parity_problems(ci_with(mutate), gate_of())
    assert any("uname -m" in p and "stale" in p for p in problems), problems


# --------------------------------------------------------------------------------------------------- a changed gate


def gate_without(name):
    mutant = gate_of()
    mutant.CHECKS = [c for c in mg.CHECKS if c["name"] != name]
    return mutant


@pytest.mark.parametrize(
    "name", [c["name"] for c in mg.CHECKS if c["name"] != "link-check"]
)
def test_a_step_removed_from_the_gate_turns_the_test_red(name):
    problems = parity_problems(real_ci(), gate_without(name))
    assert len(problems) == 1, problems
    assert "neither the argv of a CHECKS entry nor in CI_ONLY" in problems[0]


def test_the_link_check_removed_from_the_gate_turns_the_test_red():
    problems = parity_problems(real_ci(), gate_without("link-check"))
    assert any("no link-check" in p for p in problems), problems


def test_the_gate_checks_are_ci_s_steps_over_the_whole_repository():
    names = [c["name"] for c in mg.CHECKS]
    assert names == [
        "uv-lock",
        "ruff-check",
        "ruff-format",
        "pin-check",
        "pin-tests",
        "pytest",
        "design-tests",
        "scheduled-pytest",
        "records-check",
        "link-check",
    ]
    by = {c["name"]: c["argv"] for c in mg.CHECKS}
    assert by["ruff-check"] == ["uv", "run", "ruff", "check"], (
        "over the repository, as CI runs it"
    )
    assert by["ruff-format"] == ["uv", "run", "ruff", "format", "--check"]
    assert by["uv-lock"] == ["uv", "lock", "--check"]
    assert by["pin-check"] == ["uv", "run", "build/ci/pin_check.py"]
    assert by["pin-tests"] == ["uv", "run", "pytest", "build/ci/tests", "-q"]
    assert by["design-tests"] == ["uv", "run", "pytest", "tests/design", "-q"]
    assert by["records-check"] == ["uv", "run", "org/tools/records.py", "check"]
