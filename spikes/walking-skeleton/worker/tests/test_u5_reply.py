"""THROWAWAY SPIKE (S0/WP7-U5): what makes a tool reply body acceptable as carrying the meaning as unconfirmed."""

from pathlib import Path

import pytest
from checks import cli

PLANTED = Path(__file__).resolve().parent.parent / "test" / "planted" / "walk"


def _findings(name):
    return cli.reply_findings((PLANTED / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", ["reply-ok.json", "reply-binder-named-confirmed.json"])
def test_legitimate_replies_pass(name):
    assert _findings(name) == []


@pytest.mark.parametrize(
    "name,text",
    [
        ("reply-omits-field.json", "meaning.confirmation is None"),
        ("reply-no-meaning.json", "no `meaning` object"),
        ("reply-says-confirmed.json", "not 'unconfirmed'"),
        ("reply-hidden-confirmed.json", "confirmed is True"),
        ("reply-forged-newline.json", "control character"),
    ],
)
def test_planted_replies_are_refused_for_their_reason(name, text):
    assert any(text in f for f in _findings(name)), _findings(name)


def test_a_body_that_is_not_json_is_refused():
    assert cli.reply_findings("not json")


def test_a_nested_confirmation_that_is_not_unconfirmed_is_refused():
    body = '{"meaning":{"confirmation":"unconfirmed","reflection":{"confirmation":"confirmed"}}}'
    assert cli.reply_findings(body)
