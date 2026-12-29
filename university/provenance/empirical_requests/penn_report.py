"""Render a course-level spring check and three academic-year program comparisons."""

from decimal import Decimal

from .penn import HERE, derive, load

DOC = HERE / "PENN.md"


def report(x):
    y, b, f = x["years"], x["bicycle"], x["faq"]
    a, m, c = (y[k] for k in ("2022-23", "2023-24", "2024-25"))
    d = derive(x)
    first, middle, last = (d["annual"][k] for k in ("2022-23", "2023-24", "2024-25"))
    pc = sum(map(Decimal, a["standing_pct"]))
    growth = {k: 100*(c[k]/m[k]-1) for k in ("applications", "participants")}
    return f"""# Penn Global Seminars · annual applications and one spring course

Reviewed {x['checked']}. The program combines undergraduate classes with travel.
Its applications are observable in aggregate before enrollment. The published counts leave
the applicants’ other requests, eligibility, offers, declines and later assignments unknown.
The study contributes no campus acceptance result.

## Applications grew faster than participation

The links open Penn Abroad’s annual reports. Each program spread is at PDF page 8
(printed pages 14–15). The **2024–25 report supplies both years of application counts**.
The [offering archive]({x['archive']}) is a separate list of courses grouped by year.
Each travel heading attached to a course contributes one listing, even when a heading
covers several catalog numbers. The two inventories may describe different stages.

| Year | Reported courses | Archive listings | Applications | Participants | Applications per reported course |
|---|---:|---:|---:|---:|---:|
| [2022–23]({a['source']}#page=8) | {a['courses']} | {first['titles']} | Unknown | {a['participants']} | — |
| [2023–24]({m['source']}#page=8) | {m['courses']} | {middle['titles']} | {m['applications']:,} | {m['participants']} | {m['applications']/m['courses']:.2f} |
| [2024–25]({c['source']}#page=8) | {c['courses']} | {last['titles']} | {c['applications']:,} | {c['participants']} | {c['applications']/c['courses']:.2f} |

Applications rose by {c['applications']-m['applications']} ({growth['applications']:.2f}%) in the last year.
Participation rose by {c['participants']-m['participants']} ({growth['participants']:.2f}%). These reproduce
the reported 19% and 7% after rounding. The previous participant increase of 85 also reconciles.
Dividing participants by applications does not identify the share offered admission.

### Conditional bounds on applicants outside participation

The [program FAQ]({f['source']}) allows one application per semester.
If that rule also held in the reporting years, if applications were counted once across
two semesters, and if each recorded application came from an individual, at least half
the applications rounded up would represent distinct people. Even if every participation
were by a different applicant, at least the following numbers would lie outside the
participant set.

| Year | Minimum distinct applicants under those assumptions | Minimum outside participation |
|---|---:|---:|
| 2023–24 | {middle['applicants_if_two_terms'][0]} | {middle['minimum_outside_if_two_terms']} |
| 2024–25 | {last['applicants_if_two_terms'][0]} | {last['minimum_outside_if_two_terms']} |

The FAQ has no confirmed historical effective date. The bounds depend on those assumptions.
A withdrawal, decline or incomplete application could also explain a difference.

## Spring 2025 · bicycle engineering

[Penn Today]({b['source']}) on {b['report_date']} reported **{b['applications']} applications for
{b['places']} places**. The [term account]({b['term_source']}) and the offering archive identify
the spring cohort. The report describes prior physics and cycling skills. The
[selection process]({f['process']}) includes review by staff and faculty, possible
interviews and waitlist notifications.

At fixed capacity there are {d['gap']} more applications than places. That difference alone
cannot count denied eligible students. The general FAQ currently gives a maximum of
{f['stated_maximum']}. Applying it retrospectively would change the difference to
{b['applications']-f['stated_maximum']}. No assumption about revised policy or an exception resolves the discrepancy.

The archive lists two Netherlands seminars over spring break. The annual report gives
{d['combined']} participants for the destination. If those were the only two groups and the
reported bicycle limit held, at least {d['min_other_if_fixed']} participants would have been in
the other seminar. Neither course’s exact enrollment follows. Application counts for
this course should never be added to the annual figures.

## Checks by class year and destination

- **2022–23.** The four displayed year shares total {pc}% and the printed labels were
  checked visually. With {a['participants']} participants and ordinary rounding to one decimal,
  their only compatible count sum is {first['standing']['all_sums'][0]}. There is no valid
  four-way split. The destination heading says {a['reported_destinations']}, the printed list has
  {len(a['printed_labels'])} entries, and the course archive has {first['places']} destinations.
  Japan appears in the narrative. Japan and Madagascar appear in the archive but are
  missing from the printed list. No missing count was imputed.
- **2023–24.** Matching each displayed percentage at its own precision and requiring
  the sum to equal {m['participants']} gives one conditional split from first year to senior,
  {", ".join(str(k) for k in middle['standing']['valid'][0])}. The archive includes Spain in addition to all
  {m['reported_destinations']} countries listed in the report. The sources do not establish the
  reason. The Galápagos entry is mapped to Ecuador.
- **2024–25.** First through fourth year counts of {", ".join(map(str,c['standing']))}
  sum to {c['participants']}. Independently, summing all {last['places']} destinations reproduces
  every regional subtotal, which in turn sums to {c['participants']}. All four undergraduate
  schools offered at least one seminar. The archive lists {len(c['listed_by_travel_window']['winter_break_2024'])} winter-break,
  {len(c['listed_by_travel_window']['spring_break_2025'])} spring-break and {len(c['listed_by_travel_window']['may_2025'])} May trips.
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
"""


if __name__ == "__main__":
    DOC.write_text(report(load()), encoding="utf8", newline="\n")
