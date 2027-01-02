"""S0/WP24-R1, the parity test (unit U2): the gate's steps against `.github/workflows/ci.yml`.

What a pass means: every `run:` command, every `uses:` action and every architecture of CI is either run by the gate (the
argv of a `CHECKS` entry) or named in `CI_ONLY` with its reason, nothing in either table is stale, and ci.yml says nothing
this reader does not understand: a key outside the allow-lists below (a step's working-directory, env, shell, `if`,
continue-on-error; a job's or the workflow's `if`, env or defaults; a matrix that is not a list of `include` entries) is a
finding, `unparsed key X at <place>`, so no setting can change what a step does without this test going red. The function
is given the workflow as data so that the tests can plant a changed copy; the last tests plant a changed gate.

An action's commit pin is not compared here: `build/ci/pin_check.py`, one of the gate's own checks, owns the pins.
Compared beyond the steps: the workflow files are exactly ci.yml; the trigger has a push that covers `dev` and a
pull_request; the job's `runs-on` is the matrix runner and each architecture's runner label is the expected one, with an
arm64 entry present. Not compared: `permissions`, `concurrency`, `timeout-minutes`, `strategy.fail-fast`, step order and
the job name (CI's own, S0/WP15's).

A job named in PRODUCT_JOBS (owner and reason declared) is not a mirror of the gate: it gets the product checks only
(pinned actions, no secrets, no docker push or login, read-only permissions, a known runner). Every other job, declared
or not, gets the mirror rules.
"""

import copy
import json
import re
import shlex
from types import SimpleNamespace

import pytest
import yaml
from wp24helpers import ROOT, mg

CI_YML = ROOT / ".github" / "workflows" / "ci.yml"
LYCHEE_ACTION = "lycheeverse/lychee-action"

# What the reader understands. A key outside these is a finding.
WORKFLOW_KEYS = {
    "name",
    True,
    "permissions",
    "concurrency",
    "jobs",
}  # True: YAML reads `on` as a boolean
JOB_KEYS = {"name", "runs-on", "timeout-minutes", "strategy", "env", "steps"}
STRATEGY_KEYS = {"fail-fast", "matrix"}
MATRIX_KEYS = {"include"}
MATRIX_ENTRY_KEYS = {"arch", "runner"}
# the runner each architecture is expected on: arm64 is first-class, and a silent label change would drop it
EXPECTED_RUNNERS = {"amd64": "ubuntu-24.04", "arm64": "ubuntu-24.04-arm"}
RUNS_ON = "${{ matrix.runner }}"
STEP_KEYS = {"name", "run", "uses", "with"}
# The `with:` of every action ci.yml names, exactly as it is today; a key or value that differs is a finding. The lychee
# `args` are compared by the flags (see lychee_problems), not as a string.
ACTION_WITH = {
    "actions/checkout": {"fetch-depth": 0, "persist-credentials": False},
    "astral-sh/setup-uv": {"version": "0.9.18", "enable-cache": False},
    LYCHEE_ACTION: {"lycheeVersion", "args", "jobSummary"},
}
LYCHEE_JOB_SUMMARY = False

# Product CI jobs of ci.yml (the only workflow file): not mirrors of the merge gate, so the mirror rules do not apply to
# them; product_problems does (pinned actions, no secrets, no push or login, read-only permissions, known runners).
PRODUCT_JOBS = {
    "mcp": {
        "owner": "S0/WP26-U3",
        "reason": "Rust workspace build and tests of src/, not a gate mirror",
    },
    "image": {
        "owner": "S0/WP26-U6",
        "reason": "product image build, Mathlib cache and image checks, not a gate mirror",
    },
    "changes": {
        "owner": "S0/WP26-U6",
        "reason": "a path-filter helper that decides whether the product jobs run, not a gate mirror",
    },
}
# Declared ahead of the product run that adds the job to ci.yml; the run deletes its entry here, and from then on the
# job's absence is a stale finding. Empty once all have landed.
NOT_YET_LANDED = {"mcp", "image", "changes"}
PRODUCT_JOB_KEYS = JOB_KEYS | {"permissions", "needs", "outputs", "if"}
PRODUCT_STEP_KEYS = STEP_KEYS | {"id", "env", "if"}
# The trigger: pushes (dev, main, trial branches), pull requests, manual runs; and the concurrency that goes with it.
TRIGGER_EVENTS = {"push", "pull_request", "workflow_dispatch"}
PUSH_BRANCHES = {"dev", "main", "ci-trial/**"}
PR_BRANCHES = {"dev", "main"}
CONCURRENCY_GROUP = "ci-${{ github.ref }}"
CANCEL_EXPRESSIONS = {
    "${{ github.ref != 'refs/heads/dev' }}",
    "${{ github.ref != 'refs/heads/dev' && github.ref != 'refs/heads/main' }}",
}
PRODUCT_RUNNERS = {"ubuntu-24.04", "ubuntu-24.04-arm"}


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


def unknown_keys(mapping, allowed, place):
    if not isinstance(mapping, dict):
        return [f"unparsed key (not a mapping) at {place}"]
    return [f"unparsed key {k} at {place}" for k in mapping if k not in allowed]


def product_problems(job_name, job):
    """The checks a declared product job gets instead of the mirror rules: what is checkable and matters in a public repo."""
    where = f"product job {job_name}"
    if not isinstance(job, dict):
        return [f"unparsed key (not a mapping) at {where}"]
    problems = unknown_keys(job, PRODUCT_JOB_KEYS, where)
    if "permissions" in job and job["permissions"] != {"contents": "read"}:
        problems.append(
            f"{where}: permissions are {job['permissions']!r}, wider than contents: read"
        )
    # the runner: a fixed label, or the matrix runners
    runs_on = job.get("runs-on")
    if runs_on == RUNS_ON:
        matrix = (job.get("strategy") or {}).get("matrix") or {}
        runners = [
            e.get("runner") for e in matrix.get("include", []) if isinstance(e, dict)
        ]
        if not runners:
            problems.append(f"{where}: runs-on is the matrix runner but there is none")
    else:
        runners = [runs_on]
    for runner in runners:
        if runner not in PRODUCT_RUNNERS:
            problems.append(
                f"{where}: the runner is {runner!r}, not one of {sorted(PRODUCT_RUNNERS)}"
            )
    if re.search(r"\$\{\{[^}]*\bsecrets\b", json.dumps(job)):
        problems.append(f"{where} reads secrets (GITHUB_TOKEN included)")
    steps = job.get("steps")
    if not isinstance(steps, list) or not steps:
        return [*problems, f"{where} has no steps"]
    for i, step in enumerate(steps):
        label = f"{where}, step {i}"
        if not isinstance(step, dict):
            problems.append(f"unparsed key (not a mapping) at {label}")
            continue
        problems += unknown_keys(step, PRODUCT_STEP_KEYS, label)
        uses = step.get("uses")
        if uses is not None:
            if not re.search(r"@[0-9a-f]{40}$", str(uses)):
                problems.append(
                    f"{label}: uses {uses!r}, not pinned to a full 40-hex commit"
                )
            if "login" in str(uses).split("@")[0].lower():
                problems.append(f"{label}: a registry login action ({uses})")
        run = step.get("run")
        if isinstance(run, str):
            if re.search(r"\bdocker\s+(\S+\s+)*login\b", run):
                problems.append(f"{label} runs docker login")
            if re.search(r"\bdocker\s+(\S+\s+)*push\b|--push\b", run):
                problems.append(f"{label} runs docker push")
    return problems


def parity_problems(ci, gate, product_jobs=None, not_yet_landed=None):
    """Every way `ci` and `gate` disagree; an empty list when each CI step is run by the gate or named in CI_ONLY.

    A job named in `product_jobs` is not a mirror of the gate: it gets product_problems only. A declared job that is
    not in ci.yml is stale, unless `not_yet_landed` names it (declared ahead of the product run that adds it)."""
    product_jobs = PRODUCT_JOBS if product_jobs is None else product_jobs
    not_yet_landed = NOT_YET_LANDED if not_yet_landed is None else not_yet_landed
    problems = unknown_keys(ci, WORKFLOW_KEYS, "the workflow") + trigger_problems(ci)
    seen_keys = set()
    gate_argvs = {}
    jobs = ci.get("jobs")
    if not isinstance(jobs, dict) or not jobs:
        return [*problems, "the workflow has no jobs"]
    for name in product_jobs:
        if name not in jobs and name not in not_yet_landed:
            problems.append(
                f"PRODUCT_JOBS names {name!r}, which is no job of ci.yml (stale)"
            )
    for job_name, job in jobs.items():
        if job_name in product_jobs:
            problems += product_problems(job_name, job)
            continue
        where = f"job {job_name}"
        problems += unknown_keys(job, JOB_KEYS, where)
        if not isinstance(job, dict):
            continue
        job_env = {k: str(v) for k, v in (job.get("env") or {}).items()}
        for key, value in job_env.items():
            if gate.CHECK_ENV_FIXED.get(key) != value:
                problems.append(
                    f"{where}: env {key}={value} is not in the gate's CHECK_ENV_FIXED"
                )
        for check in gate.CHECKS:
            gate_argvs[tuple(without_job_env(check["argv"], job_env))] = check["name"]
        commands = set()
        steps = job.get("steps")
        if not isinstance(steps, list) or not steps:
            problems.append(f"{where} has no steps")
            steps = []
        for i, step in enumerate(steps):
            label = f"{where}, step {i} ({step.get('name', '?') if isinstance(step, dict) else '?'})"
            problems += unknown_keys(step, STEP_KEYS, label)
            if not isinstance(step, dict):
                continue
            if "run" in step:
                cmd = step["run"]
                if not isinstance(cmd, str) or not cmd.strip():
                    problems.append(f"{label}: run is not a command")
                    continue
                cmd = cmd.strip()
                commands.add(tuple(shlex.split(cmd)))
                if cmd in gate.CI_ONLY:
                    seen_keys.add(cmd)
                elif tuple(shlex.split(cmd)) not in gate_argvs:
                    problems.append(
                        f"{label} runs {cmd!r}: neither the argv of a CHECKS entry nor in CI_ONLY"
                    )
            elif "uses" in step:
                action = str(step["uses"]).split("@")[0]
                problems += action_problems(action, step.get("with"), label, gate)
                if action == LYCHEE_ACTION:
                    problems += lychee_problems(step, gate, steps)
                elif f"uses:{action}" in gate.CI_ONLY:
                    seen_keys.add(f"uses:{action}")
                else:
                    problems.append(
                        f"{label} uses {action}: not named in CI_ONLY as uses:{action}"
                    )
            else:
                problems.append(f"{label} has neither run nor uses")
        if job.get("runs-on") != RUNS_ON:
            problems.append(
                f"{where}: runs-on is {job.get('runs-on')!r}, expected {RUNS_ON!r}"
            )
        archs = [
            e.get("arch")
            for e in ((job.get("strategy") or {}).get("matrix") or {}).get(
                "include", []
            )
            if isinstance(e, dict)
        ]
        if gate.GATE_ARCH not in archs:
            problems.append(
                f"{where}: the matrix has no {gate.GATE_ARCH} entry, the gate's own architecture"
            )
        strategy = job.get("strategy")
        if strategy is not None:
            problems += unknown_keys(strategy, STRATEGY_KEYS, f"{where}, strategy")
            matrix = strategy.get("matrix") if isinstance(strategy, dict) else None
            problems += unknown_keys(matrix, MATRIX_KEYS, f"{where}, strategy.matrix")
            include = matrix.get("include") if isinstance(matrix, dict) else None
            if not isinstance(include, list):
                problems.append(f"{where}: the matrix is not a list of include entries")
                include = []
            for n, entry in enumerate(include):
                place = f"{where}, matrix.include[{n}]"
                problems += unknown_keys(entry, MATRIX_ENTRY_KEYS, place)
                arch = entry.get("arch") if isinstance(entry, dict) else None
                if (
                    isinstance(arch, str)
                    and arch in EXPECTED_RUNNERS
                    and entry.get("runner") != EXPECTED_RUNNERS[arch]
                ):
                    problems.append(
                        f"{place}: the {arch} runner is {entry.get('runner')!r}, expected {EXPECTED_RUNNERS[arch]!r}"
                    )
                if not isinstance(arch, str):
                    problems.append(f"{place} has no arch")
                elif arch == gate.GATE_ARCH:
                    continue
                elif f"matrix:{arch}" in gate.CI_ONLY:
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
        if key not in seen_keys:
            what = "architecture" if key.startswith("matrix:") else "step"
            problems.append(
                f"CI_ONLY names {key!r}, which is no {what} of ci.yml (stale)"
            )
    return problems


def trigger_problems(ci):
    """`on:` must keep CI running on pushes to `dev` and on pull requests (as it does today); a workflow that stopped
    running on `dev` would leave the gate's parity with a CI that never runs."""
    on = ci.get("on", ci.get(True))
    if not isinstance(on, dict):
        return ["the trigger `on` is not a mapping with push and pull_request"]
    problems = []
    push = on.get("push")
    branches = push.get("branches") if isinstance(push, dict) else None
    if not isinstance(branches, list) or "dev" not in branches:
        problems.append("the push trigger does not cover the branch dev")
    if not isinstance(on.get("pull_request"), dict):
        problems.append("there is no pull_request trigger")
    problems += unknown_keys(on, TRIGGER_EVENTS, "the trigger")
    for event, allowed in (("push", PUSH_BRANCHES), ("pull_request", PR_BRANCHES)):
        spec = on.get(event)
        if isinstance(spec, dict):
            problems += unknown_keys(spec, {"branches"}, f"the {event} trigger")
            extra = [b for b in spec.get("branches") or [] if b not in allowed]
            if extra:
                problems.append(
                    f"the {event} trigger covers {extra}, not in {sorted(allowed)}"
                )
    if "workflow_dispatch" in on and on["workflow_dispatch"] not in (None, {}):
        problems.append("workflow_dispatch takes no inputs or other settings")
    return problems + concurrency_problems(ci.get("concurrency"))


def concurrency_problems(concurrency):
    """The group, and a cancel-in-progress that spares dev (and, since pushes to main run CI, main)."""
    if not isinstance(concurrency, dict):
        return ["there is no concurrency mapping"]
    problems = unknown_keys(concurrency, {"group", "cancel-in-progress"}, "concurrency")
    if concurrency.get("group") != CONCURRENCY_GROUP:
        problems.append(f"concurrency group is {concurrency.get('group')!r}")
    if concurrency.get("cancel-in-progress") not in CANCEL_EXPRESSIONS:
        problems.append(
            f"concurrency cancel-in-progress is {concurrency.get('cancel-in-progress')!r}, not one of the known expressions"
        )
    return problems


def workflow_file_problems(names):
    """The reader opens ci.yml only, so ci.yml must be the only workflow file."""
    if sorted(names) != ["ci.yml"]:
        return [f"the workflow files are {sorted(names)}, not exactly ['ci.yml']"]
    return []


def action_problems(action, with_, label, gate):
    """The `with:` of an action, exactly as expected; the lychee ones are compared in lychee_problems."""
    if action not in ACTION_WITH:
        return []  # reported as not named in CI_ONLY by the caller
    if with_ is None:
        with_ = {}
    expected = ACTION_WITH[action]
    if not isinstance(with_, dict):
        return [f"unparsed key (not a mapping) at {label}, with"]
    if action == LYCHEE_ACTION:
        return unknown_keys(with_, expected, f"{label}, with")
    problems = unknown_keys(with_, expected, f"{label}, with")
    for key, value in expected.items():
        if with_.get(key) != value:
            problems.append(
                f"{label}: with.{key} is {with_.get(key)!r}, expected {value!r}"
            )
    return problems


def lychee_problems(step, gate, steps):
    problems = []
    with_ = step.get("with") or {}
    if str(with_.get("lycheeVersion", "")).lstrip("v") != gate.LYCHEE_VERSION:
        problems.append(
            f"ci.yml pins lychee {with_.get('lycheeVersion')}, the gate expects {gate.LYCHEE_VERSION}"
        )
    if with_.get("jobSummary") is not LYCHEE_JOB_SUMMARY:
        problems.append(f"lychee jobSummary is {with_.get('jobSummary')!r}")
    tokens = shlex.split(str(with_.get("args", "")))
    flags, target = [], None
    i = 0
    while i < len(tokens):
        if tokens[i] == "--files-from":
            target = tokens[i + 1] if i + 1 < len(tokens) else None
            i += 2
            continue
        if tokens[i].startswith("-"):
            flags.append(tokens[i])
        else:
            problems.append(f"lychee args carry a bare word {tokens[i]!r}")
        i += 1
    if flags != list(gate.LYCHEE_FLAGS):
        problems.append(
            f"lychee flags differ: ci.yml {flags}, the gate {list(gate.LYCHEE_FLAGS)}"
        )
    listing = [
        s["run"].strip()
        for s in steps
        if isinstance(s, dict)
        and isinstance(s.get("run"), str)
        and "git ls-files" in s["run"]
    ]
    name = target.rsplit("/", 1)[-1] if target else None
    if not name or not any(c.endswith(f'/{name}"') for c in listing):
        problems.append(
            f"lychee reads {target!r}, which no `git ls-files` step of ci.yml writes"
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


def job_of(ci):
    return ci["jobs"]["check"]


def step_named(ci, fragment):
    return next(s for s in steps_of(ci) if fragment in str(s.get("uses", s.get("run"))))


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
        step_named(d, "ruff check")["run"] = "uv run ruff check --select ALL"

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
        lambda d: job_of(d)["strategy"]["matrix"]["include"].append(
            {"arch": "riscv64", "runner": "x"}
        )
    )
    problems = parity_problems(ci, gate_of())
    assert any("riscv64" in p for p in problems), problems


RUNNER_PLANTS = {
    "arm64 on an amd64 label": lambda d: job_of(d)["strategy"]["matrix"]["include"][
        1
    ].update({"runner": "ubuntu-24.04"}),
    "amd64 on an arm label": lambda d: job_of(d)["strategy"]["matrix"]["include"][
        0
    ].update({"runner": "ubuntu-24.04-arm"}),
    "arm64 entry removed": lambda d: job_of(d)["strategy"]["matrix"]["include"].pop(1),
    "runs-on a fixed label": lambda d: job_of(d).update({"runs-on": "ubuntu-24.04"}),
    "runs-on removed": lambda d: job_of(d).pop("runs-on"),
}


@pytest.mark.parametrize("shape", sorted(RUNNER_PLANTS))
def test_a_changed_runner_turns_the_test_red(shape):
    problems = parity_problems(ci_with(RUNNER_PLANTS[shape]), gate_of())
    assert problems, f"{shape}: parity stayed green"


def test_a_variable_added_to_the_job_environment_turns_the_test_red():
    ci = ci_with(lambda d: job_of(d)["env"].update({"CI_FLAG": "1"}))
    problems = parity_problems(ci, gate_of())
    assert any("CI_FLAG" in p for p in problems), problems


def test_a_changed_lychee_pin_or_flag_turns_the_test_red():
    def pin(d):
        step_named(d, "lychee")["with"]["lycheeVersion"] = "v9.9.9"

    def flag(d):
        step_named(d, "lychee")["with"]["args"] = (
            "--no-progress --offline --include-fragments --verbose --files-from x"
        )

    assert any("9.9.9" in p for p in parity_problems(ci_with(pin), gate_of()))
    assert any("--verbose" in p for p in parity_problems(ci_with(flag), gate_of()))


def test_a_ci_only_entry_whose_step_left_ci_is_stale():
    def mutate(d):
        job_of(d)["steps"] = [s for s in steps_of(d) if s.get("run") != "uname -m"]

    problems = parity_problems(ci_with(mutate), gate_of())
    assert any("uname -m" in p and "stale" in p for p in problems), problems


# ------------------------------------------------------------------------- settings the reader used to ignore (review P2)


PLANTS = {
    "step working-directory": lambda d: step_named(d, "ruff check").update(
        {"working-directory": "org"}
    ),
    "step env": lambda d: step_named(d, "ruff check").update(
        {"env": {"RUFF_NO_CACHE": "1"}}
    ),
    "step shell": lambda d: step_named(d, "ruff check").update({"shell": "bash"}),
    "step if": lambda d: step_named(d, "ruff check").update({"if": "false"}),
    "step continue-on-error": lambda d: step_named(d, "ruff check").update(
        {"continue-on-error": True}
    ),
    "job defaults": lambda d: job_of(d).update(
        {"defaults": {"run": {"working-directory": "org"}}}
    ),
    "job if": lambda d: job_of(d).update({"if": "false"}),
    "job continue-on-error": lambda d: job_of(d).update({"continue-on-error": True}),
    "workflow env": lambda d: d.update({"env": {"X": "1"}}),
    "workflow defaults": lambda d: d.update({"defaults": {"run": {"shell": "sh"}}}),
    "matrix as a list": lambda d: job_of(d)["strategy"].update(
        {"matrix": {"arch": ["arm64"]}}
    ),
    "matrix exclude": lambda d: job_of(d)["strategy"]["matrix"].update(
        {"exclude": [{"arch": "amd64"}]}
    ),
    "matrix entry with an extra key": lambda d: job_of(d)["strategy"]["matrix"][
        "include"
    ][0].update({"if": "no"}),
    "checkout fetch-depth": lambda d: step_named(d, "checkout")["with"].update(
        {"fetch-depth": 1}
    ),
    "setup-uv version": lambda d: step_named(d, "setup-uv")["with"].update(
        {"version": "0.1.0"}
    ),
    "setup-uv extra key": lambda d: step_named(d, "setup-uv")["with"].update(
        {"python-version": "3"}
    ),
    "lychee fail": lambda d: step_named(d, "lychee")["with"].update({"fail": False}),
    "lychee short flag": lambda d: step_named(d, "lychee")["with"].update(
        {
            "args": '-v --no-progress --offline --include-fragments --files-from "${{ runner.temp }}/markdown-files.txt"'
        }
    ),
    "lychee files-from target": lambda d: step_named(d, "lychee")["with"].update(
        {
            "args": '--no-progress --offline --include-fragments --files-from "${{ runner.temp }}/other.txt"'
        }
    ),
    "run is null": lambda d: step_named(d, "ruff check").update({"run": None}),
    "a job without steps": lambda d: job_of(d).pop("steps"),
    "a matrix entry without arch": lambda d: job_of(d)["strategy"]["matrix"][
        "include"
    ].append({"runner": "x"}),
}


@pytest.mark.parametrize("shape", sorted(PLANTS))
def test_a_setting_the_reader_does_not_understand_turns_the_test_red(shape):
    problems = parity_problems(ci_with(PLANTS[shape]), gate_of())
    assert problems, f"{shape}: parity stayed green"


TRIGGER_PLANTS = {
    "workflow_dispatch only": lambda d: d.update({True: {"workflow_dispatch": {}}}),
    "push without dev": lambda d: d[True]["push"].update({"branches": ["ci-trial/**"]}),
    "push removed": lambda d: d[True].pop("push"),
    "no pull_request": lambda d: d[True].pop("pull_request"),
    "on as a string": lambda d: d.update({True: "push"}),
}


@pytest.mark.parametrize("shape", sorted(TRIGGER_PLANTS))
def test_a_changed_trigger_turns_the_test_red(shape):
    problems = parity_problems(ci_with(TRIGGER_PLANTS[shape]), gate_of())
    assert problems, f"{shape}: parity stayed green"


def test_a_second_workflow_file_turns_the_test_red():
    assert workflow_file_problems(["ci.yml", "release.yml"])
    assert workflow_file_problems([]) and workflow_file_problems(["other.yml"])


def test_the_real_workflow_directory_holds_exactly_ci_yml():
    names = [p.name for p in CI_YML.parent.iterdir()]
    assert workflow_file_problems(names) == []


def test_an_unknown_key_is_reported_as_unparsed_with_its_place():
    problems = parity_problems(
        ci_with(lambda d: step_named(d, "ruff check").update({"shell": "bash"})),
        gate_of(),
    )
    assert any(
        p.startswith("unparsed key shell at job check, step") for p in problems
    ), problems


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


# ------------------------------------------------------------------------------------------------- declared product jobs

SHA = "3d3c42e5aac5ba805825da76410c181273ba90b1"
PRODUCT_TABLE = {"prod": {"owner": "S0/test", "reason": "a product job for the test"}}


def product_job(**over):
    job = {
        "name": "prod (${{ matrix.arch }})",
        "runs-on": "${{ matrix.runner }}",
        "timeout-minutes": 30,
        "strategy": {
            "fail-fast": False,
            "matrix": {
                "include": [
                    {"arch": "amd64", "runner": "ubuntu-24.04"},
                    {"arch": "arm64", "runner": "ubuntu-24.04-arm"},
                ]
            },
        },
        "steps": [
            {
                "name": "Check out",
                "uses": f"actions/checkout@{SHA}",
                "with": {"persist-credentials": False},
            },
            {"name": "Tests", "run": "cargo test --locked --workspace"},
        ],
    }
    job.update(over)
    return job


CANCEL_SPARING_MAIN = (
    "${{ github.ref != 'refs/heads/dev' && github.ref != 'refs/heads/main' }}"
)


def gate_only_ci():
    """ci.yml as it is without any declared product job, so these tests hold whether or not the product run has landed them."""
    ci = copy.deepcopy(real_ci())
    ci["jobs"] = {k: v for k, v in ci["jobs"].items() if k not in PRODUCT_JOBS}
    return ci


def with_product(job, table=PRODUCT_TABLE):
    ci = gate_only_ci()
    ci["jobs"]["prod"] = job
    return parity_problems(ci, gate_of(), table)


def test_the_real_product_table_names_the_declared_jobs_with_owner_and_reason():
    assert set(PRODUCT_JOBS) == {"mcp", "image", "changes"}
    assert all(e["owner"] and e["reason"] for e in PRODUCT_JOBS.values())


def test_a_declared_product_job_with_a_plain_checkout_is_accepted():
    assert with_product(product_job()) == []


def test_an_undeclared_extra_job_is_still_red():
    problems = with_product(product_job(), table={})
    assert any("fetch-depth" in p for p in problems), problems


def _steps_plus(step):
    return [*product_job()["steps"], step]


PRODUCT_BAD = {
    "unpinned action": (
        lambda: product_job(
            steps=_steps_plus({"name": "x", "uses": "actions/cache@v4"})
        ),
        "pinned",
    ),
    "secrets reference": (
        lambda: product_job(
            steps=_steps_plus({"name": "x", "run": "echo ${{ secrets.TOKEN }}"})
        ),
        "secrets",
    ),
    "github token": (
        lambda: product_job(
            steps=_steps_plus({"name": "x", "run": "echo ${{ secrets.GITHUB_TOKEN }}"})
        ),
        "secrets",
    ),
    "docker push": (
        lambda: product_job(
            steps=_steps_plus({"name": "x", "run": "docker push example/img:1"})
        ),
        "docker push",
    ),
    "docker login": (
        lambda: product_job(
            steps=_steps_plus({"name": "x", "run": "docker login ghcr.io"})
        ),
        "docker login",
    ),
    "registry login action": (
        lambda: product_job(
            steps=_steps_plus({"name": "x", "uses": f"docker/login-action@{SHA}"})
        ),
        "login",
    ),
    "wide permissions": (
        lambda: product_job(permissions={"contents": "write"}),
        "permissions",
    ),
    "odd runner": (
        lambda: product_job(**{"runs-on": "self-hosted", "strategy": None}),
        "runner",
    ),
}


@pytest.mark.parametrize("shape", sorted(PRODUCT_BAD))
def test_a_declared_product_job_of_a_bad_shape_is_red(shape):
    make, word = PRODUCT_BAD[shape]
    job = make()
    if job.get("strategy") is None:
        job.pop("strategy")
    problems = with_product(job)
    assert any(word in p for p in problems), problems


def test_a_product_job_may_use_needs_if_outputs_and_step_id_env_if_with_and_a_pinned_cache():
    job = product_job(
        needs="changes",
        **{"if": "needs.changes.outputs.run == 'true'"},
        outputs={"run": "${{ steps.f.outputs.run }}"},
        steps=[
            {"name": "Check out", "uses": f"actions/checkout@{SHA}"},
            {
                "name": "Cache",
                "id": "cache",
                "uses": f"actions/cache@{SHA}",
                "with": {"path": "x", "key": "k"},
            },
            {
                "name": "Run",
                "id": "f",
                "if": "steps.cache.outputs.cache-hit != 'true'",
                "env": {"A": "${{ github.sha }}"},
                "run": "bash build/image/check.sh img vol",
            },
        ],
    )
    assert with_product(job) == []


@pytest.mark.parametrize("key", ["shell", "working-directory", "continue-on-error"])
def test_a_product_step_key_outside_the_allow_list_is_red(key):
    job = product_job()
    job["steps"][1][key] = "x"
    problems = with_product(job)
    assert any(f"unparsed key {key}" in p for p in problems), problems


def test_a_check_only_rule_does_not_bind_a_product_job():
    """The gate's CHECKS are steps of `check` only: a product job without `uv run ruff` is fine."""
    assert with_product(product_job()) == []


def with_trigger(mutate):
    return parity_problems(ci_with(mutate), gate_of())


def test_pushes_to_main_and_manual_runs_are_accepted():
    def mutate(d):
        d[True]["push"]["branches"].append("main")
        d[True]["workflow_dispatch"] = None
        d["concurrency"]["cancel-in-progress"] = CANCEL_SPARING_MAIN

    assert with_trigger(mutate) == []


TRIGGER_EXTRAS = {
    "a schedule": lambda d: d[True].update({"schedule": [{"cron": "0 0 * * *"}]}),
    "pull_request_target": lambda d: d[True].update({"pull_request_target": {}}),
    "push of tags": lambda d: d[True]["push"].update({"tags": ["*"]}),
    "push to another branch": lambda d: d[True]["push"]["branches"].append("release"),
    "pull_request to another branch": lambda d: d[True]["pull_request"][
        "branches"
    ].append("release"),
    "workflow_dispatch with inputs": lambda d: d[True].update(
        {"workflow_dispatch": {"inputs": {"x": {"default": "1"}}}}
    ),
    "another cancel-in-progress": lambda d: d["concurrency"].update(
        {"cancel-in-progress": "${{ github.ref != 'refs/heads/release' }}"}
    ),
    "another concurrency group": lambda d: d["concurrency"].update({"group": "x"}),
}


@pytest.mark.parametrize("shape", sorted(TRIGGER_EXTRAS))
def test_any_other_trigger_or_concurrency_change_stays_red(shape):
    assert with_trigger(TRIGGER_EXTRAS[shape]), f"{shape}: parity stayed green"


def test_read_only_job_permissions_are_accepted():
    assert with_product(product_job(permissions={"contents": "read"})) == []


def test_a_declared_product_job_absent_from_ci_yml_is_stale():
    ci = gate_only_ci()
    problems = parity_problems(ci, gate_of(), PRODUCT_TABLE, not_yet_landed=set())
    assert any("prod" in p and "stale" in p for p in problems), problems


def test_the_mirror_rules_still_bind_check_when_product_jobs_exist():
    ci = gate_only_ci()
    ci["jobs"]["prod"] = product_job()
    ci["jobs"]["check"]["steps"].append({"name": "New", "run": "echo surprise"})
    problems = parity_problems(ci, gate_of(), PRODUCT_TABLE)
    assert any("echo surprise" in p for p in problems), problems
