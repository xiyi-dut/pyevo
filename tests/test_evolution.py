"""演化聚合与 Git 采样相关测试。

其中涉及 Git 的用例会在临时目录里现建一个小仓库，不依赖外部网络。
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from pyevo.evolution import _evenly, build_snapshot
from pyevo.miner import CommitRecord, RepoMiner, co_change_pairs, file_churn


def test_evenly_keeps_ends_and_count():
    items = list(range(10))
    picked = _evenly(items, 4)
    assert len(picked) == 4
    assert picked[0] == 0
    assert picked[-1] == 9


def test_evenly_returns_all_when_short():
    assert _evenly([1, 2], 5) == [1, 2]


def test_build_snapshot_aggregates_findings_by_rule():
    from pyevo.analyzer import analyze_source

    first = analyze_source("import os\n", "a.py")
    second = analyze_source("import sys\n", "b.py")
    snapshot = build_snapshot(
        "v1", "abc1234", "2024-01-01", [first.metrics, second.metrics], first.findings + second.findings
    )
    assert snapshot.version == "v1"
    assert snapshot.files == 2
    assert snapshot.smell_total == 2
    assert snapshot.smell_by_rule["PE010"] == 2
    assert snapshot.smell_density > 0


def test_co_change_pairs_requires_support():
    records = [
        CommitRecord("a", "2024-01-01", "x", {"a.py": (1, 0), "b.py": (1, 0)}),
        CommitRecord("b", "2024-01-02", "x", {"a.py": (1, 0), "b.py": (1, 0)}),
        CommitRecord("c", "2024-01-03", "x", {"a.py": (1, 0)}),
    ]
    pairs = co_change_pairs(records, top=5, min_support=2)
    assert pairs[0][:3] == ("a.py", "b.py", 2)


def test_co_change_skips_massive_commits():
    huge = {f"f{i}.py": (1, 0) for i in range(40)}
    records = [CommitRecord("a", "2024-01-01", "x", huge)]
    assert co_change_pairs(records, top=5, min_support=1) == []


def test_file_churn_counts_python_only():
    records = [
        CommitRecord("a", "2024-01-01", "x", {"m.py": (3, 1), "README.md": (5, 0)}),
        CommitRecord("b", "2024-01-02", "x", {"m.py": (2, 2)}),
    ]
    churn = file_churn(records, top=5)
    assert churn == [("m.py", 2, 5, 3)]


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


@pytest.fixture()
def tiny_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "demo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "tester@example.com")
    _git(repo, "config", "user.name", "Tester")
    (repo / "pkg").mkdir()
    (repo / "pkg" / "core.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "first")
    _git(repo, "tag", "v0.1.0")

    (repo / "pkg" / "core.py").write_text(
        "def add(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8"
    )
    (repo / "pkg" / "extra.py").write_text("def sub(a, b):\n    return a - b\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "second")
    _git(repo, "tag", "v0.2.0")
    return repo


def test_repo_miner_reads_tags_and_history(tiny_repo: Path):
    miner = RepoMiner(str(tiny_repo))
    tags = miner.release_tags()
    assert [tag.name for tag in tags] == ["v0.1.0", "v0.2.0"]
    assert miner.total_commits() == 2
    history = miner.history()
    assert len(history) == 2
    assert history[0].author == "Tester"


def test_repo_miner_analyzes_revision(tiny_repo: Path):
    miner = RepoMiner(str(tiny_repo))
    files, findings, failed = miner.analyze_revision("v0.1.0")
    assert failed == 0
    assert len(files) == 1
    assert files[0].path == "pkg/core.py"
    func = files[0].functions[0]
    assert (func.name, func.params, func.annotated_params) == ("add", 2, 0)


def test_annotation_coverage_grows_between_revisions(tiny_repo: Path):
    from pyevo.metrics import summarize_files

    miner = RepoMiner(str(tiny_repo))
    first, _, _ = miner.analyze_revision("v0.1.0")
    second, _, _ = miner.analyze_revision("v0.2.0")
    assert summarize_files(first)["annotation_coverage"] == 0.0
    # v0.2.0 新增的 extra.py 没有注解，整体覆盖率是 2/4
    assert summarize_files(second)["annotation_coverage"] == pytest.approx(0.5)
