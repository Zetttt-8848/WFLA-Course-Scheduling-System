# Why open lecture seats can coexist with waiting lists

**UC Berkeley Economics · Spring 2027 · Development observation only**

The 26 undergraduate lectures showed 799 nominal open seats and 675 waitlist entries in total. Of the open seats, 438 belonged to lectures without a queue. Keeping every existing enrollment and every request in its recorded lecture, at most **20 entries** could fit the posted lecture capacities. Eligible placements could be lower. The readings were taken at different times.

这次观察覆盖经济系本科课程清单中的全部 26 个讲授班。每个候补只在原讲授班考虑。把每页登记人数与上限固定，按讲授可容纳的新增候补最多为 20 人次。若另满足同一时点、每人只对应一个所选讨论班且不换班等条件，在总数相符的 18 组中联动核算，其余仍只看讲授，上限可降到 12 人次。课程标签不能确认学生专业、年级或学籍层次。这些数据只用于开发观察，不计入独立验收。

## Scope and timing

The departmental listing ([page 1](https://econ.berkeley.edu/courses/courses?term_reference=31&page=0), [page 2](https://econ.berkeley.edu/courses/courses?term_reference=31&page=1), [page 3](https://econ.berkeley.edu/courses/courses?term_reference=31&page=2), [page 4](https://econ.berkeley.edu/courses/courses?term_reference=31&page=3)) contained 327 rows across levels. Of the 183 undergraduate rows, 26 were lectures, 153 discussions, 3 group studies and 1 independent study. The last two types are counted only in the inventory. The listing describes courses. It does not identify each registrant’s major, year, degree level, primary requirements or alternative choices. Students in other majors may occupy these places.

Public page requests ran from 2026-12-27T09:54:17+00:00 to 2026-12-27T10:41:36+00:00. The first pass ended 2026-12-27T10:17:18+00:00 with 13 lecture pages and 7 discussion panels. Later attempts filled gaps while keeping earlier readings. The longest interval from starting a lecture request to finishing its panel was 1,744 seconds. A shared effective time was unavailable. Counts can change during registration.

## Posted counts

| Lectures | Classes | Published limits | Enrollments | Open seats | Waitlist entries |
| --- | ---: | ---: | ---: | ---: | ---: |
| No queue | 6 | 818 | 380 | 438 | 0 |
| Queue without posted space | 11 | 3,118 | 3,118 | 0 | 641 |
| Queue with posted space | 9 | 1,465 | 1,104 | 361 | 34 |
| All lectures | 26 | 5,401 | 4,602 | 799 | 675 |

Class Search linked 19 discussion panels. They showed 157 distinct discussion numbers including every departmental discussion and 4 additional numbers. The panels showed 3,874 enrollments and 531 waitlist entries. Lecture and discussion counts can describe the same enrollment. One person can appear across lists or hold another seat. Summing the two components would double count.

Across 70 successful pages, 21 targeted discussion detail checks matched the earlier panel figures. The checks cover all extra listings and discussions with a queue under lectures showing openings, as well as any arithmetic or negative-opening exceptions. They use the same university system. No lecture supplied a numerical reserved-open-seat field. The quantity and timing of reserved inventory therefore remain unknown.

## What the conditional limits mean

1. For each lecture, the upper bound on immediate additions is the smaller of its queue and its nonnegative remaining capacity. This fixes registered students, posted capacities and the lecture chosen by each waiting entry. It assumes no withdrawals, switches or later releases. At least 655 entries remain under this arithmetic.
2. The [department’s policy](https://econ.berkeley.edu/courses/course-enrollment-policies) requires both a lecture and the chosen discussion when linked. For 18 lectures, the discussion totals separately match lecture registration and queue totals. Equal totals cannot establish the same identities. If each lecture waitlist entry belongs to exactly one associated discussion, nobody changes discussion and all posted counts hold simultaneously, the additional limit is the sum of the discussion-specific minima. Take the smaller of that sum and the original lecture ceiling.
3. A panel differed in its queue total. Another 7 lectures lacked a panel link. The calculation keeps their lecture ceilings. A missing link gives no evidence about an actual discussion requirement. No spare place is moved between courses.

The table counts lectures whose ceiling reaches at least the indicated number of additions. Adding the threshold frequencies counts each lecture once for each attainable unit of its arithmetic ceiling. All three columns use the same thresholds.

| Threshold | All lectures | Matching subset before linkage | Same subset after linkage |
| ---: | ---: | ---: | ---: |
| 1 | 9 | 6 | 4 |
| 2 | 4 | 2 | 0 |
| 3 | 2 | 1 | 0 |
| 4 | 2 | 1 | 0 |
| 5 | 2 | 1 | 0 |
| 6 | 1 | 1 | 0 |
| **Sum** | **20** | **12** | **4** |

The second limit removes 8 potential additions in the matched subset. Retaining the other lectures’ upper bound of 8 gives at most 12 additions and at least 663 entries remaining under the stated assumptions. These are bounds on entries in a fixed observation. No student-level outcome is predicted. The [registrar](https://registrar.berkeley.edu/registration/enrollment/) and department describe additional restrictions, including enrollment phases and unit limits. Students may change lists and lose their position.

**No formal result.** The study lacks linked requests, individual eligibility, verified reserved seats and aligned timestamps. Neither campus nor department success rates are computed. This Spring 2027 observation is excluded from independent evaluation.

## Provenance and replay

The [aggregate file](aggregate.json) includes page links, collection times, counts and threshold frequencies, plus fingerprints of the initial and expanded observations. The class number was the matching key within school and term. Posted limits, enrolled seats, open seats and waitlisted entries were reconciled separately. Class identifiers, individual course rows, HTML and personal records are outside this release. No redistribution license for the source listings was confirmed. [University online activities policy](https://security.berkeley.edu/campus-online-activities-policy)

```bash
python -B -m university.provenance.berkeley_linkage
python -B -m unittest university.provenance.berkeley_linkage.test_review
```

The offline replay checks the grouped totals, time controls and threshold arithmetic. Use `--out <folder>` for a JSON summary. A separate `--snapshot <file>` check independently reduces the exact original local observation and compares it with the release. That file is withheld, so the public replay cannot repeat the row-level check. Live pages may now differ.
