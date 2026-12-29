# External diagnostic · Purdue, fall 2018

Reviewed 2026-12-29. Purdue is outside the project population. This diagnostic contributes
zero school results or progress rows. The [March IZA paper](https://docs.iza.org/dp16859.pdf) and
[September conference paper](https://www.aeaweb.org/conference/2025/program/paper/Y5Z9YibH) are two 2024 editions of *College Course
Shutouts*. They describe one study. The [university account](https://www.rcac.purdue.edu/news/6954)
also describes research simulations using registration preferences. Simulation runs supply
no additional observed cohorts.

## Check the unit before interpreting a percentage

The conference paper covers first-year entry. PDF pages 6–7 describe up to nine ranked
preferences, an analysis limited to the first six and exclusion of adviser-designated required
requests. Its Table 1 on PDF page 32 removes 213, 108, 588, 5 and 6 people for the five reported
exclusions. The difference from 8,566 to 7,646 reconciles exactly. In the latter group
4,241 had at least one shutout and 3,405 had none. That is 55.467% with a
shutout in the analysis sample. Those counts do not include every submitted preference,
other undergraduate years or an approved-substitution audit.

Assume ordinary half-up rounding of the displayed Table 1 means to hundredths. For a group of
size n, an integer total k compatible with displayed h hundredths satisfies
(2h−1)n ≤ 200k < (2h+1)n. The resulting intervals describe rounding uncertainty only.

| Table 1 base | Printed statistic | Compatible integer total |
|---|---|---:|
| 8,566 first-year students | Any shutout, 0.51 | 4,326–4,411 people |
| Same cohort | Shutouts per person, 0.62 | 5,269–5,353 shutouts |
| 7,646 analyzed and 4,241 reporting one or more | Means 0.67 and 1.20, common numerator | 5,085–5,110 shutouts |

## What the course appendix can establish

Both editions give the same multiset of numeric pairs in Table B.1. The two aggregate columns
are transcribed as labeled. Displayed entries can combine offerings or use a different scope.

| IZA / conference PDF pages | Displayed entries | Requests | Shutouts |
|---|---:|---:|---:|
| 60 / 61 | 120 | 31,879 | 14,769 |
| 61 / 62 | 72 | 11,687 | 5,233 |
| Total | 192 | 43,566 | 20,002 |

The appendix total exceeds the highest compatible first-year shutout count by
**14,649**. It cannot be a breakdown of that same count under these assumptions.
The study description mentions 241 oversubscribed courses and 15,112 student–course
observations. Conference Table 2 on page 33 reports 15,121 observations. Table 11 on
page 42 reports 15,184, matching its two subgroups of 6,566 and 8,618. Without a crosswalk
of scopes, aggregation and exclusions, none of these differences identifies omitted records.
The published appendix cannot determine how many unique students received complete bundles.

## Reproduction

Run the following from the repository root. The optional network check reads two public PDFs
in memory and verifies hashes, table anchors and page totals. It compares numeric pairs from
the text stream with an independent grouping by rotated table coordinates, avoiding digits
in course titles. The two versions are never added together.

~~~sh
python -m university.provenance.empirical_requests.external
python -m pytest -q university/provenance/empirical_requests/test_external.py
python -m university.provenance.empirical_requests.external --fetch
~~~
