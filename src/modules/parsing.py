# =================================== #
# @Author: Fantasy_Silence            #
# @Time: 2026-11-22                   #
# @IDE: Visual Studio Code & PyCharm  #
# @Python: 3.12.7                     #
# =================================== #
# @Description: 把各阶段输入解析成数字  #
# =================================== #
"""
纯函数层：不碰 IO、不打印，只做「文本 -> 数字」与格式化。

各阶段对应的解析入口：
    第 1 阶段  学号/姓名        -> parse_identity（总分由题面得分推导，不单独录入）
    第 2 阶段  选择题错题号      -> parse_wrong
    第 3~5 阶段 各类主观题得分    -> parse_stage_scores
所有不合规输入统一抛 EntryError，异常信息即提示文案。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Sequence, Tuple

from src.common import const
from src.common.const import EntryError


@dataclass(frozen=True)
class Entry:
    """一个学生的完整成绩；总分由题面得分推导，不需要单独录入。"""

    wrong: Tuple[int, ...] = ()      # 选择题错题号，升序、去重、1..CHOICE_COUNT
    scores: Tuple[float, ...] = ()   # 主观题得分，顺序同 const.SUBJECTIVE

    @property
    def choice_score(self) -> float:
        return (const.CHOICE_COUNT - len(self.wrong)) * const.CHOICE_POINTS

    @property
    def subjective_score(self) -> float:
        return sum(self.scores)

    @property
    def total(self) -> float:
        return self.choice_score + self.subjective_score

    def is_correct(self, number: int) -> bool:
        return number not in self.wrong


# ----------------------------- 预处理 ----------------------------- #
def normalize(text: str) -> str:
    """全角空格/逗号/顿号/分号/加号统一成半角，去掉首尾空白与句末标点。"""
    text = text.replace("\u3000", " ")
    for old, new in (("，", ","), ("、", ","), ("；", ","), (";", ","), ("＋", "+")):
        text = text.replace(old, new)
    return text.strip().rstrip("。.").strip()


def split_tokens(text: str) -> List[str]:
    """按加号、逗号或空白切词，空片段丢弃（主用加号，其余只为容错）。"""
    return [tok for tok in re.split(r"[+\s,]+", normalize(text)) if tok]


# ----------------------------- 格式化 ----------------------------- #
def fmt_num(value: float) -> str:
    """4.0 -> '4'，4.5 -> '4.5'，避免出现 4.0 这种别扭写法。"""
    if abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    return f"{value:g}"


def fmt_frac(score: float, full: float) -> str:
    """主观题得分样式：4 | 9（竖线分隔，避免被表格软件当成日期）。"""
    return f"{fmt_num(score)}{const.FRACTION_SEP}{fmt_num(full)}"


# ----------------------------- 第 1 阶段 ----------------------------- #
def parse_identity(line: str) -> str:
    """解析学号或姓名（总分由题面得分自动推导，不再单独录入）。

    兼容写法：42609053 / 田昊 / ALINA SMIRNOVA（姓名可含空格）。
    """
    tokens = split_tokens(line)
    if not tokens:
        raise EntryError("请先输入学号或姓名")
    return " ".join(tokens)


# ----------------------------- 第 2 阶段 ----------------------------- #
def parse_wrong(line: str) -> Tuple[int, ...]:
    """解析选择题错题号；空输入表示全对。"""
    wrong: List[int] = []
    for token in split_tokens(line):
        if not token.isdigit():
            raise EntryError(f"错题号“{token}”应是 1~{const.CHOICE_COUNT} 的整数")
        number = int(token)
        if not 1 <= number <= const.CHOICE_COUNT:
            raise EntryError(f"错题号 {number} 超出 1~{const.CHOICE_COUNT}")
        if number in wrong:
            raise EntryError(f"错题号 {number} 重复出现")
        wrong.append(number)
    return tuple(sorted(wrong))


# ----------------------------- 第 3~5 阶段 ----------------------------- #
def parse_stage_scores(
    line: str,
    names: Sequence[str],
    fulls: Sequence[float],
) -> Tuple[float, ...]:
    """解析某个阶段的主观题得分，必须恰好 len(names) 个，且逐个在 0~满分之间。"""
    tokens = split_tokens(line)
    if len(tokens) != len(names):
        raise EntryError(
            f"需要 {len(names)} 个分数（{'、'.join(names)}），实际给了 {len(tokens)} 个"
        )

    scores: List[float] = []
    for token, name, full in zip(tokens, names, fulls):
        if not re.fullmatch(const.NUM_RE, token):
            raise EntryError(f"{name} 得分“{token}”不是数字")
        score = float(token)
        if not 0 <= score <= full:
            raise EntryError(f"{name} 得分 {fmt_num(score)} 超出 0~{fmt_num(full)}")
        scores.append(score)
    return tuple(scores)
