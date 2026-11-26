# =================================== #
# @Author: Fantasy_Silence            #
# @Time: 2026-11-22                   #
# @IDE: Visual Studio Code & PyCharm  #
# @Python: 3.12.7                     #
# =================================== #
# @Description: 成绩图表（分数段/正确率/平均得分） #
# =================================== #
"""
三张图，统一保存到 resources/pngs/：

    score_distribution.png   横向柱状图：各分数段人数
    choice_correct_rate.png  柱状图：选择题每题正确率，虚线标注 100%
    subjective_average.png   柱状图：六大题平均得分 vs 满分（同题两根柱并排）

用 matplotlib 的 Agg 后端，无界面环境也能出图；中文字体优先 Microsoft YaHei。
"""
from __future__ import annotations

import os
from typing import List, Optional, Sequence, Tuple

import matplotlib

matplotlib.use("Agg")           # 必须在 pyplot 之前设置

import matplotlib.pyplot as plt     # noqa: E402

from src.common import const, filesio   # noqa: E402
from src.modules import stats           # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "SimSun", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False

BAR_COLOR = "#3B75AF"
FULL_COLOR = "#C9D6E3"
LINE_COLOR = "#C0392B"
DPI = 150


def _scope(source: str) -> str:
    """图表标题里的班级前缀：'周一下午班·'；未指定时为 ''。"""
    return f"{source}·" if source else ""


# ----------------------------- 分数段 ----------------------------- #
def distribution_bins() -> List[Tuple[str, float, float]]:
    """分数段，从高到低：100 / 90-99 / 80-89 / … / 0-9。"""
    bins: List[Tuple[str, float, float]] = [("100", 100, 100)]
    for low in range(90, -1, -10):
        bins.append((f"{low}-{low + 9}", low, low + 9))
    return bins


def distribution_label(total: float) -> str:
    """一个总分落在哪个分数段：100 单列，其余按十位归段（89.5 -> 80-89）。"""
    if total >= 100:
        return "100"
    low = int(total // 10) * 10
    return f"{low}-{low + 9}"


def distribution_counts(totals: Sequence[float]) -> List[Tuple[str, int]]:
    """各分数段人数，去掉首尾的空段（中间为 0 的保留）。"""
    labels = [label for label, _, _ in distribution_bins()]
    tally = {label: 0 for label in labels}
    for total in totals:
        tally[distribution_label(total)] += 1
    counts = [(label, tally[label]) for label in labels]
    while counts and counts[0][1] == 0:
        counts.pop(0)
    while counts and counts[-1][1] == 0:
        counts.pop()
    return counts


# ----------------------------- 绘图 ----------------------------- #
def plot_distribution(rows: Sequence[stats.Row], path: str, source: str = "") -> str:
    """横向柱状图：各分数段人数。"""
    counts = distribution_counts([row.total for row in rows])
    labels = [label for label, _ in counts][::-1]      # 反转，让 100 在最上面
    values = [count for _, count in counts][::-1]

    figure, axes = plt.subplots(figsize=(7.5, max(3.0, 0.45 * len(labels) + 1.5)))
    bars = axes.barh(labels, values, color=BAR_COLOR, height=0.62)
    for bar, value in zip(bars, values):
        axes.text(
            bar.get_width() + 0.15, bar.get_y() + bar.get_height() / 2,
            f"{value} 人", va="center", fontsize=9,
        )
    axes.set_xlim(0, max(values) * 1.2 + 0.5)
    axes.set_xlabel("人数")
    axes.set_ylabel("分数段")
    axes.set_title(f"分数段分布（{_scope(source)}{len(rows)} 人）")
    axes.spines["top"].set_visible(False)
    axes.spines["right"].set_visible(False)
    axes.grid(axis="x", linestyle=":", alpha=0.4)
    axes.set_axisbelow(True)

    figure.tight_layout()
    figure.savefig(path, dpi=DPI)
    plt.close(figure)
    return path


def plot_choice_rate(current: stats.Stats, path: str, source: str = "") -> str:
    """柱状图：选择题每题正确率，虚线标注 100%。"""
    numbers = list(range(1, const.CHOICE_COUNT + 1))
    rates = [current.question_correct[i] / current.count * 100 for i in range(const.CHOICE_COUNT)]

    figure, axes = plt.subplots(figsize=(13.0, 4.8))
    bars = axes.bar(numbers, rates, color=BAR_COLOR, width=0.7)
    for bar, rate in zip(bars, rates):
        if rate >= 85:      # 贴着 100% 虚线的柱子，数字放进柱子里，避免压线
            axes.text(
                bar.get_x() + bar.get_width() / 2, rate - 2,
                f"{rate:.2f}%", ha="center", va="top", fontsize=7.5, color="white",
            )
        else:
            axes.text(
                bar.get_x() + bar.get_width() / 2, rate + 1.2,
                f"{rate:.2f}%", ha="center", va="bottom", fontsize=7.5, color="#1F4E79",
            )

    axes.axhline(
        100, color=LINE_COLOR, linestyle=(0, (7, 4)), linewidth=2.6, zorder=5,
    )
    axes.text(
        const.CHOICE_COUNT + 0.6, 100, "100%", color=LINE_COLOR,
        va="center", ha="right", fontsize=10, fontweight="bold", zorder=6,
        bbox=dict(boxstyle="round,pad=0.18", facecolor="white",
                  edgecolor=LINE_COLOR, linewidth=0.8),
    )

    axes.set_ylim(0, 115)
    axes.set_xticks(numbers)
    axes.set_xlim(0.3, const.CHOICE_COUNT + 0.7)
    axes.set_xlabel("选择题题号")
    axes.set_ylabel("正确率（%）")
    axes.set_title(f"选择题正确率（{_scope(source)}{current.count} 人）")
    axes.spines["top"].set_visible(False)
    axes.spines["right"].set_visible(False)
    axes.grid(axis="y", linestyle=":", alpha=0.4)
    axes.set_axisbelow(True)

    figure.tight_layout()
    figure.savefig(path, dpi=DPI)
    plt.close(figure)
    return path


def plot_subjective(current: stats.Stats, path: str, source: str = "") -> str:
    """柱状图：各大题平均得分——满分柱在下、实际平均柱叠在上面（同题同一位置）。"""
    names = [name for name, _ in const.SUBJECTIVE]
    fulls = [full for _, full in const.SUBJECTIVE]
    gained = list(current.avg_scores)

    positions = list(range(len(names)))

    figure, axes = plt.subplots(figsize=(9.0, 4.8))
    axes.bar(
        positions, fulls, width=0.4,
        color=FULL_COLOR, edgecolor="#8FA6BC", linewidth=0.8, label="满分",
    )
    axes.bar(
        positions, gained, width=0.4,
        color=BAR_COLOR, label="实际平均",
    )

    for position, value, full in zip(positions, gained, fulls):
        axes.text(                        # 实际值：写在深色柱中间（白字，保证可读）
            position, value / 2, f"{value:.2f}",
            ha="center", va="center", fontsize=9, color="white",
        )
        axes.text(                        # 满分：写在浅色柱顶
            position, full + 0.25, f"{full:.2f}",
            ha="center", va="bottom", fontsize=9, color="#5A6C7D",
        )

    axes.set_xticks(positions)
    axes.set_xticklabels(names)
    axes.set_ylim(0, max(fulls) * 1.18)
    axes.set_yticks(range(0, int(max(fulls)) + 3, 2))
    axes.set_ylabel("得分")
    axes.set_title(f"大题平均得分（{_scope(source)}{current.count} 人）")
    axes.legend(frameon=False, loc="upper left")
    axes.spines["top"].set_visible(False)
    axes.spines["right"].set_visible(False)
    axes.grid(axis="y", linestyle=":", alpha=0.4)
    axes.set_axisbelow(True)

    figure.tight_layout()
    figure.savefig(path, dpi=DPI)
    plt.close(figure)
    return path


# ----------------------------- 统一入口 ----------------------------- #
def generate(
    rows: Optional[Sequence[stats.Row]] = None,
    out_dir: Optional[str] = None,
    roster_paths: Optional[List[str]] = None,
) -> List[str]:
    """生成三张图，返回文件路径列表；无数据时抛 ValueError。

    roster_paths 指定时只用这些名单（不再叠加临时表格），便于只统计某个班。
    """
    if rows is None:
        rows = stats.from_roster(roster_paths)
        if roster_paths is None:
            rows = stats.overlay(rows, stats.from_records(filesio.FilesIO.recordFile()))
    current = stats.compute(rows)
    if current is None:
        raise ValueError("暂无成绩数据，无法绘图")

    folder = out_dir or filesio.FilesIO.pngDir()
    os.makedirs(folder, exist_ok=True)

    # 指定单个名单时，文件名带上班级前缀，免得两个班互相覆盖
    source = ""
    if roster_paths and len(roster_paths) == 1:
        source = os.path.splitext(os.path.basename(roster_paths[0]))[0]
    prefix = f"{source}_" if source else ""

    return [
        plot_distribution(rows, os.path.join(folder, f"{prefix}score_distribution.png"), source),
        plot_choice_rate(current, os.path.join(folder, f"{prefix}choice_correct_rate.png"), source),
        plot_subjective(current, os.path.join(folder, f"{prefix}subjective_average.png"), source),
    ]
