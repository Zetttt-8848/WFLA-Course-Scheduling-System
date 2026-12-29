"""Generate the checked event-repair tables. All denominator handling is ordinal."""

from __future__ import annotations

import argparse
from pathlib import Path

from ....campus.runner import read
from ..statement import LABELS
from . import BASE, KEYS, PENDING, STAGES, require
from .analysis import export, summarize
from .release import ARCHIVE, load

METHODS = dict(freeze="Hold for review", ugs="UGS only", reselect="All six choices", residual="Then fill residual places")
TRIGGERS = dict(p95_ticket="P95 attendance", p95_review="P95 review", p97_calendar="P97 changed dates",
                p98_change="P98 schedule changes", p92_unresolved="P92 unresolved exam",
                p99_clash="P99 final clash")


def frac(a, b):
    return "—" if not b else f"{100*a/b:.1f}%"


def report(panels):
    source = read(ARCHIVE)
    r = summarize(panels)
    totals, events, cuts = r["totals"], r["event"], r["cuts"]
    first, local, global_, last = (totals[k] for k in STAGES)
    ref = first["N"] - first["historically_unserved"]
    cases = first["cells"]
    timing = [cell["elapsed"] for p in panels for cell in p["cells"]]
    peak = max(p["peak_mib"] for p in panels)
    revision = source["payload"]["host"]["revision"]
    link = "https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/commit/" + revision
    out = [
        "# Can students keep their schedules when attendance and exam rules change?", "",
        "**UT Austin · Fall 2026 · Development simulation.** The underlying advising example is a first-year "
        "17-credit Neuroscience and Computer Science path. The six requirements and all classroom, laboratory "
        "and teaching reservations stay fixed. All numbers below count repeated positions across scenarios. "
        "No campus-wide rate can be verified.", "",
        f"A conservative review put **{first['affected']:,} of {ref:,} original placements** on hold. "
        f"Changing only the signature course recovered **{local['recovered']:,}**. Allowing all six original "
        f"selection sets recovered **{global_['recovered']:,}** in total. "
        f"Among the {first['unaffected']:,} unaffected positions, {last['newly_unserved']:,} lost service "
        f"and {last['unrelated_changed']:,} changed assignments.", "",
        f"The pool of {first['historically_unserved']:,} previously unserved positions remained in the model. "
        f"Of those, {last['first_service']:,} received their first complete assignment in the last stage. "
        f"**{last['unresolved']:,} original placements remained unresolved.** "
        "First service never offsets a missing recovery in the comparisons below.", "",
        "[Protocol and limits](README.md) · [Original placements](../RESULTS.md) · "
        f"[Frozen code]({link}) · [Anonymous archive](results.json)", "",
        "## Which constraints mattered?", "",
        "P95 refers to the [lecture series evidence](../../../policies/AUSTIN_EVENTS.md). It is a source number. "
        "Reasons can overlap. The affected total counts each exposed person once per cohort. A hold may reflect "
        "uncertainty about permission, an unresolved exam or a changed date. None establishes an actual rejection.",
        "",
        "| Evidence | Placed on hold | Restored by UGS only | Restored after wider search | Still pending |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for tag in PENDING:
        subset = r["affected"]["residual", tag]
        held, rematched = subset["exposed"], subset["recovered"]
        out.append(f"| {TRIGGERS[tag]} | {held:,} | {r['affected']['ugs',tag]['recovered']:,} "
                   f"| {rematched:,} | {held-rematched:,} |")
    out += [
        "", "The next table counts each affected placement exactly once, using its full combination of holds. "
        "An empty support indicates that even one returning applicant cannot find a six-slot clock set satisfying "
        "the screen and all personal ceilings. The last column is the remaining loss among people with at least one "
        "clock option. It reflects competition among compatible CS lecture pools in these trials.", "",
        "| Joint reasons | Affected | Recovered | No protected clock option | Unserved with an option |",
        "| --- | ---: | ---: | ---: | ---: |"]
    for tags in sorted(r["reasons"]["residual"]):
        segment = r["joint"]["residual", tags]
        label = " + ".join(TRIGGERS[k] for k in tags)
        out.append(f"| {label} | {segment['requests']:,} | {segment['served']:,} | {segment['empty']:,} "
                   f"| {segment['pool_limited']:,} |")
    out += [
        "", "## Recovery and first service", "",
        f"Each stage covers the same {first['N']:,} positions across {cases} cases. "
        f"{first['incident_cells']} cases included at least one affected placement. The final column counts "
        "cases reaching the conditional 95% target with all relevant checks and budgets satisfied. "
        "Each case uses its own N. These are hypothetical net quotas.", "",
        "| Stage | Complete | Recovered | Recovery | First service | Pending | Unrelated moves | Changed registrations | Cases at target |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for key in STAGES:
        a = totals[key]
        out.append(f"| {METHODS[key]} | {a['K']:,} | {a['recovered']:,} | {frac(a['recovered'], a['affected'])} "
                   f"| {a['first_service']:,} | {a['unresolved']:,} | {a['unrelated_changed']:,} "
                   f"| {a['switched_registrations']:,} | {a['hypothetical']}/{cases} |")
    out += [
        "", "The counts below combine the same 24 evidence and mobility conditions for each N and q. "
        "Each complete placement needs a seat in one of three shared computer science pools. This implies "
        "a ceiling of min(N, 3q) in any one cohort, independent of event admissions. The old plan reached "
        "that ceiling in all cases. The ceiling can still overstate what the new restrictions permit.", "",
        "| N | q | Total requests | Old complete | Held | Recovered | First service | Final complete | Cases at target |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for (n, q, method), values in sorted(r["case"].items()):
        if method == "residual":
            out.append(f"| {n} | {q} | {values['N']:,} | {min(n, 3*q)*values['cells']:,} | {values['affected']:,} "
                       f"| {values['recovered']:,} | {values['new']:,} | {values['K']:,} "
                       f"| {values['met']}/{values['cells']} |")
    out += [
        "", "## What can the bounds prove?", "",
        f"The independent single-person clock enumerations and pool cuts give a restoration ceiling of "
        f"**{cuts['recovery_upper']:,}** under the stricter screen. The checked construction restores "
        f"**{cuts['restored']:,}**. The gap is {cuts['recovery_upper']-cuts['restored']:,}. "
        f"The construction reaches the recovery bound in {cuts['recovery_tight']}/{cases} cases. "
        "This certificate concerns how many recoveries are possible. A failed heuristic order alone establishes no impossibility.", "",
        f"Of the lost original placements, {cuts['restricted_retained_unsupported']:,} have no protected clock "
        f"option. Another {cuts['restricted_retained_shared_shortfall']:,} losses follow from the CS pool cuts. "
        "The upper bound covers even routes split into smaller groups. It applies to this fixed conditional "
        "screen and original workload ceilings. Real registration availability remains unknown.", "",
        f"With the returning positions locked, at most {cuts['remaining_upper']:,} first-time assignments "
        f"could fit by the smaller of remaining demand and spare CS capacity. The last stage places "
        f"{cuts['filled']:,} and reaches this ceiling in {cuts['remaining_tight']}/{cases} cases. "
        f"The gap of {cuts['remaining_upper']-cuts['filled']:,} occurs in the syllabus edition with 10 or 15 "
        "extra transfer minutes under both lab rotations. These figures leave the exact residual optimum open.", "",
        f"Every returning person retains all eight guarantees from the earlier v1b all allocation. "
        f"Among {last['held_over']:,} returning positions, {last['both']:,} are also no worse on all eight "
        f"measures than their own first v1 assignment. Of the restored positions, {last['affected_both']:,} "
        "meet that second set of ceilings. "
        f"The pool upper bound on both guarantees is {cuts['restricted_both']:,} under the new screen. "
        f"Using the original clocks and ignoring all later evidence still gives an upper bound of "
        f"{cuts['relaxed_both']:,} of the original {ref:,}. Neither bound applies if actual teaching clocks change.",
        "", "## Separate ticket sensitivity", "",
        f"{events['appointments']:,} placements across {events['cases']} cases faced mandatory lecture-series attendance. "
        f"{events['clear']:,} had some time option under the travel and exam rules. "
        f"Among {events['options']:,} dated person-options, {events['blocked']:,} failed this time screen. "
        "The model holds the first computer science exam even on registrations with no matching document.", "",
        "The table shows how many cohorts would need each minimum uniform count **per shared event window** "
        "to serve every mandatory request on the original schedule by clock alone. The calculation compares "
        "all subsets of the four occurrences with separately constructed matching assignments at zero, the "
        "threshold and its predecessor. Empty and obstructed cohorts have no reported minimum.", "",
        "| Minimum hypothetical admissions per occurrence | Cohorts |",
        "| ---: | ---: |",
    ]
    for k, count in sorted(r["thresholds"].items()):
        out.append(f"| {k} | {count} |")
    out += [
        f"| No mandatory demand | {cases-events['cases']} |",
        f"| At least one missing time option | {events['missing_supply']} |", "",
        "An evening visit adds 60 minutes outside 09:00–17:00 to the otherwise fixed assignment. "
        "The explicitly displaced daytime meetings release no early or late minutes. "
        f"Consequently **{events['protected']:,}** mandatory person-trials retained all guarantees "
        "by adding a ticket alone. No admission was credited in the service model. Actual supply is unknown.", "",
        "## Workload on returning assignments", "",
        "All rows below use matched identities. A smaller value is preferable for each measure. "
        "A long gap lasts at least 90 minutes. A missing lunch means fewer than 30 consecutive free minutes "
        "inside 11:30–14:00. Long meetings last at least 75 minutes and close pairs have less than 20 minutes "
        "between them. The measures concern printed classroom periods and cannot establish course difficulty.",
        "", f"All {last['recovered']:,} recovered positions retained the long-gap count of their v1b allocation. "
        "Every one of those positions still had more long gaps than on the first v1 schedule. The favorable "
        "average across all returning positions hides this difference for the affected group.",
    ]
    for group, label in (("common", "All returning positions"), ("recovered", "Previously affected positions only")):
        if ("residual", group, "all") not in r["movement"]:
            continue
        number = r["movement"]["residual", group, "all"]["peak"]["after"]["n"]
        out += ["", f"### {label} ({number:,})", "",
                "| Measure | Mean v1 first | Mean v1b all | Mean after | 95th percentile after | Better vs all | Worse vs all | Worse vs first |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for metric in KEYS:
            a = r["movement"]["residual", group, "first"][metric]
            b = r["movement"]["residual", group, "all"][metric]
            out.append(f"| {LABELS[metric]} | {a['before']['mean']:.2f} | {b['before']['mean']:.2f} "
                       f"| {b['after']['mean']:.2f} | {b['after']['p95']:,} | {b['better']:,} "
                       f"| {b['worse']:,} | {a['worse']:,} |")
    out += [
        "", "## Remaining uncertainty and independent checks", "",
        f"The final proposals intersect {last['external']:,} external component-pair dates across trials. "
        f"Adding {last['home']:,} known biology home final obligations leaves {last['finals_missing']:,} "
        "course registrations without a confirmed final interval in this evidence. Third-party reservations "
        "stay fixed. No teaching period was changed. Actual net seats, workload of verified instructors, "
        "unpublished obligations and the institution-wide request population remain unknown.", "",
        f"Across {len(panels)} panels, the longest preparation was {max(p['preparation_s'] for p in panels):.3f} s. "
        f"The longest joint cohort run was {max(timing):.3f} s. The longest separate reference enumeration "
        f"was {max(p['oracle_s'] for p in panels):.3f} s. Peak process memory reached {peak:.2f} MiB. "
        f"{sum(a['timely'] for a in totals.values())} of {cases*len(STAGES)} policy rows met all timing and memory checks.",
        "", "~~~sh", "python -m university.longhorn.neuro_follow.events check",
        "python -m university.longhorn.neuro_follow.events.report",
        "python -m university.longhorn.neuro_follow.events.report --csv output/local-texas/event-tables",
        "python -m pytest -q university/longhorn/neuro_follow/events", "~~~", "",
        "The local CSV export includes each service row, workload contrasts against both controls, reason-level "
        "recovery, support cuts and ticket sensitivity. Blanks identify unavailable measurements. "
        "Use the [separate local verification](README.md) with the original projections to re-enumerate clocks "
        "and recheck dates. The public check uses anonymous classes and their overlap certificates.", "",
        "Archive payload SHA-256 " + chr(96) + source["sha256"] + chr(96) + ".", ""]
    return "\n".join(out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--csv", type=Path)
    p.add_argument("--build", action="store_true")
    args = p.parse_args()
    panels = load()
    text = report(panels)
    path = BASE / "RESULTS.md"
    if args.build:
        with path.open("x", encoding="utf8", newline="\n") as stream:
            stream.write(text)
    require(path.read_text("utf8") == text, "Report changed")
    if args.csv:
        print(export(panels, args.csv))
    print("Report verified. No institutional acceptance result.")


if __name__ == "__main__":
    main()
