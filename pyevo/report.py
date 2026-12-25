"""报告输出：Markdown 表格 + PNG 图表 + JSON 明细。"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from . import charts
from .models import RepoAnalysis


def _table(headers: List[str], rows: List[List[str]], align: Optional[List[str]] = None) -> str:
    """生成 Markdown 表格。align 取 l/c/r。"""
    align = align or ["l"] * len(headers)
    marks = {"l": ":---", "c": ":---:", "r": "---:"}
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(marks[a] for a in align) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def _fmt(value: float, digits: int = 2) -> str:
    return f"{value:.{digits}f}"


def render_markdown(analysis: RepoAnalysis, chart_files: Dict[str, Path]) -> str:
    name = Path(analysis.repo).name
    versions = analysis.versions
    method = "按时间等距采样，每段取最后一个提交" if analysis.strategy == "time" else "按发布标签等距抽取"
    parts: List[str] = []

    parts.append(f"# {name} 代码演化度量报告\n")
    parts.append(
        f"- 仓库：`{analysis.url or analysis.repo}`\n"
        f"- 提交总数：{analysis.total_commits}，发布标签：{analysis.total_tags}\n"
        f"- 历史区间：{analysis.first_commit} 至 {analysis.last_commit}\n"
        f"- 采样版本：{len(versions)}（{method}）\n"
        f"- 生成时间：{analysis.generated_at}\n"
    )

    parts.append("## 1 版本概览\n")
    rows = []
    for item in versions:
        rows.append(
            [
                item.version,
                item.date,
                str(item.files),
                str(item.sloc),
                str(item.functions),
                _fmt(item.avg_complexity),
                f"{item.annotation_coverage * 100:.1f}%",
                f"{item.smell_density:.2f}",
            ]
        )
    parts.append(
        _table(
            ["版本", "日期", "文件数", "有效代码行", "函数数", "平均复杂度", "参数注解覆盖率", "每千行异味"],
            rows,
            ["l", "c", "r", "r", "r", "r", "r", "r"],
        )
        + "\n"
    )

    if "growth" in chart_files:
        parts.append(f"![代码规模演化]({chart_files['growth'].name})\n")
    if "complexity" in chart_files:
        parts.append(f"![复杂度与函数长度演化]({chart_files['complexity'].name})\n")

    parts.append("## 2 类型注解与文档\n")
    if "annotations" in chart_files:
        parts.append(f"![注解与文档覆盖率]({chart_files['annotations'].name})\n")
    first, last = versions[0], versions[-1]
    parts.append(
        f"参数注解覆盖率由 {first.version} 的 {first.annotation_coverage * 100:.1f}% 变为 "
        f"{last.version} 的 {last.annotation_coverage * 100:.1f}%；返回值注解覆盖率由 "
        f"{first.return_annotation_coverage * 100:.1f}% 变为 {last.return_annotation_coverage * 100:.1f}%。\n"
    )

    parts.append("## 3 代码异味\n")
    if "smells" in chart_files:
        parts.append(f"![异味密度演化]({chart_files['smells'].name})\n")
    if "rules" in chart_files:
        parts.append(f"![规则命中分布]({chart_files['rules'].name})\n")

    rule_ids = sorted({key for item in versions for key in item.smell_by_rule})
    if rule_ids:
        header = ["版本"] + rule_ids + ["合计"]
        rows = []
        for item in versions:
            rows.append(
                [item.version]
                + [str(item.smell_by_rule.get(rule, 0)) for rule in rule_ids]
                + [str(item.smell_total)]
            )
        parts.append(_table(header, rows, ["l"] + ["r"] * (len(header) - 1)) + "\n")

    parts.append("## 4 改动量与协作\n")
    if analysis.changes:
        rows = [
            [
                item.version,
                item.date,
                str(item.commits),
                str(item.insertions),
                str(item.deletions),
                str(item.files_changed),
                str(item.authors),
            ]
            for item in analysis.changes
        ]
        parts.append(
            _table(
                ["版本", "日期", "区间提交数", "新增行", "删除行", "涉及文件", "参与作者"],
                rows,
                ["l", "c", "r", "r", "r", "r", "r"],
            )
            + "\n"
        )

    if analysis.churn:
        parts.append("### 4.1 改动最频繁的文件\n")
        if "churn" in chart_files:
            parts.append(f"![文件改动热度]({chart_files['churn'].name})\n")
        rows = [
            [item.path, str(item.changes), str(item.insertions), str(item.deletions)]
            for item in analysis.churn[:10]
        ]
        parts.append(_table(["文件", "改动次数", "新增行", "删除行"], rows, ["l", "r", "r", "r"]) + "\n")

    if analysis.coupling:
        parts.append("### 4.2 共同修改最紧密的文件对\n")
        rows = [
            [item.left, item.right, str(item.co_changes), f"{item.confidence * 100:.0f}%"]
            for item in analysis.coupling[:10]
        ]
        parts.append(
            _table(["文件 A", "文件 B", "共同修改次数", "耦合置信度"], rows, ["l", "l", "r", "r"]) + "\n"
        )

    if analysis.authors:
        parts.append("### 4.3 主要贡献者\n")
        rows = [
            [item["name"], str(item["commits"]), str(item["lines"])] for item in analysis.authors[:10]
        ]
        parts.append(_table(["作者", "提交数", "增删行合计"], rows, ["l", "r", "r"]) + "\n")

    parts.append("## 5 观察\n")
    parts.append(_observations(analysis) + "\n")
    parts.append(f"\n> 报告由 PyEvo 自动生成，生成时间 {datetime.now().strftime('%Y-%m-%d %H:%M')}。\n")
    return "\n".join(parts)


def _observations(analysis: RepoAnalysis) -> str:
    """根据数据写几句可核查的观察，不做超出数据的推断。"""
    versions = analysis.versions
    if len(versions) < 2:
        return "版本数量不足，无法给出趋势判断。"
    first, last = versions[0], versions[-1]
    notes = []
    growth = (last.sloc - first.sloc) / max(first.sloc, 1) * 100
    notes.append(
        f"1. 有效代码行从 {first.sloc} 增长到 {last.sloc}，区间增幅 {growth:.1f}%，"
        f"同期函数数量由 {first.functions} 变为 {last.functions}。"
    )
    notes.append(
        f"2. 平均圈复杂度由 {first.avg_complexity:.2f} 变为 {last.avg_complexity:.2f}，"
        f"平均函数长度由 {first.avg_function_length:.1f} 行变为 {last.avg_function_length:.1f} 行。"
    )
    notes.append(
        f"3. 每千行异味数由 {first.smell_density:.2f} 变为 {last.smell_density:.2f}，"
        f"参数注解覆盖率由 {first.annotation_coverage * 100:.1f}% 变为 {last.annotation_coverage * 100:.1f}%。"
    )
    if analysis.coupling:
        top = analysis.coupling[0]
        notes.append(
            f"4. 耦合最强的一对文件是 `{top.left}` 与 `{top.right}`，共同修改 {top.co_changes} 次。"
        )
    return "\n".join(notes)


def export(analysis: RepoAnalysis, out_dir: str, with_details: bool = False) -> Dict[str, Path]:
    """输出图表、Markdown 报告与 JSON 数据，返回所有产物路径。"""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    name = Path(analysis.repo).name

    chart_files: Dict[str, Path] = {}
    if analysis.versions:
        chart_files["growth"] = charts.plot_growth(analysis, out / f"{name}_growth.png")
        chart_files["complexity"] = charts.plot_complexity(analysis, out / f"{name}_complexity.png")
        chart_files["annotations"] = charts.plot_annotations(analysis, out / f"{name}_annotations.png")
        chart_files["smells"] = charts.plot_smells(analysis, out / f"{name}_smells.png")
        chart_files["rules"] = charts.plot_rule_distribution(analysis, out / f"{name}_rules.png")
    if analysis.churn:
        chart_files["churn"] = charts.plot_churn(analysis, out / f"{name}_churn.png")

    markdown = render_markdown(analysis, chart_files)
    md_path = out / f"{name}_report.md"
    md_path.write_text(markdown, encoding="utf-8")

    json_path = out / f"{name}_data.json"
    json_path.write_text(
        json.dumps(analysis.to_dict(include_details=with_details), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    result = {"markdown": md_path, "json": json_path}
    result.update(chart_files)
    return result
