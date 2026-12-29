# What can be measured before and after enrollment?

Checked 2026-12-29. Historical reference evidence for two UC campuses. Neither source identifies complete request bundles for a term. Neither yields a campus success rate.

## Berkeley · four matched mathematics offerings

The [training packet](https://calanswers.berkeley.edu/sites/default/files/Cal%20Answers%20Help%20Desk%20Training%20-%20Curriculum%20-%20All%20Materials.pdf) on PDF pages 7–8 and 15 and the [dashboard exercise](https://calanswers.berkeley.edu/sites/default/files/student_curriculum_dashboard_overview_homework.pdf) on pages 12–13 show one comparison twice. The display selects spring 2013 and contrasts it with spring 2012 at week −06, before instruction. Its filters select lower-division mathematics and primary offerings. The level describes courses. Student standing is unknown.

The historical rejection field counts distinct people per section and snapshot week. The definition includes both eligibility failures and full sections. For that reason the comparison includes all four visible courses with exactly one offering in each period. The other five visible courses have two or three offerings. Combining their section counts could count a person more than once within a course. Neither the screenshot nor this screen defines a complete departmental population.

The arrow goes from 2012 to 2013. The last column follows **2012 alone** from week −06 to the posted end of term. These are net changes.

| Math | Limit | Enrolled | Fill | Waiting | Rejected | 2012 net change |
|---|---:|---:|---:|---:|---:|---:|
| 1A | 200 → 238 | 179 → 238 | 90 → 100% | 5 → 50 | 0 → 83 | +23 |
| 32 | 100 → 50 | 39 → 50 | 39 → 100% | 0 → 20 | 0 → 30 | -1 |
| 55 | 125 → 185 | 125 → 175 | 100 → 95% | 23 → 37 | 13 → 0 | +49 |
| 16A | 425 → 440 | 368 → 375 | 87 → 85% | 2 → 29 | 0 → 0 | +60 |

For Math 32, enrollment growth at the old limit accounts for 11 percentage points of the 61-point fill increase. Holding the new enrollment fixed and then halving the limit adds 50 points. This calculation depends on the order of the two steps. It attributes no cause. Math 55 shows why a larger class can still have a longer queue. Its limit rose by 60, enrollment by 50 and its queue by 14, while reported rejections fell by 13.

### Conditional overlap bounds

Assume the queue also counts distinct people per section at that instant. If its count is Q and the rejection count is R, their intersection can range from zero through min(Q,R). For each section the union therefore lies between max(Q,R) and Q+R. The number rejected outside that section’s queue lies between max(0,R−Q) and R. Summing these intervals counts **person–section incidences**. A person can occur in several sections.

| Spring | Limits | Enrolled | Queue | Rejections | Union | Rejected outside own queue |
|---|---:|---:|---:|---:|---:|---:|
| 2012 | 850 | 711 | 30 | 13 | 30–43 | 0–13 |
| 2013 | 913 | 838 | 136 | 113 | 179–249 | 43–113 |

Both visual readings give 83 for Math 1A in 2013. The embedded images have limited resolution. Even under an alternative reading of 63, the lower bound for incidences outside the queue would remain positive at 23. Math 32 alone supplies 10. None of these bounds establishes an unmet eligible request. The publications lack links to enrollment, alternatives, later activity and the rest of each person’s schedule.

An [exploratory digit comparison](access_digit.py) uses 19 manually located controls in each dashboard. For a five-pixel-high digit it divides the darkness on the second scan line by that on the fourth. A 6 has less ink at the top right than an 8. With four-pixel windows, the training image gives 0.844 for the first digit, above the largest 6 (0.669) and within the range for 8 (minimum 0.775). The corresponding exercise values are 0.848, 0.729 and 0.777.

These coordinates and widths were explored after viewing the images. The images represent one observation and the controls include repeated values. Changing to three or five pixels keeps the training comparison but makes the exercise controls overlap. Shifting left one pixel makes the controls overlap in both. Shifting right supports 8 in the first and leaves a gap between controls in the second. This check cannot resolve the ambiguity by itself. Reading 63 instead gives 93 rejections, 159–229 union incidences and 23–93 outside the queue.

The same exercise describes a separate example, Math 1B lecture 002. The queue stayed near 50 over the first six registration weeks. Two increases in the limit within two weeks accompanied a much shorter queue. The source cautions that people could have gone elsewhere. A recovery count requires linked assignment histories before and after each change plus the applicable limits, rooms and instructors.

## UCLA · senior reports of access to general education

The [2018 Senior Survey appendix](https://www.uei.ucla.edu/wp-content/uploads/2021/07/GE_Ad_Hoc_Report.pdf) reports on graduating students. Figure 1 on PDF page 151 concerns respondents who completed most general education requirements at UCLA. The last item asks whether they could enroll in the courses needed to satisfy those requirements. Admission type describes their route into UCLA. The bars report agreement on a four-point scale.

| Admitted as | Answers | Compatible four-way counts, number of possibilities | Disagree or strongly disagree | Share |
|---|---:|---:|---:|---:|
| Transfer | 262 | 1 | 28 | 10.69% |
| Freshman | 3,466 | 4 | 407–408 | 11.74–11.77% |

These are reconstructions conditional on unweighted, exhaustive responses and conventional rounding to one decimal place. Each category count must reproduce its own printed percentage and the four counts must sum to the item base. The reported percentages for freshman admits sum to 100.1%. The constraints retain all compatible counts. The item covers general experience across years.

### Scheduling reasons for leaving or avoiding a GE Cluster

- **Did not finish the three terms.** In Table 6 on page 159, 61 of 244 respondents (25.0%) selected schedule fit. The 2 conflict codes among 29 qualitative respondents could overlap those selections.
- **Never enrolled.** Table 7 on page 160 has 4,785 respondents. Of 2,036 who marked Other, Table 7b reports 1,686 qualitative respondents. The gap is 350. The 110 conflict codes represent 6.52% of the coded base. For scale the same numerator divided by all Other selections is 5.40% and by the full Table 7 base is 2.30%. These rescalings do not estimate the incidence of conflicts among people who supplied no text.

The 51 major-related exclusions may overlap conflict codes. Suppose that each theme counts a person at most once. The two themes together could then cover 110–161 people. If every coded respondent also has at least one of the listed themes, the 1,695 theme counts leave only 9 counts beyond one per person. At most that many people can have both themes, narrowing the conditional range to 152–161. The published tables do not identify who submitted requests or received seats.

## Reproduction

From the repository root run the following commands. The last line optionally checks public PDF hashes, selected text, chart label order and survey tables using PyMuPDF. The Berkeley numbers are manual readings of the embedded images on training page 7 and exercise page 13. Recheck the two images visually if revising those readings.

~~~sh
python -m university.provenance.empirical_requests.access_report
python -m pytest -q university/provenance/empirical_requests/test_access.py
python -m university.provenance.empirical_requests.access_check --fetch
~~~
