"""生成论文中的架构图与流程图（PNG）。

单独抽出脚本，方便在修改模块划分后重新出图：
    python docs/make_diagrams.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

OUT = Path(__file__).resolve().parent / "figures"
OUT.mkdir(exist_ok=True)


def box(ax, x, y, w, h, text, face="#EAF1F8", edge="#2F6FB5", size=9, weight="normal"):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.012,rounding_size=0.02",
        linewidth=1.0, edgecolor=edge, facecolor=face,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, weight=weight)
    return patch


def arrow(ax, start, end, style="-|>", color="#555555"):
    ax.add_patch(
        FancyArrowPatch(start, end, arrowstyle=style, mutation_scale=10, color=color, linewidth=1.0)
    )


def architecture() -> Path:
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    layers = [
        ("输入层", "本地 Git 仓库　·　单文件 / 目录源码"),
        ("解析层", "编码识别　·　LibCST 解析　·　PositionProvider 定位"),
        ("度量层", "圈复杂度　·　嵌套深度　·　注解覆盖率　·　文档与注释率"),
        ("规则层", "11 条代码异味规则　·　严重度分级　·　启发式未使用导入"),
        ("演化层", "版本采样　·　改动量统计　·　共同修改耦合　·　文件热度"),
        ("输出层", "Markdown 报告　·　PNG 图表　·　JSON 明细　·　命令行摘要"),
    ]
    top = 0.9
    gap = 0.145
    for index, (title, content) in enumerate(layers):
        y = top - index * gap
        box(ax, 0.03, y, 0.2, 0.1, title, face="#D9E6F2", weight="bold", size=10)
        box(ax, 0.25, y, 0.72, 0.1, content, face="#F7F9FC", edge="#8FAFCB", size=9)
        if index < len(layers) - 1:
            arrow(ax, (0.61, y), (0.61, y - gap + 0.1))

    fig.tight_layout()
    path = OUT / "architecture.png"
    fig.savefig(path, bbox_inches="tight", facecolor="white", dpi=220)
    plt.close(fig)
    return path


def pipeline() -> Path:
    fig, ax = plt.subplots(figsize=(7.4, 2.8))
    ax.set_xlim(0, 1)
    ax.set_ylim(0.05, 0.9)
    ax.axis("off")

    steps = [
        ("读取版本标签\n与历史区间", 0.02, 0.62),
        ("均匀采样\n目标版本", 0.22, 0.62),
        ("git archive\n导出源码树", 0.42, 0.62),
        ("遍历 .py\n逐个解析", 0.62, 0.62),
        ("度量 + 规则\n逐文件计算", 0.82, 0.62),
        ("聚合为\n版本快照", 0.72, 0.16),
        ("统计改动量\n与文件耦合", 0.5, 0.16),
        ("生成图表与\nMarkdown 报告", 0.28, 0.16),
    ]
    for text, x, y in steps:
        box(ax, x, y, 0.17, 0.22, text, face="#F7F9FC", edge="#8FAFCB", size=8.5)

    for i in range(4):
        arrow(ax, (0.19 + i * 0.2 + 0.0, 0.73), (0.22 + i * 0.2, 0.73))
    arrow(ax, (0.905, 0.62), (0.905, 0.38))
    arrow(ax, (0.82, 0.27), (0.69, 0.27))
    arrow(ax, (0.5, 0.27), (0.45, 0.27))

    fig.tight_layout()
    path = OUT / "pipeline.png"
    fig.savefig(path, bbox_inches="tight", facecolor="white", dpi=220)
    plt.close(fig)
    return path


if __name__ == "__main__":
    print(architecture())
    print(pipeline())
