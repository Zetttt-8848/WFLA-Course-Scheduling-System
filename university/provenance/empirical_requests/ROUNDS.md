# Course bids and queue changes · two historic reports

Reviewed 2026-12-29. The observations below come from campus reporting.
Neither institution released individual registrar transactions through these sources.
The calculations give no campus feasibility result.

## Chicago · what was recorded before seats were assigned?

The [September 2010 campus account](https://chicagomaroon.com/6893/news/registration/) gives a rough scale of
5,000 undergraduates, 20,000 bids and 2,000 sections
when describing fall, winter and spring registration. It does not tie these approximate
figures to a named quarter or specify a common census date. The account describes up to
6 ranked bids per student, each with as many as
2 alternative sections outside that limit.
Treating each section selection as another requested course would overstate demand.

The reported process included conflict checks before the schedule was published,
bid summaries in week 8, possible limit changes in week
9, then assignment. A substantial timetable correction could
trigger another run. The account puts one run near 8 hours and reports
up to 3 runs. Neither a typical delay nor an individual disruption
count is recoverable. A replay would need both capacity versions, the submitted ballots,
the correction timestamp and the assignments on either side.

### Constructed check of the approximate scale

Treating the reported figures as exact **only for this calculation**, the mean is
4.0 bids per submitter. With one to six bids per submitter,
anywhere from 1,667 to 5,000 people could have made at least four bids.
At the lower end, 3,333 people with three bids, one with five and 1,666 with six
give exactly 20,000. At the upper end, everyone submits four. Both profiles retain all
bids. Neither is evidence about the individual demand distribution.

For n people, B bids, limit L and threshold t, a group of s people at or above t
can account for at most sL bids. The other people can have at most t−1 each.
This gives s ≥ ceil((B−n(t−1))/(L−t+1)). Since everyone files at least one,
s ≤ floor((B−n)/(t−1)). Intersect with [0,n]. Intermediate totals can be attained
by adding one bid at a time within each group's allowed range.

### Constructed check of priority rules

The 2010 account describes class year before bid rank. An [April 2017 registrar
interview](https://chicagomaroon.com/24412/news/pre-registration-uncovered-university-registrar-el/) describes a progression through bid ranks and class-year
priority at the same rank. To isolate the consequence, compare two interpretations
for a single non-Core seat, holding eligibility and all other assignments fixed.

- Compare class year from senior to first-year, then rank from first to sixth.
- Compare rank first, then class year from senior to first-year.

Across the 276 unordered pairs of distinct year–rank combinations, **90 pairs reverse
order**. Each pair of different years and different ranks has exactly one crossing.
There are six year pairs and fifteen rank pairs. This is a count of possible comparisons,
with no frequency weights, applicant data or estimated rate of harm. These reports
cannot establish the implementation in either year.

The College’s [continuing student procedures](https://college.uchicago.edu/advising/registration-procedures) and
[My Planner instructions](https://college.uchicago.edu/advising/my-planner-resources-faq) now describe up to
10 ranks and allow changes before closing. Continuing sequence
enrollments can already occupy places without a new bid. An audit needs the final submitted
revision, linked section alternatives and existing enrollments. The historical six-bid
example does not govern current registrations.

## Dartmouth · winter 2005 queue and course loads

[The January 14 campus account](https://www.thedartmouth.com/article/2005/01/majors-in-high-demand-face-teacher-shortages) reports a Government 5 queue above
30 initially and 5 later. The same article
mentions 104 enrolled students. That last figure comes from a message
to the class and does not establish a capacity limit or simultaneous roster.

- **Queue.** If these snapshots measure the same list, its net decline was at least
  26, or 83.87% at the smallest possible starting
  count. That percentage is a lower bound on the relative decline, rounded for display.
  Admissions, withdrawals and removals can all reduce a queue. New entries can increase it.
  Even with no new entries, either zero or all 26 departures in the minimal
  case could be admissions if seats and turnover are unknown.
- **Section loads.** Economics 1 reportedly had 223 enrollments in 5 closed
  sections, averaging 44.6. Economics 21 had 75 in 2,
  averaging 37.5. Section sizes, hard limits and unsuccessful requests
  cannot be recovered from these averages.

### Rounding check on the winter load mix

The article reports 7%, 85% and 8% taking two, three
and four courses respectively. If the categories are exhaustive and shares exact, the
mean number enrolled is 3.01. If percentages are rounded half up to
whole points, it lies strictly between 3.00 and
3.02. The mean equals three plus the four-course share minus
the two-course share. Neither difference endpoint is attainable because one group's
upper rounding limit is open. The tests construct compatible counts approaching each end.

The [institutional fact book](https://www.dartmouth.edu/oir/pdfs/FB_ENROLL_UG_0506.pdf) lists fall enrollment. It cannot
supply this winter denominator. A registered load does not establish the number
of courses originally requested, substitutions or the effect of a delayed prerequisite.

## Reproduction

The first two commands are offline. The optional third checks selected dates,
numerical text and registration terms on the five public HTML pages. The fact-book
term heading was checked separately. Text checks cannot authenticate the historical
counts against a registrar ledger.

~~~sh
python -m university.provenance.empirical_requests.round_report
python -m pytest -q university/provenance/empirical_requests/test_rounds.py
python -m university.provenance.empirical_requests.round_check --fetch
~~~
