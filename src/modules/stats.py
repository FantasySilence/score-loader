# =================================== #
# @Author: Fantasy_Silence            #
# @Time: 2026-11-22                   #
# @IDE: Visual Studio Code & PyCharm  #
# @Python: 3.12.7                     #
# =================================== #
# @Description: 成绩统计（平均分/正确率/平均得分） #
# =================================== #
"""
统计口径：
    平均分      —— 每个已录学生的总分（第一次测试）取平均
    正确率      —— 选择题答对题数 / 总题数（所有已录学生合计）
    平均得分    —— 每道题的平均得分；按阶段汇总后给一行摘要

数据来源两份，按学号合并（临时表格优先，因为可能是刚录还没合并的）：
    resources/tables/*.xlsx  已合并的历史成绩
    .temp/scores.csv         本次录入的成绩
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import openpyxl

from src.common import const, filesio
from src.modules import merge
from src.modules.sheet import (
    cell_text,
    header_index,
    parse_flag,
    parse_frac,
    pick_sheet,
    to_number,
)


@dataclass(frozen=True)
class Row:
    """一个已录学生的成绩（数值化后）。"""

    sid: str
    total: float
    flags: Tuple[int, ...]          # 选择题 1/0
    scores: Tuple[float, ...]       # 六道主观题得分


@dataclass(frozen=True)
class Stats:
    count: int
    avg_total: float
    max_total: float
    min_total: float
    correct: int                    # 答对的选择题总题数
    questions: int                  # 选择题总题数 = 人数 × 题量
    avg_choice: float               # 选择题平均分
    avg_scores: Tuple[float, ...]   # 各主观题平均得分
    question_correct: Tuple[int, ...]   # 每题答对人数

    @property
    def correct_rate(self) -> float:
        return self.correct / self.questions if self.questions else 0.0


# ----------------------------- 读数据 ----------------------------- #
def _columns(index: Dict[str, int]):
    """按表头定位需要的列（0 起下标）；缺列返回 None。"""
    names = (
        [const.ROSTER_ID_COL, const.ROSTER_TEST_COL]
        + [f"选择题{i}" for i in range(1, const.CHOICE_COUNT + 1)]
        + [name for name, _ in const.SUBJECTIVE]
    )
    if any(name not in index for name in names):
        return None
    return {
        "id": index[const.ROSTER_ID_COL] - 1,
        "total": index[const.ROSTER_TEST_COL] - 1,
        "choices": [index[f"选择题{i}"] - 1 for i in range(1, const.CHOICE_COUNT + 1)],
        "subjective": [index[name] - 1 for name, _ in const.SUBJECTIVE],
    }


def _row_from_cells(cells, columns) -> Optional[Row]:
    """一行名单 -> Row；没填分或缺格的返回 None。"""
    def at(position):
        return cells[position] if position < len(cells) else None

    sid = cell_text(at(columns["id"]))
    if not sid:
        return None
    total = to_number(at(columns["total"]))
    if total is None:
        return None

    flags: List[int] = []
    for position in columns["choices"]:
        flag = parse_flag(at(position))
        if flag is None:
            return None
        flags.append(flag)

    scores: List[float] = []
    for position in columns["subjective"]:
        value = parse_frac(at(position))
        if value is None:
            return None
        scores.append(value)

    return Row(sid, total, tuple(flags), tuple(scores))


def from_roster(paths: Optional[List[str]] = None) -> List[Row]:
    """读名单里已填分的行。"""
    rows: List[Row] = []
    for path in (filesio.FilesIO.rosterFiles() if paths is None else paths):
        try:
            workbook = openpyxl.load_workbook(path, data_only=True, read_only=True)
        except Exception:
            continue
        try:
            sheet = pick_sheet(workbook)
            if sheet is None:
                continue
            iterable = sheet.iter_rows(values_only=True)
            header = next(iterable, None)
            if not header:
                continue
            columns = _columns(header_index(header))
            if columns is None:
                continue
            for cells in iterable:
                row = _row_from_cells(cells, columns)
                if row is not None:
                    rows.append(row)
        finally:
            workbook.close()
    return rows


def from_records(path: str) -> List[Row]:
    """读临时表格里的行。"""
    rows: List[Row] = []
    for score in merge.load_scores(path, {}):
        total = to_number(score.total)
        if total is None:
            continue
        flags = [parse_flag(flag) for flag in score.flags]
        scores = [parse_frac(frac) for frac in score.fracs]
        if any(value is None for value in flags) or any(value is None for value in scores):
            continue
        if len(flags) != const.CHOICE_COUNT or len(scores) != len(const.SUBJECTIVE):
            continue
        rows.append(
            Row(
                score.sid,
                total,
                tuple(int(value) for value in flags),
                tuple(float(value) for value in scores),
            )
        )
    return rows


def overlay(base: Sequence[Row], extra: Sequence[Row]) -> List[Row]:
    """按学号合并两份数据，extra 覆盖 base。"""
    merged: Dict[str, Row] = {row.sid: row for row in base}
    for row in extra:
        merged[row.sid] = row
    return list(merged.values())


# ----------------------------- 计算 ----------------------------- #
def compute(rows: Sequence[Row]) -> Optional[Stats]:
    rows = [
        row for row in rows
        if len(row.flags) == const.CHOICE_COUNT
        and len(row.scores) == len(const.SUBJECTIVE)
    ]
    if not rows:
        return None

    count = len(rows)
    totals = [row.total for row in rows]
    correct = sum(sum(row.flags) for row in rows)
    question_correct = tuple(
        sum(row.flags[i] for row in rows) for i in range(const.CHOICE_COUNT)
    )
    avg_scores = tuple(
        sum(row.scores[i] for row in rows) / count
        for i in range(len(const.SUBJECTIVE))
    )
    return Stats(
        count=count,
        avg_total=sum(totals) / count,
        max_total=max(totals),
        min_total=min(totals),
        correct=correct,
        questions=count * const.CHOICE_COUNT,
        avg_choice=correct * const.CHOICE_POINTS / count,
        avg_scores=avg_scores,
        question_correct=question_correct,
    )


# ----------------------------- 展示 ----------------------------- #
def _avg(value: float) -> str:
    """平均分保留一位小数。"""
    return f"{value:.1f}"


def _full(value: float) -> str:
    """满分是整数就写整数：40 -> '40'，9.0 -> '9'。"""
    return str(int(value)) if float(value).is_integer() else f"{value:g}"


def format_line(stats: Stats) -> str:
    """一行式摘要，录入过程中实时显示用。"""
    stages = []
    for title, start, stop in const.STAGES:
        got = sum(stats.avg_scores[start:stop])
        full = sum(full for _, full in const.SUBJECTIVE[start:stop])
        stages.append(f"{title} {_avg(got)}/{_full(full)}")
    choice_full = const.CHOICE_COUNT * const.CHOICE_POINTS
    return (
        f"{stats.count} 人 ｜ 均分 {_avg(stats.avg_total)}"
        f" ｜ 正确率 {stats.correct_rate * 100:.1f}%"
        f" ｜ 均得 选择 {_avg(stats.avg_choice)}/{_full(choice_full)}"
        + " · " + " · ".join(stages)
    )


def format_detail(stats: Stats) -> List[str]:
    """多行详细统计，`main.py stats` 用。"""
    choice_full = const.CHOICE_COUNT * const.CHOICE_POINTS
    lines = [
        f"统计（{stats.count} 人）",
        f"平均分 {_avg(stats.avg_total)}    最高 {_avg(stats.max_total)}    "
        f"最低 {_avg(stats.min_total)}",
        f"选择题正确率 {stats.correct_rate * 100:.1f}%"
        f"（平均对 {stats.correct / stats.count:.1f}/{const.CHOICE_COUNT} 题，"
        f"{_avg(stats.avg_choice)}/{_full(choice_full)} 分）",
        "平均得分：",
    ]
    for title, start, stop in const.STAGES:
        items = "  ".join(
            f"{name} {_avg(stats.avg_scores[position])}/{_full(full)}"
            for position, (name, full) in enumerate(
                const.SUBJECTIVE[start:stop], start=start
            )
        )
        lines.append(f"  {title}：{items}")

    per_question = "  ".join(
        f"第{number}题 {stats.question_correct[number - 1] / stats.count * 100:.0f}%"
        for number in range(1, const.CHOICE_COUNT + 1)
    )
    lines.append(f"每题正确率：{per_question}")
    return lines
