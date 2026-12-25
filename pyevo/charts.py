"""图表绘制。

统一使用 Matplotlib 的面向对象接口，不依赖 pyplot 的全局状态，方便在
脚本和测试中重复调用。中文字体按 Windows 与 Linux 的常见字体依次回退。
"""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import MaxNLocator  # noqa: E402

from .models import RepoAnalysis, SnapshotMetrics  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "WenQuanYi Zen Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 120
plt.rcParams["savefig.dpi"] = 200

COLORS = ["#2F6FB5", "#C0504D", "#4F9153", "#8064A2", "#E3A21A", "#4BACC6"]


def _style(ax) -> None:
    ax.grid(True, axis="y", linestyle="--", linewidth=0.6, color="#CCCCCC", alpha=0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(labelsize=9)


def _save(fig, out: str | Path) -> Path:
    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def _labels(versions: Sequence[SnapshotMetrics]) -> list:
    return [item.version for item in versions]


def plot_growth(analysis: RepoAnalysis, out: str | Path) -> Path:
    """有效代码行与函数数量随版本的变化。"""
    versions = analysis.versions
    fig, ax1 = plt.subplots(figsize=(7.4, 3.6))
    x = range(len(versions))
    ax1.plot(x, [v.sloc for v in versions], marker="o", markersize=3, color=COLORS[0], label="有效代码行")
    ax1.set_ylabel("有效代码行（SLOC）", fontsize=10)
    ax1.set_xlabel("发布版本", fontsize=10)
    _style(ax1)

    ax2 = ax1.twinx()
    ax2.plot(x, [v.functions for v in versions], marker="s", markersize=3, color=COLORS[1], label="函数数量")
    ax2.set_ylabel("函数数量", fontsize=10)
    ax2.spines["top"].set_visible(False)

    ax1.set_xticks(list(x))
    ax1.set_xticklabels(_labels(versions), rotation=45, ha="right", fontsize=8)
    lines = ax1.get_lines() + ax2.get_lines()
    ax1.legend(lines, [line.get_label() for line in lines], loc="upper left", fontsize=8, frameon=False)
    return _save(fig, out)


def plot_complexity(analysis: RepoAnalysis, out: str | Path) -> Path:
    """平均圈复杂度与平均函数长度。"""
    versions = analysis.versions
    fig, ax1 = plt.subplots(figsize=(7.4, 3.6))
    x = range(len(versions))
    ax1.plot(x, [v.avg_complexity for v in versions], marker="o", markersize=3, color=COLORS[0], label="平均圈复杂度")
    ax1.set_ylabel("平均圈复杂度", fontsize=10)
    ax1.set_xlabel("发布版本", fontsize=10)
    _style(ax1)

    ax2 = ax1.twinx()
    ax2.plot(x, [v.avg_function_length for v in versions], marker="^", markersize=3, color=COLORS[4], label="平均函数长度（行）")
    ax2.set_ylabel("平均函数长度（行）", fontsize=10)
    ax2.spines["top"].set_visible(False)

    ax1.set_xticks(list(x))
    ax1.set_xticklabels(_labels(versions), rotation=45, ha="right", fontsize=8)
    lines = ax1.get_lines() + ax2.get_lines()
    ax1.legend(lines, [line.get_label() for line in lines], loc="upper left", fontsize=8, frameon=False)
    return _save(fig, out)


def plot_annotations(analysis: RepoAnalysis, out: str | Path) -> Path:
    """类型注解覆盖率与文档字符串覆盖率的演化。"""
    versions = analysis.versions
    fig, ax = plt.subplots(figsize=(7.4, 3.4))
    x = list(range(len(versions)))
    ax.plot(x, [v.annotation_coverage * 100 for v in versions], marker="o", markersize=3, color=COLORS[0], label="参数注解覆盖率")
    ax.plot(x, [v.return_annotation_coverage * 100 for v in versions], marker="s", markersize=3, color=COLORS[2], label="返回值注解覆盖率")
    ax.plot(x, [v.docstring_coverage * 100 for v in versions], marker="^", markersize=3, color=COLORS[3], label="文档字符串覆盖率")
    ax.set_ylabel("覆盖率（%）", fontsize=10)
    ax.set_xlabel("发布版本", fontsize=10)
    ax.set_ylim(0, 105)
    ax.set_xticks(x)
    ax.set_xticklabels(_labels(versions), rotation=45, ha="right", fontsize=8)
    ax.legend(fontsize=8, frameon=False, loc="upper left")
    _style(ax)
    return _save(fig, out)


def plot_smells(analysis: RepoAnalysis, out: str | Path) -> Path:
    """异味命中总数与每千行密度的演化。"""
    versions = analysis.versions
    fig, ax1 = plt.subplots(figsize=(7.4, 3.6))
    x = list(range(len(versions)))
    ax1.bar(x, [v.smell_total for v in versions], color="#B7CBE5", width=0.6, label="异味命中总数")
    ax1.set_ylabel("异味命中数", fontsize=10)
    ax1.set_xlabel("发布版本", fontsize=10)
    _style(ax1)

    ax2 = ax1.twinx()
    ax2.plot(x, [v.smell_density for v in versions], marker="o", markersize=3, color=COLORS[1], label="每千行异味数")
    ax2.set_ylabel("每千行异味数", fontsize=10)
    ax2.spines["top"].set_visible(False)

    ax1.set_xticks(x)
    ax1.set_xticklabels(_labels(versions), rotation=45, ha="right", fontsize=8)
    handles = [ax1.containers[0]] + ax2.get_lines()
    ax1.legend(handles, ["异味命中总数", "每千行异味数"], loc="upper left", fontsize=8, frameon=False)
    return _save(fig, out)


def plot_churn(analysis: RepoAnalysis, out: str | Path) -> Path:
    """改动最频繁的文件。"""
    items = analysis.churn[:10]
    fig, ax = plt.subplots(figsize=(7.4, 3.8))
    names = [item.path for item in items][::-1]
    values = [item.changes for item in items][::-1]
    ax.barh(names, values, color=COLORS[0], height=0.6)
    ax.set_xlabel("历史提交中被修改的次数", fontsize=10)
    ax.tick_params(labelsize=8)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.grid(True, axis="x", linestyle="--", linewidth=0.6, color="#CCCCCC", alpha=0.8)
    return _save(fig, out)


def plot_rule_distribution(analysis: RepoAnalysis, out: str | Path) -> Path:
    """最新版本中各规则的命中分布。"""
    if not analysis.versions:
        raise ValueError("没有版本数据")
    latest = analysis.versions[-1]
    items = sorted(latest.smell_by_rule.items(), key=lambda pair: -pair[1])
    fig, ax = plt.subplots(figsize=(7.4, 3.6))
    ax.bar([k for k, _ in items], [v for _, v in items], color=COLORS[1], width=0.6)
    ax.set_ylabel("命中次数", fontsize=10)
    ax.set_title(f"{latest.version} 版本各规则命中分布", fontsize=10)
    ax.tick_params(axis="x", labelsize=8, rotation=45)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    _style(ax)
    return _save(fig, out)
