# Three decisions that change a timetable

**Can the instructor get there? Who regains a schedule? How many seats are available?** Try one decision at a time. The figures and conclusions are readable here on GitHub.

[Download the interactive HTML](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/codex/top40-undergrad-scheduling/showcase/decisions/index.html) · [Reproduce the comparisons](../../university/showcase/decisions/) · [More scheduling studies](../)

Open the downloaded file in a recent browser. It runs offline, including every comparison and the JSON export. Evidence links open separately online.

**No school in this study has a verified university-wide 95% result.** Berkeley and Austin use simulated enrollments under public constraints. Irvine uses historical records and an explicit hypothetical reservation rule. Real campus demand, eligibility and authorized capacity are incomplete.

## 01 · Berkeley · Five minutes short

On 13 Wednesdays, a teaching label appears in ECON 375 in Evans 648 until 17:00 and in ECON 100A in Wheeler 150 from 17:10. If it represents the same instructor and travel takes 15 minutes, the original plan fails. The study keeps all 5,431 lecture requests across six rosters.

![Berkeley scheduling controls showing a ten-minute transfer against a fifteen-minute requirement.](berkeley.png)

**Try plan #222.** Start from 4,565 complete schedules among 4,825 simulated people, before enforcing the transfer. Change only Wednesday and leave Monday alone.

| 100A / 140 booking | Wednesday gap | Outcome | Finish later | More long breaks |
| --- | ---: | --- | ---: | ---: |
| 17:00 / 18:30 | 10 min | Transfer fails | — | — |
| 20:00 / 18:30 | 190 min | Keeps 4,565 conditionally | 450 | 60 |
| 18:30 / 20:00 | 100 min | Keeps 4,565 conditionally | 673 | 120 |
| 18:30 / 17:00 | 100 min | Short by 90 protected memberships | — | — |

A dash means the student outcome was unavailable. Both conditional moves add 13 long staff breaks of at least 90 minutes. The 260 previously unserved remain in the denominator. Nine request groups still fall below the descriptive 95% line.

The explorer retains 54 plans × 19 choices = **1,026 comparisons**. In order of first finding, 378 have room overlaps, 162 fail the transfer, 54 require unresolved external permissions and 296 cannot retain earlier recipients. The remaining 136 keep earlier recipients conditionally across 38 plans. No permissions have been established.

[Berkeley v3c study](../../university/berkeley/transfer_followup/) · [Source records and design](../../university/berkeley/transfer_followup/DESIGN.md) · [Independent review](../../university/berkeley/transfer_followup/review.py)

## 02 · Austin · Who came back?

A 17-credit Neuroscience and Computer Science schedule faces new event and calendar obligations. Try the syllabus edition with calendar-week labs, 10 extra transfer minutes, 120 applicants and a hypothetical net quota of 16 per CS pool. All 48 previously complete positions go on hold.

| Rule | Complete | Recovered | First schedule | Still on hold |
| --- | ---: | ---: | ---: | ---: |
| Hold for review | 0 | 0 | 0 | 48 |
| Replace the signature course | 0 | 0 | 0 | 48 |
| Reconsider all six slots | 16 | 16 | 0 | 32 |
| Fill remaining places | 32 | 16 | 16 | 32 |

![The Austin sample separates recovered applicants, first schedules and people still waiting.](austin.png)

**32 complete schedules include only 16 recoveries.** The other 16 go to previously unserved positions. The study keeps unaffected placements and teaching periods fixed. A separate four-event ticket test grants no admissions.

Across 216 overlapping samples, 12,960 simulated positions include 4,248 previously complete schedules. The stricter screen affects 3,416. **652 recover and 2,764 remain on hold.** The 1,400 first schedules are reported separately. Stage four reaches the initial arithmetic ceiling in 192 samples.

**Could switching sections help?** The other 24 samples appear to have room for 140 more placements. A [later check](../../university/longhorn/neuro_follow/mobility/RESULTS.md) lets every recipient switch while keeping all eight personal protections. Two CS pools and a biology room interval each allow q people. The two returning groups already use at least 2q and q units. Each extra person needs at least one more, so the verified additional capacity is **zero**.

All 652 returning positions have more long breaks than in the original plan (v1), even though every one meets the previous plan’s eight protections (v1b). The classroom measures cannot establish actual wellbeing or academic difficulty.

[Austin v1c results](../../university/longhorn/neuro_follow/events/RESULTS.md) · [Earlier workload controls](../../university/longhorn/neuro_follow/RESULTS.md) · [Independent review](../../university/longhorn/neuro_follow/events/review.py)

## 03 · Irvine · One class, many codes

The same quarter appears in four snapshots totaling 42,917 printed class records. A closed group has reciprocal same-class notices. Only groups with an agreeing maximum enter the sums below. Both sums describe printed limits. Neither establishes free seats.

| Spring 2014 snapshot | Closed groups | Equal limits | Per code | Per group | Difference |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2014-02-14 | 378 | 377 | 51,445 | 21,665 | 29,780 |
| 2014-02-21 | 381 | 380 | 49,807 | 21,225 | 28,582 |
| 2014-02-28 | 383 | 379 | 49,679 | 21,146 | 28,533 |
| 2014-05-02 | 368 | 340 | 51,778 | 21,758 | 30,020 |

**Try the February 28 seminar reserve.** Twelve University Studies 7 seminars list 240 places and 84 enrollments. The subtraction gives 156. Three seminars admit new students only. The other nine have 54 enrollments and reserve ten places each.

![The February 28 reservation experiment shows how the result changes with the unknown mix of new students.](irvine.png)

Let *x* be the number of new students already enrolled in those nine sections. If each counts toward the minimum and no other restriction applies, the remaining reserve is 90 − *x*. That leaves **180 − 54 − (90 − *x*) = 36 + *x*** potential continuing places. All 55 integer outcomes from 36 to 90 are possible under the rule. The actual mix and authority to offer places remain unknown.

The same twelve listings on May 2 show 196 enrollments against 120 printed places, with 11 sections above their listed maximum. The cause remains unknown. May waitlist counts are unavailable.

[Irvine study](../../university/provenance/irvine_term/) · [Archive methodology](../../university/provenance/irvine_term/METHOD.md) · [Independent review](../../university/provenance/irvine_term/independent.py)
