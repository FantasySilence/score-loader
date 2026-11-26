# -*- coding: utf-8 -*-
"""records 模块的单元测试：行组装、upsert、旧表迁移。"""
import csv
import os
import tempfile
import unittest

from src.common import const
from src.modules import parsing, records
from src.modules.roster import Student


class BuildRowTest(unittest.TestCase):
    def setUp(self):
        self.student = Student(id="42609053", name="李瀚宇", klass="周一晚上班")
        self.entry = parsing.Entry(
            wrong=(3, 8, 9, 10, 13, 15, 20), scores=(4, 3, 5, 4, 5, 6)
        )
        self.row = records.build_row(self.student, self.entry)

    def test_column_count_and_order(self):
        self.assertEqual(len(self.row), len(const.HEADER))
        self.assertEqual(self.row[:3], ["42609053", "李瀚宇", "53"])
        self.assertEqual(self.row[-6:], ["4 | 9", "3 | 9", "5 | 5", "4 | 5", "5 | 16", "6 | 16"])

    def test_choice_flags(self):
        self.assertEqual(
            self.row[3:23],
            ["1", "1", "0", "1", "1", "1", "1", "0", "0", "0",
             "1", "1", "0", "1", "0", "1", "1", "1", "1", "0"],
        )


class UpsertTest(unittest.TestCase):
    def test_append(self):
        rows = []
        self.assertEqual(records.upsert(rows, ["1", "甲"]), "新增")
        self.assertEqual(len(rows), 1)

    def test_replace_in_place(self):
        rows = [["1", "甲"], ["2", "乙"]]
        self.assertEqual(records.upsert(rows, ["1", "甲改"]), "更新")
        self.assertEqual(rows, [["1", "甲改"], ["2", "乙"]])


class LoadRowsTest(unittest.TestCase):
    def test_missing_file(self):
        self.assertEqual(records.load_rows(os.path.join(tempfile.gettempdir(), "nope.csv"), {}), [])

    def test_legacy_header_migration(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "scores.csv")
            legacy_row = ["42609053", "53"] + ["1"] * const.CHOICE_COUNT + ["4 | 9"] * 6
            self.assertEqual(len(legacy_row), len(const.LEGACY_HEADER))
            with open(path, "w", encoding=const.CSV_ENCODING, newline="") as handler:
                writer = csv.writer(handler)
                writer.writerow(const.LEGACY_HEADER)
                writer.writerow(legacy_row)

            by_id = {"42609053": Student(id="42609053", name="李瀚宇", klass="周一晚上班")}
            rows = records.load_rows(path, by_id)
            self.assertEqual(len(rows), 1)
            self.assertEqual(len(rows[0]), len(const.HEADER))
            self.assertEqual(rows[0][:3], ["42609053", "李瀚宇", "53"])

    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "scores.csv")
            student = Student(id="42626011", name="田昊", klass="周一下午班")
            entry = parsing.Entry(scores=(9, 9, 5, 5, 16, 16))
            records.save_rows(path, [records.build_row(student, entry)])

            rows = records.load_rows(path, {})
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0][0], "42626011")
            self.assertEqual(rows[0][1], "田昊")


class ClearTest(unittest.TestCase):
    def test_clear_removes_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "scores.csv")
            records.save_rows(path, [["1001", "张三", "53"]])
            self.assertTrue(os.path.exists(path))
            records.clear(path)
            self.assertFalse(os.path.exists(path))

    def test_clear_missing_file_is_silent(self):
        path = os.path.join(tempfile.gettempdir(), "no-such-scores.csv")
        records.clear(path)          # 不该抛异常
        self.assertFalse(os.path.exists(path))


class DescribeTest(unittest.TestCase):
    def test_detail(self):
        entry = parsing.Entry(wrong=(3, 8, 9, 10, 13, 15, 20), scores=(4, 3, 5, 4, 5, 6))
        detail = records.describe(entry)
        self.assertIn("对13/20", detail)
        self.assertIn("4 | 9", detail)
        self.assertEqual(entry.total, 53)


if __name__ == "__main__":
    unittest.main()
