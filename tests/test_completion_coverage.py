import os
import sys
from unittest.mock import MagicMock, patch

import click
import pytest
import typer
from typer.testing import CliRunner

from typer.completion import (
    get_completion_inspect_parameters,
    install_callback,
    show_callback,
    shell_complete,
)

runner = CliRunner()


def test_get_completion_inspect_parameters_with_disable_detection(monkeypatch):
    monkeypatch.setenv("_TYPER_COMPLETE_TEST_DISABLE_SHELL_DETECTION", "1")
    install_param, show_param = get_completion_inspect_parameters()
    assert install_param is not None
    assert show_param is not None


def test_install_callback_string_value(mocker):
    mocker.patch("typer.completion.install", return_value=("bash", "/home/user/.bashrc"))
    app = typer.Typer()

    @app.command()
    def main():
        pass

    result = runner.invoke(app, ["--install-completion", "bash"])
    assert "bash completion installed in /home/user/.bashrc" in result.output


def test_install_callback_bool_value(mocker):
    mocker.patch("typer.completion.install", return_value=("zsh", "/home/user/.zshrc"))
    app = typer.Typer(add_completion=False)
    inner_app = typer.Typer()

    @inner_app.command()
    def main():
        pass

    ctx = MagicMock(spec=click.Context)
    ctx.resilient_parsing = False
    param = MagicMock(spec=click.Parameter)
    with pytest.raises(SystemExit):
        install_callback(ctx, param, True)


def test_install_callback_non_string_value_output(mocker):
    mocker.patch("typer.completion.install", return_value=("zsh", "/home/user/.zshrc"))
    ctx = MagicMock(spec=click.Context)
    ctx.resilient_parsing = False
    param = MagicMock(spec=click.Parameter)
    with pytest.raises(SystemExit) as exc_info:
        install_callback(ctx, param, True)
    assert exc_info.value.code == 0


def test_show_callback_string_shell(mocker):
    mocker.patch(
        "typer.completion.get_completion_script",
        return_value="# bash completion script",
    )
    app = typer.Typer()

    @app.command()
    def main():
        pass

    result = runner.invoke(app, ["--show-completion", "bash"])
    assert "# bash completion script" in result.output


def test_show_callback_auto_detect_shell(mocker):
    mocker.patch("typer.completion._get_shell_name", return_value="bash")
    mocker.patch(
        "typer.completion.get_completion_script",
        return_value="# auto detected bash script",
    )
    ctx = MagicMock(spec=click.Context)
    root_ctx = MagicMock(spec=click.Context)
    root_ctx.info_name = "myapp"
    ctx.find_root.return_value = root_ctx
    ctx.resilient_parsing = False
    param = MagicMock(spec=click.Parameter)
    with pytest.raises(SystemExit) as exc_info:
        show_callback(ctx, param, True)
    assert exc_info.value.code == 0


def test_show_callback_disable_detection_env(monkeypatch, mocker):
    monkeypatch.setenv("_TYPER_COMPLETE_TEST_DISABLE_SHELL_DETECTION", "1")
    mocker.patch(
        "typer.completion.get_completion_script",
        return_value="# script for unknown shell",
    )
    ctx = MagicMock(spec=click.Context)
    root_ctx = MagicMock(spec=click.Context)
    root_ctx.info_name = "myapp"
    ctx.find_root.return_value = root_ctx
    ctx.resilient_parsing = False
    param = MagicMock(spec=click.Parameter)
    with pytest.raises(SystemExit) as exc_info:
        show_callback(ctx, param, True)
    assert exc_info.value.code == 0


def test_show_callback_auto_detect_shell_none(mocker):
    mocker.patch("typer.completion._get_shell_name", return_value=None)
    mocker.patch(
        "typer.completion.get_completion_script",
        return_value="# empty shell script",
    )
    ctx = MagicMock(spec=click.Context)
    root_ctx = MagicMock(spec=click.Context)
    root_ctx.info_name = "myapp"
    ctx.find_root.return_value = root_ctx
    ctx.resilient_parsing = False
    param = MagicMock(spec=click.Parameter)
    with pytest.raises(SystemExit) as exc_info:
        show_callback(ctx, param, True)
    assert exc_info.value.code == 0


def test_shell_complete_no_underscore_in_instruction():
    cli = click.Command("test")
    result = shell_complete(cli, {}, "test", "_TEST_COMPLETE", "nounderscore")
    assert result == 1


def test_shell_complete_unsupported_shell():
    cli = click.Command("test")
    result = shell_complete(cli, {}, "test", "_TEST_COMPLETE", "source_unknownshellxyz")
    assert result == 1


def test_shell_complete_source_bash():
    cli = click.Command("test")
    result = shell_complete(cli, {}, "test", "_TEST_COMPLETE", "source_bash")
    assert result == 0


def test_shell_complete_complete_bash(monkeypatch):
    monkeypatch.setenv("COMP_WORDS", "test")
    monkeypatch.setenv("COMP_CWORD", "0")
    cli = click.Command("test")
    result = shell_complete(cli, {}, "test", "_TEST_COMPLETE", "complete_bash")
    assert result == 0


def test_shell_complete_unsupported_instruction():
    cli = click.Command("test")
    result = shell_complete(cli, {}, "test", "_TEST_COMPLETE", "unknown_bash")
    assert result == 1
