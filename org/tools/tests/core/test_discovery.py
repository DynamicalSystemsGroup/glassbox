"""Rule discovery: a module dropped into the rules directory adds its rules (S0/WP2a, unit U2)."""

import textwrap

import pytest
from conftest import put, run_check
from recordslib.discovery import RuleError, discover_rules


def write_rule(dirpath, name, body):
    dirpath.mkdir(parents=True, exist_ok=True)
    (dirpath / f"{name}.py").write_text(textwrap.dedent(body))


def test_no_rules_directory_means_no_rules(tmp_path):
    assert discover_rules(tmp_path / "absent") == []


def test_discovers_modules_in_name_order(tmp_path):
    d = tmp_path / "rules"
    write_rule(d, "b_mod", 'RULES = {"b-rule": "b"}\ndef run(ctx):\n    return []\n')
    write_rule(d, "a_mod", 'RULES = {"a-rule": "a"}\ndef run(ctx):\n    return []\n')
    write_rule(d, "_private", "raise RuntimeError('never loaded')\n")
    found = discover_rules(d)
    assert [m.__name__.rsplit(".", 1)[-1] for m in found] == ["a_mod", "b_mod"]


def test_duplicate_rule_id_is_refused(tmp_path):
    d = tmp_path / "rules"
    write_rule(d, "a", 'RULES = {"x": "x"}\ndef run(ctx):\n    return []\n')
    write_rule(d, "b", 'RULES = {"x": "x"}\ndef run(ctx):\n    return []\n')
    with pytest.raises(RuleError):
        discover_rules(d)


def test_module_without_rules_or_run_is_refused(tmp_path):
    d = tmp_path / "rules"
    write_rule(d, "bad", "X = 1\n")
    with pytest.raises(RuleError):
        discover_rules(d)


def test_rule_findings_join_the_report(tree, tmp_path):
    from recordslib import cli

    d = tmp_path / "rules"
    write_rule(
        d,
        "extra",
        """
        from recordslib.findings import Finding

        RULES = {"extra-rule": "always complains about ops/x.yaml"}

        def run(ctx):
            yield Finding("extra-rule", "ops/x.yaml", None, "planted")
        """,
    )
    put(tree, "ops/limits.yaml", "a: 1\n")
    import io
    from contextlib import redirect_stdout

    buf = io.StringIO()
    with redirect_stdout(buf):
        code = cli.main(["check", "--root", str(tree), "--rules-dir", str(d)])
    assert code == 1
    assert "extra-rule ops/x.yaml: planted" in buf.getvalue().splitlines()


def test_rule_that_raises_exits_two(tree, tmp_path):
    from recordslib import cli

    d = tmp_path / "rules"
    write_rule(
        d, "boom", 'RULES = {"boom": "b"}\ndef run(ctx):\n    raise ValueError("x")\n'
    )
    assert cli.main(["check", "--root", str(tree), "--rules-dir", str(d)]) == 2


def test_finding_format():
    from recordslib.findings import Finding

    assert Finding("r", "a/b", 3, "m").format() == "r a/b:3: m"
    assert Finding("r", "a/b", None, "m").format() == "r a/b: m"
    run_check  # noqa: B018
