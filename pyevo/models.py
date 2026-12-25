"""数据结构定义。所有度量结果都用 dataclass 承载，便于序列化为 JSON。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class FunctionMetrics:
    """单个函数（含方法）的度量结果。"""

    name: str
    qualname: str
    line: int
    length: int
    complexity: int
    max_nesting: int
    params: int
    annotated_params: int
    annotated_return: bool
    has_docstring: bool
    is_method: bool
    is_public: bool

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "qualname": self.qualname,
            "line": self.line,
            "length": self.length,
            "complexity": self.complexity,
            "max_nesting": self.max_nesting,
            "params": self.params,
            "annotated_params": self.annotated_params,
            "annotated_return": self.annotated_return,
            "has_docstring": self.has_docstring,
            "is_method": self.is_method,
            "is_public": self.is_public,
        }


@dataclass
class FileMetrics:
    """单个 Python 文件的度量结果。"""

    path: str
    loc: int = 0
    sloc: int = 0
    blank: int = 0
    comment: int = 0
    docstring_lines: int = 0
    classes: int = 0
    imports: int = 0
    has_module_docstring: bool = False
    functions: List[FunctionMetrics] = field(default_factory=list)

    @property
    def function_count(self) -> int:
        return len(self.functions)

    @property
    def comment_ratio(self) -> float:
        """注释与文档字符串合计占有效行比例。"""
        total = self.sloc + self.comment + self.docstring_lines
        if total <= 0:
            return 0.0
        return (self.comment + self.docstring_lines) / total

    def to_dict(self) -> Dict[str, Any]:
        return {
            "path": self.path,
            "loc": self.loc,
            "sloc": self.sloc,
            "blank": self.blank,
            "comment": self.comment,
            "docstring_lines": self.docstring_lines,
            "classes": self.classes,
            "imports": self.imports,
            "has_module_docstring": self.has_module_docstring,
            "functions": [f.to_dict() for f in self.functions],
        }


@dataclass
class Finding:
    """一条代码异味检测结果。"""

    rule_id: str
    rule_name: str
    severity: str
    path: str
    line: int
    symbol: str
    message: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "rule_name": self.rule_name,
            "severity": self.severity,
            "path": self.path,
            "line": self.line,
            "symbol": self.symbol,
            "message": self.message,
        }


@dataclass
class SnapshotMetrics:
    """某个提交（或工作区）的整体度量汇总。"""

    version: str
    commit: str
    date: str
    files: int = 0
    loc: int = 0
    sloc: int = 0
    comments: int = 0
    docstring_lines: int = 0
    classes: int = 0
    functions: int = 0
    avg_complexity: float = 0.0
    max_complexity: int = 0
    avg_function_length: float = 0.0
    long_function_ratio: float = 0.0
    deep_nesting_ratio: float = 0.0
    annotation_coverage: float = 0.0
    return_annotation_coverage: float = 0.0
    docstring_coverage: float = 0.0
    comment_ratio: float = 0.0
    smell_total: int = 0
    parse_failed: int = 0
    smell_by_rule: Dict[str, int] = field(default_factory=dict)
    file_metrics: List[FileMetrics] = field(default_factory=list)
    findings: List[Finding] = field(default_factory=list)

    @property
    def kloc(self) -> float:
        return max(self.sloc, 1) / 1000.0

    @property
    def smell_density(self) -> float:
        """每千行有效代码的异味数。"""
        return self.smell_total / self.kloc

    def to_dict(self, include_details: bool = False) -> Dict[str, Any]:
        data: Dict[str, Any] = {
            "version": self.version,
            "commit": self.commit,
            "date": self.date,
            "files": self.files,
            "loc": self.loc,
            "sloc": self.sloc,
            "comments": self.comments,
            "docstring_lines": self.docstring_lines,
            "classes": self.classes,
            "functions": self.functions,
            "avg_complexity": round(self.avg_complexity, 3),
            "max_complexity": self.max_complexity,
            "avg_function_length": round(self.avg_function_length, 3),
            "long_function_ratio": round(self.long_function_ratio, 4),
            "deep_nesting_ratio": round(self.deep_nesting_ratio, 4),
            "annotation_coverage": round(self.annotation_coverage, 4),
            "return_annotation_coverage": round(self.return_annotation_coverage, 4),
            "docstring_coverage": round(self.docstring_coverage, 4),
            "comment_ratio": round(self.comment_ratio, 4),
            "smell_total": self.smell_total,
            "smell_density": round(self.smell_density, 3),
            "parse_failed": self.parse_failed,
            "smell_by_rule": dict(sorted(self.smell_by_rule.items())),
        }
        if include_details:
            data["files_detail"] = [f.to_dict() for f in self.file_metrics]
            data["findings"] = [x.to_dict() for x in self.findings]
        return data


@dataclass
class ChangeRecord:
    """相邻两个采样版本之间的代码变动量。"""

    version: str
    date: str
    commits: int = 0
    insertions: int = 0
    deletions: int = 0
    files_changed: int = 0
    authors: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "date": self.date,
            "commits": self.commits,
            "insertions": self.insertions,
            "deletions": self.deletions,
            "files_changed": self.files_changed,
            "authors": self.authors,
        }


@dataclass
class CouplingPair:
    """两个文件在同一提交中被共同修改的次数。"""

    left: str
    right: str
    co_changes: int
    left_changes: int
    right_changes: int

    @property
    def confidence(self) -> float:
        denom = max(self.left_changes, self.right_changes)
        return self.co_changes / denom if denom else 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "left": self.left,
            "right": self.right,
            "co_changes": self.co_changes,
            "left_changes": self.left_changes,
            "right_changes": self.right_changes,
            "confidence": round(self.confidence, 4),
        }


@dataclass
class FileChurn:
    """单个文件的历史改动次数。"""

    path: str
    changes: int
    insertions: int
    deletions: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "path": self.path,
            "changes": self.changes,
            "insertions": self.insertions,
            "deletions": self.deletions,
        }


@dataclass
class RepoAnalysis:
    """一次完整的仓库演化分析结果。"""

    repo: str
    url: str = ""
    first_commit: str = ""
    last_commit: str = ""
    total_commits: int = 0
    total_tags: int = 0
    strategy: str = "tags"
    versions: List[SnapshotMetrics] = field(default_factory=list)
    changes: List[ChangeRecord] = field(default_factory=list)
    coupling: List[CouplingPair] = field(default_factory=list)
    churn: List[FileChurn] = field(default_factory=list)
    authors: List[Dict[str, Any]] = field(default_factory=list)
    generated_at: str = ""

    def to_dict(self, include_details: bool = False) -> Dict[str, Any]:
        return {
            "repo": self.repo,
            "url": self.url,
            "first_commit": self.first_commit,
            "last_commit": self.last_commit,
            "total_commits": self.total_commits,
            "total_tags": self.total_tags,
            "strategy": self.strategy,
            "generated_at": self.generated_at,
            "versions": [v.to_dict(include_details) for v in self.versions],
            "changes": [c.to_dict() for c in self.changes],
            "coupling": [c.to_dict() for c in self.coupling],
            "churn": [c.to_dict() for c in self.churn],
            "authors": self.authors,
        }

    def version(self, name: str) -> Optional[SnapshotMetrics]:
        for item in self.versions:
            if item.version == name:
                return item
        return None
