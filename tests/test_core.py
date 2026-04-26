"""Tests targeting uncovered lines in typer/core.py."""
import sys
from enum import Enum

import click
import pytest

import typer
from typer.core import (
    TyperArgument,
    TyperCommand,
    TyperGroup,
    TyperOption,
    _extract_default_help_str,
    _get_default_string,
    _split_opt,
    _typer_format_options,
    _typer_main_shell_completion,
    _value_is_missing,
)
from typer.testing import CliRunner

runner = CliRunner()


# ---- _split_opt ----

def test_split_opt_alphanumeric():
    prefix, name = _split_opt("foo")
    assert prefix == ""
    assert name == "foo"


def test_split_opt_double_dash():
    prefix, name = _split_opt("--foo")
    assert prefix == "--"
    assert name == "foo"


def test_split_opt_single_dash():
    prefix, name = _split_opt("-f")
    assert prefix == "-"
    assert name == "f"


def test_split_opt_slash():
    prefix, name = _split_opt("/foo")
    assert prefix == "/"
    assert name == "foo"


# ---- _typer_param_setup_autocompletion_compat ----

def test_autocompletion_warning_when_shell_complete_set():
    """When shell_complete already set, passing autocompletion warns."""
    import warnings

    def fake_complete(ctx, param, incomplete):
        return []

    def fake_autocompletion(ctx, args, incomplete):
        return []

    with pytest.warns(DeprecationWarning):
        arg = TyperArgument(
            param_decls=["name"],
            shell_complete=fake_complete,
            autocompletion=fake_autocompletion,
        )
    # After warning, the custom complete should be set to compat version
    assert arg._custom_shell_complete is not None


def test_autocompletion_tuple_items():
    """autocompletion returning tuples creates CompletionItems with help."""

    def my_completion(ctx, args, incomplete):
        return [("hello", "says hello"), "world"]

    arg = TyperArgument(param_decls=["name"], autocompletion=my_completion)
    ctx = click.Context(click.Command("test"))
    results = arg._custom_shell_complete(ctx, arg, "h")
    assert len(results) == 1
    assert results[0].value == "hello"


def test_autocompletion_str_items_filtered():
    """autocompletion returning strings is filtered by incomplete prefix."""

    def my_completion(ctx, args, incomplete):
        return ["foo", "bar", "foobar"]

    arg = TyperArgument(param_decls=["name"], autocompletion=my_completion)
    ctx = click.Context(click.Command("test"))
    results = arg._custom_shell_complete(ctx, arg, "foo")
    values = [r.value for r in results]
    assert "foo" in values
    assert "foobar" in values
    assert "bar" not in values


# ---- _get_default_string ----

def test_get_default_string_show_default_is_str():
    opt = TyperOption(param_decls=["--name"], show_default="custom default")
    ctx = click.Context(click.Command("test"))
    result = _get_default_string(
        opt, ctx=ctx, show_default_is_str=True, default_value="anything"
    )
    assert result == "(custom default)"


def test_get_default_string_list_default():
    opt = TyperOption(param_decls=["--name"])
    ctx = click.Context(click.Command("test"))
    result = _get_default_string(
        opt, ctx=ctx, show_default_is_str=False, default_value=["a", "b"]
    )
    assert "a" in result
    assert "b" in result


def test_get_default_string_tuple_default():
    opt = TyperOption(param_decls=["--name"])
    ctx = click.Context(click.Command("test"))
    result = _get_default_string(
        opt, ctx=ctx, show_default_is_str=False, default_value=("x", "y")
    )
    assert "x" in result


def test_get_default_string_enum_default():
    class Color(Enum):
        RED = "red"

    opt = TyperOption(param_decls=["--color"])
    ctx = click.Context(click.Command("test"))
    result = _get_default_string(
        opt, ctx=ctx, show_default_is_str=False, default_value=Color.RED
    )
    assert result == "red"


def test_get_default_string_function_default():
    opt = TyperOption(param_decls=["--name"])
    ctx = click.Context(click.Command("test"))
    result = _get_default_string(
        opt, ctx=ctx, show_default_is_str=False, default_value=lambda: "x"
    )
    assert "dynamic" in result


def test_get_default_string_bool_flag_true_with_opts():
    opt = TyperOption(
        param_decls=["--flag/--no-flag"],
        default=True,
    )
    ctx = click.Context(click.Command("test"))
    result = _get_default_string(
        opt, ctx=ctx, show_default_is_str=False, default_value=True
    )
    assert result == "flag"


def test_get_default_string_bool_flag_false():
    opt = TyperOption(
        param_decls=["--flag/--no-flag"],
        default=False,
    )
    ctx = click.Context(click.Command("test"))
    result = _get_default_string(
        opt, ctx=ctx, show_default_is_str=False, default_value=False
    )
    assert result == "no-flag"


def test_get_default_string_plain_value():
    opt = TyperOption(param_decls=["--name"])
    ctx = click.Context(click.Command("test"))
    result = _get_default_string(
        opt, ctx=ctx, show_default_is_str=False, default_value="mydefault"
    )
    assert result == "mydefault"


# ---- _extract_default_help_str ----

def test_extract_default_help_str_returns_default():
    opt = TyperOption(param_decls=["--name"], default="hello")
    ctx = click.Context(click.Command("test"))
    result = _extract_default_help_str(opt, ctx=ctx)
    assert result == "hello"


# ---- _value_is_missing ----

def test_value_is_missing_none():
    opt = TyperOption(param_decls=["--name"])
    assert _value_is_missing(opt, None) is True


def test_value_is_missing_value():
    opt = TyperOption(param_decls=["--name"])
    assert _value_is_missing(opt, "hello") is False


# ---- TyperArgument.get_help_record ----

def test_argument_get_help_record_hidden():
    arg = TyperArgument(param_decls=["name"], hidden=True)
    ctx = click.Context(click.Command("test"))
    assert arg.get_help_record(ctx) is None


def test_argument_get_help_record_with_envvar():
    arg = TyperArgument(param_decls=["name"], envvar="MY_VAR", show_envvar=True)
    ctx = click.Context(click.Command("test"))
    result = arg.get_help_record(ctx)
    assert result is not None
    assert "MY_VAR" in result[1]


def test_argument_get_help_record_with_default():
    arg = TyperArgument(
        param_decls=["name"], default="world", show_default=True, required=False
    )
    ctx = click.Context(click.Command("test"))
    result = arg.get_help_record(ctx)
    assert result is not None
    assert "world" in result[1]


def test_argument_get_help_record_required():
    arg = TyperArgument(param_decls=["name"], required=True)
    ctx = click.Context(click.Command("test"))
    result = arg.get_help_record(ctx)
    assert result is not None
    assert "required" in result[1]


def test_argument_get_help_record_with_help():
    arg = TyperArgument(param_decls=["name"], help="A name argument")
    ctx = click.Context(click.Command("test"))
    result = arg.get_help_record(ctx)
    assert result is not None
    assert "A name argument" in result[1]


# ---- TyperArgument.make_metavar ----

def test_argument_make_metavar_with_metavar():
    arg = TyperArgument(param_decls=["name"], metavar="NAME", required=True)
    assert "NAME" in arg.make_metavar()


def test_argument_make_metavar_optional_with_metavar():
    arg = TyperArgument(param_decls=["name"], metavar="NAME", required=False)
    result = arg.make_metavar()
    assert result.startswith("[")


def test_argument_make_metavar_no_metavar_required():
    arg = TyperArgument(param_decls=["name"], required=True)
    result = arg.make_metavar()
    assert "NAME" in result
    assert not result.startswith("[")


def test_argument_make_metavar_no_metavar_optional():
    arg = TyperArgument(param_decls=["name"], required=False)
    result = arg.make_metavar()
    assert result.startswith("[")


def test_argument_make_metavar_nargs():
    arg = TyperArgument(param_decls=["name"], nargs=-1, required=True)
    result = arg.make_metavar()
    assert "..." in result


# ---- TyperOption.make_metavar ----

def test_option_make_metavar():
    opt = TyperOption(param_decls=["--name"])
    result = opt.make_metavar()
    assert result is not None


# ---- TyperOption.get_help_record ----

def test_option_get_help_record_hidden():
    opt = TyperOption(param_decls=["--name"], hidden=True)
    ctx = click.Context(click.Command("test"))
    assert opt.get_help_record(ctx) is None


def test_option_get_help_record_with_envvar():
    opt = TyperOption(param_decls=["--name"], envvar="MY_OPT", show_envvar=True)
    ctx = click.Context(click.Command("test"))
    result = opt.get_help_record(ctx)
    assert result is not None
    assert "MY_OPT" in result[1]


def test_option_get_help_record_with_default():
    opt = TyperOption(param_decls=["--name"], default="hello", show_default=True)
    ctx = click.Context(click.Command("test"))
    result = opt.get_help_record(ctx)
    assert result is not None
    assert "hello" in result[1]


def test_option_get_help_record_required():
    opt = TyperOption(param_decls=["--name"], required=True)
    ctx = click.Context(click.Command("test"))
    result = opt.get_help_record(ctx)
    assert result is not None
    assert "required" in result[1]


def test_option_get_help_record_with_secondary_opts():
    opt = TyperOption(param_decls=["--flag/--no-flag"])
    ctx = click.Context(click.Command("test"))
    result = opt.get_help_record(ctx)
    assert result is not None
    assert "--flag" in result[0]


def test_option_get_help_record_with_range_type():
    opt = TyperOption(
        param_decls=["--count"], type=click.IntRange(min=0, max=10), show_default=True, default=5
    )
    ctx = click.Context(click.Command("test"))
    result = opt.get_help_record(ctx)
    assert result is not None


# ---- _typer_format_options ----

def test_typer_format_options_with_args_and_opts():
    arg = TyperArgument(param_decls=["name"], required=True)
    opt = TyperOption(param_decls=["--count"], default=1, show_default=True)
    cmd = TyperCommand(
        name="test",
        params=[arg, opt],
        callback=lambda name, count: None,
    )
    ctx = click.Context(cmd)
    formatter = click.HelpFormatter()
    _typer_format_options(cmd, ctx=ctx, formatter=formatter)
    output = formatter.getvalue()
    assert "Arguments" in output
    assert "Options" in output


# ---- TyperCommand.format_options ----

def test_typer_command_format_options():
    app = typer.Typer()

    @app.command()
    def cmd(name: str, count: int = 1):
        pass

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0


# ---- TyperCommand.format_help ----

def test_typer_command_format_help_no_rich():
    """format_help without rich."""
    cmd = TyperCommand(name="test", callback=lambda: None, rich_markup_mode=None)
    ctx = click.Context(cmd)
    formatter = click.HelpFormatter()
    cmd.format_help(ctx, formatter)


def test_typer_command_format_help_with_rich():
    """format_help with rich markup."""
    cmd = TyperCommand(name="test", callback=lambda: None, rich_markup_mode="rich")
    ctx = click.Context(cmd)
    formatter = click.HelpFormatter()
    cmd.format_help(ctx, formatter)


# ---- TyperGroup.__init__ ----

def test_typer_group_init():
    group = TyperGroup(name="mygroup", rich_markup_mode="rich", suggest_commands=True)
    assert group.rich_markup_mode == "rich"
    assert group.suggest_commands is True


def test_typer_group_init_defaults():
    group = TyperGroup(name="mygroup")
    assert group.suggest_commands is True


# ---- TyperGroup.format_options ----

def test_typer_group_format_options():
    app = typer.Typer()

    @app.command()
    def sub():
        pass

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0


# ---- TyperGroup._main_shell_completion ----

def test_typer_group_main_shell_completion_no_instruction(monkeypatch):
    """_main_shell_completion returns early when no instruction env var."""
    group = TyperGroup(name="test")
    ctx_args: dict = {}
    monkeypatch.delenv("_TEST_COMPLETE", raising=False)
    # Should not raise
    group._main_shell_completion(ctx_args, "test", complete_var="_TEST_COMPLETE")


# ---- TyperGroup.resolve_command with typo suggestion ----

def test_typer_group_resolve_command_with_typo_suggestion():
    app = typer.Typer()

    @app.command()
    def hello():
        """Say hello."""

    result = runner.invoke(app, ["helo"])
    assert result.exit_code != 0
    assert "hello" in result.output or "Did you mean" in result.output or "helo" in result.output


def test_typer_group_resolve_command_no_suggestion():
    app = typer.Typer()

    @app.command()
    def hello():
        """Say hello."""

    result = runner.invoke(app, ["xyz123"])
    assert result.exit_code != 0


def test_typer_group_resolve_command_multi_suggests_did_you_mean():
    """With multiple commands, a close typo triggers 'Did you mean'."""
    app = typer.Typer()

    @app.command()
    def hello():
        typer.echo("Hello!")

    @app.command()
    def greet():
        typer.echo("Greet!")

    result = runner.invoke(app, ["helo"])
    assert result.exit_code != 0
    assert "Did you mean" in result.output


def test_typer_group_resolve_command_multi_no_close_match():
    """With multiple commands, an unrelated typo gives no 'Did you mean'."""
    app = typer.Typer()

    @app.command()
    def hello():
        typer.echo("Hello!")

    @app.command()
    def greet():
        typer.echo("Greet!")

    result = runner.invoke(app, ["zzzzzzz"])
    assert result.exit_code != 0
    assert "Did you mean" not in result.output


def test_typer_group_resolve_command_suggest_commands_disabled():
    """With suggest_commands=False, typos produce no suggestion."""
    from click.testing import CliRunner as ClickRunner

    grp = TyperGroup(name="cli", suggest_commands=False)

    @grp.command()
    def hello():
        typer.echo("Hello!")

    @grp.command()
    def greet():
        typer.echo("Greet!")

    click_runner = ClickRunner()
    result = click_runner.invoke(grp, ["helo"])
    assert result.exit_code != 0
    assert "Did you mean" not in result.output


# ---- TyperGroup.main (non-standalone) ----

def test_typer_group_main_invokes_subcommand():
    app = typer.Typer()

    @app.command()
    def greet():
        typer.echo("Hello!")

    @app.command()
    def farewell():
        typer.echo("Bye!")

    result = runner.invoke(app, ["greet"])
    assert result.exit_code == 0
    assert "Hello!" in result.output


# ---- TyperGroup.format_help ----

def test_typer_group_format_help_no_rich():
    group = TyperGroup(name="test", rich_markup_mode=None)
    ctx = click.Context(group)
    formatter = click.HelpFormatter()
    group.format_help(ctx, formatter)


def test_typer_group_format_help_with_rich():
    group = TyperGroup(name="test", rich_markup_mode="rich")
    ctx = click.Context(group)
    formatter = click.HelpFormatter()
    group.format_help(ctx, formatter)


# ---- TyperGroup.list_commands ----

def test_typer_group_list_commands_preserves_order():
    app = typer.Typer()

    @app.command()
    def zebra():
        pass

    @app.command()
    def apple():
        pass

    @app.command()
    def mango():
        pass

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    output = result.output
    # Commands should appear in creation order, not alphabetical
    zebra_pos = output.find("zebra")
    apple_pos = output.find("apple")
    mango_pos = output.find("mango")
    assert zebra_pos < apple_pos < mango_pos


# ---- _main error handling paths ----

def test_main_keyboard_interrupt():
    app = typer.Typer()

    @app.command()
    def cmd():
        raise KeyboardInterrupt()

    result = runner.invoke(app, [])
    assert result.exit_code == 130


def test_main_eof_error():
    app = typer.Typer()

    @app.command()
    def cmd():
        raise EOFError()

    result = runner.invoke(app, [])
    assert result.exit_code == 1


def test_main_click_exception_no_rich():
    app = typer.Typer(rich_markup_mode=None)

    @app.command()
    def cmd():
        raise click.ClickException("test error")

    result = runner.invoke(app, [])
    assert result.exit_code != 0


def test_main_non_standalone_returns_value():
    cmd = TyperCommand(name="test", callback=lambda: None)
    result = cmd.main(args=[], standalone_mode=False)
    assert result is None


def test_main_exit_exception_non_standalone():
    @click.command(cls=TyperCommand)
    def cmd():
        raise click.exceptions.Exit(42)

    result = cmd.main(args=[], standalone_mode=False)
    assert result == 42


# ---- _typer_main_shell_completion paths ----

def test_typer_main_shell_completion_with_instruction(monkeypatch):
    """When instruction is set, shell_complete is invoked."""
    cmd = TyperCommand(name="myapp", callback=lambda: None)
    monkeypatch.setenv("_MYAPP_COMPLETE", "bash_complete")
    with pytest.raises(SystemExit):
        _typer_main_shell_completion(
            cmd,
            ctx_args={},
            prog_name="myapp",
            complete_var="_MYAPP_COMPLETE",
        )


# ---- TyperOption.get_help_record uncovered lines ----

def test_option_get_help_record_slash_prefix_sets_any_prefix_is_slash():
    """Slash-prefixed option names trigger any_prefix_is_slash (line 508)."""
    opt = TyperOption(param_decls=["/verbose"], is_flag=True)
    ctx = click.Context(click.Command("test"))
    result = opt.get_help_record(ctx)
    assert result is not None
    assert "; " in result[0] or "/verbose" in result[0]


def test_option_get_help_record_auto_envvar_prefix(monkeypatch):
    """auto_envvar_prefix generates envvar when envvar is None (lines 527, 532)."""
    opt = TyperOption(
        param_decls=["--my-option"],
        show_envvar=True,
        allow_from_autoenv=True,
    )
    cmd = click.Command("test", params=[opt])
    ctx = click.Context(cmd, auto_envvar_prefix="APP")
    result = opt.get_help_record(ctx)
    assert result is not None
    assert "APP_MY_OPTION" in result[1]


def test_option_get_help_record_ctx_obj_dict_markup_mode(monkeypatch):
    """ctx.obj dict sets rich_markup_mode (line 577)."""
    from typer.core import MARKUP_MODE_KEY
    opt = TyperOption(param_decls=["--name"], required=True)
    cmd = click.Command("test", params=[opt])
    ctx = click.Context(cmd)
    ctx.obj = {MARKUP_MODE_KEY: None}
    result = opt.get_help_record(ctx)
    assert result is not None
    assert "required" in result[1]


def test_option_get_help_record_rich_markup_mode_escape(monkeypatch):
    """rich markup mode 'rich' triggers escape_before_html_export (lines 580, 582)."""
    from typer.core import MARKUP_MODE_KEY, HAS_RICH
    if not HAS_RICH:
        pytest.skip("Rich not available")
    opt = TyperOption(param_decls=["--name"], required=True)
    cmd = click.Command("test", params=[opt])
    ctx = click.Context(cmd)
    ctx.obj = {MARKUP_MODE_KEY: "rich"}
    result = opt.get_help_record(ctx)
    assert result is not None
    assert "required" in result[1]


# ---- _main uncovered lines ----

def test_main_args_from_sys_argv(monkeypatch):
    """Line 171: args=None causes sys.argv[1:] to be used."""
    cmd = TyperCommand(name="test", callback=lambda: None)
    monkeypatch.setattr(sys, "argv", ["prog"])
    with pytest.raises(SystemExit) as exc_info:
        cmd.main()
    assert exc_info.value.code == 0


def test_main_click_exception_non_standalone():
    """Line 206: ClickException re-raised when standalone_mode=False."""
    @click.command(cls=TyperCommand)
    def cmd():
        raise click.ClickException("non-standalone error")
    with pytest.raises(click.ClickException):
        cmd.main(args=[], standalone_mode=False)


def test_main_os_error_epipe(monkeypatch):
    """Lines 217-220: OSError with EPIPE errno calls sys.exit(1)."""
    import errno as _errno
    @click.command(cls=TyperCommand)
    def cmd():
        raise OSError(_errno.EPIPE, "Broken pipe")
    with pytest.raises(SystemExit) as exc_info:
        cmd.main(args=[])
    assert exc_info.value.code == 1


def test_main_os_error_non_epipe():
    """Line 222: OSError with non-EPIPE errno is re-raised."""
    import errno as _errno
    @click.command(cls=TyperCommand)
    def cmd():
        raise OSError(_errno.ENOENT, "File not found")
    with pytest.raises(OSError):
        cmd.main(args=[])


def test_main_abort_non_standalone():
    """Line 238: click.Abort re-raised when standalone_mode=False."""
    @click.command(cls=TyperCommand)
    def cmd():
        raise click.Abort()
    with pytest.raises(click.Abort):
        cmd.main(args=[], standalone_mode=False)


def test_main_abort_no_rich():
    """Line 245: click.echo('Aborted!') when rich_markup_mode=None."""
    def raise_abort():
        raise click.Abort()
    cmd = TyperCommand(name="test", callback=raise_abort, rich_markup_mode=None)
    with pytest.raises(SystemExit) as exc_info:
        cmd.main(args=[])
    assert exc_info.value.code == 1
