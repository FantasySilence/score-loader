# =================================== #
# @Author: Fantasy_Silence            #
# @Time: 2026-11-22                   #
# @IDE: Visual Studio Code & PyCharm  #
# @Python: 3.12.7                     #
# =================================== #
# @Description: 名单 xlsx 的通用读表工具 #
# =================================== #
"""
merge / stats 共用的小工具：单元格取值、表头索引、找工作表、
以及把「1 / 0」「4 | 9」这类单元格安全地转成数字。
"""
from __future__ import annotations

from typing import Dict, Optional

from src.common import const


def cell_text(value) -> str:
    """单元格值 -> 干净字符串（数字 42609053.0 也能对上学号）。"""
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()


def header_index(header_row) -> Dict[str, int]:
    """表头 -> {列名: 列号(1 起)}，同名列取第一次出现。"""
    index: Dict[str, int] = {}
    for position, cell in enumerate(header_row, start=1):
        text = cell_text(cell)
        if text:
            index.setdefault(text, position)
    return index


def pick_sheet(workbook):
    """找到含「学号」表头的工作表（名单通常只有 sheet1）。"""
    for sheet in workbook.worksheets:
        header = next(sheet.iter_rows(min_row=1, max_row=1, values_only=True), ())
        if const.ROSTER_ID_COL in {cell_text(cell) for cell in header}:
            return sheet
    return None


def to_number(value) -> Optional[float]:
    """单元格 -> 数字；空、非数字都返回 None。"""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = cell_text(value).replace("分", "").strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def parse_frac(value) -> Optional[float]:
    """主观题单元格 -> 得分：'4 | 9' / '4/9' / 4 都取 4；解析不了返回 None。"""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = cell_text(value).replace("／", "|").replace("/", "|")
    if not text:
        return None
    return to_number(text.split("|")[0])


def parse_flag(value) -> Optional[int]:
    """选择题单元格 -> 1 / 0；空或其它值返回 None。"""
    if value is None:
        return None
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return int(value) if float(value) in (0.0, 1.0) else None
    text = cell_text(value)
    return int(text) if text in {"0", "1"} else None
