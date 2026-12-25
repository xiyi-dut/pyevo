"""代码异味规则引擎。

每条规则都是一个独立的检测函数，统一通过 LibCST 语法树定位问题节点，
并把命中位置（文件、行号）写进 Finding。规则之间互不依赖，方便单独
测试和关闭。
"""

from __future__ import annotations

import io
import re
import tokenize
from dataclasses import dataclass
from typing import Dict, List, Mapping, Optional, Tuple

import libcst as cst
from libcst.metadata import CodeRange

from .metrics import cyclomatic_complexity, max_nesting_depth
from .models import Finding


@dataclass(frozen=True)
class Rule:
    """规则的元信息，CLI 中的 rules 子命令直接输出这张表。"""

    rule_id: str
    name: str
    severity: str
    description: str
    suggestion: str


RULES: Tuple[Rule, ...] = (
    Rule("PE001", "裸 except", "高", "使用 `except:` 捕获所有异常，会吞掉 KeyboardInterrupt 与 SystemExit。", "改写为 `except Exception:` 或指定具体异常类型。"),
    Rule("PE002", "异常被静默吞掉", "中", "except 分支只有 pass，出错时没有任何可观测信息。", "记录日志、重新抛出或返回明确的错误值。"),
    Rule("PE003", "可变对象作默认参数", "高", "list/dict/set 等可变默认值在函数定义时创建一次，多次调用会共享同一对象。", "改用 None 作为默认值，在函数体内创建新对象。"),
    Rule("PE004", "用 == 比较 None", "低", "`x == None` 依赖 __eq__ 的实现，语义上不如 `is None` 明确。", "改写为 `x is None` 或 `x is not None`。"),
    Rule("PE005", "使用 eval/exec", "高", "直接执行字符串形式的代码，输入不可信时存在代码注入风险。", "改用 ast.literal_eval 或显式解析。"),
    Rule("PE006", "星号导入", "中", "`from x import *` 污染命名空间，阅读时无法判断名字来源。", "改为显式导入需要的名字。"),
    Rule("PE007", "超长函数", "低", "函数体超过 60 行，职责可能过多。", "按职责拆分为多个小函数。"),
    Rule("PE008", "圈复杂度过高", "中", "函数圈复杂度超过 12，分支组合过多，测试覆盖成本高。", "提取条件判断、使用查表或多态替代分支。"),
    Rule("PE009", "嵌套过深", "中", "复合语句嵌套超过 4 层，控制流难以跟踪。", "提前 return 或抽取内层逻辑。"),
    Rule("PE010", "未使用的导入", "低", "导入的名字在模块内没有被引用（启发式检测）。", "删除该导入，或用 noqa 注明原因。"),
    Rule("PE011", "遗留 TODO/FIXME", "信息", "注释中保留了 TODO/FIXME 标记。", "登记为 issue 或尽快处理。"),
)

RULE_INDEX: Dict[str, Rule] = {rule.rule_id: rule for rule in RULES}

LONG_FUNCTION_LINES = 60
HIGH_COMPLEXITY = 12
DEEP_NESTING = 4
MUTABLE_FACTORIES = {"list", "dict", "set", "bytearray"}
DANGEROUS_CALLS = {"eval", "exec", "__import__"}


def _make(rule_id: str, path: str, line: int, symbol: str, message: str) -> Finding:
    rule = RULE_INDEX[rule_id]
    return Finding(
        rule_id=rule.rule_id,
        rule_name=rule.name,
        severity=rule.severity,
        path=path,
        line=line,
        symbol=symbol,
        message=message,
    )


def _is_mutable_literal(node: cst.BaseExpression) -> bool:
    if isinstance(node, (cst.List, cst.Dict, cst.Set, cst.ListComp, cst.DictComp, cst.SetComp)):
        return True
    if isinstance(node, cst.Call) and isinstance(node.func, cst.Name):
        return node.func.value in MUTABLE_FACTORIES
    return False


def _iter_params(params: cst.Parameters) -> List[cst.Param]:
    items: List[cst.Param] = list(params.posonly_params) + list(params.params)
    if isinstance(params.star_arg, cst.Param):
        items.append(params.star_arg)
    items.extend(params.kwonly_params)
    if isinstance(params.star_kwarg, cst.Param):
        items.append(params.star_kwarg)
    return items


def _binding_name(alias: cst.ImportAlias) -> Optional[str]:
    if alias.asname is not None:
        return alias.asname.name.value
    name = alias.name
    if isinstance(name, cst.Name):
        return name.value
    if isinstance(name, cst.Attribute):
        current: cst.BaseExpression = name
        while isinstance(current, cst.Attribute):
            current = current.value
        if isinstance(current, cst.Name):
            return current.value
    return None


class _StmtVisitor(cst.CSTVisitor):
    """单个文件内的语法规则检测。"""

    def __init__(self, path: str, positions: Mapping[cst.CSTNode, CodeRange]) -> None:
        super().__init__()
        self.path = path
        self.positions = positions
        self.findings: List[Finding] = []

    def _pos(self, node: cst.CSTNode) -> CodeRange:
        return self.positions[node]

    def visit_ExceptHandler(self, node: cst.ExceptHandler) -> bool:
        pos = self._pos(node)
        if node.type is None:
            self.findings.append(
                _make("PE001", self.path, pos.start.line, "except", "捕获全部异常的裸 except")
            )
        body = node.body
        statements = (
            body.body if isinstance(body, (cst.IndentedBlock, cst.SimpleStatementSuite)) else ()
        )
        if len(statements) == 1:
            only = statements[0]
            if isinstance(only, cst.SimpleStatementLine) and len(only.body) == 1:
                if isinstance(only.body[0], cst.Pass):
                    self.findings.append(
                        _make("PE002", self.path, pos.start.line, "except", "异常处理分支只有 pass")
                    )
        return True

    def visit_FunctionDef(self, node: cst.FunctionDef) -> bool:
        pos = self._pos(node)
        line = pos.start.line
        name = node.name.value

        for param in _iter_params(node.params):
            default = param.default
            if isinstance(default, cst.BaseExpression) and _is_mutable_literal(default):
                self.findings.append(
                    _make("PE003", self.path, line, name, f"参数 {param.name.value} 使用可变默认值")
                )

        length = pos.end.line - pos.start.line + 1
        if length > LONG_FUNCTION_LINES:
            self.findings.append(_make("PE007", self.path, line, name, f"函数体 {length} 行"))

        complexity = cyclomatic_complexity(node.body)
        if complexity > HIGH_COMPLEXITY:
            self.findings.append(_make("PE008", self.path, line, name, f"圈复杂度 {complexity}"))

        depth = max_nesting_depth(node.body)
        if depth > DEEP_NESTING:
            self.findings.append(_make("PE009", self.path, line, name, f"最大嵌套 {depth} 层"))
        return True

    def visit_Comparison(self, node: cst.Comparison) -> bool:
        pos = self._pos(node)
        for target in node.comparisons:
            if not isinstance(target.operator, (cst.Equal, cst.NotEqual)):
                continue
            comparator = target.comparator
            if isinstance(comparator, cst.Name) and comparator.value == "None":
                self.findings.append(
                    _make("PE004", self.path, pos.start.line, "None", "与 None 做相等比较")
                )
                break
            if isinstance(node.left, cst.Name) and node.left.value == "None":
                self.findings.append(
                    _make("PE004", self.path, pos.start.line, "None", "与 None 做相等比较")
                )
                break
        return True

    def visit_Call(self, node: cst.Call) -> bool:
        if isinstance(node.func, cst.Name) and node.func.value in DANGEROUS_CALLS:
            pos = self._pos(node)
            self.findings.append(
                _make("PE005", self.path, pos.start.line, node.func.value, f"调用了 {node.func.value}()")
            )
        return True

    def visit_ImportFrom(self, node: cst.ImportFrom) -> bool:
        if isinstance(node.names, cst.ImportStar):
            pos = self._pos(node)
            self.findings.append(_make("PE006", self.path, pos.start.line, "import *", "使用星号导入"))
            return False
        return True


class _ImportUsageVisitor(cst.CSTVisitor):
    """收集导入绑定与名字引用，用于启发式检测未使用导入。"""

    def __init__(self, positions: Mapping[cst.CSTNode, CodeRange]) -> None:
        super().__init__()
        self.positions = positions
        self.imports: List[Tuple[str, int, int]] = []  # (绑定名, 起始行, 结束行)
        self.used: List[Tuple[str, int]] = []
        self.star_import = False
        self.dunder_all = False

    def visit_Import(self, node: cst.Import) -> bool:
        pos = self.positions[node]
        for alias in node.names:
            bound = _binding_name(alias)
            if bound:
                self.imports.append((bound, pos.start.line, pos.end.line))
        return False

    def visit_ImportFrom(self, node: cst.ImportFrom) -> bool:
        pos = self.positions[node]
        if isinstance(node.names, cst.ImportStar):
            self.star_import = True
            return False
        if isinstance(node.module, cst.Name) and node.module.value == "__future__":
            return False
        for alias in node.names:
            bound = _binding_name(alias)
            if bound:
                self.imports.append((bound, pos.start.line, pos.end.line))
        return False

    def visit_Assign(self, node: cst.Assign) -> bool:
        for target in node.targets:
            if isinstance(target.target, cst.Name) and target.target.value == "__all__":
                self.dunder_all = True
        return True

    def visit_Name(self, node: cst.Name) -> bool:
        pos = self.positions[node]
        self.used.append((node.value, pos.start.line))
        return True

    def visit_SimpleString(self, node: cst.SimpleString) -> bool:
        # 字符串形式的类型注解（如 "Path"）同样算作对导入名的引用
        pos = self.positions[node]
        for word in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", node.value):
            self.used.append((word, pos.start.line))
        return False


def _scan_comments(source: str, path: str) -> List[Finding]:
    findings: List[Finding] = []
    try:
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            if token.type != tokenize.COMMENT:
                continue
            text = token.string
            if "TODO" in text or "FIXME" in text:
                findings.append(
                    _make("PE011", path, token.start[0], "comment", text.strip("# ").strip()[:60])
                )
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    return findings


def check_module(
    module: cst.Module,
    positions: Mapping[cst.CSTNode, CodeRange],
    path: str,
    source: str,
) -> List[Finding]:
    """对已解析的模块执行全部语法类规则。"""
    visitor = _StmtVisitor(path, positions)
    module.visit(visitor)
    findings = list(visitor.findings)

    usage = _ImportUsageVisitor(positions)
    module.visit(usage)
    # __init__.py 常以"导入即再导出"的方式暴露公共 API，跳过未使用导入检查
    if not usage.star_import and not usage.dunder_all and not path.endswith("__init__.py"):
        used_lines: Dict[str, List[int]] = {}
        for name, line in usage.used:
            used_lines.setdefault(name, []).append(line)
        for name, start, end in usage.imports:
            lines = used_lines.get(name, [])
            if not any(line < start or line > end for line in lines):
                findings.append(_make("PE010", path, start, name, f"导入的 {name} 未被引用"))

    findings.extend(_scan_comments(source, path))
    findings.sort(key=lambda f: (f.line, f.rule_id))
    return findings
