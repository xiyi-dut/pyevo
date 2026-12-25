"""一键复现论文中的实证分析。

脚本会：
1. 把 psf/requests 与 pallets/click 克隆到 .work/repos（已存在则复用）；
2. 按时间等距采样 14 个快照，计算度量、异味与耦合；
3. 把报告写入 reports/<仓库名>/。

用法：
    python scripts/run_experiment.py [--versions 14]
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPOS = {
    "requests": "https://github.com/psf/requests.git",
    "click": "https://github.com/pallets/click.git",
}
WORK = ROOT / ".work" / "repos"


def ensure_repo(name: str, url: str) -> Path:
    target = WORK / name
    if (target / ".git").exists():
        print(f"[skip] {name} 已存在")
        return target
    WORK.mkdir(parents=True, exist_ok=True)
    print(f"[clone] {url}")
    subprocess.run(["git", "clone", "--quiet", url, str(target)], check=True)
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="复现 PyEvo 实证分析")
    parser.add_argument("--versions", type=int, default=14, help="采样快照数")
    args = parser.parse_args()

    for name, url in REPOS.items():
        path = ensure_repo(name, url)
        out = ROOT / "reports" / name
        print(f"[analyze] {name} -> {out}")
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pyevo",
                "history",
                str(path),
                "--max-versions",
                str(args.versions),
                "--strategy",
                "time",
                "--out",
                str(out),
            ],
            cwd=ROOT,
            check=True,
        )
    print("完成，报告位于 reports/ 目录。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
