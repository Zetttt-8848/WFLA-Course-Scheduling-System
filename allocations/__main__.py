"""Usage: python -m allocations clubs [input.json] [-o report.json]."""

import argparse
import json
import sys
from pathlib import Path

from . import KINDS, example, solve


def _unique_fields(entries):
    data = dict(entries)
    if len(data) != len(entries):
        raise ValueError("JSON 含重复字段")
    return data


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description="匿名报名或排程数据的离线回放。不传输入文件时使用合成示例。"
    )
    parser.add_argument("kind", choices=KINDS)
    parser.add_argument("input", nargs="?", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--example", action="store_true", help="仅导出合成输入")
    parser.add_argument("--scale", action="store_true", help="改用 400 人、54 场社团合成压力例")
    parser.add_argument("-o", "--output", type=Path, help="写入新文件，不覆盖已有记录")
    args = parser.parse_args()
    if args.example and args.input:
        parser.error("--example 不能同时指定输入文件")
    if args.scale and (args.kind != "clubs" or args.input):
        parser.error("--scale 仅用于 clubs 合成示例")
    try:
        if args.scale:
            from .clubs import scale_example

            data = scale_example()
        elif args.input:
            data = json.loads(
                args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique_fields
            )
        else:
            data = example(args.kind)
        result = data if args.example else solve(args.kind, data)
        if not args.example:
            result["source"] = "file" if args.input else "synthetic"
        payload = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
        if args.output:
            with args.output.open("x", encoding="utf-8") as f:
                print(payload, file=f)
        else:
            print(payload)
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
