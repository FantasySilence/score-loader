# =================================== #
# @Author: Fantasy_Silence            #
# @Time: 2026-11-22                   #
# @IDE: Visual Studio Code & PyCharm  #
# @Python: 3.12.7                     #
# =================================== #
# @Description: 程序常量与可调配置     #
# =================================== #
"""
换一套试卷，通常只需要改本文件：选择题题量/单题分值、各主观题名称与满分。

主观题列表的顺序同时决定三处：录入阶段顺序、提示文案、输出列顺序。
"""
from __future__ import annotations

# ----------------------------- 试卷分值 ----------------------------- #
CHOICE_COUNT = 20          # 选择题题量
CHOICE_POINTS = 2          # 选择题每题分值

SUBJECTIVE = [             # (列名, 满分)
    ("画图题1", 9),
    ("画图题2", 9),
    ("分析题1", 5),
    ("分析题2", 5),
    ("计算题1", 16),
    ("计算题2", 16),
]

STAGES = [                 # (阶段标题, 起始下标, 结束下标)，对应 SUBJECTIVE 切片
    ("画图题", 0, 2),
    ("分析题", 2, 4),
    ("计算题", 4, 6),
]

FULL_TOTAL = CHOICE_COUNT * CHOICE_POINTS + sum(full for _, full in SUBJECTIVE)  # 整卷满分

# ----------------------------- 显示样式 ----------------------------- #
FRACTION_SEP = " | "       # 主观题显示成 "4 | 9"；想换回 "4/9" 改这里

# ----------------------------- 表格结构 ----------------------------- #
HEADER = (
    ["学号", "姓名", "总分"]
    + [f"选择题{i}" for i in range(1, CHOICE_COUNT + 1)]
    + [name for name, _ in SUBJECTIVE]
)

# 旧版表头（没有姓名列），读到就自动补一列再继续，免得历史数据白录
LEGACY_HEADER = (
    ["学号", "总分"]
    + [f"选择题{i}" for i in range(1, CHOICE_COUNT + 1)]
    + [name for name, _ in SUBJECTIVE]
)

RECORD_FILE_NAME = "scores.csv"
CSV_ENCODING = "utf-8-sig"     # 带 BOM，Excel 双击打开中文不乱码

# ----------------------------- 名单 ----------------------------- #
TABLE_DIR_NAME = "tables"      # resources/tables
ROSTER_SUFFIX = ".xlsx"
LOCK_PREFIX = "~$"             # Excel 打开时留下的锁文件前缀
ROSTER_ID_COL = "学号"
ROSTER_NAME_COL = "姓名"
ROSTER_TEST_COL = "第一次测试"   # 合并时把总分写进这一列
OUTSIDER_CLASS = "不在名单"

# ----------------------------- 合并 ----------------------------- #
BACKUP_DIR_NAME = "backup"       # 合并前备份到 .temp/backup

# ----------------------------- 图表 ----------------------------- #
PNG_DIR_NAME = "pngs"            # 图表输出到 resources/pngs

# ----------------------------- 输入 ----------------------------- #
NUM_RE = r"\d+(?:\.\d+)?"
EXIT_WORDS = {"q", "quit", "exit", "结束"}


class EntryError(Exception):
    """录入内容不合规；异常信息直接作为给用户的提示文案。"""
