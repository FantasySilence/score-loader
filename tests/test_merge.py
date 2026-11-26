# -*- coding: utf-8 -*-
"""merge 模块的单元测试：临时表格 -> 名单 xlsx。"""
import os
import tempfile
import unittest

import openpyxl

from src.common import const
from src.modules import merge, parsing, records
from src.modules.roster import Student


def _write_roster(path, rows):
    """造一个和真实名单同表头的最小 xlsx。"""
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    header = (
        ["学号", "姓名", "性别", "学院", "年级", "专业", const.ROSTER_TEST_COL]
        + [f"选择题{i}" for i in range(1, const.CHOICE_COUNT + 1)]
        + [name for name, _ in const.SUBJECTIVE]
    )
    sheet.append(header)
    for row in rows:
        sheet.append(row)
    workbook.save(path)
    workbook.close()


def _read_row(path, sid):
    workbook = openpyxl.load_workbook(path)
    try:
        sheet = workbook.active
        header = [cell.value for cell in sheet[1]]
        for row in sheet.iter_rows(min_row=2, values_only=True):
            if str(row[0]) == sid:
                return dict(zip(header, row))
    finally:
        workbook.close()
    raise AssertionError(f"名单里没有 {sid}")


class MergeTest(unittest.TestCase):
    def setUp(self):
        self._folder = tempfile.TemporaryDirectory()
        self.addCleanup(self._folder.cleanup)
        self.folder = self._folder.name

        self.roster = os.path.join(self.folder, "上午班.xlsx")
        _write_roster(self.roster, [
            ["1001", "张三", "男", "数学学院", "2026", "数学类"],
            ["1002", "李四", "女", "数学学院", "2026", "数学类"],
            ["1003", "王五", "男", "金融学院", "2026", "金融科技"],
        ])

        self.csv = os.path.join(self.folder, "scores.csv")
        records.save_rows(self.csv, [
            records.build_row(
                Student("1001", "张三", "上午班"),
                parsing.Entry(wrong=(3, 8, 9, 10, 13, 15, 20),
                              scores=(4, 3, 5, 4, 5, 6)),      # 总分自动算出 53
            ),
            records.build_row(
                Student("1002", "李四四", "上午班"),          # 姓名与名单不符
                parsing.Entry(scores=(9, 9, 5, 5, 16, 16)),
            ),
            records.build_row(
                Student("9999", "", const.OUTSIDER_CLASS),   # 名单外学号
                parsing.Entry(scores=(0, 0, 0, 0, 0, 0)),    # 全对选择题 -> 40
            ),
        ])
        self.backup = os.path.join(self.folder, "backup")

    def _merge(self, **kwargs):
        return merge.merge(
            roster_paths=[self.roster],
            record_path=self.csv,
            backup_dir=self.backup,
            **kwargs,
        )

    def test_values_written(self):
        result = self._merge()
        self.assertTrue(result.ok, [report.error for report in result.reports])
        row = _read_row(self.roster, "1001")
        self.assertEqual(row[const.ROSTER_TEST_COL], 53)
        self.assertEqual(row["选择题1"], 1)
        self.assertEqual(row["选择题3"], 0)
        self.assertEqual(row["选择题20"], 0)
        self.assertEqual(row["画图题1"], "4 | 9")
        self.assertEqual(row["计算题2"], "6 | 16")
        self.assertEqual(row["姓名"], "张三")        # 基本信息不被覆盖
        self.assertEqual(row["性别"], "男")

    def test_untouched_row_and_unmatched(self):
        result = self._merge()
        row = _read_row(self.roster, "1003")
        self.assertIsNone(row[const.ROSTER_TEST_COL])
        self.assertIsNone(row["选择题1"])
        self.assertEqual(result.unmatched, ["9999"])

    def test_name_mismatch_warned_but_written(self):
        result = self._merge()
        report = result.reports[0]
        self.assertEqual(report.name_mismatch, ["1002：名单「李四」vs 表格「李四四」"])
        self.assertEqual(_read_row(self.roster, "1002")[const.ROSTER_TEST_COL], 100)

    def test_backup_created(self):
        result = self._merge()
        backup = result.reports[0].backup
        self.assertIsNotNone(backup)
        self.assertTrue(os.path.exists(backup))

    def test_dry_run_does_not_write(self):
        result = self._merge(dry_run=True)
        self.assertTrue(result.dry_run)
        self.assertEqual(result.reports[0].updated, 2)
        self.assertIsNone(result.reports[0].backup)
        self.assertIsNone(_read_row(self.roster, "1001")[const.ROSTER_TEST_COL])
        self.assertFalse(os.path.exists(self.backup))


if __name__ == "__main__":
    unittest.main()
