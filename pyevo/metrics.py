"""基于 LibCST 的度量计算。

本模块不依赖 Git，只关心"给定一份源码，它的结构长什么样"。所有度量
都在具体语法树（CST）上进行，因此注释、空行、字符串拼接方式等信息都能
原样保留，不会像 AST 那样在解析阶段被丢弃。
"""

from __future__ import annotations

import io
import tokenize
from typing import List, Optional, Sequence, Tuple

import libcst as cst
from libcst.metadata import PositionProvider

from .models import FileMetrics, FunctionMetrics

# 会引入分支或缩进层级的复合语句。elif 分支在 CST 中表现为嵌套的 If，
# 计算嵌套深度时单独处理，避免把一条长 elif 链误判为深层嵌套。
NESTING_TYPES: Tuple[type, ...] = (cst.If, cst.For, cst.While, cst.With, cst.Try)


class _ComplexityVisitor(cst.CSTVisitor):
    """计算 McCabe 圈复杂度的增量部分。

    约定与 radon 保持一致：函数基础复杂度为 1，每个 if/elif、for、while、
    except、assert、三元表达式各加 1，每个 and/or 运算加 1，推导式的
    for 与 if 各加 1。嵌套函数体不计入外层函数，避免重复统计。
    """

    def __init__(self) -> None:
        self.score = 0

    def visit_If(self, node: cst.If) -> bool:
        self.score += 1
        return True

    def visit_IfExp(self, node: cst.IfExp) -> bool:
        self.score += 1
        return True

    def visit_For(self, node: cst.For) -> bool:
        self.score += 1
        return True

    def visit_While(self, node: cst.While) -> bool:
        self.score += 1
        return True

    def visit_ExceptHandler(self, node: cst.ExceptHandler) -> bool:
        self.score += 1
        return True

    def visit_BooleanOperation(self, node: cst.BooleanOperation) -> bool:
        self.score += 1
        return True

    def visit_Assert(self, node: cst.Assert) -> bool:
        self.score += 1
        return True

    def visit_CompFor(self, node: cst.CompFor) -> bool:
        self.score += 1
        return True

    def visit_CompIf(self, node: cst.CompIf) -> bool:
        self.score += 1
        return True

    def visit_FunctionDef(self, node: cst.FunctionDef) -> bool:
        return False

    def visit_ClassDef(self, node: cst.ClassDef) -> bool:
        return False

    def visit_Lambda(self, node: cst.Lambda) -> bool:
        return False


def cyclomatic_complexity(node: cst.CSTNode) -> int:
    """返回节点（通常是函数体）的圈复杂度。"""
    visitor = _ComplexityVisitor()
    node.visit(visitor)
    return 1 + visitor.score


def _walk_depth(node: cst.CSTNode, depth: int) -> int:
    """递归计算最大嵌套深度；elif 链不累加层级，嵌套作用域不计入外层。"""
    best = depth
    for child in node.children:
        if isinstance(child, (cst.FunctionDef, cst.ClassDef, cst.Lambda)):
            continue
        if isinstance(node, cst.If) and child is node.orelse:
            # LibCST 把 elif 表示成 orelse 位置的 If，与首个 if 同层
            best = max(best, _walk_depth(child, depth))
        elif isinstance(child, NESTING_TYPES):
            best = max(best, _walk_depth(child, depth + 1))
        else:
            best = max(best, _walk_depth(child, depth))
    return best


def max_nesting_depth(node: cst.CSTNode) -> int:
    """函数体内最深的复合语句层数，函数本身不计层。"""
    return _walk_depth(node, 0)


def _first_statement(body) -> Optional[cst.CSTNode]:
    if isinstance(body, cst.IndentedBlock):
        return body.body[0] if body.body else None
    if isinstance(body, cst.SimpleStatementSuite):
        return body.body[0] if body.body else None
    if isinstance(body, (tuple, list)):
        return body[0] if body else None
    return None


def docstring_node(body: cst.CSTNode) -> Optional[cst.SimpleString]:
    """取出函数/模块/类首条语句中的文档字符串节点。"""
    stmt = _first_statement(body)
    if isinstance(stmt, cst.SimpleStatementLine) and len(stmt.body) == 1:
        expr = stmt.body[0]
        if isinstance(expr, cst.Expr) and isinstance(expr.value, cst.SimpleString):
            return expr.value
    return None


def _param_list(params: cst.Parameters) -> List[cst.Param]:
    items: List[cst.Param] = []
    items.extend(params.posonly_params)
    items.extend(params.params)
    if isinstance(params.star_arg, cst.Param):
        items.append(params.star_arg)
    items.extend(params.kwonly_params)
    if isinstance(params.star_kwarg, cst.Param):
        items.append(params.star_kwarg)
    return items


class _FunctionCollector(cst.CSTVisitor):
    """遍历模块，收集每个函数/方法的度量。"""

    METADATA_DEPENDENCIES = (PositionProvider,)

    def __init__(self) -> None:
        super().__init__()
        self.functions: List[FunctionMetrics] = []
        self._class_stack: List[str] = []
        self._func_stack: List[str] = []

    def visit_ClassDef(self, node: cst.ClassDef) -> bool:
        self._class_stack.append(node.name.value)
        return True

    def leave_ClassDef(self, original_node: cst.ClassDef) -> None:
        self._class_stack.pop()

    def visit_FunctionDef(self, node: cst.FunctionDef) -> bool:
        position = self.get_metadata(PositionProvider, node)
        qualname = ".".join(self._class_stack + self._func_stack + [node.name.value])
        is_method = bool(self._class_stack) and not self._func_stack

        params = _param_list(node.params)
        if is_method and params and params[0].name.value in ("self", "cls"):
            params = params[1:]
        annotated = sum(1 for p in params if p.annotation is not None)

        self.functions.append(
            FunctionMetrics(
                name=node.name.value,
                qualname=qualname,
                line=position.start.line,
                length=position.end.line - position.start.line + 1,
                complexity=cyclomatic_complexity(node.body),
                max_nesting=max_nesting_depth(node.body),
                params=len(params),
                annotated_params=annotated,
                annotated_return=node.returns is not None,
                has_docstring=docstring_node(node.body) is not None,
                is_method=is_method,
                is_public=not node.name.value.startswith("_"),
            )
        )

        self._func_stack.append(node.name.value)
        return True

    def leave_FunctionDef(self, original_node: cst.FunctionDef) -> None:
        self._func_stack.pop()


class _ModuleCollector(cst.CSTVisitor):
    """收集模块级结构信息：类数量、import 数量、模块文档字符串。"""

    def __init__(self) -> None:
        super().__init__()
        self.classes = 0
        self.imports = 0
        self.has_docstring = False
        self.docstring_lines = 0

    def visit_ClassDef(self, node: cst.ClassDef) -> bool:
        self.classes += 1
        return True

    def visit_Import(self, node: cst.Import) -> bool:
        self.imports += 1
        return False

    def visit_ImportFrom(self, node: cst.ImportFrom) -> bool:
        self.imports += 1
        return False

    def visit_Module(self, node: cst.Module) -> bool:
        string = docstring_node(node.body)
        if string is not None:
            self.has_docstring = True
            raw = string.evaluated_value or ""
            self.docstring_lines = max(len(raw.splitlines()), 1)
        return True


def token_stats(source: str) -> Tuple[int, int]:
    """返回（空行数，纯注释行数）。用 tokenize 避免把字符串里的 # 当注释。"""
    lines = source.splitlines()
    blank = sum(1 for line in lines if not line.strip())
    pure_comment = 0
    try:
        tokens = tokenize.generate_tokens(io.StringIO(source).readline)
        for token in tokens:
            if token.type == tokenize.COMMENT:
                row = token.start[0]
                if 0 < row <= len(lines) and lines[row - 1].strip().startswith("#"):
                    pure_comment += 1
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return blank, 0
    return blank, pure_comment


def summarize_files(files: Sequence[FileMetrics]) -> dict:
    """把一组文件度量汇总成版本级指标。"""
    functions = [f for item in files for f in item.functions]
    total_params = sum(f.params for f in functions)
    annotated_params = sum(f.annotated_params for f in functions)
    total_sloc = sum(item.sloc for item in files)
    total_comment = sum(item.comment for item in files)
    total_doc = sum(item.docstring_lines for item in files)

    def _ratio(part: int, whole: int) -> float:
        return part / whole if whole else 0.0

    return {
        "files": len(files),
        "loc": sum(item.loc for item in files),
        "sloc": total_sloc,
        "comments": total_comment,
        "docstring_lines": total_doc,
        "classes": sum(item.classes for item in files),
        "functions": len(functions),
        "avg_complexity": (
            sum(f.complexity for f in functions) / len(functions) if functions else 0.0
        ),
        "max_complexity": max((f.complexity for f in functions), default=0),
        "avg_function_length": (
            sum(f.length for f in functions) / len(functions) if functions else 0.0
        ),
        "long_function_ratio": _ratio(
            sum(1 for f in functions if f.length > 60), len(functions)
        ),
        "deep_nesting_ratio": _ratio(
            sum(1 for f in functions if f.max_nesting > 4), len(functions)
        ),
        "annotation_coverage": _ratio(annotated_params, total_params),
        "return_annotation_coverage": _ratio(
            sum(1 for f in functions if f.annotated_return), len(functions)
        ),
        "docstring_coverage": _ratio(
            sum(1 for f in functions if f.has_docstring), len(functions)
        ),
        "comment_ratio": _ratio(
            total_comment + total_doc, total_sloc + total_comment + total_doc
        ),
    }
