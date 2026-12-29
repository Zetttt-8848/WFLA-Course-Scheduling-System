# MIT · Counting undergraduates, faculty and course requests

In Fall 2019 the Registrar counted **4,530 undergraduates**. A table with **4,820 major entries** also includes 290 second majors. A scheduling study used **4,287 people** and historical course selections to model a different academic year. None of these three figures measures the full set of original requests in a held-out term.

2019 年秋季的 4,530 名本科生已含 14 名未列年级的特殊本科生。第二专业的 290 条登记不能再加到人数中。一篇日历规划研究的 96% 是特定模型中在校满足的学生与课程需求人次占比。公开证据不足以判断有多少名学生同时获得全部所需课程和组件。全校 N、K、硬违规数和验收状态均留空。

[Download the ten-year Excel comparison](mit.xlsx?raw=1) · [Detailed observations](observed.json) · [Faculty by school and role](staff.json) · [Source notes and calendar table](sources.json) · [Counting checks](review.py) · [Field guide and reproduction](METHOD.md)

## Read the workbook

The nine sheets combine 2017–2026 enrollment and 2017–2025 faculty data. Filter Programs by year, school, code and primary or secondary role. Use the blue keys to open the source tables. The 908 program records retain 85 verified cross-school copies in separate columns. Major counts gives 554 code-level comparisons. Composition preserves the unresolved difference between two sources. Calendar uses a different unit of analysis.

## Reconcile enrollment before using it

The [Registrar’s annual series](https://registrar.mit.edu/stats-reports/enrollment-statistics-year/all) provides the three campus totals. Each annual link below leads to a separate official table. The first five columns after term are years of study, including the fifth year. The undistributed special category sits outside those five columns. Undesignated sophomores are already in year two. A second major is an extra registration. An entry in the majors total can also be an administrative non-major category.

| Fall | 1 | 2 | 3 | 4 | 5 | Special | UG | 2, undeclared | Second | Entries | Grad | All |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [2017](https://registrar.mit.edu/statistics-reports/enrollment-statistics-year/2017-2018) | 1,099 | 1,150 | 1,143 | 1,006 | 91 | 58 | 4,547 | 8 | [209](https://registrar.mit.edu/stats-reports/double-major/2017-2018) | [4,756](https://registrar.mit.edu/stats-reports/majors-count/2017-2018) | 6,919 | 11,466 |
| [2018](https://registrar.mit.edu/statistics-reports/enrollment-statistics-year/2018-2019) | 1,120 | 1,128 | 1,129 | 1,074 | 99 | 52 | 4,602 | 7 | [231](https://registrar.mit.edu/stats-reports/double-major/2018-2019) | [4,833](https://registrar.mit.edu/stats-reports/majors-count/2018-2019) | 6,972 | 11,574 |
| [2019](https://registrar.mit.edu/statistics-reports/enrollment-statistics-year/2019-2020) | 1,107 | 1,151 | 1,131 | 1,038 | 89 | 14 | 4,530 | 10 | [290](https://registrar.mit.edu/stats-reports/double-major/2019-2020) | [4,820](https://registrar.mit.edu/stats-reports/majors-count/2019-2020) | 6,990 | 11,520 |
| [2020](https://registrar.mit.edu/statistics-reports/enrollment-statistics-year/2020-2021) | 1,073 | 1,108 | 1,061 | 1,039 | 79 | 1 | 4,361 | 11 | [281](https://registrar.mit.edu/stats-reports/double-major/2020-2021) | [4,642](https://registrar.mit.edu/stats-reports/majors-count/2020-2021) | 6,893 | 11,254 |
| [2021](https://registrar.mit.edu/statistics-reports/enrollment-statistics-year/2021-2022) | 1,178 | 1,127 | 1,186 | 1,032 | 106 | 9 | 4,638 | 9 | [361](https://registrar.mit.edu/stats-reports/double-major/2021-2022) | [4,999](https://registrar.mit.edu/stats-reports/majors-count/2021-2022) | 7,296 | 11,934 |
| [2022](https://registrar.mit.edu/statistics-reports/enrollment-statistics-year/2022-2023) | 1,140 | 1,203 | 1,103 | 1,084 | 108 | 19 | 4,657 | 11 | [348](https://registrar.mit.edu/stats-reports/double-major/2022-2023) | [5,005](https://registrar.mit.edu/stats-reports/majors-count/2022-2023) | 7,201 | 11,858 |
| [2023](https://registrar.mit.edu/statistics-reports/enrollment-statistics-year/2023-2024) | 1,094 | 1,163 | 1,195 | 1,003 | 116 | 5 | 4,576 | 5 | [342](https://registrar.mit.edu/stats-reports/double-major/enrollment-second-major-2023-2024) | [4,918](https://registrar.mit.edu/stats-reports/majors-count/2023-2024) | 7,344 | 11,920 |

These 21 tables supply 628 program-by-role and year-of-census records. The reader separately checks 53 repeated joint-program rows against their primary copies. It preserves the other school affiliation without duplicating a person. The [2024–2026 version](../../census/mit.py) is checked against the same school totals. No ranking or course number is used to infer a student's year.

### Differences that survive the total checks

- [2021 standing](https://registrar.mit.edu/statistics-reports/enrollment-statistics-year/2021-2022) lists 6 primary records under Music and Theater Arts, XXI-M. The [majors count](https://registrar.mit.edu/stats-reports/majors-count/2021-2022) has 5 under XXI-M and 1 under XXI-M2. The two labels sum to 6. The separate year of the latter entry is unknown.
- [2022 second majors](https://registrar.mit.edu/stats-reports/double-major/2022-2023) show a fourth-year entry in Civil and Environmental Engineering, I-ENG. [The majors table](https://registrar.mit.edu/stats-reports/majors-count/2022-2023) instead includes a secondary entry in Chemical Engineering, X-ENG and shows no secondary count in I-ENG. This is a difference of one in either direction. It does not identify a person or establish a transfer.
- The [International Students Office](https://iso.mit.edu/about-iso/statistics/general-statistics-2019-2020/) lists 4,527 undergraduate and 14 special undergraduate records in its 2019–20 composition table. Summing these categories gives 4,541, 11 above the Registrar number. Graduate plus special graduate differs by 6 in the same direction. Excluding 1,882 exchange and visiting entries leaves a total 17 higher. Both tables reconcile internally. Their precise coverage difference remains unknown.

## Faculty serving more than one school

The first three roles below add up to the published faculty count. The broader staff total also contains a combined lecturer and emeritus category, instructors including technical instructors, and a combined practice and adjunct category. The last two columns show affiliation totals before and after accounting for shared appointments. Each link opens the relevant official edition. A dash means the table gives no separate overlap count.

| October | Prof. | Assoc. | Asst. | Lect. etc. | Instr. | Practice etc. | Staff | Gross | Shared | Faculty |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [2017](https://facts.mit.edu/wp-content/uploads/2018/11/MIT-Facts-2018-Accessible-with-Cover-and-Map.pdf#page=11) | 662 | 219 | 166 | 685 | 147 | 35 | 1,914 | 1,047 | — | 1,047 |
| [2018](https://facts.mit.edu/wp-content/uploads/2019/11/MIT-Facts-2019-Accessible-with-Cover-and-Map.pdf#page=11) | 663 | 226 | 167 | 705 | 170 | 36 | 1,967 | 1,056 | — | 1,056 |
| [2019](https://facts.mit.edu/wp-content/uploads/2020/11/MIT-Facts-2020-Accessible-with-Cover-and-Map.pdf#page=11) | 678 | 232 | 157 | 738 | 175 | 35 | 2,015 | 1,067 | — | 1,067 |
| [2020](https://facts.mit.edu/wp-content/uploads/2022/03/MIT-Facts-2021-Accessible-with-Cover.pdf#page=13) | 682 | 223 | 159 | 757 | 163 | 36 | 2,020 | 1,195 | 131 | 1,064 |
| [2021](https://facts.mit.edu/wp-content/uploads/2023/03/MIT-Facts-2022-Acessible-with-Cover.pdf#page=13) | 689 | 212 | 168 | 787 | 145 | 38 | 2,039 | 1,204 | 135 | 1,069 |
| [2022](https://facts.mit.edu/wp-content/uploads/2024/03/MIT-Facts2023-Accessible-with-Cover-and-Map.pdf#page=13) | 692 | 218 | 170 | 807 | 159 | 41 | 2,087 | 1,216 | 136 | 1,080 |
| [2023](https://facts.mit.edu/wp-content/uploads/2025/01/MIT-Facts2024-Accessible-with-Map-and-Cover.pdf#page=13) | 704 | 222 | 163 | 830 | 149 | 41 | 2,109 | 1,230 | 141 | 1,089 |
| [2024](https://facts.mit.edu/wp-content/uploads/2025/11/MIT-Facts-2025-Accessible-with-Map-and-Cover.pdf#page=15) | 704 | 223 | 163 | 822 | 145 | 46 | 2,103 | 1,229 | 139 | 1,090 |
| [2025](https://facts.mit.edu/employees/faculty/) | 702 | 233 | 152 | 839 | 142 | 50 | 2,118 | 1,246 | 159 | 1,087 |

The 2020 count of 1,064 professors equals 1,195 school affiliations less 131 shared between Engineering and Computing. By October 2025 the note spans **five** other schools. Subtracting only the 146 shared with Engineering would leave an overcount of 13. The other shares are 7 with Humanities, Arts, and Social Sciences, 3 with Science, 2 with Architecture and Planning, and 1 with Management. These are institutional headcounts. The advising relationship, role on an actual undergraduate section, teaching load, room availability and permission to cover an absence all require additional evidence.

## What did the scheduling study measure?

Barnhart and coauthors, [Course Scheduling Under Sudden Scarcity](https://doi.org/10.1287/msom.2021.0996), describe two different data sets in [section 3.1, pages 17–18 of the manuscript](https://adelarue.github.io/files/course-scheduling.pdf#page=17). The following checks use the public summary, with no individual registrations or schedules.

| Study | People | Courses | Distinct sets | People with a unique set, limits | Scope |
| --- | ---: | ---: | ---: | ---: | --- |
| Calendar | 4,287 | 620 | 4,054 | 3,821–4,053 | Undergraduate proxy from 2019–20 |
| Sloan timetable | 1,455 | 114 | 763 | 71–762 | Fall 2020 planning, mixed scope unresolved |

For N people in D nonempty sets, at least 2D − N have a set that nobody else has, with a floor of zero. If N exceeds D, at least one set repeats. Both limits follow by distributing the extra members. They constrain aggregation by identical course baskets. The same basket does not establish identical eligibility, accommodations or availability.

The calendar study used past enrollment before preregistration. It filtered actual 2019–20 choices to courses taken by at least a tenth of historical graduates in a student’s major, based on the 2019 and 2020 graduating classes, and added missing prerequisites. It reported averages of 6.57 modeled requirements for first-years and 3.40 for seniors. In the Sloan case, enrollment from Fall 2019 was supplemented by sampling for new offerings. The 115 faculty members and 26 rooms with mean capacity 19.46 belong to that separate case.

[Table 3, manuscript page 22](https://adelarue.github.io/files/course-scheduling.pdf#page=22) compares course requirements under hypothetical calendars. Its percentages count course requirements across people. Three flexible terms show 96% on campus, 3% off campus and 1% unsatisfied, after 720 minutes with a 2.4% reported optimality gap. The two-term by-year comparison reports 51%, 43% and 6% respectively. [MIT’s June decision](https://news.mit.edu/2020/letter-decisions-fall-0617) retained two semesters. [The July announcement](https://news.mit.edu/2020/plans-fall-2020-semester-0707) prioritized seniors and certain students unable to study elsewhere. The three-term case is a policy comparison.

### Why the missing distribution matters

Take a separate arithmetic illustration with 100 people and 10 requirements each. Ten missed requirements leave 990 of 1,000 fulfilled. If ten different people each miss one, 90 finish. If one person misses ten, 99 finish. The same course-level figure can lie on both sides of the project's person-level test. These examples do not estimate the MIT study's outcome.
