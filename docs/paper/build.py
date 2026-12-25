"""生成大作业 Word 文档：python3 -m docs.paper.build"""

from __future__ import annotations

from pathlib import Path

from . import docx_helpers as H
from . import front, part1, part2, part3

MEMBERS = [
    ["组长", "（请填写）", "（请填写）", "选题与总体设计、LibCST 度量模块、演化编排、论文统稿"],
    ["组员1", "（请填写）", "（请填写）", "规则引擎与用例设计、单元测试"],
    ["组员2", "（请填写）", "（请填写）", "Git 采样与过程数据统计、实验执行"],
    ["组员3", "（请填写）", "（请填写）", "图表绘制、报告模板与 JSON 导出"],
    ["组员4", "（请填写）", "（请填写）", "需求与测试文档、附录整理、交叉验证"],
]

OUT = Path(__file__).resolve().parents[2] / "开源软件基础大作业-基于LibCST的代码演化度量与异味检测工具.docx"


def main() -> Path:
    doc = H.setup_document()
    front.build(doc, MEMBERS)

    section = H.new_section(doc, page_start=1)
    H.add_page_number(section)

    part1.build(doc)
    part2.build(doc)
    part3.build(doc)

    doc.save(OUT)
    return OUT


if __name__ == "__main__":
    print(main())
