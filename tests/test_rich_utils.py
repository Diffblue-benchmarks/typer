import io
import click
import pytest
import typer
from typer.testing import CliRunner
from rich.console import Console
from rich.traceback import Traceback

from typer import rich_utils
from typer.rich_utils import (
    _has_ansi_character,
    _get_rich_console,
    _make_rich_text,
    _make_command_help,
    _print_options_panel,
    _print_commands_panel,
    rich_format_help,
    rich_format_error,
    rich_abort_error,
    escape_before_html_export,
    rich_to_html,
    rich_render_text,
    get_traceback,
    MARKUP_MODE_RICH,
    MARKUP_MODE_MARKDOWN,
    ANSI_PREFIX,
    ARGUMENTS_PANEL_TITLE,
    OPTIONS_PANEL_TITLE,
    COMMANDS_PANEL_TITLE,
)
from typer.models import DeveloperExceptionConfig

runner = CliRunner()


def test_has_ansi_character_true():
    text = f"{ANSI_PREFIX}0m hello"
    assert _has_ansi_character(text) is True


def test_has_ansi_character_false():
    assert _has_ansi_character("hello world") is False


def test_get_rich_console_returns_console():
    console = _get_rich_console()
    assert isinstance(console, Console)


def test_get_rich_console_stderr():
    console = _get_rich_console(stderr=True)
    assert isinstance(console, Console)


def test_make_rich_text_rich_mode_plain():
    result = _make_rich_text(text="hello world", markup_mode=MARKUP_MODE_RICH)
    from rich.text import Text
    assert isinstance(result, Text)
    assert "hello world" in result.plain


def test_make_rich_text_rich_mode_with_ansi():
    ansi_text = f"{ANSI_PREFIX}32mgreen text{ANSI_PREFIX}0m"
    result = _make_rich_text(text=ansi_text, markup_mode=MARKUP_MODE_RICH)
    from rich.text import Text
    assert isinstance(result, Text)


def test_make_rich_text_markdown_mode():
    result = _make_rich_text(text="# heading", markup_mode=MARKUP_MODE_MARKDOWN)
    from rich.markdown import Markdown
    assert isinstance(result, Markdown)


def test_make_rich_text_indentation_removed():
    indented = "    hello\n    world"
    result = _make_rich_text(text=indented, markup_mode=MARKUP_MODE_RICH)
    from rich.text import Text
    assert isinstance(result, Text)
    assert result.plain.startswith("hello")


def test_make_command_help_rich_mode():
    result = _make_command_help(help_text="A short help.", markup_mode=MARKUP_MODE_RICH)
    from rich.text import Text
    assert isinstance(result, Text)


def test_make_command_help_markdown_mode():
    result = _make_command_help(help_text="Some **help**.", markup_mode=MARKUP_MODE_MARKDOWN)
    from rich.markdown import Markdown
    assert isinstance(result, Markdown)


def test_make_command_help_multiline_rich():
    result = _make_command_help(
        help_text="First paragraph.\n\nSecond paragraph.",
        markup_mode=MARKUP_MODE_RICH,
    )
    from rich.text import Text
    assert isinstance(result, Text)
    assert "First paragraph" in result.plain


def test_make_command_help_special_b_prefix():
    result = _make_command_help(
        help_text="\b\nLiteral\nBlock",
        markup_mode=MARKUP_MODE_RICH,
    )
    from rich.text import Text
    assert isinstance(result, Text)


def test_escape_before_html_export_plain():
    result = escape_before_html_export("hello world")
    assert result == "hello world"


def test_escape_before_html_export_html():
    result = escape_before_html_export("<b>bold</b>")
    assert isinstance(result, str)
    assert "bold" in result


def test_escape_before_html_export_strips():
    result = escape_before_html_export("  hello  ")
    assert result == "hello"


def test_rich_to_html_basic():
    result = rich_to_html("Hello World")
    assert "Hello World" in result


def test_rich_to_html_returns_string():
    result = rich_to_html("some text")
    assert isinstance(result, str)


def test_rich_render_text_plain():
    result = rich_render_text("Hello")
    assert isinstance(result, str)
    assert "Hello" in result


def test_get_traceback_returns_traceback():
    try:
        raise ValueError("test error")
    except ValueError as exc:
        config = DeveloperExceptionConfig()
        tb = get_traceback(exc, config, [])
        assert isinstance(tb, Traceback)


def test_get_traceback_show_locals():
    try:
        raise RuntimeError("another error")
    except RuntimeError as exc:
        config = DeveloperExceptionConfig(pretty_exceptions_show_locals=False)
        tb = get_traceback(exc, config, [])
        assert isinstance(tb, Traceback)


def test_rich_format_help_basic():
    app = typer.Typer()

    @app.command()
    def cmd(name: str):
        """Say hello."""
        typer.echo(f"Hello {name}")

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "hello" in result.output.lower()


def test_rich_format_help_no_help():
    app = typer.Typer()

    @app.command()
    def cmd(name: str):
        typer.echo(name)

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0


def test_rich_format_help_with_group():
    app = typer.Typer()

    @app.command()
    def hello():
        """Say hello."""
        typer.echo("hello")

    @app.command()
    def bye():
        """Say bye."""
        typer.echo("bye")

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "hello" in result.output.lower()
    assert "bye" in result.output.lower()


def test_rich_format_help_with_option():
    app = typer.Typer()

    @app.command()
    def cmd(name: str = typer.Option("World", help="Your name")):
        """Greet someone."""
        typer.echo(f"Hello {name}")

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "Your name" in result.output


def test_rich_format_help_deprecated_command():
    app = typer.Typer()

    @app.command(deprecated=True)
    def cmd():
        """Deprecated command."""
        typer.echo("old")

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0


def test_rich_format_help_epilog():
    app = typer.Typer(epilog="This is an epilog.")

    @app.command()
    def cmd():
        """A command."""
        typer.echo("ok")

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert len(result.output) > 0


def test_rich_format_help_rich_panel():
    app = typer.Typer()

    @app.command()
    def cmd(
        name: str = typer.Option("World", help="Your name", rich_help_panel="Custom"),
    ):
        """Greet someone."""
        typer.echo(f"Hello {name}")

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0


def test_rich_format_error_missing_arg():
    app = typer.Typer()

    @app.command()
    def cmd(name: str):
        typer.echo(name)

    result = runner.invoke(app, [])
    assert result.exit_code != 0


def test_rich_format_error_bad_option():
    app = typer.Typer()

    @app.command()
    def cmd(name: str = typer.Option(...)):
        typer.echo(name)

    result = runner.invoke(app, ["--bad-option"])
    assert result.exit_code != 0


def test_rich_abort_error():
    app = typer.Typer()

    @app.command()
    def cmd():
        raise typer.Abort()

    result = runner.invoke(app, [])
    assert "Aborted" in result.output


def test_print_options_panel_basic():
    console = Console(file=io.StringIO(), width=80)
    option = click.Option(["--name"], default="World", help="A name")
    ctx = click.Context(click.Command("test"))
    _print_options_panel(
        name=OPTIONS_PANEL_TITLE,
        params=[option],
        ctx=ctx,
        markup_mode=MARKUP_MODE_RICH,
        console=console,
    )
    output = console.file.getvalue()
    assert len(output) > 0


def test_print_options_panel_required():
    console = Console(file=io.StringIO(), width=80)
    option = click.Option(["--name"], required=True, help="Required name")
    ctx = click.Context(click.Command("test"))
    _print_options_panel(
        name=OPTIONS_PANEL_TITLE,
        params=[option],
        ctx=ctx,
        markup_mode=MARKUP_MODE_RICH,
        console=console,
    )
    output = console.file.getvalue()
    assert len(output) > 0


def test_print_commands_panel_basic():
    console = Console(file=io.StringIO(), width=80)
    command = click.Command("hello", callback=lambda: None, help="Say hello")
    _print_commands_panel(
        name=COMMANDS_PANEL_TITLE,
        commands=[command],
        markup_mode=MARKUP_MODE_RICH,
        console=console,
        cmd_len=10,
    )
    output = console.file.getvalue()
    assert "hello" in output


def test_print_commands_panel_deprecated():
    console = Console(file=io.StringIO(), width=80)
    command = click.Command("old", callback=lambda: None, help="Old command", deprecated=True)
    _print_commands_panel(
        name=COMMANDS_PANEL_TITLE,
        commands=[command],
        markup_mode=MARKUP_MODE_RICH,
        console=console,
        cmd_len=5,
    )
    output = console.file.getvalue()
    assert len(output) > 0


def test_print_commands_panel_empty():
    console = Console(file=io.StringIO(), width=80)
    _print_commands_panel(
        name=COMMANDS_PANEL_TITLE,
        commands=[],
        markup_mode=MARKUP_MODE_RICH,
        console=console,
        cmd_len=0,
    )
    output = console.file.getvalue()
    assert output == ""


def test_rich_format_help_argument():
    app = typer.Typer()

    @app.command()
    def cmd(name: str = typer.Argument(..., help="Your name")):
        typer.echo(f"Hello {name}")

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "Your name" in result.output


def test_rich_format_help_with_multiline_help():
    app = typer.Typer()

    @app.command()
    def cmd():
        """First line of help.

        Second paragraph of help text.
        """
        typer.echo("ok")

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "First line" in result.output


def test_rich_format_help_with_markdown():
    app = typer.Typer(rich_markup_mode="markdown")

    @app.command()
    def cmd():
        """**Bold** help text."""
        typer.echo("ok")

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0


def test_rich_format_help_hidden_option():
    app = typer.Typer()

    @app.command()
    def cmd(
        name: str = typer.Option("World", help="Your name"),
        secret: str = typer.Option("hidden", hidden=True, help="Secret option"),
    ):
        """Command with hidden option."""
        typer.echo(name)

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "--secret" not in result.output


def test_rich_format_help_argument_with_custom_panel():
    app = typer.Typer()

    @app.command()
    def cmd(
        name: str = typer.Argument(..., help="Your name", rich_help_panel="Custom Args"),
    ):
        """Command with argument in custom panel."""
        typer.echo(name)

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "Custom Args" in result.output


def test_rich_format_help_group_command_with_custom_panel():
    app = typer.Typer()

    @app.command(rich_help_panel="Custom Commands")
    def hello():
        """Hello command."""
        typer.echo("hello")

    @app.command()
    def bye():
        """Bye command."""
        typer.echo("bye")

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "Custom Commands" in result.output


def test_print_options_panel_secondary_long_opts():
    console = Console(file=io.StringIO(), width=80)
    option = click.Option(["--flag/--no-flag"], default=False, help="A flag")
    ctx = click.Context(click.Command("test"))
    _print_options_panel(
        name=OPTIONS_PANEL_TITLE,
        params=[option],
        ctx=ctx,
        markup_mode=MARKUP_MODE_RICH,
        console=console,
    )
    output = console.file.getvalue()
    assert "--no-flag" in output


def test_print_options_panel_secondary_short_opts():
    console = Console(file=io.StringIO(), width=80)
    option = click.Option(["-f/-F"], default=False, help="A short flag")
    ctx = click.Context(click.Command("test"))
    _print_options_panel(
        name=OPTIONS_PANEL_TITLE,
        params=[option],
        ctx=ctx,
        markup_mode=MARKUP_MODE_RICH,
        console=console,
    )
    output = console.file.getvalue()
    assert len(output) > 0


def test_print_options_panel_number_range_with_range_str():
    console = Console(file=io.StringIO(), width=80)
    option = click.Option(["--count"], type=click.IntRange(0, 10), default=5, help="A count")
    ctx = click.Context(click.Command("test"))
    _print_options_panel(
        name=OPTIONS_PANEL_TITLE,
        params=[option],
        ctx=ctx,
        markup_mode=MARKUP_MODE_RICH,
        console=console,
    )
    output = console.file.getvalue()
    assert len(output) > 0


def test_rich_format_help_epilog_content():
    app = typer.Typer(epilog="This is the epilog text.")

    @app.command()
    def hello():
        """Hello."""
        typer.echo("hello")

    @app.command()
    def bye():
        """Bye."""
        typer.echo("bye")

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "epilog" in result.output.lower()
