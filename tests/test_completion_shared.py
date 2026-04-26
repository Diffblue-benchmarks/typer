import os
from pathlib import Path
from unittest.mock import MagicMock

import click
import pytest

import shellingham
from typer._completion_shared import (
    _get_shell_name,
    get_completion_script,
    install,
    install_bash,
    install_fish,
    install_powershell,
    install_zsh,
)


def test_get_completion_script_bash():
    result = get_completion_script(prog_name="myapp", complete_var="_MYAPP_COMPLETE", shell="bash")
    assert "_myapp_completion" in result
    assert "myapp" in result


def test_get_completion_script_zsh():
    result = get_completion_script(prog_name="myapp", complete_var="_MYAPP_COMPLETE", shell="zsh")
    assert "myapp" in result


def test_get_completion_script_fish():
    result = get_completion_script(prog_name="myapp", complete_var="_MYAPP_COMPLETE", shell="fish")
    assert "myapp" in result


def test_get_completion_script_unsupported_shell():
    with pytest.raises(click.exceptions.Exit):
        get_completion_script(prog_name="myapp", complete_var="_MYAPP_COMPLETE", shell="unsupported")


def test_install_bash(tmp_path, mocker):
    mocker.patch("typer._completion_shared.Path.home", return_value=tmp_path)
    path = install_bash(prog_name="myapp", complete_var="_MYAPP_COMPLETE", shell="bash")
    assert path.exists()
    assert path.name == "myapp.sh"
    rc_path = tmp_path / ".bashrc"
    assert rc_path.exists()
    assert "myapp.sh" in rc_path.read_text()


def test_install_bash_existing_rc(tmp_path, mocker):
    mocker.patch("typer._completion_shared.Path.home", return_value=tmp_path)
    rc_path = tmp_path / ".bashrc"
    rc_path.write_text("# existing content\n")
    path = install_bash(prog_name="myapp", complete_var="_MYAPP_COMPLETE", shell="bash")
    assert path.exists()
    rc_content = rc_path.read_text()
    assert "existing content" in rc_content
    assert "myapp.sh" in rc_content


def test_install_zsh(tmp_path, mocker):
    mocker.patch("typer._completion_shared.Path.home", return_value=tmp_path)
    path = install_zsh(prog_name="myapp", complete_var="_MYAPP_COMPLETE", shell="zsh")
    assert path.exists()
    assert path.name == "_myapp"
    zshrc_path = tmp_path / ".zshrc"
    assert zshrc_path.exists()
    zshrc_content = zshrc_path.read_text()
    assert "fpath+=~/.zfunc" in zshrc_content
    assert "zstyle" in zshrc_content


def test_install_zsh_existing_zshrc_with_lines(tmp_path, mocker):
    mocker.patch("typer._completion_shared.Path.home", return_value=tmp_path)
    zshrc_path = tmp_path / ".zshrc"
    zshrc_path.write_text(
        "fpath+=~/.zfunc; autoload -Uz compinit; compinit\nzstyle ':completion:*' menu select\n"
    )
    path = install_zsh(prog_name="myapp", complete_var="_MYAPP_COMPLETE", shell="zsh")
    assert path.exists()


def test_install_fish(tmp_path, mocker):
    mocker.patch("typer._completion_shared.Path.home", return_value=tmp_path)
    path = install_fish(prog_name="myapp", complete_var="_MYAPP_COMPLETE", shell="fish")
    assert path.exists()
    assert path.name == "myapp.fish"
    assert "myapp" in path.read_text()


def test_install_powershell(tmp_path, mocker):
    profile_path = tmp_path / "profile.ps1"
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = str(profile_path).encode("utf8")
    mocker.patch("typer._completion_shared.subprocess.run", return_value=mock_result)
    path = install_powershell(prog_name="myapp", complete_var="_MYAPP_COMPLETE", shell="powershell")
    assert path == profile_path
    assert profile_path.exists()
    assert "myapp" in profile_path.read_text()


def test_install_shell_bash(tmp_path, mocker):
    mocker.patch("typer._completion_shared.Path.home", return_value=tmp_path)
    shell, path = install(shell="bash", prog_name="myapp", complete_var="_MYAPP_COMPLETE")
    assert shell == "bash"
    assert path.exists()


def test_install_shell_zsh(tmp_path, mocker):
    mocker.patch("typer._completion_shared.Path.home", return_value=tmp_path)
    shell, path = install(shell="zsh", prog_name="myapp", complete_var="_MYAPP_COMPLETE")
    assert shell == "zsh"
    assert path.exists()


def test_install_shell_fish(tmp_path, mocker):
    mocker.patch("typer._completion_shared.Path.home", return_value=tmp_path)
    shell, path = install(shell="fish", prog_name="myapp", complete_var="_MYAPP_COMPLETE")
    assert shell == "fish"
    assert path.exists()


def test_install_shell_powershell(tmp_path, mocker):
    profile_path = tmp_path / "profile.ps1"
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = str(profile_path).encode("utf8")
    mocker.patch("typer._completion_shared.subprocess.run", return_value=mock_result)
    shell, path = install(shell="powershell", prog_name="myapp", complete_var="_MYAPP_COMPLETE")
    assert shell == "powershell"


def test_install_shell_pwsh(tmp_path, mocker):
    profile_path = tmp_path / "profile.ps1"
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = str(profile_path).encode("utf8")
    mocker.patch("typer._completion_shared.subprocess.run", return_value=mock_result)
    shell, path = install(shell="pwsh", prog_name="myapp", complete_var="_MYAPP_COMPLETE")
    assert shell == "pwsh"


def test_install_shell_unsupported():
    with pytest.raises(click.exceptions.Exit):
        install(shell="unsupported", prog_name="myapp", complete_var="_MYAPP_COMPLETE")


def test_install_auto_complete_var(tmp_path, mocker):
    mocker.patch("typer._completion_shared.Path.home", return_value=tmp_path)
    shell, path = install(shell="bash", prog_name="my-app")
    assert shell == "bash"
    assert path.exists()


def test_install_auto_detect_shell(tmp_path, mocker):
    mocker.patch("typer._completion_shared.Path.home", return_value=tmp_path)
    mocker.patch("shellingham.detect_shell", return_value=("bash", "/bin/bash"))
    shell, path = install(shell=None, prog_name="myapp", complete_var="_MYAPP_COMPLETE")
    assert shell == "bash"
    assert path.exists()


def test_get_shell_name(mocker):
    mocker.patch("shellingham.detect_shell", return_value=("bash", "/bin/bash"))
    result = _get_shell_name()
    assert result == "bash"


def test_get_shell_name_zsh(mocker):
    mocker.patch("shellingham.detect_shell", return_value=("zsh", "/bin/zsh"))
    result = _get_shell_name()
    assert result == "zsh"
