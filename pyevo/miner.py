"""Git 历史挖掘。

三件事：按版本取出代码快照、统计提交层面的增删行、统计文件共同修改
（耦合）。所有 Git 调用都通过 subprocess 以参数数组方式执行，不拼接
shell 字符串，路径中的空格和中文不会出问题。
"""

from __future__ import annotations

import io
import os
import re
import subprocess
import tarfile
import tempfile
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from .analyzer import DEFAULT_EXCLUDES, analyze_source, read_source
from .models import FileMetrics, Finding

SEMVER = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")


@dataclass
class TagInfo:
    name: str
    commit: str
    date: str

    @property
    def sort_key(self) -> Tuple[int, int, int]:
        match = SEMVER.match(self.name)
        if not match:
            return (-1, -1, -1)
        return tuple(int(part) for part in match.groups())  # type: ignore[return-value]


@dataclass
class CommitRecord:
    sha: str
    date: str
    author: str
    files: Dict[str, Tuple[int, int]] = field(default_factory=dict)
    insertions: int = 0
    deletions: int = 0


class GitError(RuntimeError):
    """Git 命令执行失败。"""


class RepoMiner:
    """对一个本地 Git 仓库做只读的历史查询。"""

    def __init__(self, path: str) -> None:
        self.path = str(Path(path).resolve())
        if not (Path(self.path) / ".git").exists():
            raise GitError(f"{self.path} 不是一个 Git 仓库")
        self._git = self._which_git()

    @staticmethod
    def _which_git() -> str:
        for candidate in ("git", "git.exe"):
            try:
                subprocess.run([candidate, "--version"], capture_output=True, check=True)
                return candidate
            except (OSError, subprocess.CalledProcessError):
                continue
        raise GitError("未找到 git 可执行文件")

    def _run(self, args: Sequence[str], binary: bool = False):
        result = subprocess.run(
            [self._git, "-C", self.path, *args],
            capture_output=True,
            check=False,
        )
        if result.returncode != 0:
            message = result.stderr.decode("utf-8", "replace").strip()
            raise GitError(f"git {' '.join(args)} 失败: {message}")
        return result.stdout if binary else result.stdout.decode("utf-8", "replace")

    # ---------- 仓库元信息 ----------

    def remote_url(self) -> str:
        try:
            return self._run(["config", "--get", "remote.origin.url"]).strip()
        except GitError:
            return ""

    def total_commits(self) -> int:
        output = self._run(["rev-list", "--count", "HEAD"]).strip()
        return int(output or 0)

    def first_last_commit(self) -> Tuple[str, str]:
        roots = self._run(["rev-list", "--max-parents=0", "HEAD"]).split()
        first = ""
        if roots:
            first = self._run(["log", "-1", "--format=%ad", "--date=short", roots[-1]]).strip()
        last = self._run(["log", "-1", "--format=%ad", "--date=short"]).strip()
        return first, last

    def tags(self) -> List[TagInfo]:
        output = self._run(
            [
                "for-each-ref",
                "--sort=creatordate",
                "--format=%(refname:short)\t%(objectname:short)\t%(creatordate:short)",
                "refs/tags",
            ]
        )
        items: List[TagInfo] = []
        for line in output.splitlines():
            parts = line.split("\t")
            if len(parts) != 3:
                continue
            items.append(TagInfo(name=parts[0], commit=parts[1], date=parts[2]))
        return items

    def release_tags(self, only_semver: bool = True) -> List[TagInfo]:
        items = [tag for tag in self.tags() if not only_semver or SEMVER.match(tag.name)]
        items.sort(key=lambda tag: (tag.sort_key, tag.date))
        return [tag for tag in items if tag.sort_key[0] >= 0]

    def time_samples(self, count: int = 12) -> List["TagInfo"]:
        """按时间等距采样：把历史切成 count 段，每段取最后一个提交。

        版本标签取提交所在的年月，日期保留完整的提交日期。与按标签采样
        相比，这种做法不会因为某个版本系列发布密集而在曲线上堆叠。
        """
        first, last = self.first_last_commit()
        if not first or not last or count < 1:
            return []
        start = date.fromisoformat(first)
        end = date.fromisoformat(last)
        span = (end - start).days
        if span <= 0:
            sha = self._run(["rev-list", "-1", "HEAD"]).strip()
            return [TagInfo(name=last[:7], commit=sha, date=last)]
        samples: List[TagInfo] = []
        seen: set = set()
        for index in range(count):
            target = start + timedelta(days=round(span * index / max(count - 1, 1)))
            sha = self._run(["rev-list", "-1", f"--before={target.isoformat()}", "HEAD"]).strip()
            if not sha or sha in seen:
                continue
            seen.add(sha)
            actual = self._run(["log", "-1", "--format=%ad", "--date=short", sha]).strip()
            samples.append(TagInfo(name=actual[:7], commit=sha, date=actual))
        return samples

    # ---------- 代码快照 ----------

    def archive(self, rev: str) -> str:
        """把某个提交导出到临时目录，返回目录路径。"""
        payload = self._run(["archive", "--format=tar", rev], binary=True)
        tempdir = tempfile.mkdtemp(prefix="pyevo_")
        with tarfile.open(fileobj=io.BytesIO(payload)) as tar:
            try:
                tar.extractall(tempdir, filter="data")
            except TypeError:  # Python < 3.12 不支持 filter 参数
                tar.extractall(tempdir)
        return tempdir

    def list_python(self, root: Path, include_tests: bool = False, limit: int = 0) -> List[Path]:
        paths: List[Path] = []
        for current, dirnames, filenames in os.walk(root):
            dirnames[:] = [
                name for name in dirnames if name not in DEFAULT_EXCLUDES and not name.startswith(".")
            ]
            rel = Path(current).relative_to(root).as_posix()
            if not include_tests and rel != "." and rel.split("/")[0] in {"test", "tests"}:
                dirnames[:] = []
                continue
            for filename in sorted(filenames):
                if filename.endswith(".py"):
                    paths.append(Path(current) / filename)
        paths.sort()
        if limit:
            paths = paths[:limit]
        return paths

    def snapshot(self, rev: str, include_tests: bool = False, limit: int = 0) -> List[Path]:
        return self.list_python(Path(self.archive(rev)), include_tests=include_tests, limit=limit)

    def analyze_revision(
        self, rev: str, include_tests: bool = False, limit: int = 0
    ) -> Tuple[List[FileMetrics], List[Finding], int]:
        root = Path(self.archive(rev))
        files: List[FileMetrics] = []
        findings: List[Finding] = []
        failed = 0
        for path in self.list_python(root, include_tests=include_tests, limit=limit):
            relative = path.relative_to(root).as_posix()
            try:
                source = read_source(str(path))
            except (OSError, SyntaxError, UnicodeDecodeError):
                failed += 1
                continue
            result = analyze_source(source, relative)
            files.append(result.metrics)
            findings.extend(result.findings)
            if not result.parsed:
                failed += 1
        return files, findings, failed

    # ---------- 历史统计 ----------

    def history(self, max_commits: int = 0) -> List[CommitRecord]:
        args = ["log", "--pretty=format:__C__%H\t%aI\t%an", "--numstat", "-M"]
        if max_commits:
            args.extend(["-n", str(max_commits)])
        return _parse_numstat_log(self._run(args))

    def commits_between(self, start_date: str, end_date: str, max_commits: int = 0) -> List[CommitRecord]:
        args = [
            "log",
            f"--since={start_date}",
            f"--until={end_date}",
            "--pretty=format:__C__%H\t%aI\t%an",
            "--numstat",
            "-M",
        ]
        if max_commits:
            args.extend(["-n", str(max_commits)])
        return _parse_numstat_log(self._run(args))


def _parse_numstat_log(output: str) -> List[CommitRecord]:
    """解析 `git log --numstat` 的文本输出。"""
    records: List[CommitRecord] = []
    current: Optional[CommitRecord] = None
    for line in output.splitlines():
        if line.startswith("__C__"):
            parts = line[5:].split("\t")
            if len(parts) < 3:
                current = None
                continue
            current = CommitRecord(sha=parts[0][:10], date=parts[1][:10], author=parts[2])
            records.append(current)
            continue
        if current is None or not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) != 3:
            continue
        added, deleted, path = parts
        try:
            added_i = int(added)
            deleted_i = int(deleted)
        except ValueError:
            continue
        current.files[path] = (added_i, deleted_i)
        current.insertions += added_i
        current.deletions += deleted_i
    return records


def co_change_pairs(
    records: Sequence[CommitRecord], top: int = 15, min_support: int = 3
) -> List[Tuple[str, str, int, int, int]]:
    """统计同一提交内共同修改的文件对。

    返回（文件 A, 文件 B, 共同修改次数, A 的修改次数, B 的修改次数），
    按共同修改次数降序。只统计 Python 源码；单次提交改动的文件数超过 30
    时视为批量重构，跳过以避免噪声。
    """
    counts: Dict[str, int] = {}
    pairs: Dict[Tuple[str, str], int] = {}
    for record in records:
        paths = sorted(path for path in record.files if path.endswith(".py"))
        if not paths or len(paths) > 30:
            continue
        for path in paths:
            counts[path] = counts.get(path, 0) + 1
        for i in range(len(paths)):
            for j in range(i + 1, len(paths)):
                key = (paths[i], paths[j])
                pairs[key] = pairs.get(key, 0) + 1

    result = [
        (left, right, support, counts[left], counts[right])
        for (left, right), support in pairs.items()
        if support >= min_support
    ]
    result.sort(key=lambda item: (-item[2], item[0], item[1]))
    return result[:top]


def file_churn(records: Sequence[CommitRecord], top: int = 15) -> List[Tuple[str, int, int, int]]:
    """按文件统计修改次数与增删行。"""
    stats: Dict[str, List[int]] = {}
    for record in records:
        for path, (added, deleted) in record.files.items():
            if not path.endswith(".py"):
                continue
            item = stats.setdefault(path, [0, 0, 0])
            item[0] += 1
            item[1] += added
            item[2] += deleted
    ordered = sorted(stats.items(), key=lambda pair: (-pair[1][0], pair[0]))
    return [(path, value[0], value[1], value[2]) for path, value in ordered[:top]]


def author_stats(records: Sequence[CommitRecord], top: int = 10) -> List[Tuple[str, int, int]]:
    """按作者统计提交次数与增删行合计。"""
    stats: Dict[str, List[int]] = {}
    for record in records:
        item = stats.setdefault(record.author, [0, 0])
        item[0] += 1
        item[1] += record.insertions + record.deletions
    ordered = sorted(stats.items(), key=lambda pair: (-pair[1][0], pair[0]))
    return [(name, value[0], value[1]) for name, value in ordered[:top]]
