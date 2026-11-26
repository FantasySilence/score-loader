# -*- coding: utf-8 -*-
"""compose 模块的单元测试：扫描班级图表、拼成总览图。"""
import os
import tempfile
import unittest

from PIL import Image

from src.modules import compose


def _make(path, size=(120, 70)):
    Image.new("RGB", size, "white").save(path)


class ComposeTest(unittest.TestCase):
    def setUp(self):
        self._folder = tempfile.TemporaryDirectory()
        self.addCleanup(self._folder.cleanup)
        self.folder = self._folder.name

    def test_discover_groups_by_class(self):
        for klass in ("甲班", "乙班"):
            for kind, _ in compose.KINDS:
                _make(os.path.join(self.folder, f"{klass}_{kind}.png"))
        _make(os.path.join(self.folder, "score_distribution.png"))   # 无前缀，应忽略

        classes, table = compose.discover(self.folder)
        self.assertEqual(set(classes), {"甲班", "乙班"})
        self.assertEqual(set(table["甲班"]), {kind for kind, _ in compose.KINDS})

    def test_discover_empty_folder(self):
        classes, table = compose.discover(self.folder)
        self.assertEqual(classes, [])
        self.assertEqual(table, {})

    def test_compose_creates_image(self):
        for klass in ("甲班", "乙班"):
            for kind, _ in compose.KINDS:
                _make(os.path.join(self.folder, f"{klass}_{kind}.png"), size=(300, 120))

        out = os.path.join(self.folder, "总览.png")
        classes, table = compose.discover(self.folder)
        compose.compose(classes, table, out, title="测试总览")

        self.assertTrue(os.path.exists(out))
        with Image.open(out) as image:
            # 两列，每列宽 300，四周留白 —— 图片按原尺寸摆放，不被缩小
            self.assertGreaterEqual(image.width, compose.MARGIN * 2 + 300 * 2)
            self.assertGreater(image.height, 0)
            self.assertEqual(image.mode, "RGB")

    def test_missing_kind_rejected(self):
        for kind, _ in compose.KINDS[:-1]:           # 故意少一张
            _make(os.path.join(self.folder, f"甲班_{kind}.png"))
        classes, table = compose.discover(self.folder)
        with self.assertRaises(ValueError):
            compose.compose(classes, table, os.path.join(self.folder, "x.png"))

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            compose.compose([], {}, os.path.join(self.folder, "x.png"))


if __name__ == "__main__":
    unittest.main()
