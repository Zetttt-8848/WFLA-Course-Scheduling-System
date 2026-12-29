"""Render the UC access review from the screened comparison and survey evidence."""

from .access import HERE, derive, load

DOC = HERE / "ACCESS.md"


def report(x):
    result, urls = derive(x), x["sources"]
    b, u = x["berkeley"], x["ucla"]
    t = u["tables"]
    lines = [
        "# What can be measured before and after enrollment?",
        "",
        f"Checked {x['checked']}. Historical reference evidence for two UC campuses. "
        "Neither source identifies complete request bundles for a term. Neither yields a campus success rate.",
        "",
        "## Berkeley · four matched mathematics offerings",
        "",
        "The [training packet](%s) on PDF pages 7–8 and 15 and the "
        "[dashboard exercise](%s) on pages 12–13 show one comparison twice. "
        "The display selects spring 2013 and contrasts it with spring 2012 at week −06, "
        "before instruction. Its filters select lower-division mathematics and primary offerings. "
        "The level describes courses. Student standing is unknown."
        % (urls["training"][0], urls["homework"][0]),
        "",
        "The historical rejection field counts distinct people per section and snapshot week. "
        "The definition includes both eligibility failures and full sections. For that reason the "
        "comparison includes all four visible courses with exactly one offering in each period. "
        "The other five visible courses have two or three offerings. Combining their section counts "
        "could count a person more than once within a course. Neither the screenshot nor this screen "
        "defines a complete departmental population.",
        "",
        "The arrow goes from 2012 to 2013. The last column follows **2012 alone** from week −06 "
        "to the posted end of term. These are net changes.",
        "",
        "| Math | Limit | Enrolled | Fill | Waiting | Rejected | 2012 net change |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for course in ("1A", "32", "55", "16A"):
        pairs = zip(b["spring_2012"][course], b["spring_2013"][course])
        cells = [f"{a} → {c}" + ("%" if i == 2 else "") for i, (a, c) in enumerate(pairs)]
        lines.append(f"| {course} | " + " | ".join(cells) + f" | {result['eot_growth'][course]:+d} |")
    e, c = result["change"]["32"]
    lines += [
        "",
        "For Math 32, enrollment growth at the old limit accounts for "
        f"{e} percentage points of the {e+c}-point fill increase. Holding the new enrollment fixed "
        f"and then halving the limit adds {c} points. This calculation depends on the order of "
        "the two steps. It attributes no cause. Math 55 shows why a larger class can still have "
        "a longer queue. Its limit rose by 60, enrollment by 50 and its queue by 14, while "
        "reported rejections fell by 13.",
        "",
        "### Conditional overlap bounds",
        "",
        "Assume the queue also counts distinct people per section at that instant. If its count is Q "
        "and the rejection count is R, their intersection can range from zero through min(Q,R). "
        "For each section the union therefore lies between max(Q,R) and Q+R. The number rejected "
        "outside that section’s queue lies between max(0,R−Q) and R. Summing these intervals counts "
        "**person–section incidences**. A person can occur in several sections.",
        "",
        "| Spring | Limits | Enrolled | Queue | Rejections | Union | Rejected outside own queue |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for year, r in zip((2012, 2013), result["terms"]):
        lo, hi = r["union"]
        a, z = r["rejected_only"]
        lines.append(f"| {year} | {r['limit']} | {r['enrolled']} | {r['queued']} | "
                     f"{r['rejected']} | {lo}–{hi} | {a}–{z} |")
    n6, v6 = t["6"]
    n7, v7 = t["7"]
    n7b, v7b = t["7b"]
    other = v7["other"][0]
    conflict = v7b["conflict"][0]
    major = v7b["major"][0]
    low, high = result["coded_union_if_complete"]
    lines += [
        "",
        "Both visual readings give 83 for Math 1A in 2013. The embedded images have limited "
        "resolution. Even under an alternative reading of 63, the lower bound for incidences "
        "outside the queue would remain positive at 23. Math 32 alone supplies 10. "
        "None of these bounds establishes an unmet eligible request. The publications lack "
        "links to enrollment, alternatives, later activity and the rest of each person’s schedule.",
        "",
        "An [exploratory digit comparison](access_digit.py) uses 19 manually located controls "
        "in each dashboard. For a five-pixel-high digit it divides the darkness on the second "
        "scan line by that on the fourth. A 6 has less ink at the top right than an 8. "
        "With four-pixel windows, the training image gives 0.844 for the first digit, "
        "above the largest 6 (0.669) and within the range for 8 (minimum 0.775). "
        "The corresponding exercise values are 0.848, 0.729 and 0.777.",
        "",
        "These coordinates and widths were explored after viewing the images. The images represent "
        "one observation and the controls include repeated values. Changing to three or five pixels "
        "keeps the training comparison but makes the exercise controls overlap. Shifting left one pixel "
        "makes the controls overlap in both. Shifting right supports 8 in the first and leaves a gap "
        "between controls in the second. This check cannot resolve the ambiguity by itself. Reading "
        "63 instead gives 93 rejections, 159–229 union incidences and 23–93 outside the queue.",
        "",
        "The same exercise describes a separate example, Math 1B lecture 002. The queue stayed "
        "near 50 over the first six registration weeks. Two increases in the limit within two "
        "weeks accompanied a much shorter queue. The source cautions that people could have "
        "gone elsewhere. A recovery count requires linked assignment histories before and after "
        "each change plus the applicable limits, rooms and instructors.",
        "",
        "## UCLA · senior reports of access to general education",
        "",
        "The [2018 Senior Survey appendix](%s) reports on graduating students. Figure 1 "
        "on PDF page 151 concerns respondents who completed most general education requirements "
        "at UCLA. The last item asks whether they could enroll in the courses needed to satisfy "
        "those requirements. Admission type describes their route into UCLA. "
        "The bars report agreement on a four-point scale." % urls["survey"][0],
        "",
        "| Admitted as | Answers | Compatible four-way counts, number of possibilities | "
        "Disagree or strongly disagree | Share |",
        "|---|---:|---:|---:|---:|",
    ]
    for label, values in result["chart"].items():
        n = u["ge_item"][label][0]
        neg = sorted({sum(v[2:]) for v in values})
        counts = "–".join(map(str, neg))
        pct = "–".join(f"{100*k/n:.2f}" for k in neg)
        group = "Transfer" if label == "transfer" else "Freshman"
        lines.append(f"| {group} | {n:,} | {len(values)} | {counts} | {pct}% |")
    lines += [
        "",
        "These are reconstructions conditional on unweighted, exhaustive responses and "
        "conventional rounding to one decimal place. Each category count must reproduce its "
        "own printed percentage and the four counts must sum to the item base. "
        "The reported percentages for freshman admits sum to 100.1%. The constraints retain "
        "all compatible counts. The item covers general experience across years.",
        "",
        "### Scheduling reasons for leaving or avoiding a GE Cluster",
        "",
        f"- **Did not finish the three terms.** In Table 6 on page 159, {v6['schedule_fit'][0]} "
        f"of {n6} respondents (25.0%) selected schedule fit. The {t['6b'][1]['conflict'][0]} "
        f"conflict codes among {t['6b'][0]} qualitative respondents could overlap those selections.",
        f"- **Never enrolled.** Table 7 on page 160 has {n7:,} respondents. Of {other:,} "
        f"who marked Other, Table 7b reports {n7b:,} qualitative respondents. The gap is "
        f"{other - n7b}. The {conflict} conflict codes represent {100*conflict/n7b:.2f}% "
        f"of the coded base. For scale the same numerator divided by all Other selections is "
        f"{100*conflict/other:.2f}% and by the full Table 7 base is {100*conflict/n7:.2f}%. "
        "These rescalings do not estimate the incidence of conflicts among people who supplied no text.",
        "",
        f"The {major} major-related exclusions may overlap conflict codes. Suppose that each theme "
        f"counts a person at most once. The two themes together could then cover {conflict}–"
        f"{conflict + major} people. If every coded respondent also has at least one of the "
        f"listed themes, the {n7b + result['excess']['7b']:,} theme counts leave only "
        f"{result['excess']['7b']} counts beyond one per person. At most that many people "
        f"can have both themes, narrowing the conditional range to {low}–{high}. "
        "The published tables do not identify who submitted requests or received seats.",
        "",
        "## Reproduction",
        "",
        "From the repository root run the following commands. The last line optionally checks "
        "public PDF hashes, selected text, chart label order and survey tables using PyMuPDF. "
        "The Berkeley numbers are manual readings of the embedded images on training page 7 "
        "and exercise page 13. Recheck the two images visually if revising those readings.",
        "",
        "~~~sh",
        "python -m university.provenance.empirical_requests.access_report",
        "python -m pytest -q university/provenance/empirical_requests/test_access.py",
        "python -m university.provenance.empirical_requests.access_check --fetch",
        "~~~",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    DOC.write_text(report(load()), encoding="utf8", newline="\n")
