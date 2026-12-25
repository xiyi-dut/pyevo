"""规则引擎的单元测试。"""

from __future__ import annotations

import textwrap

from pyevo.analyzer import analyze_source
from pyevo.rules import RULES


def findings(source: str, path: str = "sample.py") -> list:
    return analyze_source(textwrap.dedent(source), path).findings


def rule_ids(source: str, path: str = "sample.py") -> set:
    return {item.rule_id for item in findings(source, path)}


def test_rule_ids_are_unique():
    ids = [rule.rule_id for rule in RULES]
    assert len(ids) == len(set(ids))
    assert ids == sorted(ids)


def test_bare_except_and_silent_pass():
    ids = rule_ids(
        """
        def f():
            try:
                pass
            except:
                pass
        """
    )
    assert {"PE001", "PE002"} <= ids


def test_typed_except_is_not_flagged():
    ids = rule_ids(
        """
        def f():
            try:
                pass
            except ValueError as error:
                raise error
        """
    )
    assert "PE001" not in ids
    assert "PE002" not in ids


def test_mutable_default_argument():
    assert "PE003" in rule_ids(
        """
        def f(bucket=[]):
            return bucket
        """
    )
    assert "PE003" in rule_ids(
        """
        def g(mapping=dict()):
            return mapping
        """
    )
    assert "PE003" not in rule_ids(
        """
        def h(bucket=None):
            return bucket
        """
    )


def test_none_comparison_both_directions():
    assert "PE004" in rule_ids("def f(x):\n    return x == None\n")
    assert "PE004" in rule_ids("def f(x):\n    return None != x\n")
    assert "PE004" not in rule_ids("def f(x):\n    return x is None\n")


def test_dangerous_call():
    assert "PE005" in rule_ids("def f(code):\n    exec(code)\n")
    assert "PE005" not in rule_ids("def f(value):\n    return eval_safe(value)\n")


def test_star_import():
    assert "PE006" in rule_ids("from os.path import *\n")


def test_long_function_and_high_complexity():
    body = "\n".join(f"    x{i} = {i}" for i in range(70))
    source = "def long_one():\n" + body + "\n    return x0\n"
    ids = rule_ids(source)
    assert "PE007" in ids


def test_nested_too_deep():
    ids = rule_ids(
        """
        def f(a, b, c, d, e):
            if a:
                for x in b:
                    while c:
                        if d:
                            if e:
                                return 1
        """
    )
    assert "PE009" in ids


def test_unused_import_detected_and_used_import_ignored():
    items = findings("import os\nimport sys\n\nprint(os.sep)\n")
    flagged = {item.symbol for item in items if item.rule_id == "PE010"}
    assert "sys" in flagged
    assert "os" not in flagged


def test_init_module_skips_unused_import_rule():
    ids = rule_ids("from .core import Command\n", path="pkg/__init__.py")
    assert "PE010" not in ids


def test_future_import_is_not_flagged():
    ids = rule_ids("from __future__ import annotations\n")
    assert "PE010" not in ids


def test_todo_comment():
    items = findings("# TODO 补齐测试\ndef f():\n    return 1\n")
    assert any(item.rule_id == "PE011" for item in items)


def test_findings_are_sorted_by_position():
    items = findings(
        """
        import sys

        def f(x):
            return x == None
        """
    )
    lines = [item.line for item in items]
    assert lines == sorted(lines)
