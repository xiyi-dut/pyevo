# 仓库说明

本项目是 2026 年「开源软件基础」课程大作业，由本人独立完成（1 人）。

- 仓库地址：https://github.com/xiyi-dut/pyevo
- 默认分支：`main`
- 提交作者：xiyi-dut <3059693042@qq.com>

## 目录与产物

| 目录 | 内容 |
|---|---|
| `pyevo/` | 工具源码：度量、规则、Git 挖掘、演化编排、图表、报告与命令行 |
| `tests/` | pytest 单元测试，共 34 个用例 |
| `reports/` | 对 psf/requests 与 pallets/click 的实证报告、图表与原始数据 JSON |
| `docs/` | 架构图、流程图脚本与论文排版脚本 |
| `scripts/` | 复现实验脚本 `run_experiment.py` |

## 本地复现

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python -m pyevo rules
python scripts/run_experiment.py
```

## 提交信息约定

前缀按类型区分：`feat` 新功能、`fix` 缺陷修复、`docs` 文档、`test` 测试、`chore` 构建与杂项。

## 提交前自检

```bash
python -m pytest -q                 # 34 个用例应全部通过
python -m pyevo scan pyevo          # 扫描工具自身，确认无解析失败
```
