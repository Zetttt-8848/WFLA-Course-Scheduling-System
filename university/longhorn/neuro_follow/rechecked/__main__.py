"""Reconcile the public summaries or compare an authorized local copy of the original inputs."""

import argparse
from pathlib import Path

from . import BASE, coverage, cs, load, require


def table(info):
    labels = {"transport_incomplete": "传输未完成", "size_limit": "原本地大小上限", "text_unclear": "已有文件，文本乱码"}
    result = ["| 校方文档 | 课程 | 注册号数 | 页数 | 原状态 | 字节内容在原批次中 |", "|---|---|---:|---:|---|---|"]
    for key, v in sorted(info["receipts"].items()):
        known = "有" if v["baseline_content"] else "无"
        result.append(f"| [{key}]({cs.ROOT}{key}/) | {v['course']} | {v['numbers']} | {v['pages']} | "
                      f"{labels[v['previous']]} | {known} |")
    return "\n".join(result)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-dir", type=Path)
    p.add_argument("--old-receipts", type=Path)
    args = p.parse_args()
    info = load()
    require(bool(args.old_receipts) == bool(args.source_dir), "Supply both local inputs")
    if args.source_dir:
        from .sources import build
        require(build(args.source_dir, args.old_receipts) == info, "Local evidence differs")
        print("Verified the baseline and eleven checked local files.")
    require(table(info) in (BASE / "README.md").read_text("utf8"), "Changed source table")
    print(coverage(info))


if __name__ == "__main__":
    main()
