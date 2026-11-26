# =================================== #
# @Author: Fantasy_Silence            #
# @Time: 2026-11-22                   #
# @IDE: Visual Studio Code & PyCharm  #
# @Python: 3.12.7                     #
# =================================== #
# @Description: 五阶段交互录入与回显   #
# =================================== #
"""
一个学生依次走 5 个阶段，任一阶段输错只重问该阶段：

    1) 学号/姓名（总分不单独录入，由题面得分自动推导）
    2) 选择题错题号（空 = 全对）
    3) 画图题得分
    4) 分析题得分
    5) 计算题得分
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from src.common import const
from src.common.const import EntryError
from src.modules import parsing, records, roster
from src.modules.roster import Student


class Cancelled(Exception):
    """用户中途放弃当前学生（已录的阶段作废，不写盘）。"""


def _read_line(prompt: str) -> Optional[str]:
    """读一行；EOF / Ctrl+C 返回 None（由调用方决定是退出还是放弃）。"""
    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        print()
        return None


def _wants_cancel(line: str) -> bool:
    return line.strip().lower() in const.EXIT_WORDS


def _prompt_wrong() -> Tuple[int, ...]:
    """第 2 阶段：选择题错题号。"""
    hint = f"1~{const.CHOICE_COUNT}，用 + 分隔，全对直接回车"
    while True:
        line = _read_line(f"选择题错题号（{hint}）> ")
        if line is None or _wants_cancel(line):
            raise Cancelled
        try:
            return parsing.parse_wrong(line)
        except EntryError as exc:
            print(f"[!] {exc}")


def _prompt_stage_scores() -> Tuple[float, ...]:
    """第 3~5 阶段：各类主观题得分，逐阶段提示、逐阶段校验。"""
    scores: List[float] = []
    for title, start, stop in const.STAGES:
        names = [name for name, _ in const.SUBJECTIVE[start:stop]]
        fulls = [full for _, full in const.SUBJECTIVE[start:stop]]
        full_hint = " / ".join(parsing.fmt_num(full) for full in fulls)
        while True:
            line = _read_line(
                f"{title}得分（{len(names)} 题，用 + 分隔，满分 {full_hint}）> "
            )
            if line is None or _wants_cancel(line):
                raise Cancelled
            try:
                scores.extend(parsing.parse_stage_scores(line, names, fulls))
                break
            except EntryError as exc:
                print(f"[!] {exc}")
    return tuple(scores)


def prompt_entry(
    by_id: Dict[str, Student],
    by_name: Dict[str, List[Student]],
) -> Optional[Tuple[Student, parsing.Entry]]:
    """走完 5 个阶段，返回 (学生, 成绩)；用户要退出时返回 None。"""
    while True:                                     # 第 1 阶段（可反复重问）
        line = _read_line("学号/姓名> ")
        if line is None:
            return None
        if not line.strip() or _wants_cancel(line):
            return None

        try:
            token = parsing.parse_identity(line)
            student, warning = roster.resolve(token, by_id, by_name)
        except EntryError as exc:
            print(f"[!] {exc}")
            continue

        if warning:
            print(f"[!] {warning}")
        who = f"{student.id} {student.name}".strip()
        print(f"  -> {who}（{student.klass}）")
        break

    wrong = _prompt_wrong()
    scores = _prompt_stage_scores()

    return student, parsing.Entry(wrong=wrong, scores=scores)


def echo_result(
    student: Student,
    record: parsing.Entry,
    row: List[str],
    action: str,
) -> None:
    """录完一条的回显：学生、明细、自动算出的总分、整行内容。"""
    who = f"{student.id} {student.name}".strip()
    head = f"[{action}] {who}（{student.klass}）"
    if action == "更新":
        head += "（覆盖旧记录）"
    print(head)
    print(f"        {records.describe(record)}")
    print(
        f"        => 总分 {parsing.fmt_num(record.total)}"
        f"（选择 {parsing.fmt_num(record.choice_score)}"
        f" + 主观 {parsing.fmt_num(record.subjective_score)}）"
    )
    print("        " + " ".join(row))
    print()
