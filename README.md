# PyEvo

PyEvo 是一个面向 Python 开源项目的代码演化度量与代码异味分析工具。它以 LibCST
为解析前端，在 Git 历史中按时间等距采样项目快照，计算结构度量、类型注解覆盖率
和代码异味，并输出可复现的数据表、图表与 Markdown 报告。

本项目是 2026 年「开源软件基础」课程大作业的实现部分。

## 1 主要功能

- **单次扫描**：扫描单个文件或整个目录，输出代码规模、函数复杂度、注解覆盖率与异味清单。
- **历史演化分析**：按发布标签或时间等距采样采样 Git 历史，得到同一项目在不同时期的指标曲线。
- **代码异味检测**：11 条规则，覆盖异常处理、可变默认参数、危险调用、复杂度、嵌套、未使用导入等常见问题。
- **改动与耦合统计**：统计相邻版本之间的提交数、增删行、参与作者，以及文件共同修改（change coupling）关系。
- **报告生成**：一键导出 Markdown 报告、6 张 PNG 图表和完整 JSON 明细。

## 2 环境与安装

要求 Python 3.10 及以上、Git 2.30 及以上。

```bash
python -m pip install -r requirements.txt
```

工具本身不需要安装到环境里，在仓库根目录执行 `python -m pyevo` 即可。

## 3 使用方式

```bash
# 查看全部规则
python -m pyevo rules

# 扫描一个文件
python -m pyevo scan pyevo/rules.py

# 扫描一个目录，输出 JSON
python -m pyevo scan pyevo --json

# 分析一个本地 Git 仓库的历史（按时间等距采样 13 个快照）
python -m pyevo history /path/to/repo --max-versions 13 --strategy time --out reports

# 按发布标签采样
python -m pyevo history /path/to/repo --max-versions 12 --strategy tags --out reports
```

`history` 子命令会在输出目录生成：

| 文件 | 内容 |
|---|---|
| `<仓库名>_report.md` | 版本概览、注解演化、异味分布、改动量、耦合与主要贡献者 |
| `<仓库名>_data.json` | 全部指标与统计结果，供二次分析 |
| `<仓库名>_growth.png` | 代码规模与函数数量演化 |
| `<仓库名>_complexity.png` | 平均圈复杂度与平均函数长度演化 |
| `<仓库名>_annotations.png` | 参数注解、返回值注解、文档字符串覆盖率演化 |
| `<仓库名>_smells.png` | 异味总数与千行密度演化 |
| `<仓库名>_rules.png` | 最新快照中各规则的命中分布 |
| `<仓库名>_churn.png` | 改动最频繁的文件 |

## 4 指标口径

| 指标 | 定义 |
|---|---|
| 有效代码行（SLOC） | 总行数减去空行和纯注释行，注释行由 `tokenize` 判定，避免误判字符串中的 `#` |
| 圈复杂度 | 函数基础值 1，`if`/`elif`、`for`、`while`、`except`、`assert`、三元表达式、每个 `and`/`or`、推导式的 `for`/`if` 各加 1；嵌套函数单独计算 |
| 嵌套深度 | 函数体内 `if`/`for`/`while`/`with`/`try` 的最大层数，`elif` 链不累加，嵌套函数不计入外层 |
| 参数注解覆盖率 | 已注解参数个数 / 参数总数，方法不计 `self`、`cls` |
| 文档字符串覆盖率 | 带文档字符串的函数 / 函数总数 |
| 异味密度 | 异味命中总数 / 有效代码行（千行） |
| 改动热度 | 文件在历史提交中被修改的次数 |
| 耦合置信度 | 两文件共同修改次数 / 两文件中修改次数较多者 |

## 5 规则列表

| 编号 | 名称 | 等级 |
|---|---|---|
| PE001 | 裸 except | 高 |
| PE002 | 异常被静默吞掉 | 中 |
| PE003 | 可变对象作默认参数 | 高 |
| PE004 | 用 `==` 比较 `None` | 低 |
| PE005 | 使用 `eval`/`exec` | 高 |
| PE006 | 星号导入 | 中 |
| PE007 | 超长函数（>60 行） | 低 |
| PE008 | 圈复杂度过高（>12） | 中 |
| PE009 | 嵌套过深（>4 层） | 中 |
| PE010 | 未使用的导入（启发式） | 低 |
| PE011 | 遗留 TODO/FIXME | 信息 |

## 6 目录结构

```
pyevo/                 包源码
  models.py            数据结构
  metrics.py           基于 LibCST 的度量计算
  rules.py             代码异味规则引擎
  analyzer.py          单文件/目录分析入口
  miner.py             Git 历史挖掘
  evolution.py         演化分析编排
  charts.py            图表绘制
  report.py            Markdown / JSON 报告
  cli.py               命令行入口
tests/                 pytest 单元测试（34 个用例）
docs/                  架构图与流程图脚本
reports/               实证分析产物
scripts/               复现实验脚本
```

## 7 测试

```bash
python -m pytest -q
```

## 8 复现实验

```bash
python scripts/run_experiment.py
```

脚本会克隆 `psf/requests` 与 `pallets/click` 到 `.work/repos`，按时间等距采样 13 个
快照完成分析，并把结果写入 `reports/`。

## 9 许可

MIT License，见 [LICENSE](LICENSE)。
