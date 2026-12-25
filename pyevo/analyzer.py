"""分析入口：把一个文件或一棵目录树变成（度量, 异味）二元组。

解析只做一次：先构造 MetadataWrapper，解析出全量位置信息，再分别交给
度量器和规则引擎使用，避免同一份源码被 LibCST 解析两次。
"""

from __future__ import annotations

import os
import tokenize
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

import libcst as cst
from libcst.metadata import MetadataWrapper, PositionProvider

from .metrics import _FunctionCollector, _ModuleCollector, token_stats
from .models import FileMetrics, Finding
from .rules import check_module

DEFAULT_EXCLUDES = {
    ".git",
    ".hg",
    ".tox",
    ".nox",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "build",
    "dist",
    "node_modules",
    ".mypy_cache",
    ".pytest_cache",
    "site-packages",
    ".eggs",
    "docs",
    "doc",
}


@dataclass
class FileResult:
    metrics: FileMetrics
    findings: List[Finding] = field(default_factory=list)
    parsed: bool = True


def read_source(path: str) -> str:
    """按 PEP 263 声明的编码读取源码，避免历史文件因编码不同而读坏。"""
    with tokenize.open(path) as handle:
        return handle.read()


def analyze_source(source: str, path: str) -> FileResult:
    """解析并分析一份源码。"""
    loc = len(source.splitlines())
    blank, pure_comment = token_stats(source)
    metrics = FileMetrics(
        path=path,
        loc=loc,
        blank=blank,
        comment=pure_comment,
        sloc=max(loc - blank - pure_comment, 0),
    )

    try:
        module = cst.parse_module(source)
    except Exception:
        return FileResult(metrics=metrics, findings=[], parsed=False)

    wrapper = MetadataWrapper(module, unsafe_skip_copy=True)
    positions = wrapper.resolve(PositionProvider)

    function_collector = _FunctionCollector()
    wrapper.visit(function_collector)
    module_collector = _ModuleCollector()
    wrapper.visit(module_collector)

    metrics.functions = function_collector.functions
    metrics.classes = module_collector.classes
    metrics.imports = module_collector.imports
    metrics.has_module_docstring = module_collector.has_docstring
    metrics.docstring_lines = module_collector.docstring_lines

    findings = check_module(module, positions, path, source)
    return FileResult(metrics=metrics, findings=findings, parsed=True)


def analyze_file(path: str, display_path: Optional[str] = None) -> FileResult:
    source = read_source(path)
    return analyze_source(source, display_path or str(path))


def iter_python_files(root: str, include_tests: bool = False) -> List[str]:
    """递归列出目录下的 Python 文件，跳过虚拟环境、构建产物等目录。"""
    results: List[str] = []
    root_path = Path(root)
    for current, dirnames, filenames in os.walk(root_path):
        dirnames[:] = [
            name for name in dirnames if name not in DEFAULT_EXCLUDES and not name.startswith(".")
        ]
        rel_dir = Path(current).relative_to(root_path).as_posix()
        if not include_tests and rel_dir != "." and rel_dir.split("/")[0] in {"test", "tests"}:
            dirnames[:] = []
            continue
        for filename in sorted(filenames):
            if filename.endswith(".py"):
                results.append(str(Path(current) / filename))
    return sorted(results)


def analyze_tree(
    root: str, include_tests: bool = False, limit: int = 0
) -> Tuple[List[FileMetrics], List[Finding], int]:
    """分析一棵目录树，返回（文件度量列表, 全部异味, 无法解析的文件数）。

    limit > 0 时只分析前 limit 个文件，用于快速抽样。
    """
    paths = iter_python_files(root, include_tests=include_tests)
    if limit:
        paths = paths[:limit]

    root_path = Path(root)
    files: List[FileMetrics] = []
    findings: List[Finding] = []
    failed = 0

    for full_path in paths:
        try:
            source = read_source(full_path)
        except (OSError, SyntaxError, UnicodeDecodeError):
            failed += 1
            continue
        relative = Path(full_path).relative_to(root_path).as_posix()
        result = analyze_source(source, relative)
        files.append(result.metrics)
        findings.extend(result.findings)
        if not result.parsed:
            failed += 1

    return files, findings, failed
