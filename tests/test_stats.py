# -*- coding: utf-8 -*-
"""stats 模块的单元测试：平均分、正确率、平均得分。"""
import os
import tempfile
import unittest

import openpyxl

from src.common import const
from src.modules import parsing, records, stats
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


class ComputeTest(unittest.TestCase):
    def setUp(self):
        self.full = stats.Row(
            sid="A",
            total=100,
            flags=(1,) * const.CHOICE_COUNT,
            scores=(9, 9, 5, 5, 16, 16),
        )
        self.half = stats.Row(
            sid="B",
            total=20,
            flags=(1,) * 10 + (0,) * 10,
            scores=(0, 0, 0, 0, 0, 0),
        )

    def test_averages(self):
        result = stats.compute([self.full, self.half])
        self.assertEqual(result.count, 2)
        self.assertAlmostEqual(result.avg_total, 60.0)
        self.assertEqual(result.max_total, 100)
        self.assertEqual(result.min_total, 20)

    def test_correct_rate(self):
        result = stats.compute([self.full, self.half])
        self.assertEqual(result.correct, 30)
        self.assertEqual(result.questions, 40)
        self.assertAlmostEqual(result.correct_rate, 0.75)
        self.assertAlmostEqual(result.avg_choice, 30.0)

    def test_item_averages(self):
        result = stats.compute([self.full, self.half])
        self.assertEqual(result.avg_scores, (4.5, 4.5, 2.5, 2.5, 8.0, 8.0))
        self.assertEqual(result.question_correct[0], 2)
        self.assertEqual(result.question_correct[-1], 1)

    def test_empty(self):
        self.assertIsNone(stats.compute([]))


class OverlayTest(unittest.TestCase):
    def test_extra_wins(self):
        base = [stats.Row("A", 50, (1,) * 20, (0,) * 6)]
        extra = [stats.Row("A", 60, (1,) * 20, (0,) * 6)]
        merged = stats.overlay(base, extra)
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0].total, 60)

    def test_union(self):
        base = [stats.Row("A", 50, (1,) * 20, (0,) * 6)]
        extra = [stats.Row("B", 70, (1,) * 20, (0,) * 6)]
        merged = stats.overlay(base, extra)
        self.assertEqual({row.sid for row in merged}, {"A", "B"})


class SourceTest(unittest.TestCase):
    def setUp(self):
        self._folder = tempfile.TemporaryDirectory()
        self.addCleanup(self._folder.cleanup)
        self.folder = self._folder.name

    def test_from_roster_skips_ungraded(self):
        path = os.path.join(self.folder, "名单.xlsx")
        _write_roster(path, [
            ["1001", "张三", "男", "学院", "2026", "专业", 53,
             *([1] * 19 + [0]), "4 | 9", "3 | 9", "5 | 5", "4 | 5", "5 | 16", "6 | 16"],
            ["1002", "李四", "女", "学院", "2026", "专业"],      # 没填成绩
        ])
        rows = stats.from_roster([path])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].sid, "1001")
        self.assertEqual(rows[0].total, 53)
        self.assertEqual(rows[0].scores[0], 4)

    def test_from_records(self):
        path = os.path.join(self.folder, "scores.csv")
        entry = parsing.Entry(
            wrong=(3, 8, 9, 10, 13, 15, 20), scores=(4, 3, 5, 4, 5, 6)
        )
        records.save_rows(path, [
            records.build_row(Student("1001", "张三", "班级"), entry)
        ])
        rows = stats.from_records(path)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].total, 53)
        self.assertEqual(sum(rows[0].flags), 13)


class FormatTest(unittest.TestCase):
    def test_line_and_detail(self):
        row = stats.Row(
            sid="A",
            total=53,
            flags=(1,) * 13 + (0,) * 7,
            scores=(4, 3, 5, 4, 5, 6),
        )
        result = stats.compute([row])
        line = stats.format_line(result)
        self.assertIn("1 人", line)
        self.assertIn("均分 53.0", line)
        self.assertIn("正确率 65.0%", line)

        detail = stats.format_detail(result)
        self.assertIn("统计（1 人）", detail[0])
        self.assertTrue(any("画图题1 4.0/9" in text for text in detail))
        self.assertTrue(any("每题正确率" in text for text in detail))


if __name__ == "__main__":
    unittest.main()
