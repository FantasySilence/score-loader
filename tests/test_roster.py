# -*- coding: utf-8 -*-
"""roster 模块的单元测试：名单加载与学号/姓名定位。"""
import os
import tempfile
import unittest

import openpyxl

from src.common import const
from src.common.const import EntryError
from src.modules import roster


def _write_roster(path, records):
    """造一个最小名单：学号/姓名/性别/学院/年级/专业。"""
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.append(["学号", "姓名", "性别", "学院", "年级", "专业"])
    for row in records:
        sheet.append(row)
    workbook.save(path)
    workbook.close()


class RosterTest(unittest.TestCase):
    def setUp(self):
        self._folder = tempfile.TemporaryDirectory()
        self.folder = self._folder.name

        self.morning = os.path.join(self.folder, "上午班.xlsx")
        _write_roster(self.morning, [
            ["1001", "张三", "男", "数学学院", "2026", "数学类"],
            ["1002", "李四", "女", "数学学院", "2026", "数学类"],
        ])

        self.afternoon = os.path.join(self.folder, "下午班.xlsx")
        _write_roster(self.afternoon, [
            ["2001", "王五", "男", "金融学院", "2026", "金融科技"],
            ["1001", "张三", "男", "数学学院", "2026", "数学类"],   # 跨班重名 + 重号
        ])

        self.by_id, self.by_name = roster.load_roster([self.morning, self.afternoon])

    def tearDown(self):
        self._folder.cleanup()

    def test_load(self):
        self.assertEqual(len(self.by_id), 3)
        self.assertEqual(self.by_id["1001"].klass, "上午班")      # 先读到的为准

    def test_resolve_by_id(self):
        student, warning = roster.resolve("2001", self.by_id, self.by_name)
        self.assertEqual((student.name, student.klass), ("王五", "下午班"))
        self.assertIsNone(warning)

    def test_resolve_by_name(self):
        student, warning = roster.resolve("李四", self.by_id, self.by_name)
        self.assertEqual((student.id, student.klass), ("1002", "上午班"))
        self.assertIsNone(warning)

    def test_duplicate_name_rejected(self):
        with self.assertRaises(EntryError):
            roster.resolve("张三", self.by_id, self.by_name)

    def test_unknown_name_rejected(self):
        with self.assertRaises(EntryError):
            roster.resolve("赵六", self.by_id, self.by_name)

    def test_unknown_id_warns_but_resolves(self):
        student, warning = roster.resolve("9999", self.by_id, self.by_name)
        self.assertEqual(student.id, "9999")
        self.assertEqual(student.klass, const.OUTSIDER_CLASS)
        self.assertIsNotNone(warning)


class FilesIOTest(unittest.TestCase):
    def test_paths(self):
        from src.common.filesio import FilesIO

        self.assertTrue(os.path.isdir(FilesIO.root()))
        self.assertTrue(
            FilesIO.rosterDir().endswith(os.path.join("resources", const.TABLE_DIR_NAME))
        )
        self.assertTrue(
            FilesIO.recordFile().endswith(os.path.join(".temp", const.RECORD_FILE_NAME))
        )
        for path in FilesIO.rosterFiles():
            self.assertFalse(os.path.basename(path).startswith(const.LOCK_PREFIX))


if __name__ == "__main__":
    unittest.main()
