# =================================== #
# @Author: Fantasy_Silence            #
# @Time: 2026-11-22                   #
# @IDE: Visual Studio Code & PyCharm  #
# @Python: 3.12.7                     #
# =================================== #
# @Description: 名单加载与学生定位     #
# =================================== #
"""
读 resources/tables 下的名单 xlsx，建立「学号 -> 学生」与「姓名 -> 学生列表」索引；
再用学号或姓名把一条录入定位到具体学生。
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import openpyxl

from src.common import const, filesio
from src.common.const import EntryError


@dataclass(frozen=True)
class Student:
    """名单里的一个学生；klass 是名单文件名（如「周一下午班」）。"""

    id: str
    name: str = ""
    klass: str = ""


def name_key(name: str) -> str:
    """姓名比对用的键：去掉所有空白并忽略大小写。"""
    return re.sub(r"\s+", "", name).casefold()


def load_roster(
    paths: Optional[List[str]] = None,
) -> Tuple[Dict[str, Student], Dict[str, List[Student]]]:
    """加载名单，返回 (学号索引, 姓名索引)。

    paths 省略时读 resources/tables 下所有 xlsx；测试里可显式传入临时文件。
    同一学号在多个名单出现时以先读到的为准（按文件名排序）。
    """
    by_id: Dict[str, Student] = {}
    by_name: Dict[str, List[Student]] = {}

    for path in (filesio.FilesIO.rosterFiles() if paths is None else paths):
        try:
            workbook = openpyxl.load_workbook(path, data_only=True, read_only=True)
        except Exception as exc:                     # 文件损坏/被独占等
            print(f"[!] 打不开名单 {os.path.basename(path)}：{exc}")
            continue

        try:
            rows = workbook.active.iter_rows(values_only=True)
            header = next(rows, None)
            if not header:
                continue
            header = ["" if cell is None else str(cell).strip() for cell in header]
            if const.ROSTER_ID_COL not in header or const.ROSTER_NAME_COL not in header:
                print(f"[!] 名单 {os.path.basename(path)} 缺少“学号/姓名”列，已跳过")
                continue

            i_id = header.index(const.ROSTER_ID_COL)
            i_name = header.index(const.ROSTER_NAME_COL)
            klass = os.path.splitext(os.path.basename(path))[0]

            for row in rows:
                sid = "" if row[i_id] is None else str(row[i_id]).strip()
                if not sid:
                    continue
                student = Student(
                    id=sid,
                    name="" if row[i_name] is None else str(row[i_name]).strip(),
                    klass=klass,
                )
                by_id.setdefault(sid, student)
                if student.name:
                    by_name.setdefault(name_key(student.name), []).append(student)
        finally:
            workbook.close()

    return by_id, by_name


def resolve(
    token: str,
    by_id: Dict[str, Student],
    by_name: Dict[str, List[Student]],
) -> Tuple[Student, Optional[str]]:
    """把「学号或姓名」定位到学生，返回 (学生, 警告)。

    - 学号命中：直接用；
    - 纯数字但不在名单：警告并返回占位学生（名单可能不全，如重修生），仍记录；
    - 姓名唯一命中：用该学生；
    - 姓名查不到或重名：抛 EntryError，避免把成绩记到别人头上。
    """
    token = token.strip()

    if token in by_id:
        return by_id[token], None

    if token.isdigit():
        student = Student(id=token, name="", klass=const.OUTSIDER_CLASS)
        return student, "名单里没有这个学号，已按输入记录，请确认没输错"

    hits = by_name.get(name_key(token), [])
    if len(hits) == 1:
        return hits[0], None
    if not hits:
        raise EntryError(f"名单里找不到“{token}”这个学号/姓名")

    candidates = "、".join(f"{s.name}({s.id}·{s.klass})" for s in hits)
    raise EntryError(f"“{token}”重名，请改用学号：{candidates}")
