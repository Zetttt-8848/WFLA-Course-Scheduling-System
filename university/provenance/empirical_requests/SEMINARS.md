# Seminar intake · what changes when students can apply twice?

Reviewed 2026-12-29. The sources below cover selected undergraduate programs.
They do not give complete campus requests or linked individual decisions.

## Princeton · academic year 2009–10

The university’s [program history](https://frs.princeton.edu/program-history) reports that more than
1,200 students applied to 75 seminars that year.
Its note xvii describes a placement method that first pursued total enrollment,
then preferences, followed by essay review for remaining vacancies. The same history
mentions two of nine seminars turning away interested students in the program's first year,
1986–87. That is a count of seminars.

The university repeated the term figures on [March 29](https://www.princeton.edu/news/2010/03/29/finding-new-meanings-familiar-tales),
[April 1](https://www.princeton.edu/news/2010/04/01/taking-close-look-everglades-restoration) and [April 8](https://www.princeton.edu/index.php/news/2010/04/08/examining-and-debating-struggles-urban-education-reform), 2010. They count once here.

| Term | Seminars | Students reported | Students per seminar |
|---|---:|---:|---:|
| Fall 2009 | 37 | 462 | 12.49 |
| Spring 2010 | 35 | 365 | 10.43 |
| Sum | 72 | 827 | 11.49 |

The [president’s March 17 column](https://paw.princeton.edu/article/presidents-page-15) describes a limit of
15 per seminar. Its count of 71
mixes semester and year wording. The retrospective count of 75 exceeds
the two term counts combined by 3. The sources give no crosswalk.
Neither a cancellation count nor a number of empty seats can be established.

### Bounds, conditional on the counting unit

- At one count per person within each term, annual unique participants could range from
  462 to 827. The smaller endpoint permits all
  spring participants to have attended in fall. The larger assumes no overlap.
- If the annual applicant count is distinct and matches this scope, at least
  1,201 − 827 = **374**
  applicants lie outside the reported participation. The data cannot separate
  nonselection, withdrawal, decline and timing differences.
- If each student could instead be counted once in each term, the same published lower
  bound could represent only 601 people. That is below the upper
  bound on annual participation. The guaranteed difference in people then falls to
  **0**. Neither source verifies the deduplication convention.
- Applying the contemporary 15-person limit to all 75 offerings gives a ceiling
  of 1,125 places. Using the 72 observed seminars gives
  1,080. Relative to 1,201 distinct applicants, the
  two ceilings would leave gaps of at least 76 and
  121 respectively. Both calculations presume the same scope and
  no exceptions. They are separate sensitivity checks.

Today's [application instructions](https://frs.princeton.edu/students/application-process) allow five choices, one placement per
term, revisions before the deadline and later registration where space remains.
These instructions do not retroactively determine the 2009 application unit.

### A separate waitlist observation

An [instructor account published December 11, 2024](https://paw.princeton.edu/article/popular-photography-classes-bring-arts-focus) reports
50 students waiting for 12 places in introductory digital
photography. With a fixed section and a single simultaneous assignment, even making every place
available to that queue would leave at least 38 of the reported queue outside
the section. The exact snapshot day, queue changes, incumbent enrollment and outcomes elsewhere
are unknown. This course is separate from the first-year program.

## Stanford · reported applicants and course states

[Campus reporting on October 12, 2012](https://stanforddaily.com/2012/10/12/introductory-seminar-applications-rise-for-freshmen-drop-for-sophomores/) attributes application changes to the
program director. The following two input counts and percentages come from that article.
For a positive count n and percentage p rounded to the nearest whole point, an integer
base d must satisfy (2p−1)d ≤ 200n < (2p+1)d. For change use 100 plus the percentage
change as p. Neither inferred range is an observed headcount.

| Fall 2012 group | Reported applicants | Reported share | Compatible base | Yearly change | Compatible previous applicants |
|---|---:|---:|---:|---:|---:|
| Incoming first-years | 1,176 | 67% | 1,743–1,768 | +36% | 862–867 |
| Sophomores | 551 | 23% | 2,345–2,448 | -13% | 630–636 |

[Stanford Institutional Research](https://irds.stanford.edu/sites/g/files/sbiybj23826/files/media/file/wasc-undergraduate-graduation-rates.pdf) lists 1,762 entering first-time
freshmen in 2012–13. The first ratio is 66.74%, compatible with the
report. Its 2011–12 entry cohort of 1,704 would give 32.34% for the
second ratio. A previous entry cohort is an unsafe proxy for sophomore standing.
The reason the bases differ is unknown. The [following year’s report](https://stanforddaily.com/2013/10/23/introsem-course-offerings-increase-apps-remain-steady/)
describes the shift from 221 to 257 annual classes. Those figures cannot serve as fall
capacity denominators.

### Winter 2013 · an enrollment snapshot

A [February 12 campus account](https://stanforddaily.com/2013/02/12/humanities-introsems-applications-decline/) describes course status in Simple Enroll.
Of 62 seminars, 19 were marked closed and 16 were
below half capacity. The reported closed group divides into 13 science, 4 humanities
and 2 professional school seminars. The low-fill group divides into 14 humanities and
one each in education and medicine. If the groups are disjoint, 27
seminars remain unclassified by these labels. The report gives no complete seat totals.

One course had 9 enrolled and 9 openings, exactly
half full, which excludes it from the below-half category. A different instructor reported
4 applications. Those counts refer to different courses and stages.
A closed status alone cannot count applicants. Under [today’s process](https://exploreintrosems.stanford.edu/selection-and-enrollment),
faculty review selections, multiple offers are possible, and pre-enrollments may be dropped.
This later process does not establish historical decisions.

## Reproduction

The local review uses only aggregate facts. The optional third command checks the hash and
two entry cohorts on Stanford's PDF using PyMuPDF. Inspect the linked HTML pages manually for
source wording and dates. Campus newspaper figures have no independent transaction-level audit.

~~~sh
python -m university.provenance.empirical_requests.seminar_report
python -m pytest -q university/provenance/empirical_requests/test_seminars.py
python -m university.provenance.empirical_requests.seminar_report --fetch
~~~
