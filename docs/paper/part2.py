"""第 4 至 6 章：系统设计、系统实现、系统测试。"""

from __future__ import annotations

from pathlib import Path

from . import docx_helpers as H

FIGURES = Path(__file__).resolve().parent.parent / "figures"
REPORTS = Path(__file__).resolve().parent.parent.parent / "reports"


def build(doc) -> None:
    _chapter4(doc)
    _chapter5(doc)
    _chapter6(doc)


def _chapter4(doc) -> None:
    H.heading(doc, "第4章 系统设计", 1)

    H.heading(doc, "4.1 总体架构", 2)
    H.body(
        doc,
        "工具按职责分成六层，自上而下依次是输入、解析、度量、规则、演化与输出。分层的依据是依赖方向："
        "上层可以调用下层，下层不反向依赖上层。这样新增一条规则不需要改动报告代码，替换图表库也不影响"
        "度量结果。",
    )
    H.body(
        doc,
        "输入层负责接受三种粒度的目标，并把它们统一成“路径”。解析层解决编码问题并调用 LibCST，"
        "同时解析出全量位置信息：位置只解析一次，度量与规则共用，避免同一份源码被解析两遍。"
        "度量层与规则层是并列关系，前者产出数值，后者产出带位置的发现。演化层把单版本结果串成序列，"
        "并补充来自 Git 的过程数据。输出层只做格式化，不做计算。",
    )
    H.figure(doc, FIGURES / "architecture.png", "图 4-1 系统总体架构", width_cm=14.2)

    H.heading(doc, "4.2 模块划分", 2)
    H.body(
        doc,
        "九个模块按“数据—计算—编排—输出”四类划分。数据类模块只定义结构，不含逻辑；计算类模块只接收"
        "字符串或对象，不碰文件系统；编排类模块负责调度；输出类模块只做格式转换。模块之间通过 dataclass "
        "传递数据，不共享全局状态。",
    )
    H.table(
        doc,
        "表 4-1 模块划分",
        ["模块", "类别", "职责", "主要接口"],
        [
            ["models", "数据", "定义函数、文件、快照、发现、耦合等结构", "FileMetrics、SnapshotMetrics"],
            ["metrics", "计算", "复杂度、嵌套深度、注解与文档覆盖率的计算", "cyclomatic_complexity、summarize_files"],
            ["rules", "计算", "11 条规则的匹配与定位", "check_module、RULES"],
            ["analyzer", "编排", "单文件、目录树的分析入口，处理编码与解析失败", "analyze_source、analyze_tree"],
            ["miner", "编排", "Git 快照导出、采样、numstat 解析与耦合统计", "RepoMiner、co_change_pairs"],
            ["evolution", "编排", "把采样结果组装为仓库级分析", "analyze_repo、build_snapshot"],
            ["charts", "输出", "六类演化图表", "plot_growth 等"],
            ["report", "输出", "Markdown 报告与 JSON 导出", "render_markdown、export"],
            ["cli", "输出", "命令行解析与终端摘要", "main、build_parser"],
        ],
        widths=[2.4, 1.8, 7.0, 6.0],
        aligns=["l", "c", "l", "l"],
    )

    H.heading(doc, "4.3 指标设计", 2)
    H.body(
        doc,
        "指标设计遵循两条原则：定义可写成一个式子，口径可在报告中一句话说明。前者保证实现不含糊，"
        "后者保证别人能复核。下面给出五个核心指标的定义，符号含义见表 4-2。",
    )
    H.body(
        doc,
        "圈复杂度按判定点计数。设函数 f 的判定点集合为 D(f)，每个 if/elif、for、while、except、assert、"
        "三元表达式、每个 and/or、以及推导式中的 for 与 if 各贡献一个判定点，则：",
    )
    H.formula(doc, "C(f) = 1 + |D(f)|", "4-1")
    H.body(
        doc,
        "嵌套深度取函数体内复合语句的最大层数。设 f 的语句树中从函数体出发、经过的 if/for/while/with/try "
        "节点数最大为 d，则 D(f) = d。实现上做了两处修正：elif 分支在 LibCST 中表示为 orelse 位置的 If，"
        "与首个 if 同层，不累加；嵌套函数独立计算，不计入外层。",
    )
    H.body(
        doc,
        "参数注解覆盖率是已注解参数与参数总数之比，方法不计 self 与 cls：",
    )
    H.formula(doc, "A = P_annotated / P_total", "4-2")
    H.body(
        doc,
        "异味密度把命中数按规模归一化，便于不同版本比较：",
    )
    H.formula(doc, "S = N_smell / (SLOC / 1000)", "4-3")
    H.body(
        doc,
        "共同修改耦合用两个文件共同出现的次数除以两者各自修改次数的较大值，得到 0 到 1 的置信度：",
    )
    H.formula(doc, "K(A, B) = c(A, B) / max{c(A), c(B)}", "4-4")
    H.body(
        doc,
        "时间等距采样把闭区间 [t0, tn] 均分为 n−1 段，第 i 个取样时刻为：",
    )
    H.formula(doc, "t_i = t_0 + i·Δ，  Δ = (t_n − t_0) / (n − 1)", "4-5")

    H.table(
        doc,
        "表 4-2 指标口径",
        ["符号", "含义", "单位", "说明"],
        [
            ["C(f)", "函数圈复杂度", "—", "基础值 1 加判定点数，嵌套函数不计入"],
            ["D(f)", "函数最大嵌套深度", "层", "elif 不累加，函数本身不计层"],
            ["A", "参数注解覆盖率", "%", "方法不计 self、cls"],
            ["S", "异味密度", "条/千行", "以有效代码行为分母"],
            ["K(A,B)", "耦合置信度", "%", "共同修改次数除以较大者"],
            ["SLOC", "有效代码行", "行", "总行减去空行与纯注释行"],
        ],
        widths=[2.4, 5.4, 2.4, 6.4],
        aligns=["c", "l", "c", "l"],
    )

    H.heading(doc, "4.4 规则设计", 2)
    H.body(
        doc,
        "规则按“触发条件能否用语法树精确表达”分成两类。精确类包括裸 except、可变默认参数、None 比较、"
        "eval 调用、星号导入、超长函数、高复杂度、深嵌套，它们只看局部语法，几乎不产生误报。启发式类"
        "只有两条：未使用导入与 TODO 标记。前者需要跨语句判断名字引用，后者依赖注释文本。",
    )
    H.body(
        doc,
        "每条规则固定包含编号、名称、等级、判定条件与修改建议五部分。等级只用于排序，不参与评分：高等级"
        "指可能引发错误或安全问题，中等级指增加维护成本，低等级与信息级用于提示。规则编号以 PE 开头，"
        "按引入顺序递增，便于在报告与测试中稳定引用。",
    )
    H.table(
        doc,
        "表 4-3 规则清单",
        ["编号", "名称", "等级", "判定条件"],
        [
            ["PE001", "裸 except", "高", "ExceptHandler 的 type 为空"],
            ["PE002", "异常被静默吞掉", "中", "except 分支体只有一条 pass"],
            ["PE003", "可变对象作默认参数", "高", "参数默认值为 list/dict/set 字面量或对应构造函数调用"],
            ["PE004", "用 == 比较 None", "低", "Comparison 的运算符为 == 或 !=，任一操作数为 None"],
            ["PE005", "使用 eval/exec", "高", "调用名为 eval、exec 或 __import__ 的函数"],
            ["PE006", "星号导入", "中", "ImportFrom 的 names 为 ImportStar"],
            ["PE007", "超长函数", "低", "函数体行数大于 60"],
            ["PE008", "圈复杂度过高", "中", "圈复杂度大于 12"],
            ["PE009", "嵌套过深", "中", "最大嵌套深度大于 4"],
            ["PE010", "未使用的导入", "低", "导入绑定的名字在模块内无引用（启发式）"],
            ["PE011", "遗留 TODO/FIXME", "信息", "注释文本包含 TODO 或 FIXME"],
        ],
        widths=[2.0, 4.6, 1.8, 7.6],
        aligns=["c", "l", "c", "l"],
    )

    H.heading(doc, "4.5 关键流程设计", 2)
    H.body(
        doc,
        "历史分析的主流程是一条流水线：先读取标签与首末提交确定区间，再按策略算出取样点，逐个用 git archive "
        "导出源码树，遍历其中的 Python 文件完成解析与计算，最后汇总为版本快照。流程的第二段转入过程数据："
        "解析一次 git log --numstat 的输出，同时得到改动量、文件热度、作者统计与共同修改关系，避免为每种"
        "统计重复调用 Git。",
    )
    H.figure(doc, FIGURES / "pipeline.png", "图 4-2 历史分析主流程", width_cm=14.6)
    H.body(
        doc,
        "导出而不是检出，是这一流程的关键选择。git checkout 会改写工作区，分析中途失败可能留下半切换的"
        "仓库；git archive 只读取对象库，输出到临时目录，失败时删掉临时目录即可。这一做法同时满足了"
        "第 3 章提出的只读性要求。",
    )

    H.heading(doc, "4.6 数据结构设计", 2)
    H.body(
        doc,
        "数据按粒度分三层：函数级、文件级、版本级，另有两个过程结构承载耦合与改动。所有结构都是不可变的"
        "数据载体，字段名与报告表头一一对应，序列化时不需要额外映射。",
    )
    H.table(
        doc,
        "表 4-4 主要数据结构",
        ["结构", "粒度", "关键字段"],
        [
            ["FunctionMetrics", "函数", "名称、限定名、起始行、长度、复杂度、嵌套深度、参数数、已注解参数数、返回值注解、文档字符串"],
            ["FileMetrics", "文件", "路径、总行、有效代码行、空行、注释行、类数、导入数、函数列表"],
            ["Finding", "问题", "规则编号、名称、等级、路径、行号、符号、说明"],
            ["SnapshotMetrics", "版本", "版本、提交、日期、文件数、规模、函数数、平均复杂度、注解覆盖率、异味分布"],
            ["CommitRecord", "提交", "提交号、日期、作者、文件增删行、增删行合计"],
            ["CouplingPair", "文件对", "两个路径、共同修改次数、各自修改次数、置信度"],
        ],
        widths=[3.4, 1.6, 11.0],
        aligns=["l", "c", "l"],
    )

    H.heading(doc, "4.7 本章小结", 2)
    H.body(
        doc,
        "本章给出六层架构与九个模块的划分，定义了五个核心指标和 11 条规则，并说明了“导出而非检出”的"
        "流程选择。设计上刻意保持了两处克制：不引入数据库，中间结果全部走内存；不为规则设置可配置的"
        "权重，避免把解释成本转嫁给使用者。",
    )


def _chapter5(doc) -> None:
    H.heading(doc, "第5章 系统实现", 1)

    H.heading(doc, "5.1 开发环境与依赖", 2)
    H.table(
        doc,
        "表 5-1 开发与运行环境",
        ["项目", "版本或配置"],
        [
            ["操作系统", "Linux 6.6（开发与实验）、Windows 11（交叉验证）"],
            ["Python", "3.12.11"],
            ["LibCST", "1.5.0"],
            ["GitPython", "3.2.1"],
            ["Matplotlib", "3.11.0"],
            ["pytest", "9.2.0"],
            ["Git", "2.34.1"],
            ["代码规模", "11 个模块、1679 行有效代码、116 个函数"],
        ],
        widths=[4.0, 10.0],
        aligns=["l", "l"],
    )
    H.body(
        doc,
        "依赖只有三个运行库。LibCST 负责解析，GitPython 用于读取仓库对象（实际的历史查询仍走 git 命令），"
        "Matplotlib 负责绘图。刻意不引入 pandas 与 jinja2：前者对几千行的结果集属于过度设计，后者会让"
        "报告模板脱离代码，反而不利于复核。",
    )

    H.heading(doc, "5.2 解析与度量实现", 2)
    H.body(
        doc,
        "解析入口接收源码字符串与显示路径，先做一次行数统计，再调用 LibCST。行数统计使用标准库 tokenize，"
        "只把整行都是注释的行算作注释行，这样可以避免把字符串里的井号误判为注释。解析失败时返回已完成"
        "的行数统计与 parsed=False，由上层累计失败数量，不抛出异常。",
    )
    H.body(
        doc,
        "位置信息通过 MetadataWrapper 解析一次，得到节点到代码区间的映射。之后度量器与规则引擎直接查表，"
        "不再各自解析。这里的 unsafe_skip_copy=True 是必要的：默认包装会复制整棵树，复制的节点与原节点"
        "身份不同，位置映射就对不上了。",
    )
    H.code_block(
        doc,
        """
wrapper = MetadataWrapper(module, unsafe_skip_copy=True)
positions = wrapper.resolve(PositionProvider)

function_collector = _FunctionCollector()
wrapper.visit(function_collector)
findings = check_module(module, positions, path, source)
""",
        "代码 5-1 解析一次、复用位置信息",
    )
    H.body(
        doc,
        "圈复杂度的计算用一个独立的访问器，遇到判定节点就加分，遇到函数或类定义直接返回 False 停止下探。"
        "返回 False 是 LibCST 的约定，表示不再访问该节点的子节点，这样嵌套函数的复杂度不会被记到外层。",
    )
    H.code_block(
        doc,
        """
def visit_If(self, node: cst.If) -> bool:
    self.score += 1
    return True

def visit_BooleanOperation(self, node: cst.BooleanOperation) -> bool:
    self.score += 1
    return True

def visit_FunctionDef(self, node: cst.FunctionDef) -> bool:
    return False
""",
        "代码 5-2 复杂度访问器的增量规则",
    )
    H.body(
        doc,
        "嵌套深度不用访问器，而是直接递归遍历子节点。原因是深度需要“向下传递当前层数”，访问者模式的"
        "调用栈不好携带这个状态。实现中对 orelse 位置的 If 单独处理：LibCST 把 elif 表示成 orelse 里的 If，"
        "若按普通复合语句处理，一条五分支的 elif 链会被算成五层嵌套。",
    )
    H.code_block(
        doc,
        """
for child in node.children:
    if isinstance(child, (cst.FunctionDef, cst.ClassDef, cst.Lambda)):
        continue
    if isinstance(node, cst.If) and child is node.orelse:
        best = max(best, _walk_depth(child, depth))      # elif 同层
    elif isinstance(child, NESTING_TYPES):
        best = max(best, _walk_depth(child, depth + 1))
    else:
        best = max(best, _walk_depth(child, depth))
""",
        "代码 5-3 嵌套深度与 elif 处理",
    )
    H.body(
        doc,
        "函数级度量在访问函数定义时一次性算完：位置给出长度，参数列表拆出普通参数、仅位置参数、"
        "关键字参数与两个星号参数，方法再去掉首位的 self 或 cls。参数总数与已注解参数数同时记录，"
        "版本级覆盖率由后者除以前者得到，而不是对文件级比例再求平均，避免小文件权重被放大。",
    )

    H.heading(doc, "5.3 规则引擎实现", 2)
    H.body(
        doc,
        "规则实现集中在一个访问器里，按节点类型分派。以可变默认参数为例，需要判断默认值是不是 list、dict、"
        "set 字面量或对应构造函数的调用。字面量与调用两种写法都要覆盖，因为 dict() 与 {} 在语义上等价，"
        "只在语法上不同。",
    )
    H.code_block(
        doc,
        """
def _is_mutable_literal(node: cst.BaseExpression) -> bool:
    if isinstance(node, (cst.List, cst.Dict, cst.Set,
                         cst.ListComp, cst.DictComp, cst.SetComp)):
        return True
    if isinstance(node, cst.Call) and isinstance(node.func, cst.Name):
        return node.func.value in {"list", "dict", "set", "bytearray"}
    return False
""",
        "代码 5-4 可变默认参数的判定",
    )
    H.body(
        doc,
        "未使用导入是全部规则里唯一需要跨语句判断的一条。实现分两步：先收集导入绑定，把 import a.b 记为 a、"
        "from x import y as z 记为 z；再收集模块内所有 Name 节点的值与行号，以及字符串字面量中出现的标识符"
        "（用于兼容字符串形式的类型注解）。若某个绑定名除导入语句所在行外再无出现，就判为未使用。",
    )
    H.code_block(
        doc,
        """
if not path.endswith("__init__.py") and not usage.dunder_all:
    for name, start, end in usage.imports:
        lines = used_lines.get(name, [])
        if not any(line < start or line > end for line in lines):
            findings.append(_make("PE010", path, start, name, ...))
""",
        "代码 5-5 未使用导入的三条豁免",
    )
    H.body(
        doc,
        "三条豁免来自实测。__init__.py 常以“导入即再导出”的方式组织公共 API，导入本身就是使用；"
        "定义了 __all__ 的模块同理；星号导入无法静态确定绑定了哪些名字，直接跳过。没有这三条时，"
        "click 的一个 __init__.py 就会产生 80 条误报，把整个规则的可信度拉低。",
    )

    H.heading(doc, "5.4 Git 采样实现", 2)
    H.body(
        doc,
        "仓库对象封装了所有 Git 调用，统一用参数数组执行，不拼接命令行字符串。导出快照时调用 "
        "git archive 拿到 tar 字节流，在临时目录解包后遍历，整个过程不触碰原仓库工作区。",
    )
    H.code_block(
        doc,
        """
payload = self._run(["archive", "--format=tar", rev], binary=True)
tempdir = tempfile.mkdtemp(prefix="pyevo_")
with tarfile.open(fileobj=io.BytesIO(payload)) as tar:
    tar.extractall(tempdir, filter="data")
""",
        "代码 5-6 用 git archive 导出历史快照",
    )
    H.body(
        doc,
        "时间等距采样先取首末提交的日期，算出总跨度，再对每个目标时刻执行 rev-list -1 --before 定位提交。"
        "同一提交可能被相邻两个时刻重复选中，用集合去重；去重后标签取提交所在的年月，日期保留完整值。",
    )
    H.code_block(
        doc,
        """
for index in range(count):
    target = start + timedelta(days=round(span * index / max(count - 1, 1)))
    sha = self._run(["rev-list", "-1", f"--before={target.isoformat()}",
                     "HEAD"]).strip()
""",
        "代码 5-7 时间等距采样",
    )
    H.body(
        doc,
        "过程数据只解析一次 git log --numstat 的输出。输出里每个提交以自定义前缀开头，其后是若干行"
        "“增行 删行 路径”。解析器逐行读取，遇到前缀就新建记录，否则累加文件增删行。二进制文件的增删行"
        "显示为短横线，转换整数失败时跳过，不影响同一提交的其他文件。",
    )

    H.heading(doc, "5.5 聚合与耦合统计", 2)
    H.body(
        doc,
        "版本级聚合把全部函数的参数、复杂度、长度放在一起算均值与比例，而不是先按文件求均值再平均。"
        "两种做法在文件规模差异大时结果不同，前者反映“一个函数平均多复杂”，后者受文件粒度影响。"
        "报告采用前者，并在表头写明。",
    )
    H.body(
        doc,
        "耦合统计遍历每个提交的文件集合，对文件数不超过 30 的提交做两两计数，同时累计每个文件的修改次数。"
        "支持度低于 3 的文件对不输出，避免偶然共现占据榜单。置信度在输出时按式（4-4）计算，"
        "这样同一对文件在不同仓库之间也可以比较。",
    )
    H.code_block(
        doc,
        """
for i in range(len(paths)):
    for j in range(i + 1, len(paths)):
        key = (paths[i], paths[j])
        pairs[key] = pairs.get(key, 0) + 1
""",
        "代码 5-8 共同修改计数",
    )

    H.heading(doc, "5.6 报告与图表实现", 2)
    H.body(
        doc,
        "报告分五节：版本概览、注解与文档、代码异味、改动量与协作、观察。每节由 Markdown 表格与图片组成，"
        "表格的列顺序固定，便于横向比较。最后一节的三条观察由数据直接拼接而成，不含模型生成的判断，"
        "避免把解读伪装成事实。",
    )
    H.body(
        doc,
        "图表使用 Matplotlib 的面向对象接口，每个函数新建图形对象并在保存后关闭，不依赖 pyplot 的全局状态，"
        "这样在脚本与测试中反复调用不会互相干扰。中文字体按微软雅黑、黑体、思源黑体的顺序回退，"
        "在 Windows 与 Linux 上都能正确显示中文标签。",
    )
    H.body(
        doc,
        "JSON 明细与报告同源，都是从一个 RepoAnalysis 对象序列化而来。默认只输出汇总字段，加 --details "
        "时附上逐文件度量与全部发现，供二次分析。这样做的好处是仓库级 JSON 保持在几十 KB，"
        "不会因为逐文件明细而膨胀到无法阅读。",
    )

    H.heading(doc, "5.7 命令行与工程化", 2)
    H.body(
        doc,
        "命令行使用 argparse，提供 scan、history、rules 三个子命令。scan 支持 --json、--include-tests、"
        "--limit 与 --top；history 支持 --max-versions、--strategy、--out、--history-limit 与 --details。"
        "参数命名与报告中的术语一致，例如 --strategy time 对应报告里的“按时间等距采样”。",
    )
    H.body(
        doc,
        "工程化方面做了三件事：用 pyproject.toml 声明依赖与入口点，装好后可直接执行 pyevo；"
        "用 pytest 组织 34 个用例，其中涉及 Git 的用例在临时目录现建小仓库，不依赖网络；"
        "用 scripts/run_experiment.py 固化实验参数，克隆、分析、写报告一气呵成。",
    )

    H.heading(doc, "5.8 本章小结", 2)
    H.body(
        doc,
        "本章按“解析—度量—规则—采样—聚合—输出”的顺序说明了关键实现，并给出八段核心代码。实现中"
        "反复出现的约束是“只解析一次、只调用一次 Git”：位置信息复用、numstat 单次解析，都是为了让"
        "几十个版本的分析时间落在可接受范围内。",
    )


def _chapter6(doc) -> None:
    H.heading(doc, "第6章 系统测试", 1)

    H.heading(doc, "6.1 测试方法", 2)
    H.body(
        doc,
        "测试分三层。单元测试针对纯函数与访问器，用手写的小段源码构造输入，断言具体数值，目的是锁住口径；"
        "功能测试按用例跑完整命令，检查输出文件与终端摘要；性能测试测量单文件、目录与整仓库分析的耗时，"
        "确认在真实仓库上可用。三层测试都在同一台机器上执行，环境如表 5-1。",
    )
    H.body(
        doc,
        "测试数据的选择遵循“小而有代表性”。例如嵌套深度的用例同时包含 elif 链、普通嵌套与内嵌函数，"
        "一次覆盖三个容易出错的点；未使用导入的用例同时包含已使用、未使用与 __future__ 三种情况。"
        "涉及 Git 的用例用 fixture 现建仓库，打两个标签，避免依赖外部网络。",
    )

    H.heading(doc, "6.2 单元测试", 2)
    H.body(
        doc,
        "单元测试共 34 个用例，分为三组。执行 pytest 的结果为 34 passed，耗时不到 1 秒。分组情况见表 6-1。",
    )
    H.table(
        doc,
        "表 6-1 单元测试分布",
        ["测试文件", "用例数", "覆盖要点"],
        [
            ["test_metrics.py", "11", "复杂度计数、elif 与内嵌函数的深度处理、方法与注解统计、注释与空行判定、语法错误降级、汇总比例"],
            ["test_rules.py", "14", "11 条规则的正例与反例、__init__.py 与 __future__ 豁免、发现按位置排序、规则编号唯一"],
            ["test_evolution.py", "9", "均匀采样首尾、快照聚合、耦合支持度阈值、大批量提交过滤、文件热度、临时仓库的标签与快照读取"],
        ],
        widths=[3.8, 1.8, 10.4],
        aligns=["l", "c", "l"],
    )
    H.body(
        doc,
        "断言尽量落在具体数字上。例如“基础 1 加 if 1 加 elif 1 加 and 1 加 or 1 等于 5”，而不是只断言"
        "大于 1。这样一旦实现改动导致口径漂移，测试会立刻失败，而不是等到论文数据对不上才发现。",
    )

    H.heading(doc, "6.3 功能测试", 2)
    H.table(
        doc,
        "表 6-2 功能测试用例与结果",
        ["编号", "用例", "输入", "预期", "结果"],
        [
            ["FT1", "扫描单文件", "含 6 类问题的样例文件", "输出 10 条发现，覆盖 PE001 至 PE011 中的 8 条", "通过"],
            ["FT2", "扫描目录", "click 8.5.1 的 src/click", "输出文件数、规模、复杂度与热点文件", "通过"],
            ["FT3", "JSON 输出", "scan --json", "输出合法 JSON，含 files 与 findings", "通过"],
            ["FT4", "按标签采样", "click --strategy tags --max-versions 4", "生成 4 个快照与 6 张图", "通过"],
            ["FT5", "按时间采样", "requests --strategy time --max-versions 14", "生成 13 个快照（去重后），日期递增", "通过"],
            ["FT6", "规则查询", "rules", "打印 11 条规则", "通过"],
            ["FT7", "包含测试目录", "scan --include-tests", "文件数增加，tests 下文件进入统计", "通过"],
            ["FT8", "异常路径", "扫描不存在的路径", "返回码 2，提示“路径不存在”", "通过"],
        ],
        widths=[1.8, 3.0, 5.4, 5.8, 1.8],
        aligns=["c", "l", "l", "l", "c"],
    )

    H.heading(doc, "6.4 性能测试", 2)
    H.body(
        doc,
        "性能测试关注三档规模：单文件、单目录、整仓库多快照。计时包含 Python 解释器启动与 LibCST 导入"
        "时间，因此单文件耗时会明显高于纯计算时间；进程内测量则去掉了这部分开销，用于估算吞吐。",
    )
    H.table(
        doc,
        "表 6-3 性能测试结果",
        ["场景", "规模", "耗时", "说明"],
        [
            ["单文件扫描（进程启动）", "1 个文件、236 行", "1.05 s", "含解释器启动与库导入"],
            ["目录扫描（进程启动）", "requests 源码 20 个文件", "3.25 s", "含启动开销"],
            ["目录扫描（进程启动）", "click 源码 17 个文件", "5.61 s", "文件普遍较大"],
            ["进程内批量解析", "click 8.5.1 共 31 个文件、10225 行", "5.03 s", "约 2000 行/秒"],
            ["整仓库 13 个快照", "requests 6497 个提交区间", "约 40 s", "含 Git 导出与全历史统计"],
        ],
        widths=[5.4, 5.6, 2.4, 4.0],
        aligns=["l", "l", "r", "l"],
    )
    H.body(
        doc,
        "吞吐约每秒 2000 行，对本次实验的仓库规模足够：13 个快照在 40 秒内完成。瓶颈在两处，一是每个函数"
        "都要遍历一次函数体算复杂度与深度，二是未使用导入规则需要遍历整个模块收集名字。若要支持更大的"
        "仓库，可把两趟遍历合并为一次，或对文件级结果做进程池并行。",
    )

    H.heading(doc, "6.5 开发中修复的缺陷", 2)
    H.body(
        doc,
        "测试与实测暴露了三个实质性缺陷，都不是语法错误，而是口径与假设错误。它们的共同点是“结果看起来"
        "合理，实际是错的”，因此只靠冒烟测试发现不了，必须用真实仓库对照。",
    )
    H.table(
        doc,
        "表 6-4 开发中修复的缺陷",
        ["编号", "现象", "根因", "修复"],
        [
            ["D1", "报告抬头的历史区间显示为同一天", "git log --reverse -1 先限制条数再反转，取到的是最新提交", "改用 rev-list --max-parents=0 定位根提交"],
            ["D2", "click 的 __init__.py 产生 80 条未使用导入误报", "把“导入即再导出”的公共 API 当成未使用", "豁免 __init__.py、__all__ 与星号导入，并把字符串注解计入引用"],
            ["D3", "elif 链被判定为 5 层嵌套", "LibCST 把 elif 表示为 orelse 位置的 If，被当作普通嵌套", "在遍历中识别 orelse 的 If，与首个 if 同层处理"],
        ],
        widths=[1.6, 5.4, 6.0, 6.0],
        aligns=["c", "l", "l", "l"],
    )
    H.body(
        doc,
        "三个缺陷都补了回归用例。D3 的用例特意写成三分支 elif，断言深度为 1；D2 的用例分别测 __init__.py、"
        "__future__ 与普通模块三种路径。修复后重新跑全部实验，第 7 章的数据均来自修复后的版本。",
    )

    H.heading(doc, "6.6 本章小结", 2)
    H.body(
        doc,
        "34 个单元测试全部通过，8 个功能用例结果符合预期，性能满足实验规模。三个缺陷的修复过程说明，"
        "静态分析工具的难点不在语法匹配，而在“什么算使用”“什么算一层嵌套”这类口径判断，"
        "这些判断只能靠真实仓库的数据来校准。",
    )
