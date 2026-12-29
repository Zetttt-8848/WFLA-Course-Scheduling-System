"""Verify the protected mobility report and export all matched comparisons locally."""

from __future__ import annotations

import argparse
from pathlib import Path

from ....campus.runner import read
from ..statement import LABELS
from . import BASE, KEYS, require
from .analysis import analyze, export
from .release import ARCHIVE, load


def report(panels):
    evidence = read(ARCHIVE)
    commit = evidence["payload"]["host"]["revision"]
    link = "https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/commit/" + commit
    stats = analyze(panels)
    t, cuts = stats["summary"], stats["proof"]
    check = {("NOT_NEEDED", "NOT_NEEDED"): 192, ("OPTIMAL", "PRICES_ONLY"): 24}
    require(stats["arms"] == check and all(t[k] == 0 for k in (
        "hard", "extra", "gap", "upper", "newly_unserved", "switches", "moved_unaffected",
        "moved_recovered", "moved_first_service", "changed_teacher")), "Review changed findings")
    out = ["# Would changing existing schedules open another complete place?", "",
        "**UT Austin · Fall 2026 · Conditional simulation.** Allowing every previously assigned person to "
        "move while preserving eight individual workload guarantees added **zero** complete placements. "
        "A short integer argument explains why. This study concerns one 17-credit, six-course recommendation "
        "and hypothetical quotas. Actual campus-wide feasibility remains unknown.", "",
        f"The [previous check](../residual/RESULTS.md) found arithmetic room for {t['headroom']} more "
        f"placements across {t['open_cases']} of {t['cases']} conditions when looking only at C S 312 and "
        "remaining first requests. The [registered comparison](protocol.json) keeps every timetable option, "
        "clock restriction and net quota unchanged. It permits changes to all prior assignments, including "
        "returning students. Each existing position keeps all six courses and each workload ceiling. "
        "Counts below repeat simulated positions across scenarios.", "",
        "## Why the apparent slack disappears", "",
        f"In {t['cases'] - t['open_cases']} conditions either the three C S pools already limit service or "
        "the first-service queue is empty. The other conditions all use the syllabus edition, both lab "
        "rotations and 10 or 15 extra transfer minutes. Each has two protected groups of size q, where q "
        "is the same hypothetical quota for each registration and overlapping room interval.", "",
        "Consider three capacity constraints, one shared BIO 311C room interval and two distinct C S 312 "
        "pools. Each carries at most q people. For a direct [set-membership check](analysis.py), their "
        "anonymous registration ordinals are {6, 7, 8}, {266, 268} and {269, 275, 276}. Count a claim "
        "only when every alternative for at least one course in the clock pattern must use that capacity. "
        "Checking all patterns in the [archived menu](../residual/results.json) gives these lower limits.", "",
        "| Group | Positions | Admissible clock patterns | Minimum claims per person |",
        "|---|---:|---:|---:|", "| Returning | q | 17 | 2 |", "| Earlier first service | q | 58 | 1 |",
        "| Additional first service | x | 1,142 | 1 |", "",
        "**2q + q + x ≤ 3q.** The existing groups alone exhaust the three constraints, so x is zero. "
        "Keeping the previous placements attains this bound with zero movement. The first set of weights "
        "failed to close the gap. The continuous relaxation suggested new weights. Only integer counts "
        "and the independently checked complete placement are needed to verify the result.", "",
        "| Quota q | Conditions | Arithmetic room | New placements | Verified upper bound |",
        "|---:|---:|---:|---:|---:|"]
    for (q, a, b, c, low, middle, high, cap, n), count in sorted(cuts.items()):
        require((a, b, c, low, middle, high, cap, n) == (17, 58, 1142, 2, 1, 1, 3*q, 3),
                "Unexpected price certificate")
        out.append(f"| {q} | {count} | {q*count} | 0 | 0 |")
    out += ["", "## Who is still waiting?", "",
        f"Of {t['N']:,} positions, {t['K']:,} stay complete. These include "
        f"{t['retained']-t['recovered']:,} unaffected, {t['recovered']:,} recovered from an earlier "
        f"disruption and {t['old_first']:,} assigned for the first time in the earlier study. "
        f"The {t['unresolved']:,} earlier unresolved positions and {t['waiting']:,} other requests waiting "
        "for first service remain in the denominator. The [recovery bound](../events/RESULTS.md) applies "
        "separately. No one was removed to improve coverage.", "",
        f"Only {t['threshold']}/{t['cases']} simulated conditions meet 95%. Even the arithmetic ceiling "
        "was below 95% in every condition with apparent room. All formal 95% fields stay unknown.", "",
        "## Individual workload checks", "",
        f"The following changes compare the same {t['retained']:,} returning positions with two earlier "
        f"schedules. {t['both']:,} keep all eight guarantees against both. A lower group mean can hide "
        "individual regressions relative to v1 first. Every earlier completion keeps its v1c workload "
        "unchanged, including the earlier first services.", "",
        "| Measure | Better vs v1 first | Worse vs v1 first | Better vs v1b all | Worse vs v1b all |",
        "|---|---:|---:|---:|---:|"]
    for k in KEYS:
        first, all_old = (stats["paired"][name][k] for name in ("first", "all"))
        out.append(f"| {LABELS[k]} | {first['better']:,} | {first['worse']:,} | "
                   f"{all_old['better']:,} | {all_old['worse']:,} |")
    out += ["", "## Verification and limitations", "",
        f"All {len(panels)} panels passed a separate replay from the three local course projections. "
        f"{t['closed']}/{t['cases']} upper bounds closed and {t['timely']} met the timing and memory limits. "
        f"The longest preparation took {max(p['preparation_s'] for p in panels):.3f} s and the longest "
        f"cohort solve with audit took {max(c['elapsed'] for p in panels for c in p['cells']):.3f} s. "
        f"Peak process memory reached {max(p['peak_mib'] for p in panels):.2f} MiB. The separate source "
        "replay falls outside those timings.", "",
        f"The checked placements retain {t['external']:,} external component-pair dates across scenarios. "
        "No teaching period changed. No external occupancy was released. The model grants zero extra "
        "event admissions. Actual permissions, registration stock, complete final-exam intervals and "
        "professor workload remain unverified. Zero additional service is conditional on those holds and "
        "the stated timetable choices.", "",
        f"[Frozen implementation]({link}) · [Source replay instructions](README.md)", "",
        "~~~sh", "python -m university.longhorn.neuro_follow.mobility check",
        "python -m university.longhorn.neuro_follow.mobility.report",
        "python -m university.longhorn.neuro_follow.mobility.report --csv output/local-texas/mobility-tables",
        "python -m pytest -q university/longhorn/neuro_follow/mobility", "~~~", "",
        "The optional local export contains all conditions, the two stages of the upper-bound argument "
        "and all eight paired workload contrasts for five reference groups. Missing values stay blank.", "",
        "Archive payload SHA-256 " + chr(96) + evidence["sha256"] + chr(96) + ".", ""]
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    panels = load()
    rendered = report(panels)
    path = BASE / "RESULTS.md"
    if args.build:
        with path.open("x", encoding="utf8", newline="\n") as stream:
            stream.write(rendered)
    require(path.read_text("utf8") == rendered, "Changed mobility findings")
    if args.csv:
        print(export(panels, args.csv))
    print("Checked all protected mobility conditions. Institutional result unknown.")


if __name__ == "__main__":
    main()
