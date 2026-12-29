"""Recreate the Princeton and Stanford evidence note."""

import argparse
from hashlib import sha256

from .access_check import obtain
from .seminars import HERE, derive, load, require

DOC = HERE / "SEMINARS.md"


def verify_cohorts(raw, s):
    require(sha256(raw).hexdigest() == s["cohort_sha"], "Changed Stanford report")
    import pymupdf

    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        body = " ".join(doc[0].get_text().split())
        require("First-Time Freshmen" in body and all(f"{y} {n:,}" in body
                for y, n in s["first_time_entrants"].items()), "Wrong cohort totals")


def report(x):
    p, s = x["princeton"], x["stanford"]
    r = derive(x)
    a, b = r["fall"]["first_year"], r["fall"]["sophomore"]
    fy, sy = (s["fall_2012"][k] for k in ("first_year", "sophomore"))
    c0, c1 = (s["first_time_entrants"][k] for k in ("2011-12", "2012-13"))
    w = s["winter_2013"]
    fall, spring = (p["term_data"][k] for k in ("2009-fall", "2010-spring"))
    return f"""# Seminar intake · what changes when students can apply twice?

Reviewed {x['checked']}. The sources below cover selected undergraduate programs.
They do not give complete campus requests or linked individual decisions.

## Princeton · academic year 2009–10

The university’s [program history]({p['history']}) reports that more than
{p['applicants_strictly_above']:,} students applied to {p['offerings']} seminars that year.
Its note xvii describes a placement method that first pursued total enrollment,
then preferences, followed by essay review for remaining vacancies. The same history
mentions two of nine seminars turning away interested students in the program's first year,
1986–87. That is a count of seminars.

The university repeated the term figures on [March 29]({p['terms'][0]}),
[April 1]({p['terms'][1]}) and [April 8]({p['terms'][2]}), 2010. They count once here.

| Term | Seminars | Students reported | Students per seminar |
|---|---:|---:|---:|
| Fall 2009 | {fall[0]} | {fall[1]} | {fall[1]/fall[0]:.2f} |
| Spring 2010 | {spring[0]} | {spring[1]} | {spring[1]/spring[0]:.2f} |
| Sum | {r['terms']} | {r['observed']} | {r['observed']/r['terms']:.2f} |

The [president’s March 17 column]({p['president']}) describes a limit of
{p['cap_per_seminar']} per seminar. Its count of {p['column_count_unresolved_unit']}
mixes semester and year wording. The retrospective count of {p['offerings']} exceeds
the two term counts combined by {p['offerings']-r['terms']}. The sources give no crosswalk.
Neither a cancellation count nor a number of empty seats can be established.

### Bounds, conditional on the counting unit

- At one count per person within each term, annual unique participants could range from
  {r['person_interval'][0]} to {r['person_interval'][1]}. The smaller endpoint permits all
  spring participants to have attended in fall. The larger assumes no overlap.
- If the annual applicant count is distinct and matches this scope, at least
  {r['minimum_applications']:,} − {r['observed']} = **{r['unresolved_if_distinct']}**
  applicants lie outside the reported participation. The data cannot separate
  nonselection, withdrawal, decline and timing differences.
- If each student could instead be counted once in each term, the same published lower
  bound could represent only {r['min_unique_if_twice']} people. That is below the upper
  bound on annual participation. The guaranteed difference in people then falls to
  **{r['unresolved_if_twice']}**. Neither source verifies the deduplication convention.
- Applying the contemporary 15-person limit to all {p['offerings']} offerings gives a ceiling
  of {r['capacities'][0]:,} places. Using the {r['terms']} observed seminars gives
  {r['capacities'][1]:,}. Relative to {r['minimum_applications']:,} distinct applicants, the
  two ceilings would leave gaps of at least {r['conditional_gaps'][0]} and
  {r['conditional_gaps'][1]} respectively. Both calculations presume the same scope and
  no exceptions. They are separate sensitivity checks.

Today's [application instructions]({p['current']}) allow five choices, one placement per
term, revisions before the deadline and later registration where space remains.
These instructions do not retroactively determine the 2009 application unit.

### A separate waitlist observation

An [instructor account published December 11, 2024]({p['photo']}) reports
{p['photo_wait']} students waiting for {p['photo_places']} places in introductory digital
photography. With a fixed section and a single simultaneous assignment, even making every place
available to that queue would leave at least {r['photo_gap']} of the reported queue outside
the section. The exact snapshot day, queue changes, incumbent enrollment and outcomes elsewhere
are unknown. This course is separate from the first-year program.

## Stanford · reported applicants and course states

[Campus reporting on October 12, 2012]({s['fall']}) attributes application changes to the
program director. The following two input counts and percentages come from that article.
For a positive count n and percentage p rounded to the nearest whole point, an integer
base d must satisfy (2p−1)d ≤ 200n < (2p+1)d. For change use 100 plus the percentage
change as p. Neither inferred range is an observed headcount.

| Fall 2012 group | Reported applicants | Reported share | Compatible base | Yearly change | Compatible previous applicants |
|---|---:|---:|---:|---:|---:|
| Incoming first-years | {fy[0]:,} | {fy[1]}% | {a['class'][0]:,}–{a['class'][1]:,} | +{fy[2]}% | {a['previous'][0]}–{a['previous'][1]} |
| Sophomores | {sy[0]} | {sy[1]}% | {b['class'][0]:,}–{b['class'][1]:,} | {sy[2]}% | {b['previous'][0]}–{b['previous'][1]} |

[Stanford Institutional Research]({s['cohorts']}) lists {c1:,} entering first-time
freshmen in 2012–13. The first ratio is {100*fy[0]/c1:.2f}%, compatible with the
report. Its 2011–12 entry cohort of {c0:,} would give {100*sy[0]/c0:.2f}% for the
second ratio. A previous entry cohort is an unsafe proxy for sophomore standing.
The reason the bases differ is unknown. The [following year’s report]({s['following']})
describes the shift from 221 to 257 annual classes. Those figures cannot serve as fall
capacity denominators.

### Winter 2013 · an enrollment snapshot

A [February 12 campus account]({s['winter']}) describes course status in Simple Enroll.
Of {w['courses']} seminars, {w['closed']} were marked closed and {w['below_half']} were
below half capacity. The reported closed group divides into 13 science, 4 humanities
and 2 professional school seminars. The low-fill group divides into 14 humanities and
one each in education and medicine. If the groups are disjoint, {r['states_unknown']}
seminars remain unclassified by these labels. The report gives no complete seat totals.

One course had {w['religion_enrolled']} enrolled and {w['religion_open']} openings, exactly
half full, which excludes it from the below-half category. A different instructor reported
{w['english_applications']} applications. Those counts refer to different courses and stages.
A closed status alone cannot count applicants. Under [today’s process]({s['current']}),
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
"""


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fetch", action="store_true")
    args = p.parse_args()
    data = load()
    if args.fetch:
        s = data["stanford"]
        verify_cohorts(obtain(s["cohorts"], s["cohort_sha"]), s)
        print("Stanford cohort comparison verified.")
    else:
        DOC.write_text(report(data), encoding="utf8", newline="\n")
