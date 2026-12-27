# Berkeley · What can we recover from enrollment transactions?

2016 年秋季起的伯克利登记研究公开了操作总量和筛选条件。2024 年表格足以还原两个标记的交叉计数。2023 年发表的筛选表仍有 **3,867,184 行差值待解释**。这两组数字涵盖的末学期标注不同，分别保存。没有取得私人记录，没有计算全校满足率。申请人数、拒绝人数和候补转正人数均未知。

Reviewed 2026-12-27. The 2024 paper describes private, anonymized records held at Berkeley. We re-extracted published margins, read the public analysis notebooks without executing them and checked the later journal table. The sources do not establish an undergraduate-only population or identify unmet original requests.

## Reconstructed joint counts

**Fall 2016 to Spring 2022 · EDM 2024, table 1.** The 2025 JEDM extension repeats the counts. Treat this as one set of margins. Every number in the following table counts transactions.

| Initiator test | Status flag passes | Flag does not pass | Total |
| --- | ---: | ---: | ---: |
| Student | 9,141,091 | 316,644 | 9,457,735 |
| Other or unknown | 1,354,828 | 324,156 | 1,678,984 |
| Total | 10,495,919 | 640,800 | 11,136,719 |

Define S as the student-initiated rows and F as the rows with a status-affecting flag. Both labels can apply to a row. Starting from the reported intersection I, the remaining three cells are S − I, F − I and total − S − F + I. The four cells form a partition if the study margins refer to one transaction universe. A missing value can fail a flag test. It provides no evidence of who initiated a request or why an action failed.

The public trends notebook tests **enrollment_intitiator_type** against Student and **action_affects_enrollment_status_flag** against Y. The first spelling follows the notebook. A separate field **student_enrollment_status_outcome_cd** supplies the E, D or W outcome. A swap is detected from **enrollment_request_action_cd** and linked class fields, with separate rows for the classes involved. A swap count cannot be added as a fourth disjoint outcome. Weekly curves aggregate distinct courses for people with a recorded action of that type in that week. Absent people do not enter those means as zeros.

## Published margins requiring clarification

**Fall 2016 to Summer 2022 · EDM 2023, tables 1 and 3.** The overall transaction count and the intersection above happen to match this earlier paper. It assigns a later end date, so we do not merge them. In table 1 the filters include E, then E or D, then E or D or W. These sets overlap. The following differences require nested filters over the same rows, one outcome per row and stable course keys.

| Outcome | Rows under those assumptions | Distinct courses that could have the outcome |
| --- | ---: | ---: |
| Enrollment, including promotion from a queue | 2,807,265 | 8,817 |
| Drop | 1,528,199 | 208–9,025 |
| Waitlist | 938,443 | 8–9,033 |

Each lower bound counts newly included courses, with at least one course if there are events. An upper bound is the smaller of the outcome count and the cumulative distinct-course count. For example, the waitlist increment adds 8 previously unseen courses. Other waitlist actions could concern earlier courses or repeat the same courses. A person may enter a queue, enroll, drop, then try again. These totals cannot link individuals or courses across publications.

- **Unresolved filter** · The reported student-initiated and flagged subset exceeds the E/D/W subset by 3,867,184 rows and 218 unique courses. The paper describes excluding no-change actions. That description cannot assign a cause to this difference. Failed drops, capacity denials, duplicate attempts, missing codes and other explanations cannot be separated here.
- **Removal share** · Subtraction yields 1,995,628 removed rows, or 17.92% of all transactions. The text describes 20% removal. The two may differ in precision or scope.
- **STEM categories** · For the 100-course analysis, table 3 gives 54% and 56% for the enrolled group. Their 110% sum precludes using them as a binary partition. Both the publisher HTML and PDF give the same values.

**EDM 2024 and JEDM 2025.** The fraction of student-initiated rows computed from the counts is 84.9% at one decimal place. Both display 85.0%. The 2024 table labels 150,887 students and 629,200 student-term pairs separately. Its introduction uses the smaller number for student semesters. The table reports 18 semesters without a term-by-term inventory in that table.

### Why the averages cannot reconcile the rows by themselves

Suppose the table means are unweighted across all 629,200 student-term pairs and rounded to the nearest hundredth with ties up. For a printed mean m and count n, an integer total lies in the half-open interval from (m − 0.005)n to (m + 0.005)n. The implied inclusive integer ranges follow.

| Measure | Published mean | Conditional total |
| --- | ---: | ---: |
| Adds | 4.62 | 2,903,758–2,910,049 |
| Drops | 3.58 | 2,249,390–2,255,681 |
| Distinct courses per student-term | 3.44 | 2,161,302–2,167,593 |

If adds and drops classified every row in the intersection exactly once, the maximum paired total of 5,165,730 would fall short by at least 3,975,361 rows. One or more assumptions about denominators, grouping or coverage must be revisited. This is a consistency test of the proposed interpretation. It does not classify any residual as denied demand. The two papers’ residuals come from different comparisons.

## Limits for scheduling and workload

The later study estimates time, mental effort and stress on five-point scales and aggregates workload over courses retained at the deadline. Its daily basket calculation can skip missing lookups. The extension separately omits missing ratings in some aggregates. For a scheduling audit, require a coverage count and distinguish unknown ratings from zero. A semester load alone cannot locate a difficult morning or a week with too many high-effort sessions.

The [later Senate counts](../berkeley_demand/) concern different terms and class-level rejections. Neither they nor the [spring enrollment observations](../berkeley_linkage/) share an authorized linking key with these transaction margins. Initial eligibility, alternatives, submitted bundles, unmet requests and student outcomes remain unobserved here. This evidence is excluded from holdout evaluation.

## Sources

- [Xu and Pardos, EDM 2023, section 3 and tables 1–3](https://educationaldatamining.org/edm2023/proceedings/2023.EDM-short-papers.39/index.html)
- [EDM 2023, PDF page 3, tables 1 and 3. Visually matched to the HTML.](https://educationaldatamining.org/edm2023/proceedings/2023.EDM-short-papers.39/2023.EDM-short-papers.39.pdf)
- [Borchers, Xu and Pardos, EDM 2024, sections 2.1–2.2 and table 1](https://www.educationaldatamining.org/edm2024/proceedings/2024.EDM-short-papers.41/)
- [Borchers et al., JEDM 17(1), 2025, sections 3.1–3.3.4 and table 1](https://jedm.educationaldatamining.org/index.php/JEDM/article/download/826/241)
- [Authors’ weekly trends notebook, zero-based cells 3, 5 and 8](https://github.com/CAHLR/enrollment-procrastination-edm/blob/6d4ac0bda7dd1bf4f98ef28fecfdd1be5f87edd7/enroll_activities_trends.ipynb)
- [Authors’ course basket notebook, zero-based cells 2, 6 and 8](https://github.com/CAHLR/enrollment-procrastination-edm/blob/6d4ac0bda7dd1bf4f98ef28fecfdd1be5f87edd7/student_basket_workload_calculations.ipynb)
- [Authors’ extension notebook, zero-based cells 19–20 and 44–46](https://github.com/CAHLR/enrollment-procrastination-edm/blob/6d4ac0bda7dd1bf4f98ef28fecfdd1be5f87edd7/extended-analyses-modeling.ipynb)
- [UC Berkeley, requirements for access to student data](https://calanswers.berkeley.edu/student-data)

## Reproduce

The first two commands use only the frozen numerical observations and Python’s standard library. The third also verifies and parses the two original publisher HTML files in memory. Alternatively, supply a directory with the unmodified files named 2023.html and 2024.html using --papers. If a file has changed, compare its edition and tables before making a new observation. The 2025 table and the notebook field definitions are manual checks.

~~~sh
python -B -S -m unittest university.provenance.berkeley_events.test_review
python -B -S -m university.provenance.berkeley_events --out output/dec27/provenance/berkeley_events
python -B -S -m university.provenance.berkeley_events --fetch
~~~
