# Dartmouth · Who got none of their choices?

The [March 31, 2025 campus report](https://web.cs.dartmouth.edu/news/2025/03/choosing-classes-gets-boost-students-honors-thesis) describes a trade-off in undergraduate course election. According to the registrar, the number of students who obtained none of their selected courses fell by **85% to fewer than ten** for spring. The report also describes a slight decrease in the group receiving all their choices and fewer students getting just one.

The registrar's [Spring 2025 bulletin, p. 2](https://registrar.dartmouth.edu/sites/registrar/files/2026-03/25s_on_course.pdf#page=2) confirms deployment in spring course election. It directs readers to the campus story. It supplies no independent replication of the percentage. The [2024 thesis abstract](https://digitalcommons.dartmouth.edu/cs_senior_theses/30/) describes the undergraduate assignment problem and distinguishes section scheduling. We reviewed the text of the bulletin and the abstract. A repeat PDF fetch and access to the thesis body were unavailable. The aggregate review was conducted on 2026-12-29.

The result concerns the count receiving zero selected courses at election time. Students with one course may still have unresolved requirements. A count of those getting all selections would still need a consistent definition of required courses and acceptable substitutes. Neither the comparison design, the exact starting count nor a full person-level denominator is established here. A 95% decision cannot be calculated.

## Which counts are compatible with the report?

The following is conditional arithmetic. Let b be the positive comparison count and a the later count, both integers. Assume the percentage describes 100 × (b − a) / b. If exactly 85, 20a = 3b. If rounded to the nearest percentage point with halves rounded up, the reduction falls in [84.5, 85.5), so 29b < 200a ≤ 31b. Since a ≤ 9, b ≤ 62 in either case. Exhaustive enumeration finds 3 exact pairs and 20 under rounding. The report does not identify a rounding convention. An approximate narrative percentage or a modelled comparison can fall outside this analysis.

| Hypothetical later count | Comparison counts if exact | Comparison counts if rounded |
| ---: | --- | --- |
| 2 | — | 13 |
| 3 | 20 | 20 |
| 4 | — | 26, 27 |
| 5 | — | 33, 34 |
| 6 | 40 | 39, 40, 41 |
| 7 | — | 46, 47, 48 |
| 8 | — | 52, 53, 54, 55 |
| 9 | 60 | 59, 60, 61, 62 |

These possibilities describe a published aggregate. No pair is entered into the dataset as the observed counts. They do not measure changes in the number with a complete timetable.

## A separate teaching example

The [registrar's priority example](https://registrar.dartmouth.edu/students/registration/priorities-limited-enrollment-courses) uses 35 seats and six groups of ten. Filling in the given order allocates 10, 10, 10, 5, 0, 0 seats to the six groups. There are 252 possible five-person subsets of the fourth group. Each person appears in 126 subsets. Uniform sampling over subsets would give each person a 50% chance. This illustration supplies neither real spring requests nor draw results. The campus report does not specify which swaps the production algorithm permitted within these priority rules.

For this project's objective, preserve the best achievable number of complete schedules when testing an optional reduction in students with no courses. Report both counts at each stage and keep the same applicants, acceptable options and resource limits. A gain on one criterion does not establish a gain on the other.

~~~sh
python -m university.provenance.request_supply.dartmouth
python -m pytest -q university/provenance/request_supply/test_dartmouth.py
~~~
