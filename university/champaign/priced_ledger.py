"""Published per-policy room minutes and independently verified four-level bounds."""
from __future__ import annotations

import argparse
from collections import Counter
from itertools import chain

from .audit import require
from .calendar import HERE
from .ledger import as_row, summaries
from .paired_ledger import reviewed as second
from .priced import OUTPUT, RULE, verify
from .run import digest

RELEASE = "9241905cfed1abe6f1608c0d05a351b8295c42c489cfbef32b6345297f550c81"
REPORT = HERE / "CERTIFIED.md"


def reviewed(path=OUTPUT, *, full=False):
    archive = verify(path, full=full)
    require(digest(archive) == RELEASE, "Not the released third study")
    return archive


def records(archive):
    plans = chain.from_iterable(e["plans"] for e in archive["trials"])
    for item, plan in zip(summaries(archive, RULE["id"]), plans, strict=True):
        cc = plan["bound_check"]
        stages = plan["stages"]
        require(plan["certified"] is cc["all_exact"] and
                (not cc["all_exact"] or cc["coverage_exact"]) and
                cc["all_exact"] is (not cc["unresolved"]), "Wrong certificate count")
        yield dict(item, **cc, contested_components=len(stages),
                   contest_rows=sum(r["cliques"] for r in stages),
                   conflicting_pairs=sum(r["conflicts"] for r in stages),
                   individually_possible=plan["audit"]["individually_possible"])


def progress_rows():
    for item in records(reviewed()):
        yield as_row(item, "university/champaign/priced-results.json")


def table(archive):
    study = archive["study"]
    grouped = archive["against_second"]
    counts = Counter()
    for _, value in grouped.items():
        counts.update(value)
    b = grouped["building/campus"]
    summary = archive["summary"]["building/campus"]
    missing = summary["affected_blocks"] - summary["moved"]
    allrows = list(records(archive))
    costs = [x for r in archive["trials"] for p in r["plans"] for x in p["stages"]]
    phases = [x[k] for x in costs for k in ("coverage", "movement") if x[k] is not None]
    prices = sum(r["pricing"] == "PRICED" for r in phases)
    extra = sum(r["integer"]["status"] != "UNNECESSARY" for r in phases)
    def building(records):
        return [s for s in records if s["policy"] == "campus" and s["scenario"].startswith("building/")]
    comparisons = list(zip(building(summaries(second(), "before")), building(allrows), strict=True))
    require(counts["v3_overruns"] == 0 and counts["all_exact"] == counts["cases"],
            "Review the bound and deadline claims")
    lines = [
        "# How much room time can actually be preserved?", "",
        "Close one building at a time. Each move must keep its teaching dates, times, "
        "room type and at least the posted room size. Existing classes stay in place. "
        "These are hypothetical closures over part of the Fall 2026 Illinois calendar. "
        "There are no student requests, registrations or campus feasibility rates in this study.", "",
        "## What the evidence supports", "",
        f"* The room and building trials plus an all-closed stress test produced "
        f"{counts['cases']:,} policy results. Every integer schedule matched independently "
        "recomputed bounds on all four priorities and met the resource limits. "
        "Even an optimal schedule can leave classes without a room.",
        f"* Across {len(comparisons)} separate building closures, {summary['nonempty']} have dated "
        f"exposure. With campus moves, {summary['recovered_min']:,} of {summary['affected_min']:,} "
        f"room minutes remain in use. The retained subset posted under course numbers 100–399 is "
        f"{summary['ug_min']:,} of {summary['affected_ug_min']:,} minutes. Each simultaneous booking "
        "uses one room regardless of how many catalog names occur.",
        f"* {missing:,} of {summary['affected_blocks']:,} blocks are absent from the chosen repairs. "
        f"{summary['missing_no_equivalent']} have no equivalent room, "
        f"{summary['missing_prior_booking']} face existing bookings and "
        f"{summary['missing_closed_or_out_of_scope']} have no in-scope open alternative after the closure. "
        f"The other {summary['missing_joint_search']} have individual options but are omitted in the joint "
        "solution. Another optimum might select a different set of blocks.",
        f"* Against version 2, a smaller room-size difference was possible in "
        f"{b['excess_better']} buildings. The total difference changed by {b['excess_delta']:+,} "
        f"places across moves. Each minute total and the number of cross-building moves agree "
        f"in all {b['cases']} cases. The new search was slower for {b['slower']} buildings.", "",
        "The first priority preserves minutes for 100–399 postings. The next preserves all minutes. "
        "Then minimize moves across buildings and, last, the sum of nominal room-size increases. "
        "A single room can count on multiple unrelated dates and in several trials. No additional "
        "enrollment is implied. Excluded rooms, undated records and unobserved constraints remain unknown.", "",
        "## Each building, one closure at a time", "",
        "Both time columns include schedule decoding and an independent interval audit. "
        "The third version also checks the optimality bounds. A dash indicates no dated exposure. "
        "A blank record is never treated as spare capacity.", "",
        "| Closed building | Affected min | Kept min | Blocks moved / affected | v2 excess | v3 excess | v2 s | v3 s | v3 proof |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for old, new in comparisons:
        require(old["scenario"] == new["scenario"], "Mismatched building cases")
        require(all(old[x] == new[x] for x in ("affected_min","retained_min","retained_ug_min",
                                                "different_building")), "Unreported change")
        name = new["scenario"].split("/",1)[1].replace("|", r"\|")
        row = ["—"] * 5
        if new["affected_min"]:
            row = [f"{new['affected_min']:,}", f"{new['retained_min']:,}",
                   f"{new['moved']}/{new['blocks']}", f"{old['excess_places']:,}",
                   f"{new['excess_places']:,}"]
        status = "No exposure" if not new["affected_min"] else (
            "Open" if not new["all_exact"] else "Direct" if not new["contested_components"] else "Matched bound")
        lines.append("| " + " | ".join([name, *row, f"{old['runtime_s']:.4f}",
                                         f"{new['runtime_s']:.4f}", status]) + " |")
    require(sum(new["affected_min"] > 0 for _,new in comparisons) == summary["nonempty"], "Exposure mismatch")
    lines += [
        "", "## Verification", "",
        f"After discarding provably dominated options, {b['pairwise_exclusions']:,} "
        f"pairwise room conflicts are covered by {b['cliques']:,} exclusion groups. "
        f"Of {len(costs)} contested components, {len(phases)} optimization phases were needed. "
        f"{prices} phases used prices suggested by a linear program and {extra} used integer search. "
        "The independent checker starts with the dated intervals, rebuilds the candidate domains "
        "and verifies every positive exclusion price with exact rational arithmetic. Uncontested "
        "policies use direct comparisons. A paid exclusion is valid only for mutually incompatible moves.",
        "", f"Common preparation took {study['prepared_s']:.3f} s. Maximum recorded search "
        f"{max(x['search_s'] for x in allrows):.3f} s, delivery {max(x['runtime_s'] for x in allrows):.3f} s, "
        f"peak process memory {max(x['peak_mib'] for x in allrows):.1f} MiB. "
        "The caps are 10 s, 30 s and 1,024 MiB. A separate replay job ran on this computer. "
        "These are single-run measurements.", "",
        f"[Code at measurement](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/commit/{study['environment']['commit']})"
        " · [Study design](cliques.json) · [Full evidence](priced-results.json)"
        " · [Second trial](PAIRED.md) · [Inputs and limitations](README.md)", "",
        "Run `python -m university.champaign.priced_ledger --full` to check the entire archive without "
        "repeating the timed search.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="Independent calendar and dual replay")
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    report = table(reviewed(full=args.full))
    if args.build:
        REPORT.write_text(report, encoding="utf8", newline="\n")
    require(REPORT.read_text("utf8") == report, "Changed proof table")
    print(RELEASE)
