"""Validate the source ledger and old placements. Optional local-only source replay."""

import argparse
from pathlib import Path

from . import BASE, policies, require
from .audit import export, load, p92, records, summary


def tables(metadata, rows):
    facts = policies()
    results = summary(rows)
    lines = [
        "| 课程与原始大纲 | 复查页码 | 注册号数量 | 印刷首节 | 默认时段，仅供比对 |",
        "|---|---:|---:|---|---|"]
    for key, fact in facts.items():
        info = metadata["papers"][key]
        pages = "、".join(map(str, info["checked_pages"]))
        family, start, _ = info["first_meeting"]
        window = p92.default_window(family, start)
        lines.append(f"| [{fact['course']} · {key}]({fact['source']}) | {pages} | {len(info['indices'])} "
                     f"| {family} {start} | {window['date'][5:]} {window['start']}–{window['end']} |")
    lines.extend(["", "| 大纲编号 | 原先涉及 | 已恢复 | 待恢复 | 无合格替代时段 | 有替代但未获服务 |",
                  "|---|---:|---:|---:|---:|---:|"])
    columns = ["exposed", "restored", "outstanding", "no_protected_option", "with_option"]
    for key, v in results.items():
        lines.append("| " + key + " | " + " | ".join(f"{v[k]:,}" for k in columns) + " |")
    lines.append("| 合计 | " + " | ".join(f"{sum(v[k] for v in results.values()):,}" for k in columns) + " |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    info = load()
    if args.source_dir:
        from .sources import build
        require(build(args.source_dir) == info, "The supplied source material differs")
        print("Checked all seven local copies and all three course projections.")
    rows = records(info)
    require(tables(info, rows) in (BASE / "README.md").read_text("utf8"), "Published tables differ")
    if args.csv:
        export(rows, args.csv)
    print("Checked", len(rows), "cohort-document pairs. No registrar or campus-wide result inferred.")


if __name__ == "__main__":
    main()
