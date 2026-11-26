# -*- coding: utf-8 -*-
"""sheet 模块的单元测试：单元格取值与解析。"""
import unittest

from src.modules import sheet


class CellTextTest(unittest.TestCase):
    def test_values(self):
        self.assertEqual(sheet.cell_text(None), "")
        self.assertEqual(sheet.cell_text("  张三 "), "张三")
        self.assertEqual(sheet.cell_text(42609053.0), "42609053")   # 数字学号
        self.assertEqual(sheet.cell_text(53), "53")


class ToNumberTest(unittest.TestCase):
    def test_values(self):
        self.assertEqual(sheet.to_number(53), 53.0)
        self.assertEqual(sheet.to_number("53.5"), 53.5)
        self.assertEqual(sheet.to_number(" 53 分"), 53.0)
        self.assertIsNone(sheet.to_number(None))
        self.assertIsNone(sheet.to_number(""))
        self.assertIsNone(sheet.to_number("缺考"))


class ParseFracTest(unittest.TestCase):
    def test_styles(self):
        self.assertEqual(sheet.parse_frac("4 | 9"), 4.0)
        self.assertEqual(sheet.parse_frac("4.5 | 9"), 4.5)
        self.assertEqual(sheet.parse_frac("4/9"), 4.0)
        self.assertEqual(sheet.parse_frac(4), 4.0)
        self.assertIsNone(sheet.parse_frac(""))
        self.assertIsNone(sheet.parse_frac("缺考"))


class ParseFlagTest(unittest.TestCase):
    def test_values(self):
        self.assertEqual(sheet.parse_flag(1), 1)
        self.assertEqual(sheet.parse_flag(0), 0)
        self.assertEqual(sheet.parse_flag("1"), 1)
        self.assertEqual(sheet.parse_flag("0"), 0)
        self.assertIsNone(sheet.parse_flag(None))
        self.assertIsNone(sheet.parse_flag(""))
        self.assertIsNone(sheet.parse_flag(2))


if __name__ == "__main__":
    unittest.main()
