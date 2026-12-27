# Georgia Tech · What the Atlanta AV weekly view can establish

2026 年秋季，设备目录覆盖 49 栋楼、443 间空间。9 月选定周的 AV 周表列出 334 间，其中 2,338 个房间日显示全天空闲。按数学系课表的固定周时段合并，有 135 个房间日的 Class 分钟不足，另有 33 个无法对照。不能据此认定房间可用。全校验收指标留空。

**Fall 2026 · Atlanta · development evidence only.** Weekly pages retrieved between 2026-12-27T12:53:01+00:00 and 2026-12-27T13:08:23+00:00. Each building has its own retrieval time. These historical views can change. No enrollment totals, student requests, live room permissions or recovered schedules are observed.

## The two building sweeps

The [design](design.json) selects all buildings in the [December inventory](../../policies/ATLANTA.md) and the same AV Rooms filter for both weeks. A prior look at two September pages and one November page precludes independent validation. The November row is the Skiles diagnostic only.

| Week beginning | Buildings | Listed in equipment directory | Visible on weekly page | Exact room matches | Missing from view | Extra on view | All-day free label | Class days | Any booked days | Unloaded days |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-09-14 | 49 | 443 | 334 | 295 | 148 | 39 | 2,338 | 0 | 0 | 0 |
| 2026-12-07 | 49 | 443 | 334 | 295 | 148 | 39 | 1,018 | 1,241 | 1,320 | 0 |
| 2026-11-30 | 1 | 34 | 33 | 33 | 1 | 0 | 202 | 24 | 29 | 0 |

The last four columns count room-days. Class days are a subset of days with some booking. Unloaded days apply to visible rooms only. Missing directory rooms remain unknown throughout that week. A match uses the building code and literal room identifier.

The following building codes had an explicit empty AV Rooms display. 2026-09-14 — 022, 095, 176 · 2026-12-07 — 022, 095, 176.

On the [weekly summary](https://avservices.gatech.edu/building/057/schedule/?view=week), historical labels reflect the last refresh. The AV equipment directory and the weekly AV Rooms filter have different coverage. A blank booking history, a free label or a difference across weeks cannot establish the timing of updates, bookable inventory or actual room use. Each loaded local day must sum to 1,440 minutes.

## Published schedules and duration checks

The [Mathematics file](https://math.gatech.edu/undergraduate/class-schedule-fall-2026) includes 438 registration numbers, including 426 with fixed weekly times. 407 match the equipment directory literally. Two section-specific reviews raise this to 409. Of these, 379 have course numbers listed in the undergraduate catalog. This broader catalog filter can include co-taught and graduate sections. Neither population measures undergraduates or students seeking admission.

MATH 4107 CG and CU show an asterisk in the departmental room string. The [Fall syllabus index](https://syllabus.gatech.edu/search-syllabi?order=title&page=0&sort=asc) links [CG](https://syllabus.gatech.edu/sites/default/files/2026-08/syllabus_4.pdf#page=1) and [CU](https://syllabus.gatech.edu/sites/default/files/2026-08/syllabus_3.pdf#page=1) to the same Tuesday and Thursday interval, 14:00–15:15, Engineering Science and Mechanics 202. The copies can share an underlying document. Treat the two CRNs as one physical time interval. Directory seating of 36 cannot establish either section limit. All other ambiguous room strings stay unresolved. The export includes a parallel literal-only calculation.

For each selected teaching date, project the printed weekday pattern into that date and take the union of half-open intervals in each room. A room-day is short if its entire displayed Class duration is below the projected union. A sufficient duration can occur at entirely different times. Missing rooms and unloaded days remain unknown. The timetable supplies no section date exceptions. A discrepancy can reflect a stale display, schedule changes, different source categories or a class that did not meet on the projected date.

| Date | All MATH room-days | Printed union min | Short Class days | Unknown days | Long enough by duration | Minimum Class gap min | Minimum gap across all booking types, min | UG-code short / unknown / projected |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-09-14 | 40 | 9,375 | 31 | 9 | 0 | 7,425 | 7,425 | 28 / 8 / 36 |
| 2026-09-15 | 34 | 7,990 | 27 | 7 | 0 | 6,125 | 6,125 | 23 / 4 / 27 |
| 2026-09-16 | 40 | 9,375 | 31 | 9 | 0 | 7,425 | 7,425 | 28 / 8 / 36 |
| 2026-09-17 | 33 | 7,825 | 27 | 6 | 0 | 6,125 | 6,125 | 23 / 4 / 27 |
| 2026-09-18 | 21 | 5,065 | 19 | 2 | 0 | 4,715 | 4,715 | 19 / 2 / 21 |
| 2026-12-07 | 40 | 9,375 | 1 | 9 | 30 | 375 | 0 | 1 / 8 / 36 |
| 2026-12-08 | 34 | 7,990 | 2 | 7 | 25 | 125 | 0 | 2 / 4 / 27 |

The gap is the sum across comparable room-days of the positive part of printed union minutes minus daily source minutes. This is a necessary duration check conditional on the projection and category interpretation. The second gap credits all displayed booking types. Neither estimates lost instruction or student conflicts.

The September comparison excludes [Labor Day](https://calendar.gatech.edu/event/2026/09/07/labor-day-campus-closed). December 7 and 8 are [last instructional days](https://calendar.gatech.edu/event/2026/12/07/fall-2026-final-instructional-class-days). The [reading period](https://calendar.gatech.edu/event/2026/12/09/reading-period) and [exam period](https://calendar.gatech.edu/event/2026/12/10/final-exams-fall-2026) receive separate rows below, without projecting regular instruction. The Class label alone cannot identify the activity.

## Daily public labels

| Local date | Scope | Room-days | All-day free | Any booking | Unloaded | Class min | EMS min | LibCal min | Outlook min |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-09-14 | instruction screen | 334 | 334 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2026-09-15 | instruction screen | 334 | 334 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2026-09-16 | instruction screen | 334 | 334 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2026-09-17 | instruction screen | 334 | 334 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2026-09-18 | instruction screen | 334 | 334 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2026-09-19 | September weekend | 334 | 334 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2026-09-20 | September weekend | 334 | 334 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2026-11-30 | Skiles pilot | 33 | 33 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2026-12-01 | Skiles pilot | 33 | 33 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2026-12-02 | Skiles pilot | 33 | 33 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2026-12-03 | Skiles pilot | 33 | 33 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2026-12-04 | Skiles pilot | 33 | 8 | 25 | 0 | 6,020 | 2,130 | 0 | 0 |
| 2026-12-05 | Skiles pilot | 33 | 30 | 3 | 0 | 0 | 1,650 | 0 | 0 |
| 2026-12-06 | Skiles pilot | 33 | 32 | 1 | 0 | 0 | 930 | 0 | 0 |
| 2026-12-07 | instruction screen | 334 | 65 | 269 | 0 | 89,370 | 17,535 | 662 | 0 |
| 2026-12-08 | instruction screen | 334 | 58 | 276 | 0 | 93,820 | 19,290 | 850 | 0 |
| 2026-12-09 | reading | 334 | 54 | 280 | 0 | 89,820 | 33,307 | 546 | 0 |
| 2026-12-10 | exam window | 334 | 55 | 279 | 0 | 90,775 | 17,106 | 915 | 0 |
| 2026-12-11 | exam window | 334 | 140 | 194 | 0 | 32,260 | 13,501 | 912 | 0 |
| 2026-12-12 | exam window | 334 | 325 | 9 | 0 | 490 | 4,488 | 480 | 0 |
| 2026-12-13 | exam window | 334 | 321 | 13 | 0 | 0 | 5,208 | 510 | 0 |

## Reproduction and limits

[Aggregate source records](summary.json) include the 99 direct links, UTC times, response hashes, normalized room-week digests, counts, durations and gaps. The JSON export also includes all observed weekday and start–end patterns from the [published Mathematics snapshot](../../policies/atlanta-fall/academics.json). Weekly AV summaries contain no within-day booking intervals.

Offline checks use the standard library and the repository snapshots. They reconstruct timetable unions and check that all aggregate counts can be reconciled. They cannot reconstruct the unpublished room-to-day crosswalk. A fresh public read and a second calculation are optional.

```sh
python -m unittest university.provenance.atlanta_bookings.test_review
python -m university.provenance.atlanta_bookings --out output/dec27/provenance/gt_bookings
python -m university.provenance.atlanta_bookings.fetch tmp/gt_week_new
python -m university.provenance.atlanta_bookings --cache tmp/gt_week_new
```

Use an empty local directory for a fresh read. The reader resumes verified records in an existing directory. A normalized difference stops the replay. Preserve the historical observation. The reader checks [site rules](https://avservices.gatech.edu/robots.txt), spaces requests by at least 5.5 seconds, and reads the public weekly summary only. No API, calendar details, event titles, attendees, private identities or source HTML are published. See [AV site notice](https://avservices.gatech.edu/privacy/) and [Georgia Tech privacy information](https://www.gatech.edu/privacy). No redistribution license for the underlying pages is assumed.

Frozen summary digest `ad628e9d1bab0eec6a42ce647b46051652ca362fe6b2f189479815517e773fba`.
