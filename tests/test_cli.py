import sys
from pathlib import Path

import click
import pytest
import typer
from typer.testing import CliRunner

from typer.cli import (
    State,
    _parse_html,
    app,
    get_docs_for_click,
    get_typer_from_module,
    get_typer_from_state,
    maybe_add_run_to_cli,
    maybe_update_state,
    state,
)

runner = CliRunner()


@pytest.fixture(autouse=True)
def reset_state():
    state.app = None
    state.func = None
    state.file = None
    state.module = None
    yield
    state.app = None
    state.func = None
    state.file = None
    state.module = None


def test_state_init():
    s = State()
    assert s.app is None
    assert s.func is None
    assert s.file is None
    assert s.module is None


def test_parse_html_no_parse():
    result = _parse_html(False, "some <b>text</b>")
    assert result == "some <b>text</b>"


def test_version():
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert "Typer version:" in result.output


def test_maybe_update_state_with_file(tmp_path):
    py_file = tmp_path / "test_script.py"
    py_file.write_text("import typer\napp = typer.Typer()\n")
    ctx = click.Context(click.Command("test"))
    ctx.params = {"path_or_module": str(py_file), "app": None, "func": None}
    maybe_update_state(ctx)
    assert state.file == py_file


def test_maybe_update_state_with_module():
    ctx = click.Context(click.Command("test"))
    ctx.params = {"path_or_module": "os.path", "app": None, "func": None}
    maybe_update_state(ctx)
    assert state.module == "os.path"


def test_maybe_update_state_invalid_path():
    ctx = click.Context(click.Command("test"))
    ctx.params = {"path_or_module": "/nonexistent/path/file.py", "app": None, "func": None}
    with pytest.raises(SystemExit):
        maybe_update_state(ctx)


def test_maybe_update_state_with_app_name():
    ctx = click.Context(click.Command("test"))
    ctx.params = {"path_or_module": None, "app": "myapp", "func": None}
    maybe_update_state(ctx)
    assert state.app == "myapp"


def test_maybe_update_state_with_func_name():
    ctx = click.Context(click.Command("test"))
    ctx.params = {"path_or_module": None, "app": None, "func": "myfunc"}
    maybe_update_state(ctx)
    assert state.func == "myfunc"


def test_maybe_update_state_no_params():
    ctx = click.Context(click.Command("test"))
    ctx.params = {}
    maybe_update_state(ctx)
    assert state.app is None
    assert state.file is None
    assert state.module is None


def test_get_typer_from_module_with_app():
    test_app = typer.Typer()
    mock_module = type(sys)("mock_module")
    mock_module.myapp = test_app
    state.app = "myapp"
    result = get_typer_from_module(mock_module)
    assert result is test_app


def test_get_typer_from_module_with_invalid_app():
    mock_module = type(sys)("mock_module")
    mock_module.myapp = "not_a_typer_app"
    state.app = "myapp"
    with pytest.raises(SystemExit):
        get_typer_from_module(mock_module)


def test_get_typer_from_module_with_func():
    def my_func():
        pass
    mock_module = type(sys)("mock_module")
    mock_module.my_func = my_func
    state.func = "my_func"
    result = get_typer_from_module(mock_module)
    assert isinstance(result, typer.Typer)


def test_get_typer_from_module_with_invalid_func():
    mock_module = type(sys)("mock_module")
    mock_module.my_func = "not_callable"
    state.func = "my_func"
    with pytest.raises(typer.Exit):
        get_typer_from_module(mock_module)


def test_get_typer_from_module_default_app():
    test_app = typer.Typer()
    mock_module = type(sys)("mock_module")
    mock_module.app = test_app
    result = get_typer_from_module(mock_module)
    assert result is test_app


def test_get_typer_from_module_default_func():
    def main():
        pass
    mock_module = type(sys)("mock_module")
    mock_module.main = main
    result = get_typer_from_module(mock_module)
    assert isinstance(result, typer.Typer)


def test_get_typer_from_module_any_typer():
    test_app = typer.Typer()
    mock_module = type(sys)("mock_module")
    mock_module.custom_app = test_app
    result = get_typer_from_module(mock_module)
    assert result is test_app


def test_get_typer_from_module_any_func():
    def custom_func():
        pass
    mock_module = type(sys)("mock_module")
    mock_module.custom_func = custom_func
    result = get_typer_from_module(mock_module)
    assert isinstance(result, typer.Typer)


def test_get_typer_from_module_none():
    mock_module = type(sys)("mock_module")
    result = get_typer_from_module(mock_module)
    assert result is None


def test_get_typer_from_state_with_file(tmp_path):
    py_file = tmp_path / "myapp.py"
    py_file.write_text(
        "import typer\napp = typer.Typer()\n\n@app.command()\ndef hello():\n    pass\n"
    )
    state.file = py_file
    result = get_typer_from_state()
    assert isinstance(result, typer.Typer)


def test_get_typer_from_state_with_module(tmp_path):
    pkg_dir = tmp_path / "tmppkg_cli"
    pkg_dir.mkdir()
    (pkg_dir / "__init__.py").write_text("")
    (pkg_dir / "mymod.py").write_text(
        "import typer\napp = typer.Typer()\n\n@app.command()\ndef hello():\n    pass\n"
    )
    sys.path.insert(0, str(tmp_path))
    try:
        state.module = "tmppkg_cli.mymod"
        result = get_typer_from_state()
        assert isinstance(result, typer.Typer)
    finally:
        sys.path.pop(0)
        for mod in list(sys.modules.keys()):
            if "tmppkg_cli" in mod:
                del sys.modules[mod]


def test_get_typer_from_state_invalid_module():
    state.module = "nonexistent_module_xyz"
    with pytest.raises(SystemExit):
        get_typer_from_state()


def test_maybe_add_run_to_cli_with_state_file(tmp_path):
    py_file = tmp_path / "myapp.py"
    py_file.write_text(
        "import typer\napp = typer.Typer()\n\n@app.command()\ndef hello():\n    typer.echo('hello')\n"
    )
    state.file = py_file
    cli = click.Group()
    maybe_add_run_to_cli(cli)
    assert "run" in cli.commands


def test_maybe_add_run_to_cli_no_state():
    cli = click.Group()
    maybe_add_run_to_cli(cli)
    assert "run" not in cli.commands


def test_maybe_add_run_to_cli_no_typer_obj(tmp_path):
    py_file = tmp_path / "empty.py"
    py_file.write_text("")
    state.file = py_file
    cli = click.Group()
    maybe_add_run_to_cli(cli)
    assert "run" not in cli.commands


def test_maybe_add_run_to_cli_already_has_run(tmp_path):
    py_file = tmp_path / "myapp.py"
    py_file.write_text(
        "import typer\napp = typer.Typer()\n\n@app.command()\ndef hello():\n    pass\n"
    )
    state.file = py_file
    run_cmd = click.Command("run")
    cli = click.Group()
    cli.add_command(run_cmd)
    maybe_add_run_to_cli(cli)
    assert cli.commands["run"] is run_cmd


def test_cli_invoke_with_file(tmp_path):
    py_file = tmp_path / "myapp.py"
    py_file.write_text(
        "import typer\napp = typer.Typer()\n\n@app.command()\ndef hello(name: str):\n    typer.echo(f'Hello {name}')\n"
    )
    result = runner.invoke(app, [str(py_file), "run", "World"])
    assert result.exit_code == 0
    assert "Hello World" in result.output


def test_cli_docs_command(tmp_path):
    py_file = tmp_path / "myapp.py"
    py_file.write_text(
        "import typer\napp = typer.Typer()\n\n@app.command()\ndef hello(name: str):\n    \"\"\"Say hello.\"\"\"\n    typer.echo(f'Hello {name}')\n"
    )
    result = runner.invoke(app, [str(py_file), "utils", "docs"])
    assert result.exit_code == 0
    assert "hello" in result.output.lower()


def test_cli_docs_with_output_file(tmp_path):
    py_file = tmp_path / "myapp.py"
    py_file.write_text(
        "import typer\napp = typer.Typer()\n\n@app.command()\ndef hello(name: str):\n    \"\"\"Say hello.\"\"\"\n    typer.echo(f'Hello {name}')\n"
    )
    output_file = tmp_path / "docs.md"
    result = runner.invoke(app, [str(py_file), "utils", "docs", "--output", str(output_file)])
    assert result.exit_code == 0
    assert output_file.exists()
    assert "Docs saved to:" in result.output


def test_cli_docs_with_name(tmp_path):
    py_file = tmp_path / "myapp.py"
    py_file.write_text(
        "import typer\napp = typer.Typer()\n\n@app.command()\ndef hello():\n    \"\"\"Say hello.\"\"\"\n    pass\n"
    )
    result = runner.invoke(app, [str(py_file), "utils", "docs", "--name", "mycli"])
    assert result.exit_code == 0
    assert "mycli" in result.output


def test_cli_docs_no_typer_app(tmp_path):
    py_file = tmp_path / "empty.py"
    py_file.write_text("")
    result = runner.invoke(app, [str(py_file), "utils", "docs"])
    assert result.exit_code != 0


def test_get_docs_for_click_simple_command():
    test_app = typer.Typer()

    @test_app.command()
    def hello(name: str):
        """Say hello."""
        typer.echo(f"Hello {name}")

    click_obj = typer.main.get_command(test_app)
    ctx = click.Context(click_obj)
    docs = get_docs_for_click(obj=click_obj, ctx=ctx, name="hello")
    assert "hello" in docs
    assert "Say hello" in docs


def test_get_docs_for_click_with_call_prefix():
    test_app = typer.Typer()

    @test_app.command()
    def hello():
        """Greet."""
        pass

    click_obj = typer.main.get_command(test_app)
    ctx = click.Context(click_obj)
    docs = get_docs_for_click(obj=click_obj, ctx=ctx, name="hello", call_prefix="myapp")
    assert "myapp hello" in docs


def test_get_docs_for_click_with_title():
    test_app = typer.Typer()

    @test_app.command()
    def hello():
        """Greet."""
        pass

    click_obj = typer.main.get_command(test_app)
    ctx = click.Context(click_obj)
    docs = get_docs_for_click(obj=click_obj, ctx=ctx, name="hello", title="My Custom Title")
    assert "My Custom Title" in docs


def test_get_docs_for_click_with_options():
    test_app = typer.Typer()

    @test_app.command()
    def hello(name: str, verbose: bool = False):
        """Say hello."""
        pass

    click_obj = typer.main.get_command(test_app)
    ctx = click.Context(click_obj)
    docs = get_docs_for_click(obj=click_obj, ctx=ctx, name="hello")
    assert "Arguments" in docs or "Options" in docs


def test_get_docs_for_click_group():
    test_app = typer.Typer()
    sub_app = typer.Typer()
    test_app.add_typer(sub_app, name="sub")

    @sub_app.command()
    def item():
        """Item command."""
        pass

    click_obj = typer.main.get_command(test_app)
    ctx = click.Context(click_obj)
    docs = get_docs_for_click(obj=click_obj, ctx=ctx, name="myapp")
    assert "myapp" in docs
    assert "Commands" in docs


def test_get_docs_for_click_no_name():
    test_app = typer.Typer()

    @test_app.command()
    def hello():
        """Greet."""
        pass

    click_obj = typer.main.get_command(test_app)
    ctx = click.Context(click_obj)
    docs = get_docs_for_click(obj=click_obj, ctx=ctx)
    assert "#" in docs


def test_get_docs_for_click_indent():
    test_app = typer.Typer()

    @test_app.command()
    def hello():
        """Greet."""
        pass

    click_obj = typer.main.get_command(test_app)
    ctx = click.Context(click_obj)
    docs = get_docs_for_click(obj=click_obj, ctx=ctx, name="hello", indent=2)
    assert docs.startswith("###")


def test_cli_list_commands_via_help(tmp_path):
    py_file = tmp_path / "myapp.py"
    py_file.write_text(
        "import typer\napp = typer.Typer()\n\n@app.command()\ndef hello():\n    pass\n"
    )
    result = runner.invoke(app, [str(py_file), "--help"])
    assert result.exit_code == 0
    assert "run" in result.output
