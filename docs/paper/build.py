"""生成大作业 Word 文档：python3 -m docs.paper.build"""

from __future__ import annotations

from pathlib import Path

from . import docx_helpers as H
from . import front, part1, part2, part3

MEMBERS = [
    [
        "本人（独立完成）",
        "（请填写）",
        "（请填写）",
        "选题与总体设计、LibCST 度量模块、规则引擎、Git 演化编排、测试与实验、论文撰写",
    ],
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
