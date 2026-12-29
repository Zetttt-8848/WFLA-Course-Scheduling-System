"""Regenerate the residual-service comparison and optional local tables."""

from __future__ import annotations

import argparse
from pathlib import Path

from ....campus.runner import read
from ..statement import LABELS
from . import BASE, KEYS, TIERS, require
from .measures import summarize, export
from .release import ARCHIVE, load

NAME = {"locked": "Locked", "protected": "Protected"}
COMPARATOR = {"v1_first": "v1 first", "v1b_all": "v1b all", "v1c_residual": "v1c residual",
              "earlier_first_service": "Earlier first service only"}


def report(panels):
    evidence = read(ARCHIVE)
    commit = evidence["payload"]["host"]["revision"]
    stats = summarize(panels)
    totals = stats["totals"]
    locked, guarded = [totals[t] for t in TIERS]
    cases = guarded["cases"]
    link = "https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/commit/" + commit
    out = ["# How many more first-year requests can be served?", "",
        "**UT Austin · Fall 2026 · Conditional simulation.** In a six-course advising example, a previous "
        "repair left a gap between spare computer science seats and complete placements. This study checks "
        "whether any additional person can receive all 17 credits while preserving every existing completion. "
        "All counts repeat simulated requests across parameter choices. Actual registrations, permissions and "
        "institution-wide feasibility remain unknown.", "",
        f"The original arithmetic ceiling left room for **{guarded['headroom']:,}** additional placements. "
        f"With every prior timetable fixed, the model found {locked['additional']:,}, bounded above by "
        f"{locked['upper_extra']:,}. When the earlier first-service group could change courses without worsening "
        f"any of its eight individual metrics, it found **{guarded['additional']:,}** with an upper bound of "
        f"**{guarded['upper_extra']:,}**. In that arm, {guarded['changed_people']:,} previous first-time "
        f"recipients moved and {guarded['changed_numbers']:,} registration choices changed.", "",
        "[Methods and proof](README.md) · [Earlier event and exam review](../events/RESULTS.md) · "
        f"[Frozen code]({link}) · [Anonymous archive](results.json)", "",
        "## Whose service was retained?", "",
        f"Both arms keep all {guarded['previous_K']:,} earlier complete assignments served. "
        f"The {guarded['retained']:,} incumbents from before the event and exam review stay on their "
        f"exact timetables. They include the same {guarded['restored']:,} recoveries as in the earlier stage. "
        f"The earlier {guarded['previous_first_service']:,} first-service recipients also stay served. "
        f"{guarded['earlier_unresolved']:,} earlier unresolved positions remain in the denominator and can "
        "never be credited as new first service.", "",
        "| Arm | Original N | Complete | Total first service | Still waiting for first service | Prior unresolved | Conditional cases at 95% |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for tier in TIERS:
        t = totals[tier]
        out.append(f"| {NAME[tier]} | {t['demand']:,} | {t['assignments']:,} | {t['first_service']:,} "
                   f"| {t['still_waiting']:,} | {t['earlier_unresolved']:,} | {t['threshold']}/{cases} |")
    out += ["", "## Can the remaining gap be closed?", "",
        f"In {cases-guarded['residual_slots']} cases the earlier assignments already used all allowed "
        "capacity or all eligible requests for first service. These cases stayed in the study. The others use "
        "the syllabus edition with extra transfer time. Each row below combines the same six cohorts with "
        "arithmetic headroom. The last column counts cases with a checked placement at the independent bound.",
        "",
        "| Arm | Lab rotation | Extra travel (min) | Arithmetic room | Added | New upper bound | Previous people moved | Tight cases |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for key in sorted(stats["active"]):
        tier, _, cycle, extra = key
        d = stats["active"][key]
        out.append(f"| {NAME[tier]} | {cycle.replace('_',' ')} | {extra} | {d['slots']} | {d['extra']} "
                   f"| {d['bound']} | {d['changes']} | {d['proved']}/{d['cases']} |")
    out += ["", "The initial upper bound is the smaller of remaining first-service demand and spare shared "
        "computer science quota. The clock check keeps actual dated registration variants and removes the "
        "claims exhausted by locked placements. Integer weights can then certify a tighter bound across "
        "the remaining physical claims. The verifier recomputes every bound, including the minimum cost "
        "of a protected timetable and a new one. No numerical solver objective alone proves optimality.",
        "", "| Arm | Count or witness | No remaining complete clock | Weighted seat bound | Tight | Sum of unresolved gaps |",
        "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for tier in TIERS:
        proof = stats["proof"][tier]
        t = totals[tier]
        out.append(f"| {NAME[tier]} | {proof['count']} | {proof['no_candidate']} | {proof['price']} "
                   f"| {t['proven']}/{cases} | {t['gap']} |")
    out += ["", "### A one-pool proof of the 140-place shortfall", "",
        "Each of the four panels with headroom has **1,142** feasible individual clock patterns before "
        "fixing earlier schedules. Keeping every complete timetable exactly leaves zero new patterns. "
        "Keeping the returning incumbents fixed while allowing earlier first-service assignments to move "
        "leaves **175** individual patterns, of which eight meet all previous personal ceilings.", "",
        "The frozen certificate prices eight scarce resources. In each of the 24 affected cases a separate "
        "post-run check reduces this to **one shared C S 312 lecture pool**. Every one of the 175 patterns "
        "must use that pool. It has q modeled places and q earlier first-service recipients must keep theirs. "
        "If x further people were placed, the shared room would have to fit q + x people into q places. "
        "Thus x must be zero. The verifier checks every concrete registration variant and recomputes the reduced "
        "inequality from the published classes. No integer solver or numerical relaxation was needed in any "
        "measured cell.", "",
        "This argument depends on holding the returning incumbents' exact timetables and on the earlier "
        "eligibility, date and primary workload requirements. It cannot establish a shortage of real seats.",
        "", "## Workload and movement", "",
        "Comparisons keep each person's original ordinal. The eight quantities describe repeated classroom "
        "time and trips between buildings. They do not establish homework, course difficulty or actual welfare. "
        "The first two comparisons refer to returning pre-review students. The other two use all v1c recipients "
        "and the subset who first received service in v1c, respectively. Smaller values are preferred for each "
        "measure. People with no previous timetable have no change score.", "",
        "| Protected arm vs | Matched | Fewer long gaps | More long gaps | Longer continuous stretch | Higher peak |",
        "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for group, title in COMPARATOR.items():
        result = stats["matched"]["protected", group]
        gaps = result["long_gaps"]
        out.append(f"| {title} | {gaps['before']['n']:,} | {gaps['better']:,} | {gaps['worse']:,} "
                   f"| {result['continuous']['worse']:,} | {result['peak']['worse']:,} |")
    out += ["", "### The previous first-service group", "",
        "Every member of this group keeps a complete assignment. "
        "The last column covers only newly served people in the protected arm. A dash indicates no observations.",
        "", "| Measure | Mean before | Protected mean | Earlier recipients better | Worse | Mean for new recipients |",
        "| --- | ---: | ---: | ---: | ---: | ---: |"]
    prior = stats["matched"]["protected", "earlier_first_service"]
    for k in KEYS:
        m = prior[k]
        fresh = stats["fresh"]["protected"][k]
        new_mean = "—" if fresh is None else f"{fresh['mean']:.2f}"
        out.append(f"| {LABELS[k]} | {m['before']['mean']:.2f} | {m['after']['mean']:.2f} | "
                   f"{m['better']:,} | {m['worse']:,} | {new_mean} |")
    out += ["", "## Limits and reproduction", "",
        f"No teaching hours were added. The protected placements intersect {guarded['external_pairs']:,} "
        "external component-pair dates across repeated trials. No third-party occupancy was released. All "
        "seat counts remain hypothetical net quotas. Exam coverage, instructor identities, actual available "
        "places and the campus-wide population remain unverified.", "",
        f"All {len(panels)} panels were retained. "
        f"{sum(v['timely'] for v in totals.values())}/{cases*2} policy rows met the time and memory checks. "
        f"Longest preparation took {max(p['preparation_s'] for p in panels):.3f} s, longest two-arm cohort "
        f"took {max(r['elapsed'] for p in panels for r in p['cells']):.3f} s and peak process memory reached "
        f"{max(p['peak_mib'] for p in panels):.2f} MiB. The separate source replay is outside these timings.",
        "", "~~~sh", "python -m university.longhorn.neuro_follow.residual check",
        "python -m university.longhorn.neuro_follow.residual.report",
        "python -m university.longhorn.neuro_follow.residual.report --csv output/local-texas/residual-tables",
        "python -m pytest -q university/longhorn/neuro_follow/residual", "~~~", "",
        "The local export contains every service comparison, upper-bound certificate summary, matched workload "
        "contrast and new-recipient distribution. Unobserved values stay blank. The [source replay](README.md) "
        "requires the three original projections.", "",
        "Archive payload SHA-256 " + chr(96) + evidence["sha256"] + chr(96) + ".", ""]
    return "\n".join(out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--csv", type=Path)
    p.add_argument("--build", action="store_true")
    args = p.parse_args()
    panels = load()
    rendered = report(panels)
    path = BASE / "RESULTS.md"
    if args.build:
        with path.open("x", encoding="utf8", newline="\n") as f:
            f.write(rendered)
    require(path.read_text("utf8") == rendered, "Archived comparison changed")
    if args.csv:
        print(export(panels, args.csv))
    print("Checked both arms. University-wide result unknown.")


if __name__ == "__main__":
    main()
