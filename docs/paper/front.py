"""封面、摘要、目录。"""

from __future__ import annotations

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

from . import docx_helpers as H

TITLE_LINES = [
    "基于 LibCST 的 Python 开源项目",
    "代码演化度量与异味检测工具的设计与实现",
]

ABSTRACT = (
    "针对 Python 开源项目在长期演化中结构变化难以低成本度量的问题，本文设计并实现了静态分析工具 "
    "PyEvo。工具以 LibCST 为解析前端，在 Git 历史中按时间等距抽取项目快照，逐文件计算有效代码行、"
    "圈复杂度、嵌套深度、类型注解覆盖率与文档字符串覆盖率，并用 11 条规则检测异常处理、可变默认参数、"
    "危险调用、超长函数、深层嵌套与未使用导入等问题；在此基础上统计提交层面的增删行、文件改动热度与"
    "共同修改耦合，输出 Markdown 报告、JSON 明细与六类图表。工具包含 1679 行有效代码、116 个函数和 "
    "34 个单元测试，测试全部通过。对 psf/requests 与 pallets/click 各 13 个快照的实证分析显示：requests "
    "移除内置第三方依赖后，有效代码行由 24545 降至 3616，每千行异味数由 8.60 升至 21.02；click 在 "
    "2022 年前后完成类型注解迁移，参数注解覆盖率由 0.5% 升至 83.4%，而同期文档字符串覆盖率基本不变。"
    "结果表明，基于具体语法树的批量度量能把漫长的演化过程转化为可比较的数字，注解迁移这类工程行为也"
    "会在指标上留下清晰痕迹。"
)

KEYWORDS = "Python；开源软件；代码演化；LibCST；代码异味；静态分析；软件度量"

ABSTRACT_EN = (
    "Measuring how the internal structure of a Python open-source project changes over years is "
    "expensive: existing tools analyse a single snapshot, and comparing reports across releases "
    "requires manual alignment. This paper presents PyEvo, a static analysis tool built on LibCST. "
    "PyEvo samples a Git repository at evenly spaced dates, parses every Python file with a lossless "
    "concrete syntax tree, and computes effective lines of code, cyclomatic complexity, nesting depth, "
    "type-annotation coverage and docstring coverage. Eleven rules detect bare except clauses, silently "
    "swallowed exceptions, mutable default arguments, dangerous calls, long functions, deep nesting and "
    "unused imports. Commit-level statistics add code churn, file hotspots and change coupling. The tool "
    "consists of 1679 effective lines of code, 116 functions and 34 unit tests, all of which pass. "
    "Experiments on 13 snapshots each of psf/requests and pallets/click show that requests dropped from "
    "24545 to 3616 effective lines after vendored dependencies were removed, while its smell density rose "
    "from 8.60 to 21.02 per thousand lines; click migrated to type annotations around 2022, raising "
    "parameter annotation coverage from 0.5% to 83.4% while docstring coverage stayed almost unchanged."
)

KEYWORDS_EN = (
    "Python; open-source software; code evolution; LibCST; code smell; static analysis; software metrics"
)


def build(doc, members) -> None:
    H.blank_line(doc, 3)
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Pt(0)
    run = paragraph.add_run("《开源软件基础》课程大作业")
    H.style_run(run, H.CN_HEAD, H.EN_FONT, 16, bold=True)

    H.blank_line(doc, 4)
    for line in TITLE_LINES:
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.first_line_indent = Pt(0)
        paragraph.paragraph_format.space_after = Pt(6)
        run = paragraph.add_run(line)
        H.style_run(run, H.CN_HEAD, H.EN_FONT, 18, bold=True)

    H.blank_line(doc, 6)
    H.table(
        doc,
        None,
        ["角色", "姓名", "学号", "主要分工"],
        members,
        widths=[3.0, 4.2, 4.4, 4.4],
        aligns=["c", "c", "c", "l"],
    )

    H.blank_line(doc, 2)
    for label, value in (
        ("完成方式", "个人独立完成（1 人）"),
        ("指导教师", "（请填写）"),
        ("完成日期", "2026 年 12 月 25 日"),
    ):
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.first_line_indent = Pt(0)
        run = paragraph.add_run(f"{label}：{value}")
        H.style_run(run, H.CN_BODY, H.EN_FONT, 12)

    # ---------- 摘要 ----------
    section = H.new_section(doc, page_start=None)
    section.footer.is_linked_to_previous = False
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Pt(0)
    paragraph.paragraph_format.space_after = Pt(12)
    run = paragraph.add_run("摘　要")
    H.style_run(run, H.CN_HEAD, H.EN_FONT, 16, bold=True)

    H.body(doc, ABSTRACT)

    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.first_line_indent = Pt(0)
    paragraph.paragraph_format.space_before = Pt(12)
    run = paragraph.add_run("关键词：")
    H.style_run(run, H.CN_HEAD, H.EN_FONT, 12, bold=True)
    run = paragraph.add_run(KEYWORDS)
    H.style_run(run, H.CN_BODY, H.EN_FONT, 12)

    H.blank_line(doc, 2)
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Pt(0)
    paragraph.paragraph_format.space_after = Pt(12)
    run = paragraph.add_run("Abstract")
    H.style_run(run, H.CN_HEAD, H.EN_FONT, 16, bold=True)

    H.body(doc, ABSTRACT_EN, align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.first_line_indent = Pt(0)
    paragraph.paragraph_format.space_before = Pt(12)
    run = paragraph.add_run("Keywords: ")
    H.style_run(run, H.CN_HEAD, H.EN_FONT, 12, bold=True)
    run = paragraph.add_run(KEYWORDS_EN)
    H.style_run(run, H.CN_BODY, H.EN_FONT, 12)

    # ---------- 目录 ----------
    section = H.new_section(doc, page_start=None)
    section.footer.is_linked_to_previous = False
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Pt(0)
    paragraph.paragraph_format.space_after = Pt(12)
    run = paragraph.add_run("目　录")
    H.style_run(run, H.CN_HEAD, H.EN_FONT, 16, bold=True)
    H.add_toc(doc)
