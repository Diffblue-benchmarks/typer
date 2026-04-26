from typing import List, Optional, Tuple

import pytest

from typer.main import get_click_param
from typer.models import ArgumentInfo, OptionInfo, ParamMeta


# Line 1652: annotation = str when param.annotation is param.empty
def test_get_click_param_no_annotation_uses_str():
    param = ParamMeta(name="name", default=OptionInfo())
    click_param, convertor = get_click_param(param)
    assert click_param is not None


# Lines 1673, 1674, 1677, 1695: List[str] annotation with OptionInfo
def test_get_click_param_list_option():
    param = ParamMeta(name="names", default=OptionInfo(), annotation=List[str])
    click_param, convertor = get_click_param(param)
    assert click_param is not None
    assert click_param.multiple is True
    assert convertor is not None


# Lines 1679, 1680, 1681, 1684, 1687, 1688, 1699: Tuple annotation with OptionInfo
def test_get_click_param_tuple_option():
    param = ParamMeta(name="pair", default=OptionInfo(), annotation=Tuple[int, str])
    click_param, convertor = get_click_param(param)
    assert click_param is not None
    assert convertor is not None


# Lines 1677, 1695, 1757: List[str] annotation with ArgumentInfo (nargs=-1)
def test_get_click_param_list_argument_nargs():
    param = ParamMeta(name="items", default=ArgumentInfo(), annotation=List[str])
    click_param, convertor = get_click_param(param)
    assert click_param is not None
    assert click_param.nargs == -1


# Optional[str] with OptionInfo (union handling path)
def test_get_click_param_optional_option():
    param = ParamMeta(name="val", default=OptionInfo(), annotation=Optional[str])
    click_param, convertor = get_click_param(param)
    assert click_param is not None
