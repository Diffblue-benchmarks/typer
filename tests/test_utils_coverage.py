from typing import Annotated
import pytest
import typer
from typer.models import ArgumentInfo, OptionInfo, ParameterInfo
from typer.utils import (
    _param_type_to_user_string,
    AnnotatedParamWithDefaultValueError,
    DefaultFactoryAndDefaultValueError,
    MixedAnnotatedAndDefaultStyleError,
    MultipleTyperAnnotationsError,
    get_params_from_function,
    parse_boolean_env_var,
)


def test_param_type_to_user_string_option():
    assert _param_type_to_user_string(OptionInfo) == "`Option`"


def test_param_type_to_user_string_argument():
    assert _param_type_to_user_string(ArgumentInfo) == "`Argument`"


def test_annotated_param_with_default_value_error_init():
    err = AnnotatedParamWithDefaultValueError("my_param", OptionInfo)
    assert err.argument_name == "my_param"
    assert err.param_type is OptionInfo


def test_annotated_param_with_default_value_error_str_option():
    err = AnnotatedParamWithDefaultValueError("my_param", OptionInfo)
    msg = str(err)
    assert "`Option`" in msg
    assert "my_param" in msg
    assert "default value" in msg


def test_annotated_param_with_default_value_error_str_argument():
    err = AnnotatedParamWithDefaultValueError("my_arg", ArgumentInfo)
    msg = str(err)
    assert "`Argument`" in msg
    assert "my_arg" in msg


def test_mixed_annotated_and_default_style_error_init():
    err = MixedAnnotatedAndDefaultStyleError("my_param", OptionInfo, ArgumentInfo)
    assert err.argument_name == "my_param"
    assert err.annotated_param_type is OptionInfo
    assert err.default_param_type is ArgumentInfo


def test_mixed_annotated_and_default_style_error_str_different_types():
    err = MixedAnnotatedAndDefaultStyleError("my_param", OptionInfo, ArgumentInfo)
    msg = str(err)
    assert "`Option`" in msg
    assert "`Argument`" in msg
    assert "my_param" in msg


def test_mixed_annotated_and_default_style_error_str_same_types():
    err = MixedAnnotatedAndDefaultStyleError("my_param", OptionInfo, OptionInfo)
    msg = str(err)
    assert "`Option`" in msg
    assert "default value" in msg
    assert "my_param" in msg


def test_multiple_typer_annotations_error_init():
    err = MultipleTyperAnnotationsError("my_param")
    assert err.argument_name == "my_param"


def test_multiple_typer_annotations_error_str():
    err = MultipleTyperAnnotationsError("my_param")
    msg = str(err)
    assert "my_param" in msg
    assert "Annotated" in msg


def test_default_factory_and_default_value_error_init():
    err = DefaultFactoryAndDefaultValueError("my_param", OptionInfo)
    assert err.argument_name == "my_param"
    assert err.param_type is OptionInfo


def test_default_factory_and_default_value_error_str():
    err = DefaultFactoryAndDefaultValueError("my_param", OptionInfo)
    msg = str(err)
    assert "`Option`" in msg
    assert "default_factory" in msg


def test_get_params_from_function_multiple_typer_annotations():
    def func(x: Annotated[str, OptionInfo(), OptionInfo()]):
        pass
    with pytest.raises(MultipleTyperAnnotationsError):
        get_params_from_function(func)


def test_get_params_from_function_mixed_annotated_and_default_style():
    def func(x: Annotated[str, OptionInfo()] = OptionInfo()):
        pass
    with pytest.raises(MixedAnnotatedAndDefaultStyleError):
        get_params_from_function(func)


def test_get_params_from_function_annotated_option_with_default_name():
    def func(x: Annotated[str, OptionInfo(default="--my-opt")] = "hello"):
        pass
    params = get_params_from_function(func)
    assert "x" in params
    param_info = params["x"].default
    assert isinstance(param_info, OptionInfo)
    assert param_info.default == "hello"


def test_get_params_from_function_annotated_param_with_default_value_error():
    def func(x: Annotated[str, ArgumentInfo(default="bad")]):
        pass
    with pytest.raises(AnnotatedParamWithDefaultValueError):
        get_params_from_function(func)


def test_get_params_from_function_default_factory_only():
    def func(x: int = OptionInfo(default=..., default_factory=lambda: 42)):
        pass
    params = get_params_from_function(func)
    assert "x" in params
    param_info = params["x"].default
    assert callable(param_info.default)


def test_get_params_from_function_default_factory_and_default_value_error():
    def func(x: int = OptionInfo(default=5, default_factory=lambda: 42)):
        pass
    with pytest.raises(DefaultFactoryAndDefaultValueError):
        get_params_from_function(func)


def test_get_params_from_function_annotated_with_eq_default():
    def func(x: Annotated[str, OptionInfo()] = "default_val"):
        pass
    params = get_params_from_function(func)
    assert params["x"].default.default == "default_val"


def test_parse_boolean_env_var_none_returns_default():
    assert parse_boolean_env_var(None, True) is True
    assert parse_boolean_env_var(None, False) is False


def test_parse_boolean_env_var_truthy_values():
    for val in ("y", "yes", "t", "true", "on", "1", "YES", "True", "ON"):
        assert parse_boolean_env_var(val, False) is True


def test_parse_boolean_env_var_falsy_values():
    for val in ("n", "no", "f", "false", "off", "0", "NO", "False", "OFF"):
        assert parse_boolean_env_var(val, True) is False


def test_parse_boolean_env_var_unknown_returns_default():
    assert parse_boolean_env_var("maybe", True) is True
    assert parse_boolean_env_var("maybe", False) is False
