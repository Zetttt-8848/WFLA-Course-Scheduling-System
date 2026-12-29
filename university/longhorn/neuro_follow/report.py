"""Produce the checked UT timetabling comparison and optional local CSV tables."""

from __future__ import annotations

from argparse import ArgumentParser
from pathlib import Path

from ...campus.runner import read
from . import HERE, KEYS, POLICIES, require
from .release import ARCHIVE, load
from .statement import LABELS, export_tables, review_all


def report(data):
    r = review_all(data)
    snapshot = read(ARCHIVE)
    effects = r["effects"]
    old = effects["protected", "all"]["long_gaps"]
    early = effects["first", "all"]["long_gaps"]
    relaxed = effects["protected", "gaps"]
    prep = max(p["timing"]["preparation_s"] for p in data)
    window = max(max(c["elapsed"] for c in p["cells"] + p["sensitivity"]) for p in data)
    memory = max(p["peak_mib"] for p in data)
    machine = snapshot["payload"]["host"]
    revision = machine["revision"]
    link = "https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/commit/" + revision
    lines = [
        "# Can shorter breaks coexist with a less crowded day?", "",
        "**UT Austin · Fall 2026 · Simulated requests on a published six-course path.** "
        "Here a long gap means at least 90 free minutes between consecutive meetings on one date. "
        "The model tries to reduce the number of those gaps. The value of a particular break to a student remains unknown.",
        "",
        f"The eight-metric policy cut the average number of long gaps per term from **{old['before']['mean']:.2f} "
        f"to {old['after']['mean']:.2f}** compared with the previous peak-protected schedule. "
        f"Across {r['complete']:,} matched student-trial pairs, {old['better']:,} improved and {old['equal']:,} "
        "were unchanged. No one got worse on any of the eight measures relative to that schedule. "
        f"Relative to the first coverage schedule, {early['worse']:,} still had more long gaps.", "",
        f"Each policy retained all {r['original_N']:,} demand positions in {r['original_cells']} cohort cases, "
        f"including {r['original_N'] - r['complete']:,} unserved positions. "
        f"Each reached the conditional 95% threshold in {r['met']['all']} cases. "
        "All counts repeat simulations of one first-year program. There is no verified university-wide denominator.",
        "",
        "[Methods](README.md) · [Original study](../README.md) · [Anonymous results](results.json) · "
        f"[Frozen analysis]({link})", "",
        "## One illustrative 48-person cohort", "",
        "The motivating case uses the print edition, calendar-week lab rotation, no extra transfer buffer "
        "and eight hypothetical net seats per shared pool. Exactly 24 of 48 requests are fully assigned "
        "under every policy. The busiest day of each new assignment stays at 270 reserved minutes with "
        "zero adjacent long classes.", "",
        "| Assignment | Mean gaps | Median | 95th percentile | More gaps than first | More gaps than protected |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for key in ("first", "protected"):
        prior = r["example"]["all"][key]["metrics"]["long_gaps"]["before"]
        initial = r["example"]["base"]["metrics"]["long_gaps"]
        lines.append(f"| v1 {key} | {prior['mean']:.2f} | {prior['median']:.0f} | {prior['p95']} "
                     f"| {0 if key == 'first' else initial['worse']} | {initial['better'] if key == 'first' else 0} |")
    for policy in POLICIES:
        example = r["example"][policy]
        values = example["protected"]["metrics"]["long_gaps"]
        new = values["after"]
        lines.append(f"| {policy} | {new['mean']:.2f} | {new['median']:.0f} | {new['p95']} "
                     f"| {example['first']['metrics']['long_gaps']['worse']} | {values['worse']} |")
    lines += [
        "", "## Effects on the same students", "",
        "The gaps policy also prevents an increase in anyone's busiest day or adjacent long meetings. "
        "The all policy additionally protects every other measure shown below. "
        f"The narrower policy removed {-relaxed['long_gaps']['total_delta']:,} long gaps across repeated trials, "
        f"but {relaxed['continuous']['worse']:,} pairs had longer continuous stretches, "
        f"{relaxed['outside_9_17']['worse']:,} had more early or late minutes and "
        f"{relaxed['building_changes']['worse']:,} changed buildings more often. "
        f"The all policy removed {-old['total_delta']:,} long gaps.", "",
        "Deltas subtract the comparator from the new assignment for the same person. "
        "Means and upper percentiles use complete assignments only. The original denominators and empty "
        "assignments remain in the coverage comparison. People repeat across trials.",
    ]
    for before in ("protected", "first"):
        lines.extend(["", "### Compared with v1 " + before, "",
                      "| Policy | Measure | Mean before | Mean after | Median change | P90 change | P95 change | Better | Worse |",
                      "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for policy in POLICIES:
            for key in KEYS:
                m = effects[before, policy][key]
                d = m["delta"]
                lines.append(f"| {policy} | {LABELS[key]} | {m['before']['mean']:.2f} | {m['after']['mean']:.2f} "
                             f"| {d['median']:g} | {d['p90']} | {d['p95']} | {m['better']:,} | {m['worse']:,} |")
    lines += ["", "## Why the uniform quota thresholds are exact within this model", "",
              "Every complete assignment uses one of three shared C S 312 lecture pools. "
              "Each provides q net seats, so at most min(N, 3q) people can complete all six requirements. "
              "In every panel the same unit-quota allocation supplies three mutually compatible routes, one per pool. "
              "They share no registration number or simultaneous room occupancy. Replicate each route up to q times "
              "and retain only the first N assignments. Every seat claim is then at most q. "
              "The construction attains the upper bound for any positive integer N and nonnegative integer q "
              "under the same identical demand and uniform net-quota assumptions.", "",
              "These tests change q in separate scenarios. A passing quota does not change any original outcome. "
              "Actual net quotas, additional physical seats, teaching permissions and ticket access remain unknown.", "",
              "| N | Need | Lower q | Complete | Threshold q | Complete | Panels checked |",
              "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for (n, need, q0, k0, q1, k1, proven), count in sorted(r["supply"].items()):
        require(proven, "Unproved threshold needs separate text")
        lines.append(f"| {n} | {need} | {q0} | {k0} | {q1} | {k1} | {count} |")
    lines += ["", "## Later evidence and unresolved resources", "",
              "P95 in the next table is the [later UT event study](../../policies/AUSTIN_EVENTS.md). "
              "Percentiles in the workload tables are separate statistics. These counts use matched person-trials. "
              "Flags can overlap. A clear event clock confirms neither a ticket nor a feasible transfer.", "",
              "| Assignment | P95 event required | P95 needs review | P97 alternate calendar | P98 omitted meeting | P98 revised clock | P99 biology home |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for mode, v in r["watch"].items():
        vals = [f"{v[k]:,}" for k in ("required", "review", "p97_lecture", "p98_omitted", "p98_revised", "p99_home")]
        lines.append("| " + mode + " | " + " | ".join(vals) + " |")
    lines += ["", "No instructor hours or meetings changed. Actual instructors and available capacity remain unverified. "
              f"The gaps and all assignments respectively intersected {r['external_days']['gaps']:,} and "
              f"{r['external_days']['all']:,} external component-pair dates across repeated trials. "
              "These are possible overlaps with other printed offerings. No third-party occupancy was released. "
              "The development model assumes hypothetical seats after existing uses.", "",
              "## Reproduction", "",
              f"The search reviewed {r['orders']:,} combinations of principal-pool assignments and block orders. "
              f"{r['placed_orders']:,} yielded full block proposals. The method gives no unrestricted optimality "
              f"guarantee for long gaps. Longest preparation took {prep:.3f} seconds, longest paired cohort "
              f"including checks took {window:.3f} seconds and process peak memory was {memory:.2f} MiB. "
              "Independent replay and the initial reading of input files are separate.", "",
              "~~~sh", "python -m university.longhorn.neuro_follow check",
              "python -m university.longhorn.neuro_follow.report",
              "python -m university.longhorn.neuro_follow.report --csv output/local-texas/filtered",
              "python -m pytest -q university/longhorn/neuro_follow", "~~~", "",
              "CSV exports provide 576 trials, 6,912 metric comparisons against both controls, anonymous blocks "
              "and later evidence flags. Use a fresh output folder. Empty cells for unavailable metrics are intentional. "
              "Independent checks against the three authorized projections require the [local verification command](README.md).",
              "", "Archive payload SHA-256 " + chr(96) + snapshot["sha256"] + chr(96) + ".", ""]
    return "\n".join(lines)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--build", action="store_true")
    opts = parser.parse_args()
    panels = load()
    rendered = report(panels)
    path = HERE / "RESULTS.md"
    if opts.build:
        with path.open("x", encoding="utf8", newline="\n") as out:
            out.write(rendered)
    require(path.read_text("utf8") == rendered, "Checked comparison differs from archive")
    if opts.csv:
        print(export_tables(panels, opts.csv))
    print("Checked", len(panels), "panels. University-wide verification pending.")


if __name__ == "__main__":
    main()
