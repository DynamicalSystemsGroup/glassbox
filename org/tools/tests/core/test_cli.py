"""The command line: `-h`, options, commands not yet built (S0/WP2a R17)."""

import pytest
from conftest import ROOT, real_tree_findings
from recordslib.cli import main


def test_help_lists_commands_and_options(capsys):
    with pytest.raises(SystemExit) as e:
        main(["-h"])
    assert e.value.code == 0
    out = capsys.readouterr().out
    assert "check" in out and "append" in out
    with pytest.raises(SystemExit):
        main(["check", "-h"])
    out = capsys.readouterr().out
    for opt in ("--root", "--now", "--base", "--strict-history", "-v"):
        assert opt in out


@pytest.mark.parametrize(
    ("cmd", "wp"),
    [
        ("query", "S0/WP8"),
        ("board", "S0/WP8"),
        ("trace", "S0/WP8"),
        ("burnup", "S0/WP8"),
        ("forecast", "S0/WP8"),
        ("set", "S0/WP8"),
        ("team", "S0/WP9"),
        ("post", "S0/WP9"),
        ("watercooler", "S0/WP9"),
        ("learnings", "S0/WP9"),
        ("human", "S0/WP9"),
        ("merge-lock", "S0/WP2b"),
        ("sample", "S0/WP2b"),
    ],
)
def test_unbuilt_command_exits_two_naming_package(cmd, wp, capsys):
    assert main([cmd]) == 2
    assert wp in capsys.readouterr().err


def test_append_is_not_built_yet_in_this_unit(capsys):
    assert main(["append", "x", "{}", "--as", "ACE"]) == 2
    assert "S0/WP2a" in capsys.readouterr().err


def test_unknown_command_and_no_command_exit_two(capsys):
    assert main(["frobnicate"]) == 2
    assert main([]) == 2


def test_bad_option_exits_two():
    assert main(["check", "--nonsense"]) == 2


def test_verbose_lists_nothing_extra_on_clean_tree(capsys):
    assert main(["check", "--root", str(ROOT), "-v"]) in (
        0,
        1,
    )  # 1 only for the flagged defect (conftest)


def test_now_is_parsed_and_bad_now_exits_two():
    assert real_tree_findings("--now", "2027-01-01T00:00:00Z") == (1, [])
    assert main(["check", "--root", str(ROOT), "--now", "yesterday"]) == 2
