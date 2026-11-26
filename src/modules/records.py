# =================================== #
# @Author: Fantasy_Silence            #
# @Time: 2026-11-22                   #
# @IDE: Visual Studio Code & PyCharm  #
# @Python: 3.12.7                     #
# =================================== #
# @Description: 临时表格的读写与行组装 #
# =================================== #
"""
负责 .temp/scores.csv 的一切：读取（含旧表头迁移）、整表保存、
按学号 upsert、把一个 Entry 组装成一行、以及给人看的明细描述。
"""
from __future__ import annotations

import csv
import os
from typing import Dict, List

from src.common import const
from src.modules.parsing import Entry, fmt_frac, fmt_num
from src.modules.roster import Student


def load_rows(path: str, by_id: Dict[str, Student]) -> List[List[str]]:
    """读取已有记录（不含表头）。

    - 表头等于 HEADER：正常去头；
    - 表头等于 LEGACY_HEADER（没有姓名列）：按学号回查名单补一列后返回；
    - 其它情况：当作有表头处理，只去第一行。
    """
    try:
        with open(path, "r", encoding=const.CSV_ENCODING, newline="") as handler:
            rows = [row for row in csv.reader(handler) if row]
    except FileNotFoundError:
        return []
    if not rows:
        return []

    if rows[0] == const.HEADER:
        return rows[1:]

    if rows[0] == const.LEGACY_HEADER:
        print("[迁移] 旧表格没有姓名列，已按名单补齐姓名后继续")
        return [
            [row[0], by_id.get(row[0], Student(id=row[0])).name] + row[1:]
            for row in rows[1:]
        ]

    return rows[1:]


def save_rows(path: str, rows: List[List[str]]) -> None:
    """整表写回（带表头、UTF-8 BOM）。"""
    with open(path, "w", encoding=const.CSV_ENCODING, newline="") as handler:
        writer = csv.writer(handler)
        writer.writerow(const.HEADER)
        writer.writerows(rows)


def upsert(rows: List[List[str]], new_row: List[str]) -> str:
    """按学号覆盖旧行；没有就追加。返回「新增」或「更新」。"""
    for index, row in enumerate(rows):
        if row and row[0] == new_row[0]:
            rows[index] = new_row
            return "更新"
    rows.append(new_row)
    return "新增"


def build_row(student: Student, entry: Entry) -> List[str]:
    """组装成一行：学号, 姓名, 总分, 选择题1..20(1/0), 六个「得分 | 满分」。"""
    flags = [
        "0" if number in entry.wrong else "1"
        for number in range(1, const.CHOICE_COUNT + 1)
    ]
    fracs = [
        fmt_frac(score, full)
        for score, (_, full) in zip(entry.scores, const.SUBJECTIVE)
    ]
    return [student.id, student.name, fmt_num(entry.total)] + flags + fracs


def describe(entry: Entry) -> str:
    """给人看的明细：选择题对几道 + 各主观题「得分 | 满分」。"""
    correct = const.CHOICE_COUNT - len(entry.wrong)
    choice_score = correct * const.CHOICE_POINTS
    detail = f"选择 对{correct}/{const.CHOICE_COUNT} -> {fmt_num(choice_score)} 分"
    for (name, full), score in zip(const.SUBJECTIVE, entry.scores):
        detail += f"  {name} {fmt_frac(score, full)}"
    return detail


def clear(path: str) -> None:
    """清空临时表格（删除文件）；文件本来就没有也不报错。"""
    try:
        os.remove(path)
    except FileNotFoundError:
        pass
