"""演化分析编排：把 Git 采样、度量、异味、耦合统计组装成一次完整分析。"""

from __future__ import annotations

from datetime import datetime
from typing import Callable, Dict, List, Optional, Sequence

from .metrics import summarize_files
from .miner import (
    CommitRecord,
    RepoMiner,
    TagInfo,
    author_stats,
    co_change_pairs,
    file_churn,
)
from .models import (
    ChangeRecord,
    CouplingPair,
    FileChurn,
    Finding,
    RepoAnalysis,
    SnapshotMetrics,
)

Progress = Optional[Callable[[str], None]]


def _evenly(items: Sequence, count: int) -> List:
    """在序列中均匀抽取 count 个元素，始终包含首尾。"""
    if count <= 0 or len(items) <= count:
        return list(items)
    if count == 1:
        return [items[-1]]
    step = (len(items) - 1) / (count - 1)
    return [items[round(index * step)] for index in range(count)]


def build_snapshot(
    version: str,
    commit: str,
    date: str,
    files: Sequence,
    findings: Sequence[Finding],
    parse_failed: int = 0,
) -> SnapshotMetrics:
    """把文件度量与异味列表汇总为一个版本快照。"""
    summary = summarize_files(files)
    by_rule: Dict[str, int] = {}
    for finding in findings:
        by_rule[finding.rule_id] = by_rule.get(finding.rule_id, 0) + 1
    return SnapshotMetrics(
        version=version,
        commit=commit,
        date=date,
        smell_total=len(findings),
        parse_failed=parse_failed,
        smell_by_rule=by_rule,
        file_metrics=list(files),
        findings=list(findings),
        **summary,
    )


def _change_record(version: str, date: str, records: Sequence[CommitRecord]) -> ChangeRecord:
    files = set()
    authors = set()
    insertions = 0
    deletions = 0
    for record in records:
        insertions += record.insertions
        deletions += record.deletions
        authors.add(record.author)
        for path in record.files:
            if path.endswith(".py"):
                files.add(path)
    return ChangeRecord(
        version=version,
        date=date,
        commits=len(records),
        insertions=insertions,
        deletions=deletions,
        files_changed=len(files),
        authors=len(authors),
    )


def analyze_repo(
    path: str,
    max_versions: int = 14,
    include_tests: bool = False,
    strategy: str = "tags",
    history_limit: int = 0,
    progress: Progress = None,
) -> RepoAnalysis:
    """对仓库按发布标签采样分析，并统计改动量、耦合与文件热度。"""

    def report(message: str) -> None:
        if progress:
            progress(message)

    miner = RepoMiner(path)
    tags = miner.release_tags()
    if not tags:
        raise RuntimeError("仓库没有可用的语义化版本标签")

    if strategy == "time":
        chosen = miner.time_samples(max_versions)
        report(f"按时间等距采样 {len(chosen)} 个快照")
    else:
        chosen = _evenly(tags, max_versions)
        report(f"共 {len(tags)} 个发布标签，采样 {len(chosen)} 个版本")

    analysis = RepoAnalysis(
        repo=path,
        url=miner.remote_url(),
        total_commits=miner.total_commits(),
        total_tags=len(tags),
        strategy=strategy,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )
    first, last = miner.first_last_commit()
    analysis.first_commit = first
    analysis.last_commit = last

    for index, tag in enumerate(chosen, start=1):
        report(f"[{index}/{len(chosen)}] 分析 {tag.name} ({tag.commit})")
        files, findings, failed = miner.analyze_revision(tag.commit, include_tests=include_tests)
        snapshot = build_snapshot(tag.name, tag.commit, tag.date, files, findings, failed)
        analysis.versions.append(snapshot)

    for previous, current in zip(analysis.versions, analysis.versions[1:]):
        records = miner.commits_between(previous.date, current.date)
        analysis.changes.append(_change_record(current.version, current.date, records))

    report("统计全历史耦合与文件热度")
    records = miner.history(max_commits=history_limit)
    for left, right, support, left_count, right_count in co_change_pairs(records, top=15):
        analysis.coupling.append(
            CouplingPair(
                left=left,
                right=right,
                co_changes=support,
                left_changes=left_count,
                right_changes=right_count,
            )
        )
    for path_name, changes, insertions, deletions in file_churn(records, top=15):
        analysis.churn.append(
            FileChurn(path=path_name, changes=changes, insertions=insertions, deletions=deletions)
        )
    for name, commits, lines in author_stats(records, top=10):
        analysis.authors.append({"name": name, "commits": commits, "lines": lines})

    return analysis
