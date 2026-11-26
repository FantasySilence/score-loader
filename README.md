# score-loader

一个给任课教师/助教用的成绩录入小工具：交互式录入一次测验的成绩，自动合并进班级名单，并输出统计与图表。

## 功能

- **五阶段交互录入**：学号/姓名 → 选择题错题号 → 画图题得分 → 分析题得分 → 计算题得分；每阶段独立校验，输错只重问该阶段
- **总分自动计算**：选择题对题数 × 2 + 六道主观题得分，不需要手工输入总分
- **临时表格**：录入过程中写入 `.temp/scores.csv`，同一学号重复录入自动覆盖
- **合并名单**：结束录入时自动写回 `resources/tables/*.xlsx`；按表头名定位列、写前自动备份、支持试运行
- **统计**：平均分、选择题正确率、逐题正确率、各主观题平均得分
- **图表**：分数段分布、选择题正确率（虚线标注 100%）、大题平均得分（满分柱叠加）；多个班可拼成一张总览图

## 环境

- Python 3.12（仓库内自带 `.venv`）
- 依赖见 `requirements.txt`：openpyxl、matplotlib、pillow 及其传递依赖

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/
```

> 国内网络下若默认镜像报 403，可换阿里云源（如上）。

## 使用

先把班级名单（xlsx，至少包含「学号」「姓名」两列）放进 `resources/tables/`，**文件名即班级名**。

```powershell
# 录入：一个学生走 5 步，结束后自动合并名单并生成图表
.\.venv\Scripts\python.exe main.py

# 其他子命令
.\.venv\Scripts\python.exe main.py merge --dry-run              # 只看会改哪些行，不写文件
.\.venv\Scripts\python.exe main.py merge                        # 补录后重新合并
.\.venv\Scripts\python.exe main.py stats                        # 平均分/正确率/平均得分
.\.venv\Scripts\python.exe main.py charts --roster 周一晚上班.xlsx   # 只统计指定名单
.\.venv\Scripts\python.exe main.py compose                      # 多班图表拼成总览图
.\.venv\Scripts\python.exe main.py clear                        # 清空临时表格（--yes 免确认）
```

录入时的输入约定：

| 阶段 | 输入 | 示例 |
|---|---|---|
| 1 | 学号或姓名 | `42609053` |
| 2 | 选择题错题号，`+` 分隔，全对留空回车 | `3+8+9+10+13+15+20` |
| 3~5 | 该题型的得分，`+` 分隔 | `4+3`、`5+4`、`5+6` |

任一阶段输入 `q` 放弃当前学生；第 1 步输入 `q`/空行退出。

## 合并规则

合并时只写这些列，其余（学号、姓名、性别、学院等）保持不动：

| 名单列 | 写入内容 |
|---|---|
| `第一次测试` | 总分 |
| `选择题1` ~ `选择题20` | `1` / `0`（对 / 错） |
| `画图题1`、`画图题2`、`分析题1`、`分析题2`、`计算题1`、`计算题2` | `得分 | 满分` 文本，如 `4 | 9` |

写文件前会把原名单备份到 `.temp/backup/`；名单正在 Excel 中打开时会跳过该文件并提示。

## 目录结构

```
main.py                 入口与子命令分发
src/common/const.py     题量、分值、表头等全部常量（换试卷只改这里）
src/common/filesio.py   路径管理
src/modules/parsing.py  各阶段输入解析、总分推导、数字格式化
src/modules/roster.py   名单加载与学号/姓名匹配
src/modules/entry.py    五阶段交互与回显
src/modules/records.py  临时表格读写、行组装
src/modules/sheet.py    xlsx 单元格/表头通用工具
src/modules/merge.py    合并进名单（备份、试运行）
src/modules/stats.py    统计口径与展示
src/modules/charts.py   三张统计图
src/modules/compose.py  多班总览拼图
tests/                  70 条单元测试
```

## 数据说明

- `resources/tables/`：班级名单与成绩（含学生信息，已加入 `.gitignore`，不入库）
- `resources/pngs/`：生成的图表（产物，不入库）
- `.temp/`：临时表格、备份等中间产物（不入库）

## 测试

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```
