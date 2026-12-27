"""Produce an aggregate-only, source-linked description for readers and reviewers."""

from .extract import URL
from .metrics import AUDITED


def number(n):
    return "—" if n is None else f"{n:,}"


def markdown(report):
    left, right = report["term_reviews"]
    f, s = left["appendix"], right["appendix"]
    sf, ss = left["stem"], right["stem"]
    layout, controls = report["extraction"], report["published_controls"]
    af, au = left["division"], right["division"]
    parts = [
        "# Course demand beyond the waitlist at UC Berkeley", "",
        f"Among the selected undergraduate courses, {f['rows_zero_queue_with_rejections']} in fall 2024 and "
        f"{s['rows_zero_queue_with_rejections']} in spring 2025 had an empty published waitlist alongside "
        "unsuccessful attempts. A scheduling model that relies on waitlists alone would miss these records. "
        f"[Berkeley Academic Senate, July 2025]({URL}#page=5)", "",
        "**Campus-wide feasibility remains unknown.** These are historical course aggregates. "
        "They do not identify each person's initial requests, eligibility, substitutions or final schedule. "
        "The assessment denominator, numerator, hard violations and 95% outcome remain unset.", "",
        "伯克利的报告把尝试过但始终未能注册或进入候补的记录单列。每个学生在同一班次、同一学期内只计一次。"
        "同一人可尝试多班、多课，表中合计不能当成独立人数，也不能据此判断全校排课可行率。"
        "这些数据只反映本科课程，选课者本人的学籍层次未知。", "",
        "## What the university counted", "",
        f"The [March 2025 appendix]({URL}#page=5) distinguishes a course from an individual class. "
        f"The [definition on page 11]({URL}#page=11) counts an unsuccessful applicant once per class and semester "
        "after removing anyone who ever reached enrollment or a waitlist in that class. Repeated attempts in that "
        "class do not raise the count. The report does not establish a person's status in any alternate class.", "",
        f"The [selection method]({URL}#page=10) uses second-week enrollment plus the waitlist, divided by the "
        "listed limit. It screens for a limit of at least 15 and fullness of at least 100%. The recurring set "
        "requires at least three offerings across 2021–22 through 2024–25 and a full or overfull result for "
        "every relevant offering, considering fall and spring separately. The rejection rule uses enrollment "
        "history. Its precise extraction time is unspecified. A snapshot and a history count cannot be added "
        "to recover an original request list.", "",
        "## Recurring set", "",
        f"Pages [11–22]({URL}#page=11) contain {layout['appendix_offered_labels']} distinct printed course labels. "
        f"{layout['appendix_in_both_terms']} appear in both semester columns. "
        "A blank cell supplies no observation for that term. The selected courses have a history of pressure. "
        "The totals cannot describe a representative student or an unselected course.", "",
        "| Measure | Fall 2024 | Spring 2025 |",
        "| --- | ---: | ---: |",
    ]
    for k, label in [
        ("course_terms", "Printed course terms"),
        ("enrolled", "Registrations"),
        ("limit", "Sum of listed limits"),
        ("waitlisted", "Waitlist entries"),
        ("rejected", "Rejection counts summed across course rows"),
        ("rows_with_rejections", "Courses with positive rejections"),
        ("rows_zero_queue_with_rejections", "Courses with zero waitlist and positive rejections"),
        ("rejected_on_zero_queue_rows", "Rejections on those zero-waitlist rows"),
        ("rows_over_limit", "Courses with registrations above the listed limit"),
        ("rows_below_limit_with_queue", "Courses below the listed limit with a waitlist"),
    ]:
        parts.append(f"| {label} | {number(f[k])} | {number(s[k])} |")
    parts += [
        "", "The numbers describe each printed course separately. Seat limits can differ from current enrollment "
        "and do not establish free, unreserved or interchangeable seats. No row was removed and no limit was raised.", "",
        "### People represented by the rejection entries", "",
        "The paper gives class-level deduplication and course-level tables. It supplies neither the number of "
        "classes combined per course nor a same-term cross-tabulation of rejected applicants across courses. "
        "The very broad bounds below apply only to people represented in the **recurring set's rejection counts**. "
        "They cannot bound all unserved undergraduates. No one is matched across semesters.", "",
        "| Assumption | Fall 2024 | Spring 2025 |",
        "| --- | ---: | ---: |",
    ]
    for field, label in [
        ("people_among_reported_rejections", "No bound on classes behind a course row"),
        ("if_each_row_deduplicated_by_person", "Only if each printed row already counts distinct people"),
    ]:
        spans = [" to ".join(number(n) for n in term[field]) for term in (f, s)]
        parts.append(f"| {label} | {spans[0]} | {spans[1]} |")
    parts.extend([
        "", "When the number of classes per row is unknown, a positive rejection count proves only that someone "
        "is represented. In the conditional second row, the largest course count supplies the lower bound. "
        "The sum permits no overlap. More generally, for a documented maximum of m classes per course, "
        "the lower bound is the largest course count divided by m and rounded up. "
        f"The largest two rows appear on pages [{f['largest_rejection_row']['page']}]({URL}#page=21) and "
        f"[{s['largest_rejection_row']['page']}]({URL}#page=22). No such class maximum is asserted here.", "",
        "## Independent checks", "",
        f"1. The [summary]({URL}#page=5) reports {controls['summary_pages_2_and_5']['2024-fall']} and "
        f"{controls['summary_pages_2_and_5']['2025-spring']} impacted courses. "
        f"The [screening discussion]({URL}#page=10) gives {controls['screen_page_10']['2024-fall']} and "
        f"{controls['screen_page_10']['2025-spring']}. The difference is unresolved. The narrower recurring set "
        "agrees with its stated term totals.",
        f"2. The same methodology page reports {controls['undergraduate_courses_2024_25']:,} undergraduate courses "
        f"for the year, {controls['impacted_any_term']:,} impacted and {controls['routine_any_term']} repeatedly "
        "impacted. A course in both semesters contributes once to the annual count.",
        f"3. The [division summary]({URL}#page=9) totals {af['summary_rows']} and {au['summary_rows']}. "
        f"The full list adds one [FPF Social Sciences entry]({URL}#page=12) in fall. "
        "Every other listed division count agrees. FPF and Letters and Science remain separate.",
        f"4. The [fall entry on page 15, row 17]({URL}#page=15) shows a limit of "
        f"{left['below_minimum'][0]['limit']}, below the stated 15. It remains in all printed-set totals.",
        f"5. All {f['course_terms'] + s['course_terms']} main percentages agree with the published formula within "
        "half a percentage point. No course-level percentage was averaged into an institutional student rate.",
        "", "### Separate STEM comparison", "",
        f"The university's [STEM comparison on pages 6–7]({URL}#page=6) includes courses outside the recurring set. "
        "These extra observations help test whether an empty waitlist indicates no unmet interest. "
        "Registrations below the limit can coexist with unsuccessful attempts because the dates, "
        "eligible applicants and required components can differ. No cause is assigned.", "",
        "| Comparison | Fall 2024 | Spring 2025 |", "| --- | ---: | ---: |",
    ])
    for k, label in [
        ("course_terms", "STEM rows with reported numbers"),
        ("rows_below_limit_zero_queue_with_rejections", "Below limit with zero waitlist and positive rejections"),
        ("rejected_on_below_limit_zero_queue_rows", "Rejections reported on those rows"),
        ("fits_fullness_with_queue", "Displayed percentage agrees with enrollment plus waitlist"),
        ("fits_enrollment_alone", "Displayed percentage agrees with enrollment alone"),
    ]:
        parts.append(f"| {label} | {number(sf[k])} | {number(ss[k])} |")
    parts.extend([
        "", f"The spring STEM percentages depart from the published formula on "
        f"{ss['course_terms'] - ss['fits_fullness_with_queue']} rows. All {ss['course_terms']} are consistent "
        f"with enrollment alone after rounding. The {right['cross_table']['stem']['also_in_appendix']} spring "
        "STEM rows also present in the main list have identical enrollment, limit, queue and rejection counts "
        "but different displayed percentages. This is a numerical observation about the table. The underlying "
        "spreadsheet formulas are unavailable.", "",
        "### Overlap between tables", "",
        "The comparison uses the exact printed course label and semester. Repeated entries match in all four "
        "underlying counts. When combining the tables, each key contributes once, retaining the main-list "
        "percentage when available. Course aliases and cross-listings cannot be resolved from these labels.", "",
        "| Subject table | Fall rows | Already listed | Spring rows | Already listed |",
        "| --- | ---: | ---: | ---: | ---: |",
    ])
    for k, label in [("stem", "STEM"), ("composition", "Reading and composition"),
                     ("cultures", "American cultures"), ("language", "Language")]:
        u, v = left["cross_table"][k], right["cross_table"][k]
        parts.append(f"| {label} | {u['rows']} | {u['also_in_appendix']} | {v['rows']} | {v['also_in_appendix']} |")
    all_f, all_s = left["union_of_printed_tables"], right["union_of_printed_tables"]
    parts.extend([
        "", f"Across all printed tables, {layout['course_labels_across_all_tables']} labels yield "
        f"{all_f['course_terms']} observed fall course terms and {all_s['course_terms']} spring course terms. "
        f"Their rejection sums are {all_f['rejected']:,} and {all_s['rejected']:,}. "
        "These broader totals include the recurring set. Do not add them to it.", "",
        "## Division reconciliation", "",
        "The first number counts entries in the full list. The second comes from the division summary. "
        "A dash means the division is absent from that summary. The aggregate data file also gives division "
        "totals for registrations, limits, waitlists and rejections. Units with only one or two listed courses "
        "are pooled for those sums to avoid reproducing small source tables.", "",
        "| Academic unit | Fall list | Fall summary | Spring list | Spring summary |",
        "| --- | ---: | ---: | ---: | ---: |",
    ])
    for a, b in zip(af["counts"], au["counts"], strict=True):
        if a["unit"] != b["unit"]:
            raise ValueError("Division order changed")
        parts.append(f"| {a['unit']} | {a['appendix']} | {number(a['summary'])} | "
                     f"{b['appendix']} | {number(b['summary'])} |")
    parts.extend([
        "", "## Reproduce the checks", "",
        f"The [Senate site](https://academic-senate.berkeley.edu/) carries a UC Regents copyright notice. "
        f"No redistribution license specific to the [memo]({URL}) was identified. "
        "See the [campus notice guidance](https://technology.berkeley.edu/copyright-notices-campus-websites). "
        "This directory supplies project calculations, code and source locators. It omits the PDF, page images, "
        "course-row transcripts and personal data.", "",
        f"The two independent parsers agreed on {sum(layout['physical_rows'].values())} physical data rows, "
        f"including {layout['appendix_numeric_fields']:,} numerical fields in the main course list. "
        "One places text within vector cell boundaries. The other uses a separate PDF library's table detector. "
        "The numbers stated in the prose on pages 2, 5 and 10 were checked separately and saved as controls. "
        "Both parsers read the same publication, so they cannot establish that the university's inputs were complete.", "",
        "Run from the project root. The first two commands use only the frozen aggregates and tests. "
        "The PDF replay needs the project's research dependencies. It verifies the file digest before parsing. "
        "The optional fetch reads the public memo in memory and respects the host's access policy.", "",
        "\x60\x60\x60sh",
        "python -m university.provenance.berkeley_demand",
        "python -m unittest university.provenance.berkeley_demand.test_demand",
        "python -m pip install -r requirements-research.txt",
        "python -m university.provenance.berkeley_demand --fetch",
        "\x60\x60\x60", "",
        "For a local copy named senate.pdf, run either parser or compare both. The comparison also needs "
        "pdfplumber. The output directory receives aggregate results only.", "",
        "\x60\x60\x60sh",
        "python -m pip install pdfplumber==0.11.9",
        "python -m university.provenance.berkeley_demand --pdf senate.pdf --parser both --out output/berkeley-demand",
        "\x60\x60\x60", "", f"Original PDF SHA-256 \x60{report['source']['sha256']}\x60", "",
        f"Reviewed aggregate digest \x60{AUDITED}\x60", "",
    ])
    return "\n".join(parts)
