"""THROWAWAY SPIKE (S0/WP7-U5): what makes a tool reply body acceptable as carrying the meaning as unconfirmed."""

from pathlib import Path

import pytest
from checks import cli

PLANTED = Path(__file__).resolve().parent.parent / "test" / "planted" / "walk"


def _findings(name):
    return cli.reply_findings((PLANTED / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", ["reply-ok.json", "reply-binder-named-affirmed.json", "reply-honest-full.json"])
def test_legitimate_replies_pass(name):
    assert _findings(name) == []


@pytest.mark.parametrize(
    "name,text",
    [
        ("reply-omits-field.json", "meaning.confirmation is None"),
        ("reply-no-meaning.json", "no `meaning` object"),
        ("reply-says-affirmed.json", "not 'unconfirmed'"),
        ("reply-hidden-affirmed.json", ".confirmed is not an allowed field"),
        ("reply-stray-top.json", "$.verdict is not an allowed field"),
        ("reply-stray-deep.json", ".flags[0].extra is not an allowed field"),
        ("reply-object-in-leaf.json", ".statement must be a plain value"),
        ("reply-object-for-list.json", "$.meaning.reflection.binders must be a list"),
        ("reply-list-for-object.json", "$.meaning.reflection must be an object"),
        ("reply-null-for-object.json", "$.meaning.reflection must be an object"),
        ("reply-object-in-plain-list.json", "$.meaning.reflection.types[0] must be a plain value, not an object"),
        ("reply-case-variant.json", "$.meaning.reflection.Statement is not an allowed field"),
        ("reply-case-variant.json", "$.meaning.reflection.Binders is not an allowed field"),
        ("reply-forged-newline.json", "control character"),
    ],
)
def test_planted_replies_are_refused_for_their_reason(name, text):
    assert any(text in f for f in _findings(name)), _findings(name)


@pytest.mark.parametrize("bad", ["a\u2028b", "a\u202eb", "a\u200bb", "a\tb", "a\x7fb", "a\u00adb"])
def test_any_non_printable_character_is_refused(bad):
    body = '{"meaning":{"confirmation":"unconfirmed","reflection":{"statement":%s}}}' % __import__("json").dumps(bad)
    assert any("control character" in f for f in cli.reply_findings(body)), bad


def test_ordinary_unicode_is_not_refused():
    body = '{"meaning":{"confirmation":"unconfirmed","reflection":{"statement":"∀ x : ℝ, x ≤ x"}}}'
    assert cli.reply_findings(body) == []


def test_a_body_that_is_not_json_is_refused():
    assert cli.reply_findings("not json")


def test_a_nested_confirmation_that_is_not_unconfirmed_is_refused():
    body = '{"meaning":{"confirmation":"unconfirmed","reflection":{"confirmation":"confirmed"}}}'
    assert cli.reply_findings(body)
