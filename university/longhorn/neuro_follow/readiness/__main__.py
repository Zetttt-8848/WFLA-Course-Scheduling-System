"""Rebuild fixed-plan outer bounds. The optional CSV contains every case and evidence screen."""

from collections import Counter
import argparse
from pathlib import Path

from ..assessments.audit import export
from . import BASE, SCREENS, require
from .screen import at_least_95, check

LABELS = {
    "principal": "三门正常考试",
    "retake": "再保留可选重考",
    "spacing": "三门正常考试另避开紧邻双考",
    "combined": "三门正常考试、重考和紧邻双考",
    "all_duties": "全套资料确认",
    "in_person_explicit": "若两门明确参与的课程要求新增现场出席",
    "in_person_dated": "若再含给出讲座日期选择的课程",
    "in_person_all": "若全部研讨课都要求新增现场出席",
}


def rows(cases):
    for case in cases:
        edition, phase, margin = case["key"]
        for mode in SCREENS:
            value = case["bounds"][mode]
            yield dict(edition=edition, rotation=phase, extra_transfer_minutes=margin, N=case["N"],
                       q=case["q"], previous_K=case["K"], previous_unserved=case["earlier_unserved"],
                       screen=mode, **value, interval_status=at_least_95(value, case["N"]),
                       **case["missing"], **case["lecture"], chemistry_conflict=case["chemistry_contradiction"],
                       chemistry_optional=case["chemistry_replacement"], lab_no_link=case["lab_no_link"],
                       lab_window=case["lab_window"], evidence_type=case["evidence_type"], pass_95=None)


def table(cases):
    totals = {k: Counter() for k in SCREENS}
    for item in rows(cases):
        values = totals[item["screen"]]
        values.update({name: item[name] for name in ("clear", "pending", "conflict", "upper")})
        values["rule_" + item["interval_status"]] += 1
    out = ["| 固定课表上的检查 | 已知相容 | 待核 | 确定不符合该行条件 | 上界 | 上界低于目标的条件 | 目标待核的条件 |",
           "|---|---:|---:|---:|---:|---:|---:|"]
    for mode, counts in totals.items():
        require(counts["rule_clear"] == 0, "Review changed threshold")
        out.append("| " + LABELS[mode] + " | " + " | ".join(f"{counts[k]:,}" for k in (
            "clear", "pending", "conflict", "upper", "rule_below", "rule_pending")) + " |")
    return "\n".join(out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--csv", type=Path)
    args = p.parse_args()
    data = check()
    require(table(data) in (BASE/"README.md").read_text("utf8"), "Evidence table has changed")
    if args.csv:
        export(args.csv, list(rows(data)))
    print("Independently checked", len(data), "conditions and", len(SCREENS), "screens. Official outcome unknown.")


if __name__ == "__main__":
    main()
