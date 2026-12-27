"""Human-readable evidence with units, source pages and denominator examples."""

from __future__ import annotations

from fractions import Fraction

from .review import DESIGNS, METRICS, UNITS


def percent(ratio):
    return f"{float(Fraction(ratio) * 100):.2f}%"


def markdown(x):
    o = x["evidence"]
    src = o["details"]
    docs = o["details"]["documents"]
    a, b, c = (docs[key]["url"] for key in ("lats2016", "asee2016", "asee2017"))
    scale = o["scale"]
    rows = []
    for key in DESIGNS:
        split = key == DESIGNS[1]
        label = "Random split means" if split else "Same term"
        for unit in UNITS:
            for metric, title in zip(METRICS, ("RMSE", "MAE", "Median AE")):
                values = src[key][unit][metric]
                factor = o["comparisons"][key][unit]["relative_reduction"][metric]
                rows.append(f"| {label} | {unit} | {title} | {values[0]} | "
                            f"{values[2 if split else 3]} | {percent(factor)} |")
    text = "\n".join(rows)
    examples = []
    for z in x["illustrative_histograms"]:
        h = z["counts_by_changes"]
        examples.append("| " + " | ".join(str(h.get(str(i), 0)) for i in range(4))
                        + f" | {z['multiple_changes']} |")
    witnesses = "\n".join(examples)
    return f"""# Illinois · What exam reservations reveal

伊利诺伊大学厄巴纳－香槟分校的记录显示，实际可预约的时段会影响考生选择。取消比例按预约计，未改约比例按学生与考试的组合计。公开论文没有给出逐人选课需求、落选记录或完整资源清单。此项仅用作研究参考，不能计入全校验收。

## Distinguishing the populations

* [ASEE 2016, PDF pp. 3–5]({b}#page=3) describes eight large courses across computer science, electrical and computer engineering, and mechanical engineering in fall 2015. Over 3,000 distinct students took over 20,000 exams across the semester. The booking study covers September 1 through December 12. The semester counts lack an undergraduate-only breakdown and cannot serve as the booking denominator.
* That study describes 49 general seats, four separate low-distraction seats, a temporary 40-seat lab in finals week and seven part-time proctors. It describes a daily planning target of at most 85% and typical windows of three to five days. These figures give no seat-level availability or proctor shifts. The historical one-hour booking and change cutoff applies to that study.
* [L@S 2016, PDF pp. 1–2 and 4]({a}#page=2) discusses undergraduate behavior, describes nine large courses and uses a simultaneous maximum of 45. The different course counts and seat figures remain unresolved. We keep both descriptions and never combine them into one inventory.
* The [ASEE 2017 abstract]({src['abstract']}) reports approximately 50,000 reservations across spring 2015 through spring 2016. Its [fall 2015 comparison]({c}#page=8) excludes unusual exams such as makeups and retains final choices after changes. A decision depends on the exam, the available slots at booking and the chosen slot. Forced placements need separate handling.

## Why a cancellation is a different unit

[The behavioral study, PDF p. 5]({b}#page=5) reports cancellations for 42% of reservations. In 58% of student–exam instances there was no change. A sequence of replacement bookings contributes multiple reservations to a single instance. Over 23% of bookings were made within 24 hours, over half within three days and over 55% of rescheduling actions within 24 hours of the exam. These are overlapping or differently defined groups.

The following two **invented arithmetic examples** both match the two printed percentages exactly. Each chain ends in one retained booking and every cancellation has one replacement. Real cases can also end without a replacement.

| No change | One change | Two changes | Three changes | Chains with repeated changes |
| ---: | ---: | ---: | ---: | ---: |
{witnesses}

Both have 2,100 cancellations in 5,000 bookings and 1,682 unchanged chains out of 2,900. Even under the simplified model the aggregate percentages leave the number of repeated changes undetermined. The examples carry no evidentiary weight for how many students were served.

## Checking the published prediction errors

The [same-term model comparison]({c}#page=9) and [16 random reservation splits]({c}#page=11) report errors in reservation counts. The two-factor model combines the hour of the week and position within the exam window. For the splits, 70% of reservations trained each model and the remaining 30% tested it, with training occupancy deducted from available capacity. These tests can share a term, courses and students. A new-term or new-campus result cannot be inferred.

| Design | Per | Error | Uniform | Two factors | Relative drop |
| --- | --- | --- | ---: | ---: | ---: |
{text}

Relative drop uses one minus the ratio of printed errors, calculated separately in each row. For random splits it is a ratio of means. The split design has a smaller test load. Comparing raw errors across designs would confound scale with predictive quality. The two single-factor models have daily median absolute errors of 26.22 and 27.40, both above the uniform 22.38. A single ordering of all four models misses that exception.

### A precision check across two papers

[The earlier table]({a}#page=4) prints errors in tenths of a percent of maximum simultaneous capacity. The later per-slot table uses thousandths of a reservation. For each comparable pair take the printed percentage p and reservation error e. Under nearest rounding with both endpoints allowed, the implied scale lies between 100(e − 0.0005)/(p + 0.05) and 100(e + 0.0005)/(p − 0.05).

Intersecting all {scale['pairs']} intervals gives [{scale['lower']}, {scale['upper']}]. The sole integer is {scale['first_integer']}, consistent with the early paper. This arithmetic check establishes unit compatibility. It cannot prove shared records or independent replication. We count neither comparison as a new school-level experiment.

## Reproduction

Run from the repository root.

~~~text
python -m university.provenance.illinois_assessments --out output/dec27/provenance/uiuc_cb
python -m unittest university.provenance.illinois_assessments.test_review
~~~

The offline build checks the frozen facts, recomputes ratios with exact fractions and separates illustrative histograms from observations. The source manifest lists PDF page numbers and byte digests. A separate optional check uses PyMuPDF 1.28.2 and retrieves the three public PDFs at low frequency. It compares byte digests, selected behavioral labels and all numeric cells in the cited error tables in memory.

~~~text
python -m university.provenance.illinois_assessments.fetch
~~~

All three documents were checked twice on December 27, 2026 UTC. No reservation records were collected. The paper data cannot identify initial course requests, unmet demand, instructor permissions, eligibility or simultaneous seat supply. Formal acceptance and recovery fields stay null.
"""
