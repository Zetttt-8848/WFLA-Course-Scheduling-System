"""Render the measurement ledger and the separate conditional calculations."""

from __future__ import annotations

import argparse

from . import berkeley as m

DOC = m.HERE / "BERKELEY.md"


def report(data):
    computed = m.derive(data)
    d, src, fig = data["design"], data["sources"], data["figure"]
    paper = src["pdf"]
    revision = src["repository"] + "/blob/" + src["commit"] + "/"
    a, b, error = m.calibration(fig)
    by_tolerance = computed["fits"]
    fits = [g[0] for g in by_tolerance[m.DEFAULT]]
    participants = d["participants"]
    compared = d["university_pairs"] + d["college_pairs"]
    total = d["protocol_control"] + d["protocol_intervention"]
    odds = computed["odds_visible"]
    values = computed["chi2_probabilities"]
    table3 = data["table3"]
    lines = [
        "# Berkeley · How workload information changed course choices", "",
        f"**{participants} undergraduates · One college · Hypothetical course pairs**", "",
        f"[Borchers and Pardos, 2025]({src['article']}) asked participants to choose between two courses "
        "meeting the same requirement. The catalogue experiment varied whether students saw predicted "
        "workload. The study provides a reason to measure mental effort, time and stress separately. "
        "It does not estimate the effect of attending several demanding classes in a row.", "",
        "The prompts omitted meeting time, location and seats. Choices were elicited in a survey. "
        "There is no verified request population, assignment record or campus feasibility measure here. "
        "The sample includes 11 first-year students and 50 in later years. The study term and a "
        "representative grade-by-major distribution remain unverified.", "",
        "## What can be checked directly", "",
        "| Source | Reported design or result | Arithmetic check |", "| --- | --- | --- |",
        f"| [OSF preregistration]({src['protocol']}) · questions 6, 7, 11 and 13 "
        f"| {d['protocol_control']} control and {d['protocol_intervention']} intervention choices per participant. "
        f"Target {d['target']}, recruitment goal {d['recruitment_goal']}. | At the reported sample size, "
        f"{computed['planned']:,} choices would be expected under this design. |",
        f"| [Article, §§3.1–3.3]({paper}#page=5) | {d['university_pairs']} university and "
        f"{d['college_pairs']} college pairs, {d['table1_ratings']:,} ratings. "
        f"| {participants} × {compared} = {d['table1_ratings']:,}, "
        f"{computed['discrepancy']} fewer than the preregistered design at the same sample size. |",
        f"| [Procedure, §3.5]({paper}#page=8) | The same {total} pairs for all students, half under "
        f"each condition. | The two descriptions differ by {total-compared} prompts per participant. |",
        f"| [Predictions, §3.3]({paper}#page=6) | Workload predictions for {d['courses_with_predictions']} unique courses. "
        f"| {total} common pairs could display at most {total * 2} courses, a difference of "
        f"{computed['course_excess_over_shared_pairs']}. A larger pool could have preceded the final pairs. |",
        f"| [Table 1]({paper}#page=9) and [Table 3]({paper}#page=11) "
        f"| Both captions refer to {d['table3_ratings']:,} pairs. "
        f"| The [published model script]({revision}4-modeling.R#L29-L68) uses intervention rows for the "
        "joint workload dimensions and both conditions for the interaction model. The caption alone "
        "cannot establish the fitted row count for each model. |", "",
        f"The [prompt generator]({revision}2-generate-html.ipynb) loads a final list of pairs and "
        "alternates conditions starting with intervention. The [preprocessing code]("
        f"{revision}3-analysis.ipynb) retains completed responses with a reference field and identifies "
        "pair questions by prompt text. The [pinned code release]("
        f"{src['repository']}/tree/{src['commit']}) contains no final pair file or model input table. "
        "Its exports directory contains only a placeholder. We cannot tell how many questions were "
        "presented, skipped, filtered or otherwise changed from the protocol.", "",
        "## A separate calculation from Figure 4", "",
        f"The [published plot]({paper}#page={fig['pdf_page']}) gives three intervention proportions and "
        f"95% intervals. The [plotting code]({revision}4-modeling.R#L150-L216) counts choices in each bin "
        "and calls R's [exact binomial test](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/binom.test.html). "
        "Assuming that code produced the plot, we can test which integer totals would put all three marks "
        "of each bin in their published positions. These are conditional aggregate reconstructions.", "",
        "| Course A had lower predicted workload | Course A had fewer credits | A choices / ratings | "
        "Fraction choosing A | Equivalent pairs per participant if complete |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for mark, (k, n) in zip(fig["marks"], fits):
        label = ["Yes" if mark[f] else "No" for f in ("less_predicted", "less_credit")]
        lines.append(f"| {label[0]} | {label[1]} | {k} / {n} | {k/n:.2%} | {n/participants:g} |")
    lines += [
        "", "The code tests strictly lower values. A no can include a tie. The paper reports no fourth "
        "bin where A has fewer credits and a higher predicted workload.", "",
        f"The fitted denominators total **{computed['plotted']:,} ratings**, "
        f"{computed['planned_intervention_gap']} below the planned intervention count. If these ratings "
        f"and Table 3 share the same data, the control remainder is {computed['residual_control_if_common']:,}. "
        f"Dividing by {participants} gives 28 and 27. That split agrees with alternating conditions "
        f"over {compared} complete pairs. It is one possible explanation. The graph does not reveal "
        "which questions any person saw. Repeated decisions by the same participant can be correlated. "
        "We use the intervals solely to check the graphic, without treating repeated ratings as independent "
        "evidence about the population.", "",
        "### Numerical checks", "",
        f"The eight horizontal grid lines span probabilities 0.40 through 0.75. In PDF points from "
        f"the top, the fitted axis is y = {a:.6f} − {b:.6f}p, with a maximum grid error of "
        f"{error:.6f} points. We read the centre of each dot and the ends of each vertical stroke. "
        f"For denominators 1 through {computed['planned']:,} we retained every integer numerator "
        "consistent with the dot. For each candidate k of n we checked that the lower bar encloses the "
        "root of Pr(X ≥ k) = 0.025 for X binomial with n trials. We applied the same check to n − k "
        "at the complementary upper endpoint.", "",
        "Both a floating-point upper-tail calculation and a separate rational-axis, 42-digit decimal "
        "lower-tail calculation agree at 0.010 points. The bounds describe agreement with drawing "
        "coordinates. Changing the axis or confidence method requires a new analysis.", "",
        "| Allowed error in PDF points | First bin | Second bin | Third bin |",
        "| ---: | --- | --- | --- |",
    ]
    for tolerance in m.TOLERANCES:
        cells = [", ".join(f"{k}/{n}" for k, n in row) for row in by_tolerance[tolerance]]
        lines.append(f"| {tolerance/1000:.3f} | " + " | ".join(cells) + " |")
    lines += [
        "", "## What the odds ratios can support", "",
        f"[Table 1]({paper}#page=9) reports conditional odds ratios of "
        f"{data['table1']['time'][0]} for lower time load, {data['table1']['mental'][0]} for lower mental "
        f"effort and {data['table1']['stress'][0]} for lower stress. The pairwise comparisons in "
        f"[Table 2]({paper}#page=11) use one degree of freedom. Recomputing the tail probabilities "
        "from the printed chi-square statistics gives the following checks.", "",
        "| Comparison | Statistic | Published p | Recomputed p |", "| --- | ---: | ---: | ---: |",
    ]
    for k, name in (("time_mental", "Time and mental effort"), ("time_stress", "Time and stress"),
                    ("mental_stress", "Mental effort and stress")):
        chi, p = data["table2"][k]
        lines.append(f"| {name} | {chi} | {p} | {values[k]:.5g} |")
    lines += [
        "", "The difference between mental effort and stress does not clear a 0.05 threshold here. "
        "These results do not determine how much weight each person would put on workload or justify "
        "a fixed penalty for consecutive classes.", "",
        f"In [Table 3]({paper}#page=11), the control group is the reference. A reported interaction is "
        "a **ratio of odds ratios**. The estimated within-intervention odds ratio combines that term "
        "with the corresponding control coefficient on the odds scale, holding the other indicators fixed.", "",
        "| Indicator | Control | Interaction | Implied intervention |", "| --- | ---: | ---: | ---: |",
    ]
    for k, name in (("credit", "Fewer credits"), ("predicted", "Lower predicted workload")):
        lines.append(f"| {name} | {table3[k]} | {table3[k+'_visible']} | {odds[k]:.4f} |")
    lines += [
        "", "Products use the printed rounded estimates. Coefficient covariances would be necessary to "
        "compute their uncertainty. The interaction p-values cannot be assigned to these products.", "",
        "## Reproduction", "",
        f"Checked {data['checked']}. [Measured coordinates and source fingerprints](berkeley.json) "
        "support offline replay. The first three commands are local. The last one optionally uses "
        "PyMuPDF and public HTTPS to recheck the publisher's PDF, registry answers and pinned repository "
        "inventory. It reads no response files and executes no external code.", "",
        "~~~sh", "python -m university.provenance.empirical_requests.berkeley_report",
        "python -m university.provenance.empirical_requests.figure_check",
        "python -m pytest -q university/provenance/empirical_requests/test_berkeley.py",
        "python -m university.provenance.empirical_requests.source_check --fetch", "~~~", "",
        "A rate-limited GitHub API can prevent the last check. If you already have a copy of the "
        "pinned public repository, save the output of the following command there as UTF-8. "
        "Pass its path with `--fetch --inventory FILE`. This compares every path and blob identifier. "
        "The supplied list alone cannot attest to its origin. The article and registry are still checked.", "",
        "~~~sh", "git ls-tree -r " + src["commit"] + " > inventory.txt", "~~~", "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    content = report(m.load())
    if args.build:
        DOC.write_text(content, encoding="utf8", newline="\n")
    m.require(content == DOC.read_text("utf8"), "Report differs")
    print(m.CHECKSUM, len(list(m.progress_rows())))
