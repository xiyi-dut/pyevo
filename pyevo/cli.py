"""命令行入口。

三个子命令：scan 单次扫描、history 历史演化分析、rules 查看规则表。
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from . import __version__
from .analyzer import analyze_source, analyze_tree, read_source
from .evolution import analyze_repo
from .report import export
from .rules import RULES


def _print_file_summary(files, findings) -> None:
    functions = [f for item in files for f in item.functions]
    sloc = sum(item.sloc for item in files)
    print(f"文件数      : {len(files)}")
    print(f"有效代码行  : {sloc}")
    print(f"函数/方法数 : {len(functions)}")
    if functions:
        avg = sum(f.complexity for f in functions) / len(functions)
        print(f"平均复杂度  : {avg:.2f}")
        print(f"最大复杂度  : {max(f.complexity for f in functions)}")
    total_params = sum(f.params for f in functions)
    annotated = sum(f.annotated_params for f in functions)
    if total_params:
        print(f"参数注解覆盖: {annotated / total_params * 100:.1f}%")
    print(f"异味命中    : {len(findings)}")


def cmd_scan(args: argparse.Namespace) -> int:
    target = Path(args.target)
    if not target.exists():
        print(f"路径不存在: {target}", file=sys.stderr)
        return 2

    if target.is_file():
        result = analyze_source(read_source(str(target)), target.name)
        files = [result.metrics]
        findings = result.findings
        failed = 0 if result.parsed else 1
    else:
        files, findings, failed = analyze_tree(
            str(target), include_tests=args.include_tests, limit=args.limit
        )

    if args.json:
        payload = {
            "files": [item.to_dict() for item in files],
            "findings": [item.to_dict() for item in findings],
            "parse_failed": failed,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(f"扫描目标: {target}")
    _print_file_summary(files, findings)
    if failed:
        print(f"无法解析  : {failed}")

    if findings:
        counter = Counter(item.rule_id for item in findings)
        print("\n规则命中分布:")
        for rule in RULES:
            if rule.rule_id in counter:
                print(f"  {rule.rule_id} {rule.name:<16} {counter[rule.rule_id]:>4} 次")

        print(f"\n异味最集中的文件（前{args.top}）:")
        per_file = Counter(item.path for item in findings)
        for path, count in per_file.most_common(args.top):
            print(f"  {count:>4} 次  {path}")

        print(f"\n部分明细（前{args.top * 3} 条）:")
        for item in findings[: args.top * 3]:
            print(f"  {item.path}:{item.line} [{item.rule_id}] {item.rule_name} - {item.symbol}")
    return 0


def cmd_history(args: argparse.Namespace) -> int:
    def progress(message: str) -> None:
        print(message, flush=True)

    try:
        analysis = analyze_repo(
            args.repo,
            max_versions=args.max_versions,
            include_tests=args.include_tests,
            history_limit=args.history_limit,
            strategy=args.strategy,
            progress=progress,
        )
    except Exception as error:  # noqa: BLE001 - CLI 需要把错误转成可读提示
        print(f"分析失败: {error}", file=sys.stderr)
        return 1

    paths = export(analysis, args.out, with_details=args.details)
    print("\n产物:")
    for key, path in paths.items():
        print(f"  {key:<10} {path}")
    return 0


def cmd_rules(args: argparse.Namespace) -> int:
    print(f"{'编号':<6}{'名称':<18}{'等级':<6}说明")
    for rule in RULES:
        print(f"{rule.rule_id:<6}{rule.name:<18}{rule.severity:<6}{rule.description}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pyevo",
        description="Python 开源项目代码演化度量与代码异味分析工具",
    )
    parser.add_argument("--version", action="version", version=f"pyevo {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    scan = sub.add_parser("scan", help="扫描单个文件或目录")
    scan.add_argument("target", help="文件或目录路径")
    scan.add_argument("--json", action="store_true", help="输出 JSON")
    scan.add_argument("--include-tests", action="store_true", help="包含 tests 目录")
    scan.add_argument("--limit", type=int, default=0, help="最多分析的文件数")
    scan.add_argument("--top", type=int, default=10, help="展示前 N 个热点")
    scan.set_defaults(func=cmd_scan)

    history = sub.add_parser("history", help="分析 Git 仓库的代码演化")
    history.add_argument("repo", help="本地 Git 仓库路径")
    history.add_argument("--max-versions", type=int, default=14, help="采样版本数")
    history.add_argument("--out", default="reports", help="产物输出目录")
    history.add_argument("--include-tests", action="store_true", help="包含 tests 目录")
    history.add_argument("--history-limit", type=int, default=0, help="限制统计的历史提交数")
    history.add_argument("--strategy", choices=("tags", "time"), default="tags", help="采样方式：发布标签或时间等距")
    history.add_argument("--details", action="store_true", help="JSON 中包含逐文件明细与异味")
    history.set_defaults(func=cmd_history)

    rules = sub.add_parser("rules", help="列出全部检测规则")
    rules.set_defaults(func=cmd_rules)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
