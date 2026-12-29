# Penn Global Seminars · annual applications and one spring course

Reviewed 2026-12-29. The program combines undergraduate classes with travel.
Its applications are observable in aggregate before enrollment. The published counts leave
the applicants’ other requests, eligibility, offers, declines and later assignments unknown.
The study contributes no campus acceptance result.

## Applications grew faster than participation

The links open Penn Abroad’s annual reports. Each program spread is at PDF page 8
(printed pages 14–15). The **2024–25 report supplies both years of application counts**.
The [offering archive](https://global.upenn.edu/pennabroad/pgs/course-offerings-by-term/2/) is a separate list of courses grouped by year.
Each travel heading attached to a course contributes one listing, even when a heading
covers several catalog numbers. The two inventories may describe different stages.

| Year | Reported courses | Archive listings | Applications | Participants | Applications per reported course |
|---|---:|---:|---:|---:|---:|
| [2022–23](https://global.upenn.edu/pennabroad/wp-content/uploads/sites/5/2025/02/Penn-Abroad-2022-2023-Annual-Report.pdf#page=8) | 13 | 14 | Unknown | 198 | — |
| [2023–24](https://global.upenn.edu/pennabroad/wp-content/uploads/sites/5/2025/02/PA-Annual-Report-23-24-final.pdf#page=8) | 17 | 18 | 1,217 | 283 | 71.59 |
| [2024–25](https://global.upenn.edu/pennabroad/wp-content/uploads/sites/5/2025/12/PA-Annual-Report-24-25-Final.pdf#page=8) | 18 | 18 | 1,445 | 303 | 80.28 |

Applications rose by 228 (18.73%) in the last year.
Participation rose by 20 (7.07%). These reproduce
the reported 19% and 7% after rounding. The previous participant increase of 85 also reconciles.
Dividing participants by applications does not identify the share offered admission.

### Conditional bounds on applicants outside participation

The [program FAQ](https://global.upenn.edu/pennabroad/pgs/faq/) allows one application per semester.
If that rule also held in the reporting years, if applications were counted once across
two semesters, and if each recorded application came from an individual, at least half
the applications rounded up would represent distinct people. Even if every participation
were by a different applicant, at least the following numbers would lie outside the
participant set.

| Year | Minimum distinct applicants under those assumptions | Minimum outside participation |
|---|---:|---:|
| 2023–24 | 609 | 326 |
| 2024–25 | 723 | 420 |

The FAQ has no confirmed historical effective date. The bounds depend on those assumptions.
A withdrawal, decline or incomplete application could also explain a difference.

## Spring 2025 · bicycle engineering

[Penn Today](https://penntoday.upenn.edu/news/penn-global-turning-bicycles-engineering-study-tool) on 2025-04-11 reported **63 applications for
22 places**. The [term account](https://global.upenn.edu/pennabroad/gearing-up-for-innovation-bicycles-engineering-and-amsterdam/) and the offering archive identify
the spring cohort. The report describes prior physics and cycling skills. The
[selection process](https://global.upenn.edu/pennabroad/pgs/application/) includes review by staff and faculty, possible
interviews and waitlist notifications.

At fixed capacity there are 41 more applications than places. That difference alone
cannot count denied eligible students. The general FAQ currently gives a maximum of
20. Applying it retrospectively would change the difference to
43. No assumption about revised policy or an exception resolves the discrepancy.

The archive lists two Netherlands seminars over spring break. The annual report gives
36 participants for the destination. If those were the only two groups and the
reported bicycle limit held, at least 14 participants would have been in
the other seminar. Neither course’s exact enrollment follows. Application counts for
this course should never be added to the annual figures.

## Checks by class year and destination

- **2022–23.** The four displayed year shares total 104.0% and the printed labels were
  checked visually. With 198 participants and ordinary rounding to one decimal,
  their only compatible count sum is 206. There is no valid
  four-way split. The destination heading says 12, the printed list has
  11 entries, and the course archive has 13 destinations.
  Japan appears in the narrative. Japan and Madagascar appear in the archive but are
  missing from the printed list. No missing count was imputed.
- **2023–24.** Matching each displayed percentage at its own precision and requiring
  the sum to equal 283 gives one conditional split from first year to senior,
  84, 81, 67, 51. The archive includes Spain in addition to all
  13 countries listed in the report. The sources do not establish the
  reason. The Galápagos entry is mapped to Ecuador.
- **2024–25.** First through fourth year counts of 76, 94, 91, 42
  sum to 303. Independently, summing all 15 destinations reproduces
  every regional subtotal, which in turn sums to 303. All four undergraduate
  schools offered at least one seminar. The archive lists 4 winter-break,
  8 spring-break and 6 May trips.
  Travel windows do not establish the complete meeting calendar or available capacity.

## Reproduction

The offline audit uses only relative counts, aggregate facts and destination codes.
The last command optionally reads about 74 MB of public reports into memory using PyMuPDF.
It checks file hashes, participant totals, standing labels, growth figures and 2024–25
geographic counts. The linked HTML pages were inspected manually. No applications or
student records were retrieved.

~~~sh
python -m university.provenance.empirical_requests.penn_report
python -m pytest -q university/provenance/empirical_requests/test_penn.py
python -m university.provenance.empirical_requests.penn_check --fetch
~~~
