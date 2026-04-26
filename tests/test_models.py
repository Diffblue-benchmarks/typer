import warnings
import pytest
import click
from typer.models import ParameterInfo, OptionInfo, DeveloperExceptionConfig, TyperPath


def test_parameter_info_raises_when_parser_and_click_type_both_provided():
    with pytest.raises(ValueError, match="Multiple custom type parsers provided"):
        ParameterInfo(parser=lambda x: x, click_type=click.STRING)


def test_option_info_warns_when_is_flag_provided():
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        OptionInfo(is_flag=True)
    assert len(w) == 1
    assert issubclass(w[0].category, DeprecationWarning)
    assert "is_flag" in str(w[0].message)


def test_option_info_warns_when_flag_value_provided():
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        OptionInfo(flag_value="val")
    assert len(w) == 1
    assert issubclass(w[0].category, DeprecationWarning)
    assert "flag_value" in str(w[0].message)


def test_developer_exception_config_stores_custom_values():
    config = DeveloperExceptionConfig(
        pretty_exceptions_enable=False,
        pretty_exceptions_show_locals=False,
        pretty_exceptions_short=False,
    )
    assert config.pretty_exceptions_enable is False
    assert config.pretty_exceptions_show_locals is False
    assert config.pretty_exceptions_short is False


def test_typer_path_shell_complete_returns_empty_list():
    path_type = TyperPath()
    ctx = click.Context(click.Command("test"))
    param = click.Argument(["arg"])
    result = path_type.shell_complete(ctx, param, "")
    assert result == []
