# =================================== #
# @Author: Fantasy_Silence            #
# @Time: 2026-11-22                   #
# @IDE: Visual Studio Code & PyCharm  #
# @Python: 3.12.7                     #
# =================================== #
# @Description: 把临时表格合并回名单   #
# =================================== #
"""
把 .temp/scores.csv 的成绩写进 resources/tables/*.xlsx：

    第一次测试   <- 总分
    选择题1..20  <- 1 / 0（对 / 错）
    六列主观题   <- "得分 | 满分"（与临时表格同一样式）

行为约定：
  - 按学号匹配；名单里找不到的学号不写，最后统一列出；
  - 姓名对不上只提示、不阻断（以学号为准）；
  - 写文件前先备份到 .temp/backup/；
  - 名单文件被 Excel 占用时跳过该文件并报错，其余文件照常处理。
"""
from __future__ import annotations

import os
import shutil
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import openpyxl

from src.common import const, filesio
from src.modules import records, roster
from src.modules.roster import Student
from src.modules.sheet import cell_text, header_index, pick_sheet, to_number


@dataclass(frozen=True)
class ScoreRow:
    """临时表格里的一行（已转成好用的类型）。"""

    sid: str
    name: str
    total: str
    flags: List[str]        # 选择题 1/0
    fracs: List[str]        # "4 | 9"


@dataclass
class FileReport:
    path: str
    updated: int = 0
    name_mismatch: List[str] = field(default_factory=list)
    backup: Optional[str] = None
    error: Optional[str] = None


@dataclass
class MergeResult:
    reports: List[FileReport] = field(default_factory=list)
    unmatched: List[str] = field(default_factory=list)
    dry_run: bool = False

    @property
    def ok(self) -> bool:
        return not any(report.error for report in self.reports)


# ----------------------------- 小工具 ----------------------------- #
def _backup(path: str, backup_dir: Optional[str] = None) -> str:
    """写前备份，返回备份文件路径。"""
    folder = backup_dir or os.path.join(filesio.FilesIO.tempDir(), const.BACKUP_DIR_NAME)
    os.makedirs(folder, exist_ok=True)
    stem = os.path.splitext(os.path.basename(path))[0]
    stamp = time.strftime("%Y%m%d-%H%M%S")
    target = os.path.join(folder, f"{stem}_{stamp}.xlsx")
    shutil.copy2(path, target)
    return target


# ----------------------------- 读临时表格 ----------------------------- #
def load_scores(path: str, by_id: Dict[str, Student]) -> List[ScoreRow]:
    """读 .temp/scores.csv，转成 ScoreRow 列表（跳过列数不全的残行）。"""
    expected = 3 + const.CHOICE_COUNT + len(const.SUBJECTIVE)
    scores: List[ScoreRow] = []
    for row in records.load_rows(path, by_id):
        if len(row) < expected:
            continue
        scores.append(
            ScoreRow(
                sid=cell_text(row[0]),
                name=cell_text(row[1]),
                total=cell_text(row[2]),
                flags=row[3:3 + const.CHOICE_COUNT],
                fracs=row[3 + const.CHOICE_COUNT:expected],
            )
        )
    return scores


# ----------------------------- 写一行 ----------------------------- #
def _write_score(sheet, row_index: int, index: Dict[str, int], score: ScoreRow) -> None:
    if const.ROSTER_TEST_COL in index and score.total:
        total = to_number(score.total)
        if total is not None:
            value = int(total) if total.is_integer() else total
            sheet.cell(row=row_index, column=index[const.ROSTER_TEST_COL], value=value)

    for offset, flag in enumerate(score.flags, start=1):
        name = f"选择题{offset}"
        if name in index:
            value = int(flag) if flag.strip() in {"0", "1"} else flag
            sheet.cell(row=row_index, column=index[name], value=value)

    for (name, _), frac in zip(const.SUBJECTIVE, score.fracs):
        if name in index:
            sheet.cell(row=row_index, column=index[name], value=frac)


# ----------------------------- 合并 ----------------------------- #
def merge(
    roster_paths: Optional[List[str]] = None,
    record_path: Optional[str] = None,
    backup_dir: Optional[str] = None,
    dry_run: bool = False,
) -> MergeResult:
    """把临时表格合并进名单；同一个学号只写进第一个包含他的名单文件。"""
    by_id, _ = roster.load_roster(roster_paths)
    record_path = record_path or filesio.FilesIO.recordFile()
    scores = load_scores(record_path, by_id)

    result = MergeResult(dry_run=dry_run)
    if not scores:
        return result

    pending: Dict[str, ScoreRow] = {score.sid: score for score in scores}
    claimed: set = set()
    paths = roster_paths if roster_paths is not None else filesio.FilesIO.rosterFiles()

    for path in paths:
        report = FileReport(path=path)
        result.reports.append(report)
        try:
            workbook = openpyxl.load_workbook(path)
        except Exception as exc:                       # 损坏 / 被独占
            report.error = f"打不开：{exc}"
            continue

        try:
            sheet = pick_sheet(workbook)
            if sheet is None:
                report.error = "找不到含「学号」表头的工作表"
                continue

            header = next(sheet.iter_rows(min_row=1, max_row=1, values_only=True), ())
            index = header_index(header)
            if const.ROSTER_ID_COL not in index:
                report.error = "表头缺「学号」列"
                continue

            id_col = index[const.ROSTER_ID_COL]
            name_col = index.get(const.ROSTER_NAME_COL)
            targets: Dict[str, int] = {}
            for row_index in range(2, sheet.max_row + 1):
                sid = cell_text(sheet.cell(row=row_index, column=id_col).value)
                if sid and sid not in targets:
                    targets[sid] = row_index

            for sid, row_index in targets.items():
                score = pending.get(sid)
                if score is None or sid in claimed:
                    continue
                claimed.add(sid)

                if name_col and score.name:
                    actual = cell_text(sheet.cell(row=row_index, column=name_col).value)
                    if actual and actual != score.name:
                        report.name_mismatch.append(
                            f"{sid}：名单「{actual}」vs 表格「{score.name}」"
                        )

                _write_score(sheet, row_index, index, score)
                report.updated += 1

            if report.updated and not dry_run:
                report.backup = _backup(path, backup_dir)
                workbook.save(path)
        except PermissionError as exc:
            report.error = f"保存失败（文件可能正在 Excel 中打开）：{exc}"
        except Exception as exc:
            report.error = f"处理失败：{exc}"
        finally:
            workbook.close()

    result.unmatched = sorted(sid for sid in pending if sid not in claimed)
    return result
