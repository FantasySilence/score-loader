# -*- coding: utf-8 -*-
"""charts 模块的单元测试：分段统计与出图落盘。"""
import os
import tempfile
import unittest

from src.common import const
from src.modules import charts, stats


def _row(sid, total, wrong=(), scores=(0, 0, 0, 0, 0, 0)):
    flags = tuple(0 if number in wrong else 1 for number in range(1, const.CHOICE_COUNT + 1))
    return stats.Row(sid, total, flags, scores)


class DistributionTest(unittest.TestCase):
    def test_bins(self):
        bins = charts.distribution_bins()
        self.assertEqual(len(bins), 11)
        self.assertEqual(bins[0], ("100", 100, 100))
        self.assertEqual(bins[1], ("90-99", 90, 99))
        self.assertEqual(bins[-1], ("0-9", 0, 9))

    def test_counts_trim_empty_ends(self):
        totals = [100, 94, 90, 89.5, 45]
        counts = dict(charts.distribution_counts(totals))
        self.assertEqual(counts["100"], 1)
        self.assertEqual(counts["90-99"], 2)
        self.assertEqual(counts["80-89"], 1)
        self.assertEqual(counts["40-49"], 1)
        self.assertNotIn("30-39", counts)      # 末尾空段被裁掉
        self.assertIn("70-79", counts)         # 中间空段保留
        self.assertEqual(counts["70-79"], 0)

    def test_all_in_one_segment(self):
        counts = charts.distribution_counts([55, 51, 59])
        self.assertEqual(counts, [("50-59", 3)])


class GenerateTest(unittest.TestCase):
    def test_writes_three_pngs(self):
        rows = [
            _row("1001", 53, wrong=(3, 8, 9), scores=(4, 3, 5, 4, 5, 6)),
            _row("1002", 100, scores=(9, 9, 5, 5, 16, 16)),
        ]
        with tempfile.TemporaryDirectory() as folder:
            paths = charts.generate(rows=rows, out_dir=folder)
            self.assertEqual(len(paths), 3)
            for path in paths:
                self.assertTrue(os.path.exists(path))
                self.assertGreater(os.path.getsize(path), 1024)
            self.assertEqual(
                {os.path.basename(path) for path in paths},
                {"score_distribution.png", "choice_correct_rate.png", "subjective_average.png"},
            )

    def test_no_data(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                charts.generate(rows=[], out_dir=folder)

    def test_roster_prefixes_filenames(self):
        """指定名单时文件名带班级前缀，避免不同班互相覆盖。"""
        rows = [_row("1001", 53, wrong=(3,), scores=(4, 3, 5, 4, 5, 6))]
        with tempfile.TemporaryDirectory() as folder:
            paths = charts.generate(
                rows=rows,
                out_dir=folder,
                roster_paths=[os.path.join(folder, "周一下午班.xlsx")],
            )
            names = {os.path.basename(path) for path in paths}
            self.assertEqual(names, {
                "周一下午班_score_distribution.png",
                "周一下午班_choice_correct_rate.png",
                "周一下午班_subjective_average.png",
            })
            for path in paths:
                self.assertTrue(os.path.exists(path))


if __name__ == "__main__":
    unittest.main()
