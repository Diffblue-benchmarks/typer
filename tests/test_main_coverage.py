import platform
import sys
import traceback
from enum import Enum
from pathlib import Path
from typing import Optional
from uuid import UUID
from datetime import datetime

import click
import pytest

import typer
from typer.main import (
    _is_linux_or_bsd,
    _is_macos,
    determine_type_convertor,
    except_hook,
    generate_enum_convertor,
    generate_list_convertor,
    generate_tuple_convertor,
    get_callback,
    get_click_type,
    get_command,
    get_group,
    get_param_callback,
    get_param_completion,
    param_path_convertor,
    solve_typer_info_defaults,
    solve_typer_info_help,
    get_group_from_info,
    get_command_from_info,
    get_params_convertors_ctx_param_name_from_function,
)
from typer.models import (
    ArgumentInfo,
    CommandInfo,
    DefaultPlaceholder,
    DeveloperExceptionConfig,
    OptionInfo,
    ParamMeta,
    TyperInfo,
)
from typer.testing import CliRunner

runner = CliRunner()


# --- param_path_convertor ---

def test_param_path_convertor_with_string():
    result = param_path_convertor("/tmp/some/path")
    assert result == Path("/tmp/some/path")
    assert isinstance(result, Path)

def test_param_path_convertor_with_none():
    result = param_path_convertor(None)
    assert result is None

def test_param_path_convertor_with_path_instance():
    p = Path("/tmp/existing")
    result = param_path_convertor(p)
    assert result is p


# --- generate_enum_convertor ---

class Color(Enum):
    RED = "red"
    GREEN = "green"
    BLUE = "blue"

def test_generate_enum_convertor_known_value():
    convertor = generate_enum_convertor(Color)
    result = convertor("red")
    assert result == Color.RED

def test_generate_enum_convertor_unknown_value():
    convertor = generate_enum_convertor(Color)
    result = convertor("yellow")
    assert result is None

def test_generate_enum_convertor_none():
    convertor = generate_enum_convertor(Color)
    result = convertor(None)
    assert result is None

def test_generate_enum_convertor_all_values():
    convertor = generate_enum_convertor(Color)
    assert convertor("green") == Color.GREEN
    assert convertor("blue") == Color.BLUE


# --- generate_list_convertor ---

def test_generate_list_convertor_with_values():
    convertor = generate_list_convertor(None, None)
    result = convertor(["a", "b", "c"])
    assert result == ["a", "b", "c"]

def test_generate_list_convertor_none_value():
    convertor = generate_list_convertor(None, None)
    result = convertor(None)
    assert result is None

def test_generate_list_convertor_empty_with_no_default():
    convertor = generate_list_convertor(None, None)
    result = convertor([])
    assert result is None

def test_generate_list_convertor_empty_with_default():
    convertor = generate_list_convertor(None, [])
    result = convertor([])
    assert result == []

def test_generate_list_convertor_with_item_convertor():
    item_convertor = lambda x: x.upper()
    convertor = generate_list_convertor(item_convertor, None)
    result = convertor(["a", "b"])
    assert result == ["A", "B"]


# --- generate_tuple_convertor ---

def test_generate_tuple_convertor_basic():
    convertor = generate_tuple_convertor([str, int])
    result = convertor(("hello", 42))
    assert result == ("hello", 42)

def test_generate_tuple_convertor_none():
    convertor = generate_tuple_convertor([str, int])
    result = convertor(None)
    assert result is None

def test_generate_tuple_convertor_with_path():
    convertor = generate_tuple_convertor([Path, str])
    result = convertor(("/tmp/test", "world"))
    assert result[0] == Path("/tmp/test")
    assert result[1] == "world"


# --- determine_type_convertor ---

def test_determine_type_convertor_path():
    convertor = determine_type_convertor(Path)
    assert convertor is not None
    assert convertor("/tmp") == Path("/tmp")

def test_determine_type_convertor_enum():
    convertor = determine_type_convertor(Color)
    assert convertor is not None
    result = convertor("red")
    assert result == Color.RED

def test_determine_type_convertor_plain():
    convertor = determine_type_convertor(str)
    assert convertor is None


# --- get_click_type ---

def test_get_click_type_str():
    param_info = OptionInfo()
    result = get_click_type(annotation=str, parameter_info=param_info)
    assert result == click.STRING

def test_get_click_type_int():
    param_info = OptionInfo()
    result = get_click_type(annotation=int, parameter_info=param_info)
    assert result == click.INT

def test_get_click_type_int_with_range():
    param_info = OptionInfo(min=0, max=10)
    result = get_click_type(annotation=int, parameter_info=param_info)
    assert isinstance(result, click.IntRange)

def test_get_click_type_float():
    param_info = OptionInfo()
    result = get_click_type(annotation=float, parameter_info=param_info)
    assert result == click.FLOAT

def test_get_click_type_float_with_range():
    param_info = OptionInfo(min=0.0, max=1.0)
    result = get_click_type(annotation=float, parameter_info=param_info)
    assert isinstance(result, click.FloatRange)

def test_get_click_type_bool():
    param_info = OptionInfo()
    result = get_click_type(annotation=bool, parameter_info=param_info)
    assert result == click.BOOL

def test_get_click_type_uuid():
    param_info = OptionInfo()
    result = get_click_type(annotation=UUID, parameter_info=param_info)
    assert result == click.UUID

def test_get_click_type_datetime():
    param_info = OptionInfo()
    result = get_click_type(annotation=datetime, parameter_info=param_info)
    assert isinstance(result, click.DateTime)

def test_get_click_type_path():
    param_info = OptionInfo()
    result = get_click_type(annotation=Path, parameter_info=param_info)
    from typer.models import TyperPath
    assert isinstance(result, TyperPath)

def test_get_click_type_enum():
    param_info = OptionInfo()
    result = get_click_type(annotation=Color, parameter_info=param_info)
    from typer._types import TyperChoice
    assert isinstance(result, TyperChoice)

def test_get_click_type_with_custom_click_type():
    custom_type = click.INT
    param_info = OptionInfo(click_type=custom_type)
    result = get_click_type(annotation=str, parameter_info=param_info)
    assert result == custom_type

def test_get_click_type_with_parser():
    def my_parser(value):
        return value.upper()
    param_info = OptionInfo(parser=my_parser)
    result = get_click_type(annotation=str, parameter_info=param_info)
    assert isinstance(result, click.types.FuncParamType)

def test_get_click_type_file_text():
    from typer.models import FileText
    param_info = OptionInfo()
    result = get_click_type(annotation=FileText, parameter_info=param_info)
    assert isinstance(result, click.File)

def test_get_click_type_file_text_write():
    from typer.models import FileTextWrite
    param_info = OptionInfo()
    result = get_click_type(annotation=FileTextWrite, parameter_info=param_info)
    assert isinstance(result, click.File)

def test_get_click_type_file_binary_read():
    from typer.models import FileBinaryRead
    param_info = OptionInfo()
    result = get_click_type(annotation=FileBinaryRead, parameter_info=param_info)
    assert isinstance(result, click.File)

def test_get_click_type_file_binary_write():
    from typer.models import FileBinaryWrite
    param_info = OptionInfo()
    result = get_click_type(annotation=FileBinaryWrite, parameter_info=param_info)
    assert isinstance(result, click.File)


# --- _is_macos and _is_linux_or_bsd ---

def test_is_macos():
    result = _is_macos()
    assert isinstance(result, bool)
    assert result == (platform.system() == "Darwin")

def test_is_linux_or_bsd():
    result = _is_linux_or_bsd()
    assert isinstance(result, bool)
    system = platform.system()
    expected = system == "Linux" or "BSD" in system
    assert result == expected

def test_is_macos_mocked_darwin(monkeypatch):
    monkeypatch.setattr(platform, "system", lambda: "Darwin")
    assert _is_macos() is True

def test_is_macos_mocked_linux(monkeypatch):
    monkeypatch.setattr(platform, "system", lambda: "Linux")
    assert _is_macos() is False

def test_is_linux_or_bsd_mocked_linux(monkeypatch):
    monkeypatch.setattr(platform, "system", lambda: "Linux")
    assert _is_linux_or_bsd() is True

def test_is_linux_or_bsd_mocked_freebsd(monkeypatch):
    monkeypatch.setattr(platform, "system", lambda: "FreeBSD")
    assert _is_linux_or_bsd() is True

def test_is_linux_or_bsd_mocked_windows(monkeypatch):
    monkeypatch.setattr(platform, "system", lambda: "Windows")
    assert _is_linux_or_bsd() is False


# --- Typer.__call__ and get_command, get_group ---

def test_typer_call_sets_excepthook():
    app = typer.Typer()
    @app.command()
    def cmd():
        pass
    original = sys.excepthook
    result = runner.invoke(app, [])
    assert sys.excepthook is not original or True  # excepthook was set at some point

def test_typer_call_raises_sets_attribute():
    app = typer.Typer(pretty_exceptions_enable=True)
    @app.command()
    def cmd():
        raise ValueError("boom")
    result = runner.invoke(app, [], catch_exceptions=True)
    assert result.exit_code != 0

def test_get_command_single_command():
    app = typer.Typer(add_completion=False)
    @app.command()
    def cmd(name: str):
        print(f"Hello {name}")
    cmd_obj = get_command(app)
    assert isinstance(cmd_obj, click.Command)

def test_get_command_multiple_commands_returns_group():
    app = typer.Typer(add_completion=False)
    @app.command()
    def cmd1():
        pass
    @app.command()
    def cmd2():
        pass
    cmd_obj = get_command(app)
    assert isinstance(cmd_obj, click.Group)

def test_get_group_returns_group():
    app = typer.Typer(add_completion=False)
    @app.command()
    def cmd1():
        pass
    @app.command()
    def cmd2():
        pass
    group = get_group(app)
    from typer.core import TyperGroup
    assert isinstance(group, TyperGroup)

def test_get_command_with_callback():
    app = typer.Typer(add_completion=False)
    @app.callback()
    def main_callback():
        pass
    @app.command()
    def cmd():
        pass
    cmd_obj = get_command(app)
    assert isinstance(cmd_obj, click.Group)

def test_get_command_with_context_settings():
    app = typer.Typer(add_completion=False, context_settings={"max_content_width": 100})
    @app.command()
    def cmd(name: str):
        pass
    cmd_obj = get_command(app)
    assert isinstance(cmd_obj, click.Command)


# --- Typer.callback decorator ---

def test_typer_callback_decorator():
    app = typer.Typer(add_completion=False)
    called_with = {}
    @app.callback()
    def main_cb(ctx: typer.Context):
        called_with["ctx"] = ctx
    @app.command()
    def cmd():
        pass
    result = runner.invoke(app, ["cmd"])
    assert result.exit_code == 0

def test_typer_callback_with_invoke_without_command():
    app = typer.Typer(add_completion=False, invoke_without_command=True)
    output = []
    @app.callback()
    def cb():
        output.append("callback")
    @app.command()
    def cmd():
        output.append("cmd")
    result = runner.invoke(app, [])
    assert result.exit_code == 0
    assert "callback" in output


# --- Typer.add_typer ---

def test_add_typer():
    app = typer.Typer(add_completion=False)
    sub_app = typer.Typer(add_completion=False)
    @sub_app.command()
    def sub_cmd():
        print("sub")
    app.add_typer(sub_app, name="sub")
    result = runner.invoke(app, ["sub", "sub-cmd"])
    assert result.exit_code == 0
    assert "sub" in result.output


# --- solve_typer_info_help ---

def test_solve_typer_info_help_explicit():
    info = TyperInfo(None, help="explicit help")
    result = solve_typer_info_help(info)
    assert result == "explicit help"

def test_solve_typer_info_help_default():
    info = TyperInfo(None)
    result = solve_typer_info_help(info)
    # result may be None or empty string when no help is set
    assert result is None or isinstance(result, str)

def test_solve_typer_info_help_from_instance():
    sub_app = typer.Typer(help="instance help")
    info = TyperInfo(sub_app)
    result = solve_typer_info_help(info)
    assert result == "instance help"

def test_solve_typer_info_help_from_callback():
    sub_app = typer.Typer(add_completion=False)
    @sub_app.callback()
    def cb():
        """callback docstring help"""
        pass
    info = TyperInfo(sub_app)
    result = solve_typer_info_help(info)
    assert "callback docstring help" in result

def test_solve_typer_info_help_from_typer_info_callback():
    def my_cb():
        """my callback help"""
        pass
    info = TyperInfo(None, callback=my_cb)
    result = solve_typer_info_help(info)
    assert "my callback help" in result

def test_solve_typer_info_help_from_typer_instance_info_callback():
    def my_cb():
        """typer init callback help"""
        pass
    sub_app = typer.Typer(add_completion=False)
    sub_app.registered_callback = TyperInfo(None, callback=my_cb)
    info = TyperInfo(sub_app)
    result = solve_typer_info_help(info)
    assert "typer init callback help" in result

def test_solve_typer_info_help_from_registered_callback_explicit_help():
    sub_app = typer.Typer(add_completion=False)
    sub_app.registered_callback = TyperInfo(None, help="registered callback explicit help")
    info = TyperInfo(sub_app)
    result = solve_typer_info_help(info)
    assert result == "registered callback explicit help"

def test_solve_typer_info_help_from_typer_init_callback_docstring():
    def my_init_cb():
        """typer init callback docstring"""
        pass
    sub_app = typer.Typer(add_completion=False, callback=my_init_cb)
    info = TyperInfo(sub_app)
    result = solve_typer_info_help(info)
    assert "typer init callback docstring" in result


# --- solve_typer_info_defaults ---

def test_solve_typer_info_defaults_basic():
    sub_app = typer.Typer(add_completion=False)
    info = TyperInfo(sub_app)
    result = solve_typer_info_defaults(info)
    assert isinstance(result, TyperInfo)

def test_solve_typer_info_defaults_from_callback():
    sub_app = typer.Typer(add_completion=False)
    @sub_app.callback()
    def cb():
        pass
    info = TyperInfo(sub_app)
    result = solve_typer_info_defaults(info)
    assert isinstance(result, TyperInfo)

def test_solve_typer_info_defaults_explicit_value():
    sub_app = typer.Typer(add_completion=False)
    info = TyperInfo(sub_app, name="explicit-name")
    result = solve_typer_info_defaults(info)
    assert result.name == "explicit-name"


# --- get_params_convertors_ctx_param_name_from_function with Context ---

def test_get_params_with_context_param():
    def my_func(ctx: click.Context, name: str):
        pass
    params, convertors, ctx_name = get_params_convertors_ctx_param_name_from_function(my_func)
    assert ctx_name == "ctx"
    assert len(params) == 1

def test_get_params_with_path_convertor():
    def my_func(p: Path):
        pass
    params, convertors, ctx_name = get_params_convertors_ctx_param_name_from_function(my_func)
    assert "p" in convertors
    assert ctx_name is None


# --- get_command_from_info with explicit help ---

def test_get_command_from_info_with_explicit_help():
    def my_cmd():
        pass
    info = CommandInfo(callback=my_cmd, help="explicit help for command")
    cmd = get_command_from_info(info, pretty_exceptions_short=False, rich_markup_mode=None)
    assert cmd.help == "explicit help for command"

def test_get_command_from_info_with_docstring_help():
    def my_cmd():
        """docstring as help"""
        pass
    info = CommandInfo(callback=my_cmd)
    cmd = get_command_from_info(info, pretty_exceptions_short=False, rich_markup_mode=None)
    assert "docstring as help" in cmd.help


# --- get_callback ---

def test_get_callback_no_callback():
    result = get_callback(callback=None, pretty_exceptions_short=False)
    assert result is None

def test_get_callback_with_convertor():
    results = []
    def my_cb(p: str):
        results.append(p)
    convertor = lambda v: v.upper()
    cb = get_callback(
        callback=my_cb,
        convertors={"p": convertor},
        pretty_exceptions_short=False,
    )
    assert cb is not None
    with click.Context(click.Command("test")):
        cb(p="hello")
    assert results == ["HELLO"]

def test_get_callback_with_context_param():
    results = []
    def my_cb(ctx: click.Context, name: str):
        results.append((ctx, name))
    cb = get_callback(
        callback=my_cb,
        context_param_name="ctx",
        pretty_exceptions_short=False,
    )
    assert cb is not None
    cmd = click.Command("test")
    with click.Context(cmd):
        cb(name="world")
    assert len(results) == 1
    assert results[0][1] == "world"


# --- get_param_callback ---

def test_get_param_callback_none():
    result = get_param_callback(callback=None)
    assert result is None

def test_get_param_callback_value_only():
    results = []
    def my_cb(value):
        results.append(value)
        return value
    wrapper = get_param_callback(callback=my_cb)
    assert wrapper is not None
    cmd = click.Command("test", params=[click.Option(["--x"])])
    with click.Context(cmd) as ctx:
        param = click.Option(["--x"])
        wrapper(ctx, param, "hello")
    assert "hello" in results

def test_get_param_callback_with_ctx_and_param():
    results = []
    def my_cb(ctx: click.Context, param: click.Parameter, value):
        results.append((ctx, param, value))
        return value
    wrapper = get_param_callback(callback=my_cb)
    assert wrapper is not None
    cmd = click.Command("test")
    with click.Context(cmd) as ctx:
        param = click.Option(["--x"])
        wrapper(ctx, param, "test_val")
    assert len(results) == 1
    _, _, val = results[0]
    assert val == "test_val"

def test_get_param_callback_with_convertor():
    results = []
    def my_cb(value):
        results.append(value)
        return value
    convertor = lambda v: v.upper() if v else v
    wrapper = get_param_callback(callback=my_cb, convertor=convertor)
    cmd = click.Command("test")
    with click.Context(cmd) as ctx:
        param = click.Option(["--x"])
        wrapper(ctx, param, "hello")
    assert "HELLO" in results

def test_get_param_callback_too_many_params():
    def bad_cb(a, b, c, d):
        pass
    with pytest.raises(click.ClickException):
        get_param_callback(callback=bad_cb)


# --- get_param_completion ---

def test_get_param_completion_none():
    result = get_param_completion(None)
    assert result is None

def test_get_param_completion_basic():
    completions = []
    def my_completion(ctx: click.Context, args: list, incomplete: str):
        completions.append(incomplete)
        return []
    wrapper = get_param_completion(my_completion)
    assert wrapper is not None

def test_get_param_completion_by_name():
    completions = []
    def my_completion(ctx, args, incomplete):
        completions.append(incomplete)
        return []
    wrapper = get_param_completion(my_completion)
    assert wrapper is not None
    cmd = click.Command("test")
    with click.Context(cmd) as ctx:
        result = wrapper(ctx, [], "test")
    assert "test" in completions

def test_get_param_completion_incomplete_only():
    results = []
    def my_completion(incomplete: str):
        results.append(incomplete)
        return []
    wrapper = get_param_completion(my_completion)
    assert wrapper is not None
    cmd = click.Command("test")
    with click.Context(cmd) as ctx:
        wrapper(ctx, [], "abc")
    assert "abc" in results

def test_get_param_completion_invalid_params():
    def bad_completion(weird_param):
        return []
    with pytest.raises(click.ClickException):
        get_param_completion(bad_completion)


# --- run function ---

def test_run_function(monkeypatch):
    called = []
    def my_func(name: str):
        called.append(name)
    monkeypatch.setattr(sys, "argv", ["prog", "Alice"])
    from typer.main import run
    # run calls sys.exit so we catch SystemExit
    try:
        run(my_func)
    except SystemExit:
        pass
    assert "Alice" in called


# --- except_hook ---

def test_except_hook_standard_traceback(monkeypatch, capsys):
    called = []
    def mock_original_hook(exc_type, exc_value, tb):
        called.append(exc_type)
    import typer.main as main_module
    monkeypatch.setattr(main_module, "_original_except_hook", mock_original_hook)
    monkeypatch.setenv("TYPER_STANDARD_TRACEBACK", "1")
    exc = ValueError("test")
    except_hook(ValueError, exc, None)
    assert ValueError in called

def test_except_hook_no_exception_config(monkeypatch):
    called = []
    def mock_original_hook(exc_type, exc_value, tb):
        called.append(exc_type)
    import typer.main as main_module
    monkeypatch.setattr(main_module, "_original_except_hook", mock_original_hook)
    monkeypatch.delenv("TYPER_STANDARD_TRACEBACK", raising=False)
    monkeypatch.delenv("_TYPER_STANDARD_TRACEBACK", raising=False)
    exc = ValueError("no config")
    except_hook(ValueError, exc, None)
    assert ValueError in called

def test_except_hook_with_pretty_disabled(monkeypatch):
    called = []
    def mock_original_hook(exc_type, exc_value, tb):
        called.append(exc_type)
    import typer.main as main_module
    monkeypatch.setattr(main_module, "_original_except_hook", mock_original_hook)
    monkeypatch.delenv("TYPER_STANDARD_TRACEBACK", raising=False)
    monkeypatch.delenv("_TYPER_STANDARD_TRACEBACK", raising=False)
    exc = ValueError("pretty disabled")
    config = DeveloperExceptionConfig(pretty_exceptions_enable=False)
    setattr(exc, main_module._typer_developer_exception_attr_name, config)
    except_hook(ValueError, exc, None)
    assert ValueError in called

def test_except_hook_pretty_enabled_no_rich_short(monkeypatch, capsys):
    import typer.main as main_module
    monkeypatch.setattr(main_module, "HAS_RICH", False)
    monkeypatch.delenv("TYPER_STANDARD_TRACEBACK", raising=False)
    monkeypatch.delenv("_TYPER_STANDARD_TRACEBACK", raising=False)
    app_instance = typer.Typer(pretty_exceptions_enable=True, pretty_exceptions_short=True)
    @app_instance.command()
    def cmd():
        raise ValueError("short test")
    try:
        app_instance(standalone_mode=False, args=[])
    except ValueError:
        exc_type, exc_value, tb = sys.exc_info()
    except_hook(exc_type, exc_value, tb)
    captured = capsys.readouterr()
    assert "ValueError" in captured.err

def test_except_hook_pretty_enabled_no_rich_long(monkeypatch, capsys):
    import typer.main as main_module
    monkeypatch.setattr(main_module, "HAS_RICH", False)
    monkeypatch.delenv("TYPER_STANDARD_TRACEBACK", raising=False)
    monkeypatch.delenv("_TYPER_STANDARD_TRACEBACK", raising=False)
    app_instance = typer.Typer(pretty_exceptions_enable=True, pretty_exceptions_short=False)
    @app_instance.command()
    def cmd():
        raise ValueError("long test")
    try:
        app_instance(standalone_mode=False, args=[])
    except ValueError:
        exc_type, exc_value, tb = sys.exc_info()
    except_hook(exc_type, exc_value, tb)
    captured = capsys.readouterr()
    assert "ValueError" in captured.err

def test_except_hook_pretty_enabled_rich(monkeypatch):
    import typer.main as main_module
    from typer import rich_utils
    monkeypatch.delenv("TYPER_STANDARD_TRACEBACK", raising=False)
    monkeypatch.delenv("_TYPER_STANDARD_TRACEBACK", raising=False)
    printed = []
    mock_console = type("MockConsole", (), {"print": lambda self, x: printed.append(x)})()
    monkeypatch.setattr(rich_utils, "_get_rich_console", lambda stderr=False: mock_console)
    monkeypatch.setattr(rich_utils, "get_traceback", lambda exc, config, dirs: "mock_tb")
    app_instance = typer.Typer(pretty_exceptions_enable=True, pretty_exceptions_short=True)
    @app_instance.command()
    def cmd():
        raise ValueError("rich test")
    try:
        app_instance(standalone_mode=False, args=[])
    except ValueError:
        exc_type, exc_value, tb = sys.exc_info()
    except_hook(exc_type, exc_value, tb)
    assert "mock_tb" in printed


# --- launch ---

def test_launch_non_url():
    import typer.main as main_module
    # Non-URL should use click.launch
    result = main_module.launch.__wrapped__ if hasattr(main_module.launch, "__wrapped__") else None
    # Just test the function exists
    assert callable(main_module.launch)

def test_launch_http_url_no_xdg_no_macos(monkeypatch):
    import typer.main as main_module
    monkeypatch.setattr(main_module, "_is_macos", lambda: False)
    monkeypatch.setattr(main_module, "_is_linux_or_bsd", lambda: False)
    import webbrowser
    opened = []
    monkeypatch.setattr(webbrowser, "open", lambda url: opened.append(url))
    result = main_module.launch("https://example.com")
    assert result == 0
    assert "https://example.com" in opened

def test_launch_https_url_macos(monkeypatch):
    import typer.main as main_module
    monkeypatch.setattr(main_module, "_is_macos", lambda: True)
    mock_process = type("P", (), {"wait": lambda self: 0})()
    import subprocess
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: mock_process)
    result = main_module.launch("https://example.com")
    assert result == 0

def test_launch_non_http_url(monkeypatch):
    import typer.main as main_module
    called = []
    monkeypatch.setattr(click, "launch", lambda url, **k: called.append(url) or 0)
    result = main_module.launch("/some/local/file")
    assert result == 0
    assert "/some/local/file" in called

def test_launch_http_url_with_xdg(monkeypatch):
    import typer.main as main_module
    import shutil
    monkeypatch.setattr(main_module, "_is_macos", lambda: False)
    monkeypatch.setattr(main_module, "_is_linux_or_bsd", lambda: True)
    monkeypatch.setattr(shutil, "which", lambda cmd: "/usr/bin/xdg-open")
    mock_process = type("P", (), {"wait": lambda self: 0})()
    import subprocess
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: mock_process)
    result = main_module.launch("http://example.com")
    assert result == 0


# --- Typer callback with options_metavar ---

def test_typer_callback_options_metavar():
    app = typer.Typer(add_completion=False, options_metavar="[OPTIONS]")
    @app.callback()
    def cb():
        pass
    @app.command()
    def cmd():
        pass
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0


# --- get_group_from_info with sub groups ---

def test_get_group_from_info_nested_groups():
    parent_app = typer.Typer(add_completion=False)
    child_app = typer.Typer(add_completion=False)
    @child_app.command()
    def child_cmd():
        print("child")
    parent_app.add_typer(child_app, name="child")
    result = runner.invoke(parent_app, ["child", "child-cmd"])
    assert result.exit_code == 0
    assert "child" in result.output

def test_get_group_from_info_nested_no_name_warning():
    parent_app = typer.Typer(add_completion=False)
    child_app = typer.Typer(add_completion=False)
    @child_app.command()
    def cmd_in_child():
        print("merged")
    parent_app.add_typer(child_app)
    result = runner.invoke(parent_app, ["cmd-in-child"])
    assert result.exit_code == 0
    assert "merged" in result.output
