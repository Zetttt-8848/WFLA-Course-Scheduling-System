# Rice · What did the Fall 2026 enrollment report actually count?

Rice's public section report has **30,033 registration entries at the two bachelor's levels**. The enrollment application includes auditors. A student may appear in several sections. The report does not say which students requested a place, who was turned down, or who received a complete schedule. Campus acceptance and incident recovery remain unmeasured.

[Registrar's description](https://registrar.rice.edu/facstaff/data-reporting) · [Public reporting form](https://courses.rice.edu/courses/swkenrc.main) · [Aggregate snapshot](aggregate.json) · [Historical meeting times](../../policies/RICE.md)

## The population and the missing fields

We selected Fall Semester 2026, term 202710, left all organizational filters empty and selected CSV. The response covered **4,922 distinct section identifiers in 97 subjects**. Fall Quadmester has a different code and is outside this report. [Rice's glossary](https://registrar.rice.edu/facstaff/glossary_academic_terms) defines CRNs within a term and student levels independently of course number.

| Section field | Population described by Rice | Sum of numeric cells |
| --- | --- | ---: |
| UG | Undergraduate degree program | 29,932 |
| UP | Undergraduate professional, Bachelor of Architecture after a BA in Architecture | 101 |
| VU | Visiting undergraduate, non-degree | 174 |
| GR | Graduate | 14,572 |
| VG | Visiting graduate | 181 |
| VS | Meaning unverified in the glossary | 0 |
| SECT ENRL | All six fields above | 44,960 |

UG and UP give the bachelor's subtotal. VU is shown separately. Of 3,296 sections with numeric counts, 1,740 show a positive UG or UP count and 1,731 show a positive UG count. All six fields sum to the section value on every numeric row. Another **1,626** rows have all seven cells blank. We retain missingness. In 67 such rows, a cross-list total is positive. Copying that number into the section would count someone else's registration again.

The [undergraduate request instructions](https://registrar.rice.edu/students/reg_instructions) distinguish the locked list of desired classes from enrollment. The public report has neither those lists nor a join key for individual outcomes. A missing section value cannot show how many people applied. The report also lacks students' eligibility, year, major, linked components, active reservations, and staff and room availability. The [public classroom policy](https://registrar.rice.edu/students/class_meeting_locations) limits access to locations.

## Which counts can be added?

Of the sections, 4,281 have no cross-list code and 641 carry one of 287 codes. Adding the displayed **TTL ENRL** field across rows gives 55,453. Reading it once per visible group and once per ungrouped section gives 44,960, matching the sum of numeric **SECT ENRL** entries. The difference of **10,493** measures repeated totals. This check says nothing about unique students.

The program checks peer identifiers and labels as sets, common group fields, and the sum of numeric section entries for each group. Of 287 codes, 286 have complete reciprocal membership. The remaining code links [ENGI 221](https://courses.rice.edu/courses/!SWKSCAT.cat?p_action=COURSE&p_term=202710&p_crn=12697) and [ENTR 221](https://courses.rice.edu/courses/!SWKSCAT.cat?p_action=COURSE&p_term=202710&p_crn=16689) to BUSI 221 section 001, CRN 12696. That CRN was absent from both tabulations. Its [public detail page](https://courses.rice.edu/courses/!SWKSCAT.cat?p_action=COURSE&p_term=202710&p_crn=12696) returned a search page without course details on December 29. No cancellation or zero enrollment is inferred. Both visible sections remain in the enrollment audit. The incomplete group is outside the joint limit calculation.

### Shared limits

Rice describes [joint and individual limits](https://registrar.rice.edu/facstaff/cross_list_courses) and [permission requirements](https://registrar.rice.edu/facstaff/catalog-rules). Of 286 closed groups, 32 have at least one nonnumeric limit. In the remaining **254 groups with 562 sections**, write A for the sum of local section limits and B for the common limit. If both sets of limits apply, the group upper bound is the smaller of A and B. Apply this rule separately to each group before adding.

| Calculation on the same 254 groups | Sum of displayed limits | Excess relative to applying both limits |
| --- | ---: | ---: |
| Add section limits | 18,761 | 6,774 |
| Count each group limit once | 12,017 | 30 |
| Use the smaller limit in each group | 11,987 | 0 |

A exceeds B in 134 groups, B exceeds A in four, and 116 match. Each individual limit is at most its group limit. These are mixed-level administrative ceilings. Reservations, permissions and staffing could reduce usable places. The calculation confers no authority to add seats or to infer simultaneous room use from a shared limit.

Across the entire report, 1,828 section limits and 17 distinct shared limits are marked **Perm**. We assign no numeric capacity to that marker. For availability, the governing display limit is the shared value for grouped rows and the section value otherwise. The report shows **N/A** on 1,811 rows. For numeric limits, the difference between that limit and TTL ENRL matches the signed availability field on every row. Negative values appear on 95 rows and cover 67 ungrouped sections and nine group codes. Counting each once gives a negative balance of 297 places across these entries. Separately, 96 individual sections have a numeric registration count above their own numeric maximum. These two tests overlap. The report has no history of overrides or capacity changes with which to establish violations.

## Which registrations have usable clock times?

The [December 20 schedule](../../policies/RICE.md) and December 29 enrollment report agree on CRN, subject, course number and section for all **4,917** earlier sections. Five further report rows belong to AWAY (three) and XCHG (two). We retained them in the group without usable clock times. The earlier schedule includes all parts of term under 202710 and excludes exam meetings.

| Weekly clock coverage | Sections | Numeric rows | Blank rows | UG entries | UP entries | VU entries |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Complete weekly times | 2,110 | 1,998 | 112 | 28,469 | 68 | 62 |
| Missing or outside earlier schedule | 2,812 | 1,298 | 1,514 | 1,463 | 33 | 112 |

A weekly clock is complete only when all meeting rows for the section have days and both endpoints. Across complete sections, adding every weekly interval gives 409,490 minutes. Taking the union within each section and weekday gives 362,510 minutes. The totals differ in 86 sections. Meetings that appear to overlap on a weekly grid can occur on different dates.

Multiplying each section's union minutes by its reported entries gives **4,090,452 UG**, **28,375 UP** and **9,298 VU** nominal registration-minutes. The UG and UP sum of 4,118,827 covers 28,537 registration entries. Another 1,496 UG and UP entries lack complete weekly clocks. These measures describe the association between two public snapshots. They do not measure attendance, time on a particular date, individual workload or satisfaction. Two independent implementations check the clock union by interval merging and by marking each weekday minute.

## A nine-day comparison

[CMOR and ECON](../../policies/RICE_CASES.md) and [COMP](../../policies/RICE_RESERVATIONS.md) supply earlier results for every timed primary CRN in those subjects. The comparison reuses exactly those keys. It excludes extra cross-list peers from the subject sums. The earlier section pages showed December 20 enrollment times spanning 02:23 to 03:22 on their displayed clock. The aggregate JSON distinguishes those labels from UTC retrieval windows.

| Subject | Matched sections | Earlier registrations | Later numeric sum | Difference | Later blank section counts | Numeric maxima unchanged | Earlier permission and zero, now Perm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CMOR | 40 | 694 | 696 | +2 | 2 | 37 | 3 |
| COMP | 81 | 2,041 | 2,047 | +6 | 0 | 79 | 2 |
| ECON | 47 | 1,100 | 1,107 | +7 | 0 | 47 | 0 |

The [main semester](https://registrar.rice.edu/calendars/fall-semester-2026) ended December 15. The full-term grade deadline was December 22. Other parts of term have separate dates. Differences between later report sums and earlier detail pages cannot establish late admissions, withdrawals or changes by particular students. They may also reflect differences in report conventions.

## Evidence and reproduction

The [registrar](https://registrar.rice.edu/facstaff/course-miscellaneous) offers a public term-level report. We used the [CSV option](https://courses.rice.edu/courses/!swkenrc.main?term=202710&dept=&subj=&coll=&nonav=Y&export=CSV) without a login. The response header gave 2026-12-29 23:57:29 GMT. We received the 969,676 bytes at 23:59:33 UTC. No enrollment freeze time appears in the CSV. The [snapshot](aggregate.json) records the response SHA-256 and historical data fingerprints. A second check on December 30 at 00:04:13 UTC returned identical bytes and aggregates with the same HTTP date. It may have reused a cached response.

The public form and guidance reviewed here did not establish an open license for redistribution of the entire response. The release contains aggregate analysis, source references and code. No original CSV, instructor names, student records or section-level enrollment figures are included. We accessed no restricted roster. No university authorization or endorsement is implied.

~~~sh
python -B -S -m unittest university.provenance.rice_term.test_review
python -B -S -m university.provenance.rice_term.review
python -B -S -m university.provenance.rice_term.review --live
~~~

The first two commands check the aggregate, recompute the local historical scope and exercise synthetic edge cases offline. Recomputing enrollment fields requires the last command while the public report remains available. It makes one fixed public GET, processes the result in memory and checks both bytes and aggregates. Redirects, unexpected columns, unresolved inconsistencies or a changed response stop verification. A new observation needs separate review. No command overwrites the snapshot.
