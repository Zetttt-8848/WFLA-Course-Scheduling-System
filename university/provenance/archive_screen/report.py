"""Render the archive screen and the inclusion checks from numeric observations."""

from .review import build

_LABELS = {
    "observed_public_graph": "Verified enrollment graph",
    "article_only": "Study summary",
    "approval_required": "Approval required",
    "private_study": "Private study data",
    "cohort_summary": "Cohort summary",
    "internal_report": "Internal reporting",
    "unverified_files": "File contents unverified",
    "simulation": "Simulation",
    "unattributed": "Campus unnamed",
    "different_population": "Other population",
}


def markdown(x=None):
    x = build() if x is None else x
    obs = x["observations"]
    v = {k: item["values"] for k, item in obs.items()}
    src, checks, rows = x["sources"], x["derived"], x["rows"]
    names = {r["school_id"]: r["name"] for r in rows}
    archive, h, m, b, u, carta = (v[k] for k in ("cornell", "harvard", "mic", "berkeley", "ease", "carta"))
    e = checks["uci_ease_conditional"]
    screening = []
    for r in rows:
        links = ", ".join(f'[{ref["channel"]}]({ref["url"]})' for ref in r["student_offices"])
        labels = ", ".join(_LABELS[obs[key]["stage"]] for key in r["cases"]) or "No further verified archive"
        screening.append(f'| {r["name"]} | {links} | {labels} |')
    published, excluded = [], []
    for k, item in obs.items():
        refs = " · ".join(f'[{src[key]["locator"]}]({src[key]["url"]})' for key in item["sources"])
        name = names.get(item["school_id"], _LABELS[item["stage"]])
        line = f'**{name}** · {item["period"]}. {item["limit"]} {refs}'
        (published if item["school_id"] else excluded).append(line)
    course_rows = []
    for k, label in (("raw_2014", "Original"), ("clean_2014", "After cleaning")):
        z = h[k]
        r = checks["harvard_course_comparison"][k]
        course_rows.append(f'| {label} | {z["earlier"]:,} | {z["later"]:,} | {r["shared"]:,} | '
                           f'{r["only_one"]:,} | {r["union"]:,} |')
    paras = "\n\n"
    linebreak = "\n"
    return f"""# Which enrollment archives can support a timetable audit?

本轮沿用项目的 {len(rows)} 所学校名单。康奈尔有可复核的脱敏登记档案，另 {sum(bool(r["queries"]) for r in rows)} 校经过相同的公开检索。这里保留学校、覆盖人群和授权依据。仍未核实任何一校有可供本项目使用的全量本科原始需求档案。研究者取得数据、论文开放阅读、院系能看内部报表、项目可下载逐人登记记录，分别判断。

As of {x["checked"]}, we verified one [public enrollment graph](../cornell_enrollment/). In the Cornell release, the undergraduate-coded group includes {archive["people"]:,} people, {archive["class_nodes"]:,} class nodes and {archive["registrations"]:,} registrations. That group includes pre-baccalaureate continuing education. The [Ithaca timetable](../cornell_clocks/) is separate. None of the screened sources verifies a university-wide file of initial requests available to this project. No school-level acceptance rate follows from this review.

## What the published figures do establish

### Harvard · Validate overlap before combining histories

The earlier FAS extract, {h["before"]["first"]} to {h["before"]["last"]}, has {h["before"]["enrollment_rows"]:,} student enrollment entries. The later extract, {h["after"]["first"]} to {h["after"]["last"]}, has {h["after"]["enrollment_rows"]:,}. Spring and Fall 2014 occur in both. The following checks count courses in those two overlapping terms. The union counts each common course once.

| 2014 comparison | Earlier system | Later system | In both | In one only | Union |
| --- | ---: | ---: | ---: | ---: | ---: |
{linebreak.join(course_rows)}

The thesis retained electronic records for duplicate course instances and ultimately reported {h["student_records_final"]:,} student records across years. Neither summing the enrollment extracts nor subtracting their overlapping course count gives unique applicants.

### UC Irvine · A cohort constraint with independent checks

A first-year biological sciences study reported {u["participants"]} EASE students spread over {u["groups"]} cohorts. Table 1 adds {u["other_students"]} other students, giving {u["sample"]}. Their participation percentage computed to one decimal place is {e["sample_share_tenths"]/10:.1f}%, compared with {u["printed_share_tenths"]/10:.1f}% in the prose. The publication appeared in 2019. The cohort year remains unverified here.

If every participating student belonged to exactly one cohort, at least one group had **{e["minimum_largest_group"]} or more members**. At least **{e["minimum_group_pairs"]:,} distinct student pairs** shared a cohort. Balancing group sizes minimizes the sum of within-group pair counts. Moving one person from a larger group to one at least two smaller decreases that sum. The balanced sizes here are 12 groups of 24 and four of 25. These are conditional bounds on membership. A pair may share multiple classes and has no established time conflict.

The historical program coordinated lectures and discussions and included a {u["seminar_minutes"]}-minute weekly seminar. The current school page states a maximum of {u["current_size_cap"]} per group and priority in biology and chemistry. The registrar separately requires linked class components to be enrolled within a single session. Program grouping, component validity and seat priority need separate checks. We do not impose today’s cap on the historical groups.

### Michigan and Berkeley · Check the unit of observation

- Michigan reported {m["undirected_pairs"]:,} student pairs among {m["people"]:,} people across first-term cohorts in 2006–2013. A simple undirected graph on this many people admits up to {checks["michigan_possible_student_pairs"]:,} pairs. The reported edges are shared-class relationships. Scheduling collisions concern courses meeting at incompatible times.
- The Berkeley study spans {b["terms_including_summer"]} terms including summer from fall 2008 to spring 2016. It covers {b["registrations"]:,} registrations by {b["undergraduates"]:,} undergraduates in {b["programs"]} programs. The analysis moves from {b["course_ids_before"]:,} to {b["course_ids_after"]:,} course IDs, removing {checks["berkeley_course_ids_removed"]:,}. Enrollment histories require permission. The [later transaction audit](../berkeley_events/) has different dates and units.

## Evidence tied to an institution

{paras.join(published)}

## Cases excluded from campus counts

{paras.join(excluded)}

The Carta study covers {carta["admitted"]:,} students admitted in two entering groups. It reports about {carta["approx_mean_considered"]} courses considered on average and a median of {carta["median_enrolled"]} ultimately enrolled out of a pool of {carta["fall_course_pool"]}. A mean minus a median has no interpretation as an average rejection count. The pool itself is conditioned on some first-year enrollment.

## Campus screen

We used three queries in one search batch per remaining institution, with at most 11 returned links per batch. The [search log](search.json) records templates, dates and the number of distinct links retained within each batch after filtering. Batches can overlap. Searches are bounded and can miss archives. Full query strings are generated in the offline JSON output. Additional targeted searches led to the papers and program guides above. Only references reviewed for this screen support the case findings.

The campus links below reuse the [existing student-data review](../SCHOOL_INDEX.md). They point to access procedures, policies or office resources. A link does not grant access. “No further verified archive” means no new usable public person-to-class file was confirmed in this screen. The [registration process review](../registration_signals/) covers separate official summaries, including outcomes for restricted populations.

| University | Office links | Additional evidence reviewed |
| --- | --- | --- |
{linebreak.join(screening)}

## Reproduce

The offline check validates source fingerprints and populations, reproduces the numerical checks and generates the query strings. It does not rerun a changing external search or fetch student information. [Source index](sources.json) records the fields and locations reviewed.

~~~sh
python -B -S -m unittest university.provenance.archive_screen.test_review
python -B -S -m university.provenance.archive_screen --out output/dec27/provenance/archive_screen
~~~
"""
