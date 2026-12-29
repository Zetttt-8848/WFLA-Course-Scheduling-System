"""Generate the public tables. Preserve year-by-program detail outside the narrative."""
from __future__ import annotations

from .collect import SETTINGS, STAFF
from .review import verification

DASH = "—"


def row(*fields):
    cells = [DASH if x is None else f"{x:,}" if type(x) is int else str(x) for x in fields]
    return "| " + " | ".join(cells) + " |"


def render(inputs):
    v = verification(inputs)
    extra = v["extra"]
    count = v["academic"]
    total = sum(sum(a["program_rows"].values()) for a in count)
    copies = sum(sum(a["excluded_copies"].values()) for a in count)
    doc = ["# MIT · Counting undergraduates, faculty and course requests", "",
           "In Fall 2019 the Registrar counted **4,530 undergraduates**. A table with **4,820 major "
           "entries** also includes 290 second majors. A scheduling study used **4,287 people** "
           "and historical course selections to model a different academic year. None of these "
           "three figures measures the full set of original requests in a held-out term.", "",
           "2019 年秋季的 4,530 名本科生已含 14 名未列年级的特殊本科生。第二专业的 290 条登记不能再加到人数中。"
           "一篇日历规划研究的 96% 是特定模型中在校满足的学生与课程需求人次占比。"
           "公开证据不足以判断有多少名学生同时获得全部所需课程和组件。全校 N、K、硬违规数和验收状态均留空。", "",
           "[Download the ten-year Excel comparison](mit.xlsx?raw=1) · "
           "[Detailed observations](observed.json) · [Faculty by school and role](staff.json) · "
           "[Source notes and calendar table](sources.json) · [Counting checks](review.py) · "
           "[Field guide and reproduction](METHOD.md)", "",
           "## Read the workbook", "",
           "The nine sheets combine 2017–2026 enrollment and 2017–2025 faculty data. "
           "Filter Programs by year, school, code and primary or secondary role. Use the blue keys to "
           "open the source tables. The 908 program records retain 85 verified cross-school copies "
           "in separate columns. Major counts gives 554 code-level comparisons. Composition preserves "
           "the unresolved difference between two sources. Calendar uses a different unit of analysis.", "",
           "## Reconcile enrollment before using it", "",
           f'The [Registrar’s annual series]({SETTINGS["all"]}) provides the three campus totals. '
           "Each annual link below leads to a separate official table. The first five columns after "
           "term are years of study, including the fifth year. The undistributed special category "
           "sits outside those five columns. Undesignated sophomores are already in year two. "
           "A second major is an extra registration. An entry in the majors total can also be an "
           "administrative non-major category.", "",
           row("Fall","1","2","3","4","5","Special","UG","2, undeclared","Second","Entries","Grad","All"),
           row("---",*(["---:"]*12))]
    for item,x in zip(inputs,count,strict=True):
        links = item["sources"]
        doc.append(row(f'[{x["year"]}]({links["primary"]["url"]})',
                       *(x["standing"][str(y)] for y in range(1,6)),
                       x["special"],x["undergraduates"],x["undeclared_year2"],
                       f'[{x["second_majors"]}]({links["secondary"]["url"]})',
                       f'[{x["published_entries"]:,}]({links["check"]["url"]})',
                       x["graduates"],x["headcount"]))
    doc += ["",f"These 21 tables supply {total:,} program-by-role and year-of-census records. "
            f"The reader separately checks {copies} repeated joint-program rows against their "
            "primary copies. It preserves the other school affiliation without duplicating a person. "
            "The [2024–2026 version](../../census/mit.py) is checked against the same school totals. "
            "No ranking or course number is used to infer a student's year.", "",
            "### Differences that survive the total checks", "",
            "- [2021 standing](https://registrar.mit.edu/statistics-reports/enrollment-statistics-year/2021-2022) "
            "lists 6 primary records under Music and Theater Arts, XXI-M. The "
            "[majors count](https://registrar.mit.edu/stats-reports/majors-count/2021-2022) "
            "has 5 under XXI-M and 1 under XXI-M2. The two labels sum to 6. "
            "The separate year of the latter entry is unknown.",
            "- [2022 second majors](https://registrar.mit.edu/stats-reports/double-major/2022-2023) "
            "show a fourth-year entry in Civil and Environmental Engineering, I-ENG. "
            "[The majors table](https://registrar.mit.edu/stats-reports/majors-count/2022-2023) "
            "instead includes a secondary entry in Chemical Engineering, X-ENG and shows no "
            "secondary count in I-ENG. This is a difference of one in either direction. "
            "It does not identify a person or establish a transfer.",
            f'- The [International Students Office]({SETTINGS["iso_url"]}) lists 4,527 undergraduate '
            "and 14 special undergraduate records in its 2019–20 composition table. "
            f'Summing these categories gives {extra["iso_counts_with_special"][0]:,}, '
            "11 above the Registrar number. Graduate plus special graduate differs by 6 in the same "
            "direction. Excluding 1,882 exchange and visiting entries leaves a total 17 higher. "
            "Both tables reconcile internally. Their precise coverage difference remains unknown.", "",
            "## Faculty serving more than one school", "",
            "The first three roles below add up to the published faculty count. The broader staff "
            "total also contains a combined lecturer and emeritus category, instructors including "
            "technical instructors, and a combined practice and adjunct category. The last two "
            "columns show affiliation totals before and after accounting for shared appointments. "
            "Each link opens the relevant official edition. A dash means the table gives no "
            "separate overlap count.", "",
            row("October","Prof.","Assoc.","Asst.","Lect. etc.","Instr.","Practice etc.","Staff","Gross","Shared","Faculty"),
            row("---",*(["---:"]*10))]
    for r in [*STAFF["rows"],STAFF["current_html"]]:
        year = r.get("year",2025)
        t = v["faculty"][year]
        link = r["url"]+(f'#page={r["pages"]["staff"]}' if year!=2025 else "")
        doc.append(row(f"[{year}]({link})",*r["staff"],t["affiliations"],t["reported_shared"],r["faculty"]))
    paper = SETTINGS["paper"]
    doc += ["", "The 2020 count of 1,064 professors equals 1,195 school affiliations less 131 "
            "shared between Engineering and Computing. By October 2025 the note spans **five** "
            "other schools. Subtracting only the 146 shared with Engineering would leave an "
            "overcount of 13. The other shares are 7 with Humanities, Arts, and Social Sciences, "
            "3 with Science, 2 with Architecture and Planning, and 1 with Management. "
            "These are institutional headcounts. The advising relationship, role on an actual "
            "undergraduate section, teaching load, room availability and permission to cover an "
            "absence all require additional evidence.", "",
            "## What did the scheduling study measure?", "",
            f'Barnhart and coauthors, [Course Scheduling Under Sudden Scarcity]({paper["doi"]}), '
            f'describe two different data sets in [section 3.1, pages 17–18 of the manuscript]({paper["file"]}#page=17). '
            "The following checks use the public summary, with no individual registrations or schedules.", "",
            row("Study","People","Courses","Distinct sets","People with a unique set, limits","Scope"),
            row("---","---:","---:","---:","---:","---"),
            row("Calendar",4287,620,4054,"3,821–4,053","Undergraduate proxy from 2019–20"),
            row("Sloan timetable",1455,114,763,"71–762","Fall 2020 planning, mixed scope unresolved"), "",
            "For N people in D nonempty sets, at least 2D − N have a set that nobody else has, "
            "with a floor of zero. If N exceeds D, at least one set repeats. Both limits follow "
            "by distributing the extra members. They constrain aggregation by identical course "
            "baskets. The same basket does not establish identical eligibility, accommodations or "
            "availability.", "",
            "The calendar study used past enrollment before preregistration. It filtered actual "
            "2019–20 choices to courses taken by at least a tenth of historical graduates in a "
            "student’s major, based on the 2019 and 2020 graduating classes, and added missing "
            "prerequisites. It reported averages of 6.57 modeled requirements for first-years and "
            "3.40 for seniors. In the Sloan case, enrollment from Fall 2019 was supplemented by "
            "sampling for new offerings. The 115 faculty members and 26 rooms with mean capacity "
            "19.46 belong to that separate case.", "",
            f'[Table 3, manuscript page 22]({paper["file"]}#page=22) compares course requirements under '
            "hypothetical calendars. Its percentages count course requirements across people. "
            "Three flexible terms show 96% on campus, 3% off campus and 1% unsatisfied, after "
            "720 minutes with a 2.4% reported optimality gap. The two-term by-year comparison "
            "reports 51%, 43% and 6% respectively. "
            f'[MIT’s June decision]({SETTINGS["news_june"]}) retained two semesters. '
            f'[The July announcement]({SETTINGS["news_july"]}) prioritized seniors and certain students '
            "unable to study elsewhere. The three-term case is a policy comparison.", "",
            "### Why the missing distribution matters", "",
            "Take a separate arithmetic illustration with 100 people and 10 requirements each. "
            "Ten missed requirements leave 990 of 1,000 fulfilled. If ten different people each miss "
            "one, 90 finish. If one person misses ten, 99 finish. The same course-level figure can "
            "lie on both sides of the project's person-level test. These examples do not estimate "
            "the MIT study's outcome.", ""]
    return "\n".join(doc)
