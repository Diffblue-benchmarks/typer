from enum import Enum

import click
import pytest

from typer._types import TyperChoice


class Color(Enum):
    RED = "red"
    GREEN = "green"
    BLUE = "blue"


def test_normalize_choice_with_enum_value():
    choice_type = TyperChoice([c.value for c in Color])
    result = choice_type.normalize_choice(Color.RED, None)
    assert result == "red"


def test_normalize_choice_with_string_value():
    choice_type = TyperChoice(["foo", "bar"])
    result = choice_type.normalize_choice("foo", None)
    assert result == "foo"


def test_normalize_choice_with_ctx_token_normalize_func():
    choice_type = TyperChoice(["foo", "bar"])
    ctx = click.Context(click.Command("test"))
    ctx.token_normalize_func = lambda x: x.upper()
    result = choice_type.normalize_choice("foo", ctx)
    assert result == "FOO"


def test_normalize_choice_case_insensitive():
    choice_type = TyperChoice(["foo", "bar"], case_sensitive=False)
    result = choice_type.normalize_choice("FOO", None)
    assert result == "foo"


def test_normalize_choice_enum_case_insensitive():
    choice_type = TyperChoice([c.value for c in Color], case_sensitive=False)
    result = choice_type.normalize_choice(Color.GREEN, None)
    assert result == "green"


def test_normalize_choice_ctx_no_token_normalize_func():
    choice_type = TyperChoice(["foo", "bar"])
    ctx = click.Context(click.Command("test"))
    ctx.token_normalize_func = None
    result = choice_type.normalize_choice("foo", ctx)
    assert result == "foo"
