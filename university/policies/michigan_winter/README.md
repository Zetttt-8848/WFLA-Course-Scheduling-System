# Ann Arbor · When the weekly grid misses an exam

**Winter 2027, University of Michigan Comprehensive Studies Program (CSP).** Consider the two entries below from the [November 10, 2026 list, p. 2](https://lsa.umich.edu/content/dam/csp-assets/course-lists/CSP%20Course%20List%20-%20Winter-2027.pdf#page=2). The Tuesday lab and the Monday, Wednesday and Friday lecture share no listed weekday. Both courses have the same special exam window.

| Listing | Published class time | Main exam candidate |
| --- | --- | --- |
| EECS 280 lab 021 · 19544 | Tuesday 14:30–16:30 | April 30, 10:30–12:30 |
| MATH 115 lecture 170 · 11391 | Monday, Wednesday, Friday 13:00–15:00 | April 30, 10:30–12:30 |

The [registrar's exam schedule](https://ro.umich.edu/calendars/final-exams/winter-2027) gives EECS 280 an April 30 conflict period from 13:30 to 15:30. It requires an actual conflict and permission. The lab alone provides no EECS lecture time. Neither the course combination, individual eligibility, attendance nor an alternate exam is confirmed.

## What the comparison covers

The [weekly facts](winter.csv) contain 22 course numbers, 56 distinct class IDs, 57 time patterns and 122 occurrences in a template week. CHEM 130 class 10983 meets on Monday and Wednesday at 11:00–12:00 and Friday at 10:00–12:00. Its two time patterns belong to the same section. R means Thursday. Mode labels P and MC are kept literally. The two MC entries belong to MATH 116. We do not convert them into attendance or location rules.

The program publishes a selective list. The [prior Fall study](../MICHIGAN.md) covers 75 classes in its August 18 edition. Twenty course numbers appear in both terms. All lookups use school, term and class ID. We never reuse a Fall seat, date, lecture link or exam. None of the Fall-to-Winter differences establishes cancellation.

We check every unordered pair of the 56 sections. The 1,540 comparisons include 85 same-course pairs and four comparisons between BIOPHYS 150 and PHYSICS 150. [Biophysics](https://lsa.umich.edu/biophysics/undergraduates/courses.html) calls the course Biophysics 150 and uses BIOPHYS/PHYSICS 150. [Physics](https://lsa.umich.edu/physics/undergraduate-students/introductory-physics-courses.html) also identifies that joint label. We keep all class IDs, distinguish the four pairs and report the two BIOPHYS entries matched to the BIOPHYSICS exam spelling separately. Joint naming does not imply extra teaching capacity or prove a shared seat pool.

The remaining 1,451 different-course pairs are classified in order.

| First matching condition | Pairs | Interpretation |
| --- | ---: | --- |
| Weekly times intersect | 242 | At least one shared weekday has overlapping minutes, subject to both classes meeting that date. |
| Only the exam candidates intersect | 30 | This includes 16 EECS 280 and MATH 115 pairs. The [full table](exam_only.csv) includes every example. |
| At least one exam candidate is missing | 395 | No weekly overlap appears. The exam evidence cannot resolve the pair. |
| Neither comparison shows an overlap | 784 | Eligibility, other components, dates, seats and travel remain unresolved. |

An end time equal to a start time is a zero-minute gap. Of these different-course pairs, 146 have no weekly overlap but touch on at least one shared day. There are no measured walks or rooms. The pairs are comparisons of published times. Some may involve sequential courses or students who would never take both. **These numbers provide no enrollment or feasibility rate.**

### Exam scope

[Local exam facts](exam_facts.csv) cover all 38 regular first-meeting starts and 14 special course entries relevant to this list, plus one conditional alternate. A special course period takes precedence over a general pattern. The [candidate table](exam_candidates.csv) associates a course period with each section for traceability. This does not create a separate exam for each component. Of the 56 entries, 35 match a literal special course code, two use the departmental label and ten use regular timings. Seven lack a regular Monday or Tuesday anchor and need separate scheduling. Two have only a lab or discussion component without a matching special period. A lab or discussion alone never determines a regular exam time.

The registrar also provides a relief request process for more than three same-day finals. It requires contact at least two weeks before the exam period. No alternate or relief request is assumed here.

### Registration and study level

The [CSP rules](https://lsa.umich.edu/csp/current-students/courses.html) distinguish program membership, first-year Summer Bridge scholars, first- and second-year members excluding transfers, members with at least 55 earned credits, and a group whose published criterion names all U-M undergraduates. More than one group can apply. [The predicates](registration.py) preserve unknowns. No per-section group allocation or remaining seat count is published in this table.

The [Winter course list](https://lsa.umich.edu/content/dam/csp-assets/course-lists/CSP%20Course%20List%20-%20Winter-2027.pdf) identifies six lectures that require a linked discussion. Ten discussion rows share the relevant course numbers, but the authorized links are missing. Eleven sections are managed by a partner department. The other 39 color cells are unmarked. CSP 150 requires an override and both CSP 300 seminars require concurrent BIOLOGY 305 enrollment. The list describes opening remaining seats to CSP students on December 14 and requiring instructor permission after classes begin.

[Mathematics](https://lsa.umich.edu/math/undergraduates/policies/waitlist-policy.html) also describes a manual queue for Winter 2027 MATH 115 and 116 once every section of a course is full. An override does not complete registration. We do not infer queue priority or merge this policy with CSP's section-level waitlist. The [Ross study](../../catalogs/pathways/ross_bba/README.md) separately names four BBA-reserved MATH 115 sections. None is one of the ten MATH 115 entries here.

## Reproduction

From the repository root, run the following commands offline.

```bash
python -m unittest university.policies.michigan_winter.test_michigan_winter
python -m university.policies.michigan_winter
python -m university.policies.michigan_winter --out output/michigan-winter-check
```

[Source notes](sources.json) record the access boundary. On December 27, 2026 we reviewed all three PDF pages, including the legend, through a public reader and checked the official university pages. A direct policy request returned HTTP 403. The hashes cover normalized local facts only. No personal names, original documents or enrollment records are included. [The audit](audit.py) reads the fact tables a second way, reconstructs occupied minutes, computes separate exam lookups and checks every pair and [summary](review.json).
