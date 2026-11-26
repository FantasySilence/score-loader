# -*- coding: utf-8 -*-
"""parsing 模块的单元测试：各阶段输入 -> 数字。"""
import unittest

from src.common import const
from src.common.const import EntryError
from src.modules import parsing


class NormalizeTest(unittest.TestCase):
    def test_full_width_to_half_width(self):
        self.assertEqual(parsing.normalize("42609053，53。"), "42609053,53")
        self.assertEqual(parsing.normalize("  a、b；c  "), "a,b,c")

    def test_split_tokens(self):
        self.assertEqual(parsing.split_tokens("3、8  9"), ["3", "8", "9"])
        self.assertEqual(parsing.split_tokens(""), [])

    def test_plus_separator(self):
        self.assertEqual(parsing.split_tokens("3+8+9"), ["3", "8", "9"])
        self.assertEqual(parsing.split_tokens("3＋8＋9"), ["3", "8", "9"])   # 全角加号
        self.assertEqual(parsing.split_tokens("4.5 + 7"), ["4.5", "7"])


class ParseIdentityTest(unittest.TestCase):
    def test_id(self):
        self.assertEqual(parsing.parse_identity("42609053"), "42609053")

    def test_chinese_name(self):
        self.assertEqual(parsing.parse_identity("田昊"), "田昊")

    def test_name_with_spaces(self):
        self.assertEqual(parsing.parse_identity("ALINA SMIRNOVA"), "ALINA SMIRNOVA")

    def test_surrounding_spaces(self):
        self.assertEqual(parsing.parse_identity("  42609053  "), "42609053")

    def test_empty_rejected(self):
        with self.assertRaises(EntryError):
            parsing.parse_identity("   ")


class TotalTest(unittest.TestCase):
    def test_full_marks(self):
        self.assertEqual(const.FULL_TOTAL, 100)
        self.assertEqual(parsing.Entry(scores=(9, 9, 5, 5, 16, 16)).total, 100)

    def test_example(self):
        entry = parsing.Entry(wrong=(3, 8, 9, 10, 13, 15, 20), scores=(4, 3, 5, 4, 5, 6))
        self.assertEqual(entry.choice_score, 26)
        self.assertEqual(entry.subjective_score, 27)
        self.assertEqual(entry.total, 53)

    def test_half_points(self):
        entry = parsing.Entry(wrong=(1,), scores=(4.5, 7, 3.5, 4, 15, 6))
        self.assertEqual(entry.total, 78)


class ParseWrongTest(unittest.TestCase):
    def test_empty_means_all_correct(self):
        self.assertEqual(parsing.parse_wrong(""), ())
        self.assertEqual(parsing.parse_wrong("   "), ())

    def test_sorted_and_deduped_list(self):
        self.assertEqual(parsing.parse_wrong("9 3 8"), (3, 8, 9))
        self.assertEqual(parsing.parse_wrong("3,8,9"), (3, 8, 9))
        self.assertEqual(parsing.parse_wrong("3+8+9"), (3, 8, 9))

    def test_duplicate_rejected(self):
        with self.assertRaises(EntryError):
            parsing.parse_wrong("3 3")

    def test_out_of_range_rejected(self):
        with self.assertRaises(EntryError):
            parsing.parse_wrong("0")
        with self.assertRaises(EntryError):
            parsing.parse_wrong(str(const.CHOICE_COUNT + 1))

    def test_non_integer_rejected(self):
        with self.assertRaises(EntryError):
            parsing.parse_wrong("3.5")


class ParseStageScoresTest(unittest.TestCase):
    NAMES = [name for name, _ in const.SUBJECTIVE[0:2]]      # 画图题1/画图题2
    FULLS = [full for _, full in const.SUBJECTIVE[0:2]]      # 9/9

    def test_two_scores(self):
        self.assertEqual(parsing.parse_stage_scores("4 3", self.NAMES, self.FULLS), (4.0, 3.0))
        self.assertEqual(parsing.parse_stage_scores("4+3", self.NAMES, self.FULLS), (4.0, 3.0))

    def test_half_score(self):
        self.assertEqual(
            parsing.parse_stage_scores("4.5 3", self.NAMES, self.FULLS), (4.5, 3.0)
        )
        self.assertEqual(
            parsing.parse_stage_scores("4.5+3", self.NAMES, self.FULLS), (4.5, 3.0)
        )

    def test_wrong_count(self):
        with self.assertRaises(EntryError):
            parsing.parse_stage_scores("4", self.NAMES, self.FULLS)
        with self.assertRaises(EntryError):
            parsing.parse_stage_scores("4 3 2", self.NAMES, self.FULLS)

    def test_over_full_mark(self):
        with self.assertRaises(EntryError):
            parsing.parse_stage_scores("10 3", self.NAMES, self.FULLS)

    def test_negative_rejected(self):
        with self.assertRaises(EntryError):
            parsing.parse_stage_scores("-1 3", self.NAMES, self.FULLS)


class FormatTest(unittest.TestCase):
    def test_fmt_num(self):
        self.assertEqual(parsing.fmt_num(4.0), "4")
        self.assertEqual(parsing.fmt_num(4.5), "4.5")
        self.assertEqual(parsing.fmt_num(0), "0")

    def test_fmt_frac(self):
        self.assertEqual(parsing.fmt_frac(4, 9), "4 | 9")
        self.assertEqual(parsing.fmt_frac(4.5, 16), "4.5 | 16")

    def test_is_correct(self):
        entry = parsing.Entry(wrong=(3, 8), scores=(4, 3, 5, 4, 5, 6))
        self.assertTrue(entry.is_correct(1))
        self.assertFalse(entry.is_correct(3))


if __name__ == "__main__":
    unittest.main()
