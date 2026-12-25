"""度量计算的单元测试。"""

from __future__ import annotations

import textwrap

import libcst as cst
import pytest

from pyevo.analyzer import analyze_source
from pyevo.metrics import cyclomatic_complexity, max_nesting_depth, summarize_files


def parse_func(source: str) -> cst.FunctionDef:
    module = cst.parse_module(textwrap.dedent(source))
    stmt = module.body[0]
    assert isinstance(stmt, cst.FunctionDef)
    return stmt


def test_complexity_of_straight_line_is_one():
    func = parse_func(
        """
        def f(a):
            return a + 1
        """
    )
    assert cyclomatic_complexity(func.body) == 1


def test_complexity_counts_branches_and_boolean_ops():
    func = parse_func(
        """
        def f(a, b):
            if a and b:
                return 1
            elif a or b:
                return 2
            return 3
        """
    )
    # 基础 1 + if 1 + elif 1 + and 1 + or 1
    assert cyclomatic_complexity(func.body) == 5


def test_nesting_ignores_elif_chain():
    func = parse_func(
        """
        def f(n):
            if n > 3:
                return 3
            elif n > 2:
                return 2
            elif n > 1:
                return 1
            return 0
        """
    )
    assert max_nesting_depth(func.body) == 1


def test_nesting_counts_embedded_statements():
    func = parse_func(
        """
        def f(items):
            for item in items:
                if item:
                    while item:
                        item -= 1
        """
    )
    assert max_nesting_depth(func.body) == 3


def test_nesting_skips_nested_function_scope():
    func = parse_func(
        """
        def outer():
            def inner(x):
                if x:
                    while x:
                        pass
        """
    )
    assert max_nesting_depth(func.body) == 0


def test_function_metrics_exclude_self_and_count_annotations():
    source = textwrap.dedent(
        '''
        class Repo:
            def load(self, path: str, limit: int = 10) -> list:
                """读取文件。"""
                return []
        '''
    )
    result = analyze_source(source, "sample.py")
    assert result.parsed
    func = result.metrics.functions[0]
    assert func.qualname == "Repo.load"
    assert func.is_method
    assert func.params == 2
    assert func.annotated_params == 2
    assert func.annotated_return
    assert func.has_docstring


def test_docstring_without_annotation():
    source = textwrap.dedent(
        '''
        def plain(a, b):
            return a
        '''
    )
    result = analyze_source(source, "plain.py")
    func = result.metrics.functions[0]
    assert func.params == 2
    assert func.annotated_params == 0
    assert not func.annotated_return
    assert not func.has_docstring


def test_line_statistics_ignore_comment_markers_in_strings():
    source = 'URL = "#not-a-comment"\n\n# 真正的注释\nx = 1\n'
    result = analyze_source(source, "lines.py")
    assert result.metrics.loc == 4
    assert result.metrics.blank == 1
    assert result.metrics.comment == 1
    assert result.metrics.sloc == 2


def test_module_docstring_lines():
    source = '"""模块说明\n第二行\n"""\nx = 1\n'
    result = analyze_source(source, "mod.py")
    assert result.metrics.has_module_docstring
    assert result.metrics.docstring_lines == 2


def test_syntax_error_is_reported_not_raised():
    result = analyze_source("def broken(:\n    pass\n", "broken.py")
    assert not result.parsed
    assert result.metrics.loc == 2


def test_summarize_files_aggregates_ratios():
    first = analyze_source("def a(x: int, y) -> None:\n    return None\n", "a.py").metrics
    second = analyze_source("def b(z):\n    return z\n", "b.py").metrics
    summary = summarize_files([first, second])
    assert summary["functions"] == 2
    assert summary["annotation_coverage"] == pytest.approx(1 / 3)
    assert summary["return_annotation_coverage"] == pytest.approx(0.5)
