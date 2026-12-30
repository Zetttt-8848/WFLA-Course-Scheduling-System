"""Validate the selected assessment audit and reconstruct all conditional comparisons."""

from __future__ import annotations

from collections import Counter
import argparse
from pathlib import Path

from . import BASE, MISSING, cs, hb, require
from .audit import export, inspect, load
from .catalog import GROUPS, LECTURES, TITLES, WEB


def link(key):
    if key == MISSING:
        return "[索引核查](" + hb.query("CH 104M", unique="52660") + ")"
    address = "https://utexas.simplesyllabus.com/doc/" + key if key in WEB else cs.ROOT + key + "/"
    return "[" + key + "](" + address + ")"


def tables(info, analysis):
    totals, uses = analysis["totals"], analysis["usages"]
    out = ["| 课程 | 原始文件或网页 | 复查页或网页栏目 | 班号数 | 重复课次 | 证据类型 | 核查结果 |",
           "|---|---|---|---:|---:|---|---|"]
    counts = Counter()
    for keys, subject, pages, status, duty, note in GROUPS:
        refs = "、".join(map(link, keys))
        slots = [j for k in keys for j in info["sources"][k]["slots"]]
        location = "、".join(map(str, pages)) if pages else (WEB[keys[0]][1] if keys[0] in WEB else "未匹配")
        exposure = sum(uses[j] for j in slots)
        counts[status] += exposure
        if duty:
            counts[duty] += exposure
        out.append(f"| {subject} | {refs} | {location} | {len(slots)} | {exposure:,} | {TITLES[status]} | {note} |")
    require(all(counts[k] == totals[k] for k in (*TITLES, *LECTURES)), "Document and schedule totals differ")
    out += ["", "| 讲座线索 | 涉及人次 |", "|---|---:|"]
    out += [f"| {title} | {counts[k]:,} |" for k, title in LECTURES.items()]
    out += ["", "| 期末与交付证据 | 课程出现次数 |", "|---|---:|"]
    out += [f"| {title} | {counts[k]:,} |" for k, title in TITLES.items()]
    return "\n".join(out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-dir", type=Path)
    p.add_argument("--old-receipts", type=Path)
    p.add_argument("--csv", type=Path)
    args = p.parse_args()
    require(bool(args.source_dir) == bool(args.old_receipts), "Supply both local inputs")
    data = load()
    if args.source_dir:
        from .sources import build
        require(data == build(args.source_dir, args.old_receipts), "Changed source files")
        print("Checked 25 PDFs, all registration links and prior receipts. Four web readings are manual.")
    analysis = inspect(data)
    require(tables(data, analysis) in (BASE / "README.md").read_text("utf8"), "Changed source summary")
    if args.csv:
        export(args.csv, analysis["grid"])
    t = analysis["totals"]
    print(t["cases"], "conditions,", t["served"], "previously complete positions,",
          t["retake_clash"], "optional retake overlaps. University result unknown.")


if __name__ == "__main__":
    main()
