import typer
from typer.testing import CliRunner

runner = CliRunner()


def test_argument_basic():
    app = typer.Typer()

    @app.command()
    def main(name: str = typer.Argument("World")):
        typer.echo(f"Hello {name}")

    result = runner.invoke(app, ["Camila"])
    assert result.exit_code == 0
    assert "Hello Camila" in result.output


def test_argument_default():
    app = typer.Typer()

    @app.command()
    def main(name: str = typer.Argument("World")):
        typer.echo(f"Hello {name}")

    result = runner.invoke(app, [])
    assert result.exit_code == 0
    assert "Hello World" in result.output


def test_argument_returns_argument_info():
    info = typer.Argument("default_val")
    from typer.models import ArgumentInfo
    assert isinstance(info, ArgumentInfo)
    assert info.default == "default_val"
