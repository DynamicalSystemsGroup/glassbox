"""Cross-references that can run today: traces, dependencies, blast zones, capability owners (S0/WP2a R12)."""

from chelpers import board, check, edit, make_tree, plan, put, rule, sub_scope, wp_scope

WP = "ops/work-packages"


def tree_with_scope(tmp_path, **kw):
    t = make_tree(tmp_path)
    put(t, f"{WP}/S3/WP1-scope-of-work.md", wp_scope("S3", 1, **kw))
    return t


def test_a_clean_scope_passes(tmp_path):
    assert check(tree_with_scope(tmp_path)) == (0, [])


def test_trace_to_a_missing_requirement_is_refused(tmp_path):
    code, lines = check(tree_with_scope(tmp_path, traces=("R-99",)))
    assert code == 1
    (ln,) = rule(lines, "xref-trace-unresolved")
    assert "R-99" in ln and "WP1-scope-of-work.md" in ln


def test_trace_to_a_missing_goal_or_deliverable_is_refused(tmp_path):
    _, lines = check(tree_with_scope(tmp_path, traces=("MG99", "R-1")))
    assert "MG99" in rule(lines, "xref-trace-unresolved")[0]


def test_serves_naming_nothing_is_refused(tmp_path):
    _, lines = check(tree_with_scope(tmp_path, serves=("S3/WP1-G9",)))
    assert "S3/WP1-G9" in rule(lines, "xref-trace-unresolved")[0]


def test_serves_a_goal_of_its_own_scope_passes(tmp_path):
    assert check(tree_with_scope(tmp_path, serves=("S3/WP1-G1",))) == (0, [])


def test_trace_to_another_packages_requirement_resolves_when_its_scope_exists(tmp_path):
    t = tree_with_scope(tmp_path, traces=("S3/WP2-R1",))
    _, lines = check(t)
    assert rule(lines, "xref-trace-unresolved")  # no scope of S3/WP2
    put(t, f"{WP}/S3/WP2-scope-of-work.md", wp_scope("S3", 2))
    assert check(t) == (0, [])


def test_trace_to_a_subsystem_requirement_needs_its_scope_md(tmp_path):
    t = tree_with_scope(tmp_path, traces=("S4-R1",))
    assert check(t) == (0, [])  # S4 has no scope.md: the rule did not run for it
    put(t, f"{WP}/S4/scope.md", sub_scope("S4"))
    assert check(t) == (0, [])
    put(
        t,
        f"{WP}/S4/scope.md",
        sub_scope("S4", reqs=()).replace(
            "requirements:\n",
            "requirements:\n  - {id: S4-R7, text: r, traces_to: [R-1], verified_by: v, validated_by: null}\n",
        ),
    )
    _, lines = check(t)
    assert rule(lines, "xref-trace-unresolved")


def test_the_unrun_subsystem_trace_is_listed_in_verbose(tmp_path, capsys):
    from chelpers import run_cli

    t = tree_with_scope(tmp_path, traces=("S4-R1",))
    run_cli(t, "-v")
    assert "S4" in capsys.readouterr().err


def test_mission_file_missing_with_a_scope_present_is_a_finding(tmp_path):
    t = tree_with_scope(tmp_path)
    (t / ".git").mkdir()
    (t / "org/missions/1/mission.yaml").unlink()
    code, lines = check(t)
    assert code == 1 and rule(lines, "xref-data-unreadable")


def test_mission_file_missing_with_no_scope_is_not_a_finding(tmp_path):
    t = make_tree(tmp_path)
    (t / "org/missions/1/mission.yaml").unlink()
    assert check(t) == (0, [])


def test_dependency_on_a_package_in_a_plan_passes(tmp_path):
    t = make_tree(tmp_path)
    put(
        t,
        f"{WP}/S3/plan.yaml",
        plan(
            "S3",
            ("S3/WP1", "approved", []),
            ("S3/WP2", "proposed", ["S3/WP1", "gate:mission-merge"]),
        ),
    )
    assert check(t) == (0, [])


def test_dependency_on_a_missing_package_is_refused(tmp_path):
    t = make_tree(tmp_path)
    put(t, f"{WP}/S3/plan.yaml", plan("S3", ("S3/WP2", "proposed", ["S3/WP7"])))
    code, lines = check(t)
    assert code == 1
    (ln,) = rule(lines, "xref-depends-unresolved")
    assert "S3/WP7" in ln and ln.split()[1].rstrip(":") == f"{WP}/S3/plan.yaml"


def test_dependency_on_a_dropped_package_is_refused(tmp_path):
    t = make_tree(tmp_path)
    put(
        t,
        f"{WP}/S3/plan.yaml",
        plan("S3", ("S3/WP1", "dropped", []), ("S3/WP2", "proposed", ["S3/WP1"])),
    )
    _, lines = check(t)
    assert "dropped" in rule(lines, "xref-depends-unresolved")[0]


def test_dependency_on_a_package_of_another_subsystem_resolves(tmp_path):
    t = make_tree(tmp_path)
    put(t, f"{WP}/S4/plan.yaml", plan("S4", ("S4/WP1", "approved", [])))
    put(t, f"{WP}/S3/plan.yaml", plan("S3", ("S3/WP2", "proposed", ["S4/WP1"])))
    assert check(t) == (0, [])


def test_dependency_on_an_unknown_gate_is_refused(tmp_path):
    t = make_tree(tmp_path)
    put(
        t,
        f"{WP}/S3/plan.yaml",
        plan("S3", ("S3/WP2", "proposed", ["gate:no-such-gate"])),
    )
    _, lines = check(t)
    assert "no-such-gate" in rule(lines, "xref-depends-unresolved")[0]


def test_gates_file_missing_while_a_gate_is_named_is_a_finding(tmp_path):
    t = make_tree(tmp_path)
    (t / ".git").mkdir()
    put(
        t,
        f"{WP}/S3/plan.yaml",
        plan("S3", ("S3/WP2", "proposed", ["gate:mission-merge"])),
    )
    (t / "org/gates.yaml").unlink()
    _, lines = check(t)
    assert rule(lines, "xref-data-unreadable")


def test_board_dependency_on_a_unit_and_a_missing_unit(tmp_path):
    t = make_tree(tmp_path)
    put(t, f"{WP}/S3/plan.yaml", plan("S3", ("S3/WP1", "approved", [])))
    put(
        t,
        f"{WP}/S3/board.yaml",
        board(("S3/WP1-U1", "planned", []), ("S3/WP1-U2", "planned", ["S3/WP1-U1"])),
    )
    assert check(t) == (0, [])
    edit(
        t,
        f"{WP}/S3/board.yaml",
        'depends_on: ["S3/WP1-U1"]',
        'depends_on: ["S3/WP1-U9"]',
    )
    _, lines = check(t)
    assert "S3/WP1-U9" in rule(lines, "xref-depends-unresolved")[0]


def test_a_dependency_that_is_prose_is_refused(tmp_path):
    t = make_tree(tmp_path)
    put(t, f"{WP}/S3/plan.yaml", plan("S3", ("S3/WP2", "proposed", ["when ready"])))
    _, lines = check(t)
    assert rule(lines, "xref-depends-unresolved")


def test_contract_dependencies_are_not_checked_and_say_so(tmp_path, capsys):
    from chelpers import run_cli

    t = make_tree(tmp_path)
    put(t, f"{WP}/S3/plan.yaml", plan("S3", ("S3/WP2", "proposed", ["contract:c1@1"])))
    assert run_cli(t, "-v")[0] == 0
    assert "contract" in capsys.readouterr().err


def test_blast_zone_inside_the_subsystem_files_passes(tmp_path):
    t = tree_with_scope(tmp_path, blast=("src/x/lib/**", "src/x/a.rs"))
    put(t, f"{WP}/S3/scope.md", sub_scope("S3", files=("src/x/**",)))
    assert check(t) == (0, [])


def test_blast_zone_outside_the_subsystem_files_is_refused(tmp_path):
    t = tree_with_scope(tmp_path, blast=("src/x/lib/**", "src/other/**"))
    put(t, f"{WP}/S3/scope.md", sub_scope("S3", files=("src/x/**",)))
    code, lines = check(t)
    assert code == 1
    (ln,) = rule(lines, "xref-blast-outside")
    assert "src/other/**" in ln


def test_blast_zone_is_not_checked_without_the_subsystem_scope_md(tmp_path, capsys):
    from chelpers import run_cli

    t = tree_with_scope(tmp_path, blast=("anywhere/**",))
    assert run_cli(t, "-v")[0] == 0
    assert "S3" in capsys.readouterr().err


def test_capability_with_one_owner_each_passes(tmp_path):
    t = make_tree(tmp_path)
    put(
        t,
        "docs/design/capability-map.yaml",
        "- {capability: a, owner: S1}\n- {capability: b, owner: S2}\n",
    )
    assert check(t) == (0, [])


def test_capability_with_two_owners_is_refused(tmp_path):
    t = make_tree(tmp_path)
    put(
        t,
        "docs/design/capability-map.yaml",
        "- {capability: a, owner: S1}\n- {capability: a, owner: S2}\n",
    )
    code, lines = check(t)
    assert code == 1
    (ln,) = rule(lines, "xref-capability-owner")
    assert "S1" in ln and "S2" in ln


def test_capability_listed_twice_by_one_owner_is_refused(tmp_path):
    t = make_tree(tmp_path)
    put(
        t,
        "docs/design/capability-map.yaml",
        "- {capability: a, owner: S1}\n- {capability: a, owner: S1}\n",
    )
    _, lines = check(t)
    assert rule(lines, "xref-capability-owner")


def test_missing_capability_map_runs_nothing_and_says_so(tmp_path, capsys):
    from chelpers import run_cli

    t = make_tree(tmp_path)
    assert run_cli(t, "-v")[0] == 0
    assert "capability-map" in capsys.readouterr().err


def test_mission_file_unreadable_is_a_finding_even_in_a_bare_tree(tmp_path):
    t = tree_with_scope(tmp_path)
    put(t, "org/missions/1/mission.yaml", "goals: [unclosed\n")
    code, lines = check(t)
    assert code == 1 and rule(lines, "xref-data-unreadable")


def test_mission_file_missing_in_a_bare_tree_is_a_note_only(tmp_path, capsys):
    from chelpers import run_cli

    t = tree_with_scope(tmp_path)
    (t / "org/missions/1/mission.yaml").unlink()
    assert run_cli(t, "-v")[0] == 0
    assert "mission.yaml" in capsys.readouterr().err
