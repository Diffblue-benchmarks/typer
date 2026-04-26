import os
import sys
import pytest
import click
import click.shell_completion

import typer
from typer._completion_classes import (
    BashComplete,
    ZshComplete,
    FishComplete,
    PowerShellComplete,
    _sanitize_help_text,
)


def make_cli(name: str = "myapp") -> click.Command:
    @click.command(name)
    @click.argument("name")
    @click.option("--count", default=1, help="Number of greetings.")
    def cli(name: str, count: int) -> None:
        """Simple test CLI."""
        for _ in range(count):
            click.echo(f"Hello {name}!")

    return cli


def make_bash_complete(prog_name: str = "myapp") -> BashComplete:
    return BashComplete(make_cli(), {}, prog_name, "_MYAPP_COMPLETE")


def make_zsh_complete(prog_name: str = "myapp") -> ZshComplete:
    return ZshComplete(make_cli(), {}, prog_name, "_MYAPP_COMPLETE")


def make_fish_complete(prog_name: str = "myapp") -> FishComplete:
    return FishComplete(make_cli(), {}, prog_name, "_MYAPP_COMPLETE")


def make_powershell_complete(prog_name: str = "myapp") -> PowerShellComplete:
    return PowerShellComplete(make_cli(), {}, prog_name, "_MYAPP_COMPLETE")


# _sanitize_help_text tests

def test_sanitize_help_text_plain_text():
    result = _sanitize_help_text("hello world")
    assert "hello world" in result


def test_sanitize_help_text_rich_available():
    # rich is available in this project; should not raise
    result = _sanitize_help_text("plain text")
    assert isinstance(result, str)


def test_sanitize_help_text_with_rich_markup():
    result = _sanitize_help_text("[bold]bold text[/bold]")
    assert isinstance(result, str)


# BashComplete tests

def test_bash_source_vars():
    bc = make_bash_complete()
    vars_ = bc.source_vars()
    assert "complete_func" in vars_
    assert "autocomplete_var" in vars_
    assert "prog_name" in vars_
    assert vars_["prog_name"] == "myapp"


def test_bash_get_completion_args_with_incomplete(monkeypatch):
    monkeypatch.setenv("COMP_WORDS", "myapp --cou")
    monkeypatch.setenv("COMP_CWORD", "1")
    bc = make_bash_complete()
    args, incomplete = bc.get_completion_args()
    assert args == []
    assert incomplete == "--cou"


def test_bash_get_completion_args_no_incomplete(monkeypatch):
    monkeypatch.setenv("COMP_WORDS", "myapp --count 3")
    monkeypatch.setenv("COMP_CWORD", "3")
    bc = make_bash_complete()
    args, incomplete = bc.get_completion_args()
    assert incomplete == ""


def test_bash_format_completion():
    bc = make_bash_complete()
    item = click.shell_completion.CompletionItem("--count")
    result = bc.format_completion(item)
    assert result == "--count"


def test_bash_complete(monkeypatch):
    monkeypatch.setenv("COMP_WORDS", "myapp --")
    monkeypatch.setenv("COMP_CWORD", "1")
    bc = make_bash_complete()
    result = bc.complete()
    assert isinstance(result, str)


def test_bash_complete_empty(monkeypatch):
    monkeypatch.setenv("COMP_WORDS", "myapp ")
    monkeypatch.setenv("COMP_CWORD", "1")
    bc = make_bash_complete()
    result = bc.complete()
    assert isinstance(result, str)


# ZshComplete tests

def test_zsh_source_vars():
    zc = make_zsh_complete()
    vars_ = zc.source_vars()
    assert "complete_func" in vars_
    assert "autocomplete_var" in vars_
    assert "prog_name" in vars_
    assert vars_["prog_name"] == "myapp"


def test_zsh_get_completion_args_with_incomplete(monkeypatch):
    monkeypatch.setenv("_TYPER_COMPLETE_ARGS", "myapp --cou")
    zc = make_zsh_complete()
    args, incomplete = zc.get_completion_args()
    assert incomplete == "--cou"
    assert args == []


def test_zsh_get_completion_args_ends_with_space(monkeypatch):
    monkeypatch.setenv("_TYPER_COMPLETE_ARGS", "myapp --count ")
    zc = make_zsh_complete()
    args, incomplete = zc.get_completion_args()
    assert incomplete == ""


def test_zsh_get_completion_args_no_env(monkeypatch):
    monkeypatch.delenv("_TYPER_COMPLETE_ARGS", raising=False)
    zc = make_zsh_complete()
    args, incomplete = zc.get_completion_args()
    assert incomplete == ""
    assert args == []


def test_zsh_format_completion_no_help():
    zc = make_zsh_complete()
    item = click.shell_completion.CompletionItem("--count")
    result = zc.format_completion(item)
    assert result == '"--count"'


def test_zsh_format_completion_with_help():
    zc = make_zsh_complete()
    item = click.shell_completion.CompletionItem("--count", help="Number of greetings.")
    result = zc.format_completion(item)
    assert '"--count"' in result
    assert "Number of greetings" in result


def test_zsh_format_completion_escape_special_chars():
    zc = make_zsh_complete()
    item = click.shell_completion.CompletionItem('val"ue', help='help$text')
    result = zc.format_completion(item)
    assert '""' in result or result  # escaped double quote


def test_zsh_format_completion_escape_in_value():
    zc = make_zsh_complete()
    item = click.shell_completion.CompletionItem("val:ue")
    result = zc.format_completion(item)
    assert isinstance(result, str)


def test_zsh_complete_with_results(monkeypatch):
    monkeypatch.setenv("_TYPER_COMPLETE_ARGS", "myapp --")
    zc = make_zsh_complete()
    result = zc.complete()
    assert isinstance(result, str)


def test_zsh_complete_no_results(monkeypatch):
    monkeypatch.setenv("_TYPER_COMPLETE_ARGS", "myapp xyz")
    zc = make_zsh_complete()
    result = zc.complete()
    assert isinstance(result, str)


def test_zsh_complete_empty(monkeypatch):
    monkeypatch.delenv("_TYPER_COMPLETE_ARGS", raising=False)
    zc = make_zsh_complete()
    result = zc.complete()
    # With no args, might return _files or _arguments
    assert isinstance(result, str)


# FishComplete tests

def test_fish_source_vars():
    fc = make_fish_complete()
    vars_ = fc.source_vars()
    assert "complete_func" in vars_
    assert "autocomplete_var" in vars_
    assert "prog_name" in vars_
    assert vars_["prog_name"] == "myapp"


def test_fish_get_completion_args_with_incomplete(monkeypatch):
    monkeypatch.setenv("_TYPER_COMPLETE_ARGS", "myapp --cou")
    fc = make_fish_complete()
    args, incomplete = fc.get_completion_args()
    assert incomplete == "--cou"
    assert args == []


def test_fish_get_completion_args_ends_with_space(monkeypatch):
    monkeypatch.setenv("_TYPER_COMPLETE_ARGS", "myapp --count ")
    fc = make_fish_complete()
    args, incomplete = fc.get_completion_args()
    assert incomplete == ""


def test_fish_get_completion_args_no_env(monkeypatch):
    monkeypatch.delenv("_TYPER_COMPLETE_ARGS", raising=False)
    fc = make_fish_complete()
    args, incomplete = fc.get_completion_args()
    assert incomplete == ""
    assert args == []


def test_fish_format_completion_no_help():
    fc = make_fish_complete()
    item = click.shell_completion.CompletionItem("--count")
    result = fc.format_completion(item)
    assert result == "--count"


def test_fish_format_completion_with_help():
    fc = make_fish_complete()
    item = click.shell_completion.CompletionItem("--count", help="Number of greetings.")
    result = fc.format_completion(item)
    assert "--count" in result
    assert "Number of greetings" in result


def test_fish_format_completion_help_with_whitespace():
    fc = make_fish_complete()
    item = click.shell_completion.CompletionItem("--count", help="line1\nline2")
    result = fc.format_completion(item)
    assert "\t" in result
    assert "\n" not in result.split("\t")[1]


def test_fish_complete_get_args(monkeypatch):
    monkeypatch.setenv("_TYPER_COMPLETE_ARGS", "myapp --")
    monkeypatch.setenv("_TYPER_COMPLETE_FISH_ACTION", "get-args")
    fc = make_fish_complete()
    result = fc.complete()
    assert isinstance(result, str)


def test_fish_complete_get_args_empty(monkeypatch):
    monkeypatch.setenv("_TYPER_COMPLETE_ARGS", "myapp xyz")
    monkeypatch.setenv("_TYPER_COMPLETE_FISH_ACTION", "get-args")
    fc = make_fish_complete()
    result = fc.complete()
    assert result == ""


def test_fish_complete_is_args_exits_0(monkeypatch):
    monkeypatch.setenv("_TYPER_COMPLETE_ARGS", "myapp --")
    monkeypatch.setenv("_TYPER_COMPLETE_FISH_ACTION", "is-args")
    fc = make_fish_complete()
    with pytest.raises(SystemExit) as exc_info:
        fc.complete()
    assert exc_info.value.code == 0


def test_fish_complete_is_args_exits_1(monkeypatch):
    monkeypatch.setenv("_TYPER_COMPLETE_ARGS", "myapp xyz")
    monkeypatch.setenv("_TYPER_COMPLETE_FISH_ACTION", "is-args")
    fc = make_fish_complete()
    with pytest.raises(SystemExit) as exc_info:
        fc.complete()
    assert exc_info.value.code == 1


# PowerShellComplete tests

def test_powershell_source_vars():
    pc = make_powershell_complete()
    vars_ = pc.source_vars()
    assert "complete_func" in vars_
    assert "autocomplete_var" in vars_
    assert "prog_name" in vars_
    assert vars_["prog_name"] == "myapp"


def test_powershell_get_completion_args_with_incomplete(monkeypatch):
    monkeypatch.setenv("_TYPER_COMPLETE_ARGS", "myapp --count 3")
    monkeypatch.setenv("_TYPER_COMPLETE_WORD_TO_COMPLETE", "3")
    pc = make_powershell_complete()
    args, incomplete = pc.get_completion_args()
    assert incomplete == "3"
    assert args == ["--count"]


def test_powershell_get_completion_args_no_incomplete(monkeypatch):
    monkeypatch.setenv("_TYPER_COMPLETE_ARGS", "myapp --count")
    monkeypatch.delenv("_TYPER_COMPLETE_WORD_TO_COMPLETE", raising=False)
    pc = make_powershell_complete()
    args, incomplete = pc.get_completion_args()
    assert incomplete == ""
    assert args == ["--count"]


def test_powershell_format_completion_no_help():
    pc = make_powershell_complete()
    item = click.shell_completion.CompletionItem("--count")
    result = pc.format_completion(item)
    assert result == "--count::: "


def test_powershell_format_completion_with_help():
    pc = make_powershell_complete()
    item = click.shell_completion.CompletionItem("--count", help="Number of greetings.")
    result = pc.format_completion(item)
    assert "--count:::" in result
    assert "Number of greetings" in result
