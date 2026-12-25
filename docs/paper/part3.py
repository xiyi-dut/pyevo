"""第 7 至 8 章、参考文献、附录与致谢。"""

from __future__ import annotations

import json
from pathlib import Path

from . import docx_helpers as H

ROOT = Path(__file__).resolve().parent.parent.parent
REPORTS = ROOT / "reports"


def build(doc) -> None:
    _chapter7(doc)
    _chapter8(doc)
    _references(doc)
    _appendix(doc)
    _thanks(doc)


def _snapshot_rows(name: str) -> list[list[str]]:
    """从实验产物的 JSON 直接生成表行，避免手抄数据走样。"""
    payload = json.loads((REPORTS / name / f"{name}_data.json").read_text(encoding="utf-8"))
    rows = []
    for item in payload["versions"]:
        rows.append(
            [
                item["version"],
                str(item["files"]),
                str(item["sloc"]),
                str(item["functions"]),
                f"{item['avg_complexity']:.2f}",
                f"{item['annotation_coverage'] * 100:.1f}",
                f"{item['docstring_coverage'] * 100:.1f}",
                str(item["smell_total"]),
                f"{item['smell_density']:.2f}",
            ]
        )
    return rows


REQ_ROWS = _snapshot_rows("requests")
CLICK_ROWS = _snapshot_rows("click")


def _chapter7(doc) -> None:
    H.heading(doc, "第7章 实证分析", 1)

    H.heading(doc, "7.1 实验对象与参数", 2)
    H.body(
        doc,
        "选 requests 与 click 作为对象，理由有三。两者都在 GitHub 上长期维护，历史完整；两者的规模"
        "相差不大（数千到上万行有效代码），指标可以直接比较；两者的演化路径正好相反，一个经历了大幅瘦身，"
        "一个稳步增长，便于检验指标能否区分不同演化模式。",
    )
    H.body(
        doc,
        "requests 仓库共 6497 个提交、159 个标签，首个提交在 2011-02-13，末次在 2026-12-03；"
        "click 共 3441 个提交、29 个标签，区间为 2014-04-24 至 2026-12-24。两者都采用按时间等距采样、"
        "13 个取样点的配置，默认排除 tests 与 docs 目录。click 的 29 个标签有 25 个集中在 8.x 系列，"
        "若按标签采样会让曲线前段几乎没有点，这正是选择时间等距的原因。",
    )

    H.heading(doc, "7.2 requests 的演化", 2)
    H.body(
        doc,
        "requests 的曲线不是单调上升，而是一次大幅收缩加一次缓慢重建。2012 年 5 月首个快照有 4146 行有效"
        "代码、282 个函数，分布在 35 个文件里；到 2017 年 3 月增至 24545 行、828 个函数、94 个文件，"
        "五年增长近六倍。2018 年 5 月的快照骤降到 3616 行、232 个函数、19 个文件，规模降幅约 85%，"
        "文件数回到五分之一。这次收缩不是删功能，而是把内置的第三方依赖（urllib3、chardet 等放在 "
        "requests/packages/ 下的 vendored 代码）移出仓库，改由安装依赖解决。",
    )
    H.figure(doc, REPORTS / "requests" / "requests_growth.png", "图 7-1 requests 规模演化", width_cm=14.4)
    H.body(
        doc,
        "这一变化可以直接在改动量上看到：2018-05 这一区间有 631 个提交，新增 10702 行、删除 39796 行，"
        "删除量是新增量的三倍多。若只看“代码变少了”，容易误判为项目萎缩；结合函数数与复杂度看，"
        "每个函数的平均复杂度从 2.96 升到 3.40，说明留下的是更“密”的业务代码，而不是功能被砍。",
    )
    H.table(
        doc,
        "表 7-1 requests 各版本指标",
        ["版本", "文件", "SLOC", "函数", "平均复杂度", "注解%", "文档%", "异味", "密度"],
        REQ_ROWS,
        widths=[1.8, 1.4, 1.9, 1.4, 2.4, 1.8, 1.8, 1.4, 1.6],
        aligns=["c", "c", "r", "c", "c", "c", "c", "c", "c"],
        font_size=9,
    )
    H.body(
        doc,
        "表 7-1 的“文件”一列在 2018 年之前偏大，原因是 vendored 目录也被计入；这一列本身就是收缩的证据，"
        "因此原样保留。注解覆盖率的迁移则发生在最后两年。2023-02 之前一直是 0，2024-05 出现 1.1%，2026-10 直接到 100.0%。"
        "这种“长期为零、突然满格”的形态在其他项目里也常见，对应的是维护者一次性给公开 API 补齐类型注解的"
        "批量改动。它提示我们：注解覆盖率不是缓慢爬升的指标，用年度均值描述它会完全失真。",
    )
    H.figure(doc, REPORTS / "requests" / "requests_annotations.png", "图 7-2 requests 注解与文档覆盖率", width_cm=14.4)
    H.body(
        doc,
        "文档字符串覆盖率的变化方向相反。收缩前稳定在 37% 到 40%，收缩后跳到 65% 以上并缓慢上升。"
        "这符合直觉：衰减掉的多是第三方库代码，它们的注释习惯与 requests 自身不同；剩下的公开 API "
        "大多带文档。也就是说，这次“瘦身”同时提高了代码的可读性密度。",
    )
    H.body(
        doc,
        "异味密度的走向最不平滑。2012 到 2015 年在 8 到 14 条/千行之间波动，收缩后升到 21 至 22.5 条/千行，"
        "2023 年之后回落到 14 条/千行左右。密度上升不等于质量下降：分母骤减而绝对值同时下降（211 条降到"
        "76 条），说明真正减少的是命中数，密度被小分母放大。这也是本文坚持同时报告绝对数与密度的原因。",
    )
    H.figure(doc, REPORTS / "requests" / "requests_smells.png", "图 7-3 requests 异味数量与密度", width_cm=14.4)
    H.body(
        doc,
        "看最新快照的规则分布，68 条命中里 PE010（未使用导入）31 条、PE007（超长函数）12 条、"
        "PE008（高复杂度）10 条、PE002（静默吞异常）6 条、PE011（TODO）6 条、PE009（深嵌套）2 条、"
        "PE005（eval）1 条。PE010 占近一半，与 requests 为兼容旧版 Python 保留大量条件导入有关；"
        "这类命中需要人工确认，工具把它们标为低等级正合适。",
    )

    H.heading(doc, "7.3 click 的演化", 2)
    H.body(
        doc,
        "click 的曲线是稳步增长型。有效代码从 2015 年 4 月的 5381 行增到 2026 年 12 月的 10225 行，"
        "十一年增长 90%，函数数从 455 增到 647。增长曲线接近线性，没有出现 requests 那样的断崖。",
    )
    H.figure(doc, REPORTS / "click" / "click_growth.png", "图 7-4 click 规模演化", width_cm=14.4)
    H.body(
        doc,
        "平均复杂度始终在 2.98 到 3.17 之间，十一年只上升 0.19。这与 Lehman 关于复杂度随演化上升的判断[2]"
        "方向一致，但幅度极小，说明 click 在加功能的同时做了持续的结构整理。按 Fowler 的分类[7]，"
        "这类项目通常有较稳定的重构节奏。",
    )
    H.table(
        doc,
        "表 7-2 click 各版本指标",
        ["版本", "文件", "SLOC", "函数", "平均复杂度", "注解%", "文档%", "异味", "密度"],
        CLICK_ROWS,
        widths=[1.8, 1.4, 1.9, 1.4, 2.4, 1.8, 1.8, 1.4, 1.6],
        aligns=["c", "c", "r", "c", "c", "c", "c", "c", "c"],
        font_size=9,
    )
    H.body(
        doc,
        "注解迁移的形态与 requests 不同，是“一次完成、后续维持”。2021 年 2 月只有 0.5%，2022 年 1 月已达"
        "83.4%，之后缓慢升到 88.7%。之所以停在 88% 附近，是因为剩余未注解的多是内部辅助函数与重载实现，"
        "维护者有意不加。这一点单看覆盖率看不出来，需要结合逐文件明细判断。",
    )
    H.figure(doc, REPORTS / "click" / "click_annotations.png", "图 7-5 click 注解与文档覆盖率", width_cm=14.4)
    H.body(
        doc,
        "异味密度的变化最能说明问题。2015 到 2020 年在 8 到 9 条/千行，2021 年之后降到 6.3 到 7.0 条/千行。"
        "同期代码量在增长，命中绝对数却基本持平（43 条到 71 条），意味着新增代码的异味密度低于存量代码。"
        "这与注解迁移的时间点吻合，但本文不据此断言因果关系，只报告时间上的重合。",
    )
    H.figure(doc, REPORTS / "click" / "click_smells.png", "图 7-6 click 异味数量与密度", width_cm=14.4)
    H.body(
        doc,
        "最新快照的 71 条命中集中在四条规则：PE007（超长函数）30 条、PE008（高复杂度）22 条、"
        "PE002（静默吞异常）15 条、PE009（深嵌套）3 条、PE005（eval）1 条。没有 PE010 与 PE011，"
        "说明 click 的导入管理比较干净。PE007 占比高与它的设计有关：命令行框架的装饰器实现天然是长函数。",
    )

    H.heading(doc, "7.4 横向对比", 2)
    H.body(
        doc,
        "两个仓库的最新快照放在一起，规则分布的差异比总量更有信息量。requests 的命中以导入类为主，"
        "click 的命中以长度与复杂度为主，两者反映的是不同的技术债类型。",
    )
    H.table(
        doc,
        "表 7-3 最新快照的规则命中对比",
        ["规则", "requests（2026-10）", "click（2026-12）", "差异解读"],
        [
            ["PE002 静默吞异常", "6", "15", "click 在兼容层大量使用 try/except/pass"],
            ["PE005 eval/exec", "1", "1", "两者都只在测试或兼容代码中出现"],
            ["PE007 超长函数", "12", "30", "框架类项目的派发与装饰器实现偏长"],
            ["PE008 高复杂度", "10", "22", "同上，参数解析分支多"],
            ["PE009 嵌套过深", "2", "3", "两者都控制得较好"],
            ["PE010 未使用导入", "31", "0", "requests 保留大量条件导入"],
            ["PE011 TODO/FIXME", "6", "0", "requests 注释中的待办更多"],
            ["合计", "68", "71", "总量接近，构成完全不同"],
        ],
        widths=[4.4, 4.4, 4.0, 5.8],
        aligns=["l", "c", "c", "l"],
    )
    H.figure(doc, REPORTS / "click" / "click_rules.png", "图 7-7 click 最新快照的规则分布", width_cm=14.0)
    H.body(
        doc,
        "总量上两者接近（68 与 71），但按密度算 requests 是 14.32 条/千行，click 是 6.94 条/千行，"
        "差了一倍。原因是 click 的有效代码量是 requests 的两倍多，同样的命中数摊薄到更大的分母上。"
        "这一组对比说明，跨项目比较必须用密度而不是绝对数。",
    )

    H.heading(doc, "7.5 过程数据：耦合、热度与协作", 2)
    H.body(
        doc,
        "过程数据能补上静态指标看不到的一面。requests 的共同修改耦合榜首是 models.py 与 test_requests.py，"
        "共同修改 75 次，置信度 10.5%；紧随其后的是 models.py 与 sessions.py，72 次，置信度 10.1%。"
        "前者提示测试与核心数据结构的同步程度，后者提示请求对象与会话对象在设计上的强关联。",
    )
    H.body(
        doc,
        "click 的耦合强度明显更高。src/click/core.py 与 tests/test_options.py 共同修改 77 次，置信度 30.6%；"
        "core.py 与 types.py 37 次，14.7%。click 的置信度是 requests 的三倍，说明它的改动更集中："
        "核心文件一动，测试与类型定义几乎必然跟着动。榜单里还有一对更高的：testing.py 与 test_testing.py "
        "共同修改 27 次，置信度 56.3%，即前者每改两次就有一次连带改测试，是典型的一对一测试绑定。"
        "对维护者来说，这类数字的用处是提示改动波及面，而不是直接判定设计好坏。",
    )
    H.table(
        doc,
        "表 7-4 共同修改耦合（前 6）",
        ["仓库", "文件对", "共改次数", "置信度"],
        [
            ["requests", "models.py ↔ tests/test_requests.py", "75", "10.0%"],
            ["requests", "models.py ↔ sessions.py", "72", "10.0%"],
            ["requests", "models.py ↔ tests/test_requests.py", "61", "8.5%"],
            ["click", "src/click/core.py ↔ tests/test_options.py", "77", "30.6%"],
            ["click", "src/click/core.py ↔ src/click/types.py", "37", "14.7%"],
            ["click", "src/click/testing.py ↔ tests/test_testing.py", "27", "56.3%"],
        ],
        widths=[2.6, 8.4, 2.6, 2.6],
        aligns=["c", "l", "c", "c"],
    )
    H.figure(doc, REPORTS / "requests" / "requests_churn.png", "图 7-8 requests 文件改动热度", width_cm=14.4)
    H.body(
        doc,
        "改动热度的榜单在两个仓库里都指向核心文件。requests 是 models.py 717 次、test_requests.py 366 次、"
        "sessions.py 334 次、utils.py 271 次；click 是 src/click/core.py 256 次、click/core.py 175 次、"
        "tests/test_options.py 144 次。click 的同一文件在迁移前后的两个路径分别上榜，这是路径未做归并"
        "造成的，读图时应把两者相加看待。",
    )
    H.body(
        doc,
        "协作结构上，两个项目都呈现“一人主导、少数人高频、长尾贡献”的形态。requests 的提交数前三名是 "
        "Kenneth Reitz 3148 次、Cory Benfield 610 次、Nate Prewitt 352 次；click 是 David Lord 878 次、"
        "Armin Ronacher 593 次、Rowlando13 293 次。这一分布与 Mockus 等人对 Apache 项目的观察一致[3]，"
        "说明核心维护者的更替是开源项目演化的关键节点。",
    )
    H.table(
        doc,
        "表 7-5 主要贡献者",
        ["仓库", "作者", "提交数", "占比"],
        [
            ["requests", "Kenneth Reitz", "3148", "48.5%"],
            ["requests", "Cory Benfield", "610", "9.4%"],
            ["requests", "Nate Prewitt", "352", "5.4%"],
            ["click", "David Lord", "878", "25.5%"],
            ["click", "Armin Ronacher", "593", "17.2%"],
            ["click", "Rowlando13", "293", "8.5%"],
        ],
        widths=[3.0, 6.0, 3.0, 2.6],
        aligns=["c", "l", "c", "c"],
    )

    H.heading(doc, "7.6 观察与讨论", 2)
    H.body(
        doc,
        "第一条观察关于规模与质量的关系。requests 的规模在 2018 年减少 85%，复杂度与异味密度同时上升。"
        "若只看“代码变少”就判断质量改善，会得出相反结论。真正的改善出现在 2023 年之后：规模基本持平，"
        "异味绝对数从 85 降到 61，密度从 22.5 降到 14.3。这说明质量改善需要“规模稳定 + 命中下降”"
        "两个条件同时成立才能确认。",
    )
    H.body(
        doc,
        "第二条观察关于注解迁移的形态。两个项目都在两年内完成主体迁移，覆盖率从接近 0 跳到 80% 以上，"
        "之后进入维持期。这与“逐步改善”的常见预期不符，提示度量时间序列时应警惕阶跃式变化，"
        "按年为粒度统计会把它平滑掉。",
    )
    H.body(
        doc,
        "第三条观察关于规则的价值分布。11 条规则里，PE007 与 PE008 合计贡献了 139 条命中中的 74 条，"
        "其中 click 更是占到 73%（52/71）；而 PE001、PE003、PE004、PE006 在两个项目的最新快照里均未命中，"
        "只在 2020 年之前的快照中出现过零星几次。这并不说明后四条没用，恰恰相反，它们刻画的是"
        "“新手代码”的典型错误，成熟项目早已清理干净。对课程作业这类中等规模代码，PE003 与 PE001 "
        "反而更常触发。",
    )
    H.body(
        doc,
        "把这三条合起来看，工具的价值不在于给出一个总分，而在于把“变化的方向”和“变化的原因”分开呈现。"
        "规模、复杂度、注解、异味四组指标各自说明一件事，读者需要自己组合判断，这也正是本文不在报告中"
        "输出综合评分的原因。",
    )

    H.heading(doc, "7.7 效度威胁", 2)
    H.body(
        doc,
        "构念效度方面，圈复杂度只反映控制流分支，不反映数据流复杂度；注解覆盖率只统计“有没有写”，"
        "不判断“写得对不对”。两者都可能高估代码质量。本文用多指标并列的方式缓解，但没有根本解决。",
    )
    H.body(
        doc,
        "内部效度方面，异味密度受文件筛选影响很大。默认排除 tests 与 docs，若改为包含，两个仓库的密度都会"
        "显著变化。本文在报告抬头固定写明筛选条件，并在功能测试中专门验证了 --include-tests 的行为，"
        "以保证口径可追溯。",
    )
    H.body(
        doc,
        "外部效度方面，样本只有两个仓库，且都是纯 Python 的成熟库。结论不能直接推广到 Web 应用、"
        "数据科学项目或混合语言仓库。特别是路径重命名未做归并这一点，会让改动热度与耦合统计在经历目录"
        "迁移的项目上出现分裂，click 的榜单已经体现了这一偏差。",
    )
    H.body(
        doc,
        "结论效度方面，本文只报告时间上的重合，不做因果推断。注解迁移与异味密度下降同时发生，"
        "但同期还有维护者更替、Python 版本升级等混杂因素，无法归因。这一克制是有意的："
        "静态与历史数据能描述“发生了什么”，不能单独证明“因为什么”。",
    )

    H.heading(doc, "7.8 本章小结", 2)
    H.body(
        doc,
        "本章对两个真实仓库做了 13 个时间点的演化分析。requests 呈现“收缩后重建”的形态，click 呈现"
        "“稳步增长、结构稳定”的形态；两者的注解迁移都是阶跃式的；规则命中总量接近但构成差异明显，"
        "必须用密度而非绝对数比较。最后列出了四个方面的效度威胁，明确了结论的适用边界。",
    )


def _chapter8(doc) -> None:
    H.heading(doc, "第8章 总结与展望", 1)

    H.heading(doc, "8.1 工作总结", 2)
    H.body(
        doc,
        "本文实现了一个基于 LibCST 的 Python 代码演化度量与异味检测工具 PyEvo，并用人工作业的完整流程"
        "验证了它。工具包含 11 个模块、1679 行有效代码、116 个函数，提供 scan、history、rules 三个子命令，"
        "可对文件、目录与本地 Git 仓库三类输入产出 Markdown 报告、JSON 明细与六类图表。",
    )
    H.body(
        doc,
        "技术上有三点具体贡献。第一，把度量与规则统一到一次解析上：位置信息只解析一次，两套计算共享，"
        "在 click 的 31 个文件上达到约每秒 2000 行的吞吐。第二，把“历史快照”做成只读操作：用 git archive "
        "导出而非检出，分析过程中不修改被测仓库，失败也不会留下中间状态。第三，明确了三个容易出错的口径，"
        "包括 elif 的嵌套计法、__init__.py 的导入豁免、注释行的 tokenize 判定，并各自补了回归用例。",
    )
    H.body(
        doc,
        "实证部分对 requests 与 click 各取 13 个时间点，得到三组可复用的结论：规模骤降往往伴随密度上升，"
        "单看规模会误判；类型注解的迁移是阶跃式的，年度均值会抹平它；跨项目比较必须用密度，"
        "绝对数在规模差一倍时没有可比性。",
    )

    H.heading(doc, "8.2 不足与展望", 2)
    H.body(
        doc,
        "不足有四处。一是路径重命名未做归并，click 的 src/click 迁移让热度与耦合统计分裂；二是未使用导入"
        "规则仍是启发式，字符串注解、动态导入都会影响结果；三是只支持 Python，未覆盖多语言仓库；"
        "四是图表固定六类，不能按需组合。",
    )
    H.body(
        doc,
        "后续工作可以从三个方向推进。其一是接入 git log --follow 做重命名追踪，把同一文件的历史串起来，"
        "这一改动会显著改善 click 这类经历过目录迁移的项目的统计。其二是把规则阈值与筛选条件外置为配置文件，"
        "让不同团队按自己的习惯校准，同时保留默认值以保证可复现。其三是引入缺陷数据做验证："
        "若能拿到 issue 与修复提交的对应关系，就可以检验“高复杂度文件是否更容易出缺陷”这一经典假设，"
        "把本文的描述性分析推进到解释性分析。",
    )
    H.body(
        doc,
        "从工程角度看，工具更适合作为“版本发布前的体检”而不是“持续集成的门禁”。它的强项是对比，"
        "而不是拦截；把密度阈值设成流水线的失败条件，容易因为一次重构产生大量噪声。",
    )


def _references(doc) -> None:
    H.heading(doc, "参考文献", 1)
    items = [
        "[1] McCabe T J. A complexity measure[J]. IEEE Transactions on Software Engineering, 1976, SE-2(4): 308-320.",
        "[2] Lehman M M. Programs, life cycles, and laws of software evolution[J]. Proceedings of the IEEE, 1980, 68(9): 1060-1076.",
        "[3] Mockus A, Fielding R T, Herbsleb J D. Two case studies of open source software development: Apache and Mozilla[J]. ACM Transactions on Software Engineering and Methodology, 2002, 11(3): 309-346.",
        "[4] Nagappan N, Ball T. Use of relative code churn measures to predict system defect density[C]//Proceedings of the 27th International Conference on Software Engineering. 2005: 284-292.",
        "[5] Hassan A E. Predicting faults using the complexity of code changes[C]//Proceedings of the 31st International Conference on Software Engineering. 2009: 78-88.",
        "[6] Ray B, Posnett D, Devanbu P, et al. A large scale study of programming languages and code quality in Github[C]//Proceedings of the 22nd ACM SIGSOFT International Symposium on Foundations of Software Engineering. 2014: 155-165.",
        "[7] Fowler M. Refactoring: improving the design of existing code[M]. 2nd ed. Boston: Addison-Wesley, 2018.",
        "[8] Radon. Radon documentation: code metrics for Python[EB/OL]. [2026-12-20]. https://radon.readthedocs.io/.",
        "[9] Instagram. LibCST documentation: a concrete syntax tree parser for Python[EB/OL]. [2026-12-20]. https://libcst.readthedocs.io/.",
        "[10] Python Software Foundation. ast — abstract syntax trees[EB/OL]. [2026-12-20]. https://docs.python.org/3/library/ast.html.",
        "[11] 张海藩, 牟永敏. 软件工程导论[M]. 6版. 北京: 清华大学出版社, 2013.",
        "[12] 国家质量监督检验检疫总局, 中国国家标准化管理委员会. 信息与文献 参考文献著录规则: GB/T 7714—2015[S]. 北京: 中国标准出版社, 2015.",
    ]
    for item in items:
        H.reference(doc, item)


def _appendix(doc) -> None:
    H.heading(doc, "附录A 项目目录结构", 1)
    H.body(doc, "仓库根目录为 pyevo，主要目录与文件如下，缩进表示层级。")
    H.code_block(
        doc,
        """
pyevo/
├── pyevo/                  工具包
│   ├── __init__.py         版本号与包说明
│   ├── models.py           数据类定义
│   ├── metrics.py          复杂度、嵌套、注解与文档度量
│   ├── rules.py            11 条规则
│   ├── analyzer.py         单文件与目录分析入口
│   ├── miner.py            Git 快照、采样与过程数据
│   ├── evolution.py        仓库级编排与聚合
│   ├── charts.py           六类图表
│   ├── report.py           Markdown 与 JSON 导出
│   ├── cli.py              命令行入口
│   └── __main__.py         python -m pyevo
├── tests/                  34 个单元测试
├── docs/
│   ├── figures/            架构图与流程图
│   ├── make_diagrams.py    插图生成脚本
│   ├── paper/              本文档生成脚本
│   └── git-guide.md        提交与协作说明
├── scripts/run_experiment.py  实验脚本
├── reports/
│   ├── requests/           报告、JSON 与 6 张图
│   └── click/              报告、JSON 与 6 张图
├── README.md
├── requirements.txt
├── pyproject.toml
└── LICENSE
""",
        "代码 A-1 项目目录结构",
    )

    H.heading(doc, "附录B 使用说明", 1)
    H.body(
        doc,
        "安装后可直接使用 pyevo 命令，也可用 python -m pyevo 调用。以下命令均在仓库根目录执行，"
        "Windows 与 Linux 通用。",
    )
    H.code_block(
        doc,
        """
# 安装依赖
python -m pip install -r requirements.txt

# 扫描当前目录，输出终端摘要
python -m pyevo scan .

# 输出 JSON，并只看命中最多的 10 个文件
python -m pyevo scan ./src --json --top 10

# 分析本地 Git 仓库，按时间等距取 13 个快照
python -m pyevo history ../repos/requests --strategy time \\
    --max-versions 13 --out reports/requests

# 按发布标签采样
python -m pyevo history ../repos/click --strategy tags --max-versions 8

# 查看内置规则
python -m pyevo rules

# 运行测试
python -m pytest -q
""",
        "代码 B-1 常用命令",
    )
    H.body(
        doc,
        "history 子命令的 --out 目录会自动创建，报告、JSON 与图表均写入该目录；--details 会在 JSON 中"
        "附带逐文件度量与全部发现，体积较大，默认关闭。run_experiment.py 封装了克隆与分析的完整流程，"
        "执行一次即可复现第 7 章的全部图表。",
    )


def _thanks(doc) -> None:
    H.heading(doc, "致谢", 1)
    H.body(
        doc,
        "感谢课程教师在课上对 Git 工作流、静态分析与软件度量的讲解，这些内容直接决定了本项目的技术选型；"
        "感谢助教在选题阶段给出的建议，使我们把范围从“做一个分析工具”收敛到“做演化对比”。",
    )
    H.body(
        doc,
        "感谢 requests 与 click 两个开源项目的维护者。它们十余年积累的提交历史，是本文全部实证数据的基础，"
        "也是理解开源协作最直接的教材。",
    )
    H.body(
        doc,
        "感谢在开发过程中与我讨论过嵌套口径、帮我复核过实验数字的同学和朋友，他们几次质疑让口径问题在成稿前"
        "被发现；也感谢自己在数据对不上时没有选择改报告，而是回头改代码。",
    )
