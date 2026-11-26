# =================================== #
# @Author: Fantasy_Silence            #
# @Time: 2026-11-23                   #
# @IDE: Visual Studio Code & PyCharm  #
# @Python: 3.12.7                     #
# =================================== #
# @Description: 把各班图表拼成一张总览大图 #
# =================================== #
"""
resources/pngs 下的文件按「班级_图表类型.png」命名，本模块把它们拼成一张大图：

    行 = 图表类型（分数段 / 选择题正确率 / 大题平均得分）
    列 = 班级（按文件名排序）

不依赖原图尺寸，逐张等比缩放到统一列宽后排版。
"""
from __future__ import annotations

import os
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

from src.common import filesio

KINDS: List[Tuple[str, str]] = [
    ("score_distribution", "分数段分布"),
    ("choice_correct_rate", "选择题正确率"),
    ("subjective_average", "大题平均得分"),
]

SUFFIX = ".png"
GAP = 40                   # 图与图的间距
MARGIN = 40                # 画布留白
TITLE_HEIGHT = 70
HEADER_HEIGHT = 55
LABEL_HEIGHT = 44

FONT_CANDIDATES = [
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
]


def _font(size: int):
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def discover(folder: str) -> Tuple[List[str], Dict[str, Dict[str, str]]]:
    """扫描目录，返回 (班级列表, {班级: {图表类型: 路径}})。

    只认「班级_类型.png」；没有班级前缀的通用图（score_distribution.png）忽略。
    """
    classes: List[str] = []
    table: Dict[str, Dict[str, str]] = {}
    if not os.path.isdir(folder):
        return classes, table

    for name in sorted(os.listdir(folder)):
        if not name.endswith(SUFFIX):
            continue
        for kind, _ in KINDS:
            tail = f"_{kind}{SUFFIX}"
            if not name.endswith(tail):
                continue
            klass = name[: -len(tail)]
            if not klass:
                continue
            table.setdefault(klass, {})[kind] = os.path.join(folder, name)
            if klass not in classes:
                classes.append(klass)
            break
    return classes, table


def _load(path: str) -> Image.Image:
    """原样载入，不缩放——保证各图文字保持生成时的像素大小。"""
    return Image.open(path).convert("RGB")


def compose(
    classes: List[str],
    table: Dict[str, Dict[str, str]],
    out_path: str,
    title: str = "成绩总览",
) -> str:
    """按「行=图表类型、列=班级」拼图并保存。"""
    if not classes:
        raise ValueError("没有可拼的图表")
    for klass in classes:
        missing = [label for kind, label in KINDS if kind not in table.get(klass, {})]
        if missing:
            raise ValueError(f"{klass} 缺少图表：{'、'.join(missing)}")

    images_by_class = {
        klass: [_load(table[klass][kind]) for kind, _ in KINDS] for klass in classes
    }
    # 列宽取该班三张图里最宽的那张；图不缩放，按原尺寸居中摆放
    column_widths = [
        max(image.width for image in images_by_class[klass]) for klass in classes
    ]
    column_lefts: List[int] = []
    left = MARGIN
    for column_width in column_widths:
        column_lefts.append(left)
        left += column_width + GAP

    rows: List[Tuple[str, List[Image.Image]]] = [
        (label, [images_by_class[klass][index] for klass in classes])
        for index, (_, label) in enumerate(KINDS)
    ]

    width = MARGIN * 2 + sum(column_widths) + GAP * (len(classes) - 1)
    height = (
        MARGIN * 2
        + TITLE_HEIGHT
        + HEADER_HEIGHT
        + sum(LABEL_HEIGHT + max(image.height for image in images) + GAP
              for _, images in rows)
    )

    canvas = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(canvas)

    draw.text(
        (width // 2, MARGIN + TITLE_HEIGHT // 2), title,
        fill="#1F3B57", font=_font(40), anchor="mm",
    )
    y = MARGIN + TITLE_HEIGHT

    header_font = _font(30)
    for column, klass in enumerate(classes):
        draw.text(
            (column_lefts[column] + column_widths[column] // 2, y + HEADER_HEIGHT // 2),
            klass, fill="#2C5F8D", font=header_font, anchor="mm",
        )
    y += HEADER_HEIGHT

    label_font = _font(26)
    for label, images in rows:
        draw.text((MARGIN, y + LABEL_HEIGHT // 2), label,
                  fill="#444444", font=label_font, anchor="lm")
        y += LABEL_HEIGHT
        for column, image in enumerate(images):
            offset = (column_widths[column] - image.width) // 2      # 列内居中
            canvas.paste(image, (column_lefts[column] + offset, y))
        y += max(image.height for image in images) + GAP

    canvas.save(out_path)
    return out_path


def overview(out_path: Optional[str] = None, folder: Optional[str] = None) -> str:
    """扫描 resources/pngs 并生成总览图。"""
    folder = folder or filesio.FilesIO.pngDir()
    classes, table = discover(folder)
    if not classes:
        raise ValueError("resources/pngs 下没有分班图表，请先运行 charts --roster <名单>")

    target = out_path or os.path.join(folder, "成绩总览.png")
    return compose(classes, table, target)
