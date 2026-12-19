"""Offline CLI for time and room adjustments to a published timetable."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from . import solve, validate, verify
from .csv_io import load_csv, write_changes


EXAMPLE = Path(__file__).with_name("example")
SUCCESS = {"OPTIMAL", "FEASIBLE"}


def _unique(entries):
    fields = dict(entries)
    if len(fields) != len(entries):
        raise ValueError("JSON 中出现重复字段")
    return fields


def _reject_constant(text):
    raise ValueError(f"JSON 中出现无效数值 {text}")


def _json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique,
                      parse_constant=_reject_constant)


def _fingerprint(problem):
    """Detect accidental use of a different input file during replay."""
    canonical = json.dumps(problem, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return sha256(canonical.encode("utf-8")).hexdigest()


def _review(problem, report):
    if not isinstance(report, dict) or report.get("input_sha256") != _fingerprint(problem):
        raise ValueError("报告与当前输入版本不符")
    for result, direct in [(report, False), (report.get("direct"), True)]:
        if not isinstance(result, dict) or not isinstance(result.get("status"), str):
            raise ValueError("报告缺少联动或直接调整的求解状态")
        if result["status"] in SUCCESS:
            errors = verify(problem, result, direct=direct)
            if errors:
                raise ValueError("变动复核未通过 · " + " / ".join(errors[:5]))
        elif result["status"] not in {"INFEASIBLE", "UNKNOWN"}:
            raise ValueError("求解状态无效")


def _print_json(value, stream=None):
    print(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2), file=stream)


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="离线调课 · 比较只调整受影响课次与联动调整")
    parser.add_argument("input", nargs="?", type=Path, default=EXAMPLE,
                        help="四个 CSV 所在的文件夹，或标准调课问题 JSON。省略时运行合成样例。")
    parser.add_argument("--seconds", type=float, default=5,
                        help="每种方式各自的搜索时间预算，单位秒，默认 5，范围 0 至 600")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--out", "-o", type=Path, help="写入新目录，已有目录不覆盖")
    mode.add_argument("--problem", action="store_true", help="只输出校验通过的标准输入 JSON")
    mode.add_argument("--check", type=Path, help="复核此前输出的 report.json，不重新求解")
    args = parser.parse_args(argv)

    try:
        if not 0 <= args.seconds <= 600:
            raise ValueError("搜索时间预算应为 0 至 600 秒")
        if args.input.is_dir():
            problem = load_csv(args.input)
        else:
            problem = _json(args.input)
            validate(problem)
        if args.problem:
            _print_json(problem)
            return
        if args.check:
            report = _json(args.check)
            _review(problem, report)
            if report["status"] not in SUCCESS:
                raise ValueError("没有可复核的联动候选方案")
            print("通过复核 · 课次变动满足声明的约束，四项指标一致。复核不证明最优性。")
            return
        if args.out and args.out.exists():
            raise ValueError("输出目录已经存在，请指定新目录")
        direct = solve(problem, direct=True, seconds=args.seconds)
        report = solve(problem, seconds=args.seconds)
        report.update(direct=direct, input_sha256=_fingerprint(problem))
        _review(problem, report)
        if not args.out:
            _print_json(report)
            return
        args.out.mkdir(parents=True, exist_ok=False)
        with (args.out / "report.json").open("x", encoding="utf-8") as stream:
            _print_json(report, stream)
        print(f"只改受影响课次 {direct['status']} · 联动调整 {report['status']}")
        if report["status"] in SUCCESS:
            write_changes(args.out / "changes.csv", problem, report)
            print(f"复核通过，调整 {len(report['changes'])} 个课次，已写入 report.json 和 changes.csv")
        else:
            print("未生成可用调整表，请查看 report.json 中的状态和原因。")
    except (ValueError, OSError, RuntimeError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
