# =================================== #
# @Author: Fantasy_Silence            #
# @Time: 2026-11-22                   #
# @IDE: Visual Studio Code & PyCharm  #
# @Python: 3.12.7                     #
# =================================== #
# @Description: 主程序入口             #
# =================================== #
"""
子命令：

    python main.py                  五阶段交互录入，录入结束后自动合并 + 出图
    python main.py merge            只把临时表格合并进名单（补录后重跑）
    python main.py merge --dry-run  只看会改哪些行，不写文件
    python main.py stats            查看平均分 / 正确率 / 平均得分
    python main.py charts           生成图表到 resources/pngs/
    python main.py clear            清空临时表格（已合并的成绩不受影响）
    python main.py compose          把各班图表拼成一张总览大图
"""
from __future__ import annotations

import os
import sys
from typing import List, Optional

from src.common import const, filesio
from src.modules import entry, merge, records, roster, stats


USAGE = """用法：
  python main.py                  录入成绩（五阶段交互，结束自动合并并出图）
  python main.py merge            把临时表格合并进名单
  python main.py merge --dry-run  只统计会改哪些行，不写文件
  python main.py stats            查看统计（平均分/正确率/平均得分）
  python main.py charts           生成图表到 resources/pngs/
  python main.py charts --roster 周一晚上班.xlsx   只统计指定名单
  python main.py clear            清空临时表格（已合并的成绩不受影响）
  python main.py clear --yes      清空且不再询问
  python main.py compose          把各班图表拼成一张总览大图"""


def _pad(text: str, width: int) -> str:
    """按显示宽度补空格（中日韩字符算 2 格），用于对齐帮助信息。"""
    visual = sum(2 if ord(char) > 127 else 1 for char in text)
    return text + " " * max(0, width - visual)


def _print_help(record_path: str, count: int) -> None:
    print(f"临时表格：{record_path}（已有 {count} 条）")
    print("=" * 72)
    print("一个学生分 5 步录入，录完自动写表；任一阶段输 q 放弃本条，第 1 步输 q 退出。")
    print("题号和分数用 + 分隔；总分按题面得分自动计算，录入结束会自动合并进名单。")
    print(_pad("  1) 学号/姓名", 26) + "例：42609053")
    print(_pad("  2) 选择题错题号", 26) + "例：3+8+9+10+13+15+20（全对直接回车）")
    examples = ["4+3", "5+4", "5+6"]
    for offset, (title, start, stop) in enumerate(const.STAGES):
        fulls = " / ".join(str(full) for _, full in const.SUBJECTIVE[start:stop])
        label = _pad(f"  {offset + 3}) {title}得分", 26)
        print(f"{label}例：{examples[offset]}（满分 {fulls}）")
    print("=" * 72)


def run_record() -> int:
    """五阶段录入，写临时表格。"""
    by_id, by_name = roster.load_roster()
    if by_id:
        classes = sorted({student.klass for student in by_id.values()})
        print(f"已载入名单：{len(by_id)} 人"
              f"（{const.TABLE_DIR_NAME} 下 {len(classes)} 个班：{'、'.join(classes)}）")
    else:
        print("[!] 没读到名单，将不校验学号/姓名，按输入原样记录")

    record_path = filesio.FilesIO.recordFile()
    rows = records.load_rows(record_path, by_id)
    roster_rows = stats.from_roster()
    _print_help(record_path, len(rows))

    def show_stats() -> None:
        current = stats.compute(stats.overlay(roster_rows, stats.from_records(record_path)))
        if current is not None:
            print(f"        统计 {stats.format_line(current)}")

    show_stats()

    added = updated = cancelled = 0
    outsiders: List[str] = []

    while True:
        try:
            got = entry.prompt_entry(by_id, by_name)
        except entry.Cancelled:
            cancelled += 1
            print("[放弃] 本条未写入")
            continue

        if got is None:
            break

        student, record = got
        row = records.build_row(student, record)
        action = records.upsert(rows, row)
        records.save_rows(record_path, rows)

        added += action == "新增"
        updated += action == "更新"
        if student.klass == const.OUTSIDER_CLASS and student.id not in outsiders:
            outsiders.append(student.id)

        entry.echo_result(student, record, row, action)
        show_stats()

    print("-" * 72)
    print(f"本次：新增 {added} 条，更新 {updated} 条，放弃 {cancelled} 条；"
          f"表格现有 {len(rows)} 条")
    if outsiders:
        print(f"不在名单中的学号（请复核）：{'、'.join(outsiders)}")
    print(f"文件：{record_path}")
    print()
    print("录入结束，自动合并到名单……")
    merge_code = run_merge()
    print()
    run_charts()
    return merge_code


def run_merge(dry_run: bool = False) -> int:
    """把临时表格合并进名单。"""
    record_path = filesio.FilesIO.recordFile()
    print(f"临时表格：{record_path}")
    print("=" * 72)
    print("试运行：只统计，不写入名单" if dry_run else "合并到名单")
    print("=" * 72)

    result = merge.merge(dry_run=dry_run)
    if not result.reports:
        if records.load_rows(record_path, {}):
            print("临时表格有成绩，但 resources/tables 下没有名单文件；无法合并")
            return 1
        print("临时表格为空，无可合并内容")
        return 0

    for report in result.reports:
        name = os.path.basename(report.path)
        if report.error:
            print(f"  {name}：失败 — {report.error}")
            continue
        line = f"  {name}：更新 {report.updated} 行"
        if report.backup:
            backup = f"{const.BACKUP_DIR_NAME}/{os.path.basename(report.backup)}"
            line += f"，备份 .temp/{backup}"
        print(line)
        for mismatch in report.name_mismatch:
            print(f"    姓名不符（以学号为准）：{mismatch}")

    if result.unmatched:
        print(f"  未在名单中找到（未合并）：{'、'.join(result.unmatched)}")

    print("-" * 72)
    print("完成" if result.ok else "部分失败，请检查上面的错误")
    return 0 if result.ok else 1


def run_stats() -> int:
    """查看统计：名单里已填分的 + 临时表格里未合并的。"""
    record_path = filesio.FilesIO.recordFile()
    rows = stats.overlay(stats.from_roster(), stats.from_records(record_path))
    current = stats.compute(rows)
    if current is None:
        print("暂无成绩数据（名单里还没有填分的行）")
        return 1
    for line in stats.format_detail(current):
        print(line)
    return 0


def run_charts(roster_name: Optional[str] = None) -> int:
    """生成三张图表到 resources/pngs/；roster_name 指定时只统计该名单。"""
    from src.modules import charts        # 延迟导入，避免启动时加载 matplotlib

    roster_paths = None
    if roster_name:
        path = os.path.join(filesio.FilesIO.rosterDir(), roster_name)
        if not os.path.exists(path):
            print(f"[!] 找不到名单：{path}")
            return 2
        roster_paths = [path]

    try:
        paths = charts.generate(roster_paths=roster_paths)
    except ValueError as exc:
        print(f"[!] {exc}")
        return 1

    print("图表已保存到 resources/pngs/：")
    for path in paths:
        print(f"  {os.path.basename(path)}")
    return 0


def run_clear(assume_yes: bool = False) -> int:
    """清空临时表格；已合并进名单的成绩不受影响。"""
    record_path = filesio.FilesIO.recordFile()
    rows = records.load_rows(record_path, {})
    if not rows:
        print(f"临时表格本来就是空的：{record_path}")
        return 0

    print(f"临时表格：{record_path}（{len(rows)} 条未合并记录）")
    if not assume_yes:
        try:
            answer = input("确认清空？清空后需重新录入（y/N）> ")
        except (EOFError, KeyboardInterrupt):
            print()
            answer = ""
        if answer.strip().lower() not in {"y", "yes", "是", "确认"}:
            print("已取消，未做任何修改")
            return 0

    records.clear(record_path)
    print(f"已清空临时表格（删除 {len(rows)} 条记录）")
    print(f"提示：已合并进名单的成绩不受影响；"
          f".temp/{const.BACKUP_DIR_NAME}/ 下的备份也未删除")
    return 0


def run_compose() -> int:
    """把 resources/pngs 下的各班图表拼成一张总览图。"""
    from src.modules import compose

    try:
        path = compose.overview()
    except ValueError as exc:
        print(f"[!] {exc}")
        return 1

    print(f"总览图已保存：{path}")
    return 0


def _option(args: List[str], name: str) -> Optional[str]:
    """取 --xxx 后面的值。"""
    if name in args:
        index = args.index(name) + 1
        if index < len(args):
            return args[index]
    return None


def main(argv: Optional[List[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        return run_record()
    if args[0] in {"merge", "--merge"}:
        return run_merge(dry_run="--dry-run" in args or "-n" in args)
    if args[0] in {"stats", "--stats"}:
        return run_stats()
    if args[0] in {"charts", "--charts"}:
        return run_charts(_option(args, "--roster") or _option(args, "-r"))
    if args[0] in {"clear", "--clear", "reset"}:
        return run_clear(assume_yes="--yes" in args or "-y" in args)
    if args[0] in {"compose", "--compose", "overview"}:
        return run_compose()
    if args[0] in {"help", "--help", "-h"}:
        print(USAGE)
        return 0
    print(USAGE)
    return 2


if __name__ == "__main__":
    sys.exit(main())
