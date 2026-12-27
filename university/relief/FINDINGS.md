# Which students can still finish after a disruption?

**Synthetic experiment · 100 incumbents · 10 linked lecture–lab cohorts.** Each runtime covers an entire treatment, including all conditional views. No row is an observed university service rate.

**7 of 21 required events** kept at least 95% complete, restored at least 95% of the injured group where present, kept all previously intact people, and met the original change and time limits. Only **5** also cleared every reported subgroup. In two demand surges everyone who arrived late missed out.

原始 21 个必测事件中，综合服务条件有 7 个达标，所有分组也达标的有 5 个。5 个事件维持硬约束所需的最低变动已超过上限。原先全局重排的完整人数和变更班次数均未提高。新结果给出了固定条件下的上界，并核实哪些人会受到不同影响。所有测试均为合成数据，校级真实结果仍未知。

[Design and assumptions](README.md) · [Registration](../confirmation/frontier.json) · [Previous trial](../confirmation/EXERCISE.md) · [Raw deliveries](evidence.json) · [Paired outcomes](analysis.json)

## Original incidents

The first three methods are the frozen controls. K is the number of complete schedules. The next solution prioritizes intact incumbents, then recovery and overall completion. The independent upper bound on total K was attained in every row. The edit floor includes withdrawals required even when a student can no longer complete. An empty capped set has no hard-valid plan, even with zero students served. The last row is a separate stress test.

| Incident | N | No repair | Local | Global | K / ceiling | Recovered | Added people served | Edits / limit | K under limit | Groups below 95% | Service |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| instructor_absence.light | 100 | 90 | 100 | 100 | 100 of 100 | 10/10 | n/a | 2/4 | 100 | 0 | yes |
| instructor_absence.medium | 100 | 80 | 90 | 90 | 90 of 90 | 10/20 | n/a | 4/8 | 90 | 12 | no |
| instructor_absence.heavy | 100 | 70 | 80 | 80 | 80 of 80 | 10/30 | n/a | 6/12 | 80 | 17 | no |
| lab_closure.light | 100 | 90 | 100 | 100 | 100 of 100 | 10/10 | n/a | 1/4 | 100 | 0 | yes |
| lab_closure.medium | 100 | 80 | 100 | 100 | 100 of 100 | 20/20 | n/a | 2/8 | 100 | 0 | yes |
| lab_closure.heavy | 100 | 70 | 90 | 90 | 90 of 90 | 20/30 | n/a | 3/12 | 90 | 12 | no |
| building_closure.light | 100 | 90 | 100 | 100 | 100 of 100 | 10/10 | n/a | 1/4 | 100 | 0 | yes |
| building_closure.medium | 100 | 70 | 100 | 100 | 100 of 100 | 30/30 | n/a | 3/8 | 100 | 0 | yes |
| building_closure.heavy | 100 | 50 | 80 | 80 | 80 of 80 | 30/50 | n/a | 6/12 | 80 | 17 | no |
| demand_surge.light | 102 | 100 | 100 | 100 | 100 of 100 | n/a | 0/2 | 0/4 | 100 | 3 | yes |
| demand_surge.medium | 105 | 100 | 100 | 100 | 100 of 100 | n/a | 0/5 | 0/8 | 100 | 6 | yes |
| demand_surge.heavy | 110 | 100 | 100 | 100 | 100 of 100 | n/a | 0/10 | 0/12 | 100 | 11 | no |
| section_cancelled.light | 100 | 90 | 90 | 90 | 90 of 90 | 0/10 | n/a | 1/4 | 90 | 12 | no |
| section_cancelled.medium | 100 | 80 | 80 | 80 | 80 of 80 | 0/20 | n/a | 3/8 | 80 | 17 | no |
| section_cancelled.heavy | 100 | 50 | 50 | 50 | 50 of 50 | 0/50 | n/a | 6/12 | 50 | 32 | no |
| travel_delay.light | 100 | 0 | 40 | 40 | 40 of 40 | 40/100 | n/a | 10/4 | empty | 37 | no |
| travel_delay.medium | 100 | 0 | 40 | 40 | 40 of 40 | 40/100 | n/a | 10/8 | empty | 37 | no |
| travel_delay.heavy | 100 | 0 | 40 | 40 | 40 of 40 | 40/100 | n/a | 10/12 | 40 | 37 | no |
| compound.light | 102 | 0 | 40 | 40 | 40 of 40 | 40/100 | 0/2 | 11/4 | empty | 37 | no |
| compound.medium | 105 | 0 | 40 | 40 | 40 of 40 | 40/100 | 0/5 | 13/8 | empty | 37 | no |
| compound.heavy | 110 | 0 | 40 | 40 | 40 of 40 | 40/100 | 0/10 | 16/12 | empty | 37 | no |
| all_teaching_sites_closed | 100 | 0 | 0 | 0 | 0 of 0 | 0/100 | n/a | 20/20 | 0 | 57 | no |

Both the count and upper bound are zero at total closure. Actual demand remains 100. n/a indicates an empty comparison group. Groups overlap across campus, discipline, major, year, major by year and the directly injured cohort. The newcomer test is tracked independently.

## Why the original shortfalls persist

- **Faculty absence** costs two substitute duties per linked cohort. The one reserve can cover three duties. Two or three absences leave at least one or two cohorts incomplete.
- **Rooms and buildings** have two spare hall and two spare laboratory windows. The largest lab closure needs a third lab window. The largest building closure exceeds the specific spare-room limits.
- **Cancellation** prevents a required linked component from continuing. Its recorded first week cannot be transferred to a different class.
- **Travel delays** require at least one change in each of ten pairs, including the instructor's own transfer. Four spare opportunities can protect at most four cohorts. An all-sites closure leaves no eligible meeting.
- **New arrivals** cannot earn retroactive credit. A single late component leaves a required component missing. See the separate curriculum change below.

## Minimum authorized additions within the registered catalog

Entries show the number of extra sections × seats **in each component**, beginning with no change. A pair with five seats per section can serve five people. Zero means the original meets that one measure. The priority rule stays fixed. Unmet means no registered offer reached that measure under the rule. Empty means the limit prevents even a hard-valid repair. Completion, recovery and newcomers are separate 95% tests.

| Incident | Entrants | Overall | Recovery | Newcomers | Capped overall | Capped recovery | Capped newcomers |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| demand_surge.light | 2 | 0 | n/a | 2 × 2 | 0 | n/a | 2 × 2 |
| demand_surge.medium | 5 | 0 | n/a | 2 × 5 | 0 | n/a | 2 × 5 |
| demand_surge.heavy | 10 | 2 × 5 | n/a | 2 × 10 | 2 × 5 | n/a | 2 × 10 |
| compound.light | 2 | unmet | unmet | unmet | empty | empty | empty |
| compound.medium | 5 | unmet | unmet | unmet | empty | empty | empty |
| compound.heavy | 10 | unmet | unmet | unmet | empty | empty | empty |

仅需求增长时，重度的 110 人至少需要 105 人获配才能达到整体门槛。新增一对各 5 席的班次即可，但保障这 10 名新生的 95% 仍需每班 10 席。单独新增讲授班或实验班均无法解决联选要求。复合事件中，原有变更上限已不足，新增班次不能解除这一矛盾。

### Who gives up a place if late registration is required?

Both views below authorize ten seats in each late section and ignore the edit ceiling for diagnosis. The second additionally requires all newcomers to finish. The reserve needs four one-hour meetings, including two of the four spare opportunities. In the compound cases this reduces injured incumbents restored from 40 to 20. It also uses two more section edits. All 100 incumbent requests remain.

| Incident | K first | K if required | Recovered first | Recovered if required | New first | New if required | Edits first | Edits if required | Added sections / duty min / room meetings if required |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| demand_surge.light | 102 | 102 | n/a | n/a | 2 | 2 | 2 | 2 | 2 / 240 / 4 |
| demand_surge.medium | 105 | 105 | n/a | n/a | 5 | 5 | 2 | 2 | 2 / 240 / 4 |
| demand_surge.heavy | 110 | 110 | n/a | n/a | 10 | 10 | 2 | 2 | 2 / 240 / 4 |
| compound.light | 40 | 22 | 40/100 | 20/100 | 0 | 2 | 11 | 13 | 2 / 240 / 4 |
| compound.medium | 40 | 25 | 40/100 | 20/100 | 0 | 5 | 13 | 15 | 2 / 240 / 4 |
| compound.heavy | 40 | 30 | 40/100 | 20/100 | 0 | 10 | 16 | 18 | 2 / 240 / 4 |


## Distribution and change of beneficiaries

The previous global solution and the new one serve the same counts. In 9 original events, 200 injured person–event pairs gained a full schedule and 200 lost one relative to that solution. These are exchanges within the injured cohort. No intact student newly lost a complete schedule. A deterministic tie break has distributional consequences.

Peak is the day's sum of class minutes times synthetic intensity. Student pairs include only incumbents complete both before the shock and after repair. All 11 instructors stay, including the reserve, those absent and those without any remaining work. A drop due to lost teaching is not a welfare gain. The distributions below show changes within pairs, relative to the same remaining days of the uninjured timetable. Full files also give active and all-population peaks, student and staff dates, group counts, preferred time, gaps, travel and reasons for every incomplete assignment.

### Students

| Incident | Pairs | All P95 | Active P95 | Mean Δ | Median Δ | P90 Δ | P95 Δ | Max Δ | Lower | Higher | Longer run | More class time | More adjacent highs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| instructor_absence.light | 100 | 480 | 480 | -24 | 0 | 0 | 0 | 0 | 10 | 0 | 0 | 0 | 0 |
| instructor_absence.medium | 90 | 480 | 480 | -26.67 | 0 | 0 | 0 | 0 | 10 | 0 | 0 | 0 | 0 |
| instructor_absence.heavy | 80 | 480 | 480 | -30 | 0 | 0 | 0 | 0 | 10 | 0 | 0 | 0 | 0 |
| lab_closure.light | 100 | 480 | 480 | -24 | 0 | 0 | 0 | 0 | 10 | 0 | 0 | 0 | 0 |
| lab_closure.medium | 100 | 480 | 480 | -48 | 0 | 0 | 0 | 0 | 20 | 0 | 0 | 0 | 0 |
| lab_closure.heavy | 90 | 480 | 480 | -53.33 | 0 | 0 | 0 | 0 | 20 | 0 | 0 | 0 | 0 |
| building_closure.light | 100 | 480 | 480 | -24 | 0 | 0 | 0 | 0 | 10 | 0 | 0 | 0 | 0 |
| building_closure.medium | 100 | 480 | 480 | -72 | 0 | 0 | 0 | 0 | 30 | 0 | 0 | 0 | 0 |
| building_closure.heavy | 80 | 480 | 480 | -90 | 0 | 0 | 0 | 0 | 30 | 0 | 0 | 0 | 0 |
| demand_surge.light | 100 | 480 | 480 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| demand_surge.medium | 100 | 480 | 480 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| demand_surge.heavy | 100 | 480 | 480 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| section_cancelled.light | 90 | 480 | 480 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| section_cancelled.medium | 80 | 480 | 480 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| section_cancelled.heavy | 50 | 480 | 480 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| travel_delay.light | 40 | 240 | 240 | -240 | -240 | -240 | -240 | -240 | 40 | 0 | 0 | 0 | 0 |
| travel_delay.medium | 40 | 240 | 240 | -240 | -240 | -240 | -240 | -240 | 40 | 0 | 0 | 0 | 0 |
| travel_delay.heavy | 40 | 240 | 240 | -240 | -240 | -240 | -240 | -240 | 40 | 0 | 0 | 0 | 0 |
| compound.light | 40 | 240 | 240 | -240 | -240 | -240 | -240 | -240 | 40 | 0 | 0 | 0 | 0 |
| compound.medium | 40 | 240 | 240 | -240 | -240 | -240 | -240 | -240 | 40 | 0 | 0 | 0 | 0 |
| compound.heavy | 40 | 240 | 240 | -240 | -240 | -240 | -240 | -240 | 40 | 0 | 0 | 0 | 0 |
| all_teaching_sites_closed | 0 | 0 | — | — | — | — | — | — | 0 | 0 | 0 | 0 | 0 |


### Instructors

| Incident | Pairs | All P95 | Active P95 | Mean Δ | Median Δ | P90 Δ | P95 Δ | Max Δ | Lower | Higher | Longer run | More class time | More adjacent highs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| instructor_absence.light | 11 | 480 | 480 | -21.82 | 0 | 0 | 240 | 240 | 1 | 1 | 1 | 1 | 0 |
| instructor_absence.medium | 11 | 480 | 480 | -65.45 | 0 | 0 | 240 | 240 | 2 | 1 | 1 | 1 | 0 |
| instructor_absence.heavy | 11 | 480 | 480 | -109.09 | 0 | 0 | 240 | 240 | 3 | 1 | 1 | 1 | 0 |
| lab_closure.light | 11 | 480 | 480 | 0 | 0 | 0 | 240 | 240 | 1 | 1 | 1 | 1 | 0 |
| lab_closure.medium | 11 | 480 | 480 | -21.82 | 0 | 0 | 240 | 240 | 2 | 1 | 1 | 1 | 0 |
| lab_closure.heavy | 11 | 480 | 480 | -43.64 | 0 | 0 | 240 | 240 | 3 | 1 | 1 | 1 | 0 |
| building_closure.light | 11 | 480 | 480 | 0 | 0 | 0 | 240 | 240 | 1 | 1 | 1 | 1 | 0 |
| building_closure.medium | 11 | 480 | 480 | -43.64 | 0 | 0 | 240 | 240 | 3 | 1 | 1 | 1 | 0 |
| building_closure.heavy | 11 | 480 | 480 | -109.09 | 0 | 0 | 240 | 240 | 5 | 1 | 1 | 1 | 0 |
| demand_surge.light | 11 | 480 | 480 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| demand_surge.medium | 11 | 480 | 480 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| demand_surge.heavy | 11 | 480 | 480 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| section_cancelled.light | 11 | 480 | 480 | -21.82 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| section_cancelled.medium | 11 | 480 | 480 | -65.45 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| section_cancelled.heavy | 11 | 480 | 480 | -130.91 | 0 | 0 | 0 | 0 | 5 | 0 | 0 | 0 | 0 |
| travel_delay.light | 11 | 240 | 240 | -196.36 | -240 | -240 | 240 | 240 | 10 | 1 | 1 | 1 | 0 |
| travel_delay.medium | 11 | 240 | 240 | -196.36 | -240 | -240 | 240 | 240 | 10 | 1 | 1 | 1 | 0 |
| travel_delay.heavy | 11 | 240 | 240 | -196.36 | -240 | -240 | 240 | 240 | 10 | 1 | 1 | 1 | 0 |
| compound.light | 11 | 240 | 240 | -218.18 | -240 | -240 | 240 | 240 | 10 | 1 | 1 | 1 | 0 |
| compound.medium | 11 | 240 | 240 | -261.82 | -240 | -240 | 240 | 240 | 10 | 1 | 1 | 1 | 0 |
| compound.heavy | 11 | 240 | 240 | -327.27 | -480 | -240 | 240 | 240 | 10 | 1 | 1 | 1 | 0 |
| all_teaching_sites_closed | 11 | 0 | — | -436.36 | -480 | -480 | 0 | 0 | 10 | 0 | 0 | 0 | 0 |


Across the original events, 390 of 1,600 matched student–event pairs have a lower daily peak. No matched student's daily peak rose. Fifteen of 242 instructor–event pairs have a higher peak. The additional late pairs also concentrate the reserve instructor's teaching. Counting every offered cap as independent evidence of benefit would be misleading.

原时段中，学生确有受益，但代课教师承担了额外集中负荷。全关停时，零课时会使全体峰值为零，共同获配学生为空，不能把这一结果解释为体验改善。

### People, groups and costs

Exchanges compare the new solution to the earlier global method. Spillover counts previously unaffected students and instructors whose timetable changed relative to the published normal. The displayed major is the first among the lowest ratios, then the largest group, then by label. Several groups can tie. Each required request needs a full linked pair.

| Incident | Gained / lost | Student / teacher spillover | Lowest major | Lowest year | Lowest major × year | Required served | First choices | Alternatives | Open / candidates | Teachers |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| instructor_absence.light | 0 / 0 | 0 / 1 | M0 10/10 | 1 30/30 | M0/1 3/3 | 100/100 | 100 | 0 | 20/20 | 10 |
| instructor_absence.medium | 10 / 10 | 0 / 1 | M8 0/10 | 1 27/30 | M8/1 0/3 | 90/100 | 90 | 0 | 18/20 | 9 |
| instructor_absence.heavy | 10 / 10 | 0 / 1 | M1 0/10 | 1 24/30 | M1/1 0/3 | 80/100 | 80 | 0 | 16/20 | 8 |
| lab_closure.light | 0 / 0 | 0 / 1 | M0 10/10 | 1 30/30 | M0/1 3/3 | 100/100 | 100 | 0 | 20/20 | 11 |
| lab_closure.medium | 0 / 0 | 0 / 1 | M0 10/10 | 1 30/30 | M0/1 3/3 | 100/100 | 100 | 0 | 20/20 | 11 |
| lab_closure.heavy | 10 / 10 | 0 / 1 | M0 0/10 | 1 27/30 | M0/1 0/3 | 90/100 | 90 | 0 | 19/20 | 11 |
| building_closure.light | 0 / 0 | 0 / 1 | M0 10/10 | 1 30/30 | M0/1 3/3 | 100/100 | 100 | 0 | 20/20 | 11 |
| building_closure.medium | 0 / 0 | 0 / 1 | M0 10/10 | 1 30/30 | M0/1 3/3 | 100/100 | 100 | 0 | 20/20 | 11 |
| building_closure.heavy | 10 / 10 | 0 / 1 | M0 0/10 | 1 24/30 | M0/1 0/3 | 80/100 | 80 | 0 | 17/20 | 10 |
| demand_surge.light | 0 / 0 | 0 / 0 | M0 10/12 | 4 20/22 | M0/4 2/4 | 100/102 | 100 | 0 | 20/20 | 10 |
| demand_surge.medium | 0 / 0 | 0 / 0 | M0 10/15 | 4 20/22 | M0/4 2/4 | 100/105 | 100 | 0 | 20/20 | 10 |
| demand_surge.heavy | 0 / 0 | 0 / 0 | M0 10/20 | 1 30/33 | M0/1 3/6 | 100/110 | 100 | 0 | 20/20 | 10 |
| section_cancelled.light | 0 / 0 | 0 / 0 | M2 0/10 | 1 27/30 | M2/1 0/3 | 90/100 | 90 | 0 | 19/20 | 10 |
| section_cancelled.medium | 0 / 0 | 0 / 0 | M2 0/10 | 1 24/30 | M2/1 0/3 | 80/100 | 80 | 0 | 17/20 | 9 |
| section_cancelled.heavy | 0 / 0 | 0 / 0 | M1 0/10 | 1 15/30 | M1/1 0/3 | 50/100 | 50 | 0 | 14/20 | 9 |
| travel_delay.light | 30 / 30 | 0 / 1 | M0 0/10 | 1 12/30 | M0/1 0/3 | 40/100 | 40 | 0 | 14/20 | 11 |
| travel_delay.medium | 30 / 30 | 0 / 1 | M0 0/10 | 1 12/30 | M0/1 0/3 | 40/100 | 40 | 0 | 14/20 | 11 |
| travel_delay.heavy | 30 / 30 | 0 / 1 | M0 0/10 | 1 12/30 | M0/1 0/3 | 40/100 | 40 | 0 | 14/20 | 11 |
| compound.light | 40 / 40 | 0 / 1 | M0 0/12 | 4 8/22 | M0/4 0/4 | 40/102 | 40 | 0 | 13/20 | 10 |
| compound.medium | 30 / 30 | 0 / 1 | M0 0/15 | 4 8/22 | M0/1 0/5 | 40/105 | 40 | 0 | 11/20 | 8 |
| compound.heavy | 0 / 0 | 0 / 1 | M0 0/20 | 1 12/33 | M0/1 0/6 | 40/110 | 40 | 0 | 9/20 | 5 |
| all_teaching_sites_closed | 0 / 0 | 0 / 0 | M0 0/10 | 1 0/30 | M0/1 0/3 | 0/100 | 0 | 0 | 0/20 | 0 |


## Every delivery

All 94 treatments were recorded once. The largest time was 1.9151 s and the process peak was 98.21 MiB. 237 nonempty views matched their bound and independent audit. The views share the treatment clock and can share an identical solution. Unrestricted means only the section edit ceiling is set aside. Conditional views require serving as many new people as the authorized pair can seat. All denominators and historical attendance requirements remain fixed. File numbers correspond to the expansion commands below.

| File | Event / offer / seats | K / N | Restored | Entrants | Edits / cap | Extra sections / min / meetings | Capped K | Conditional K | Both K | Seconds | Peak MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 000 | instructor_absence.light/original/0 | 100/100 | 10/10 | n/a | 2/4 | 0 / 0 / 0 | 100 | n/a | n/a | 1.4079 | 98.21 |
| 001 | instructor_absence.medium/original/0 | 90/100 | 10/20 | n/a | 4/8 | 0 / 0 / 0 | 90 | n/a | n/a | 1.1233 | 98.21 |
| 002 | instructor_absence.heavy/original/0 | 80/100 | 10/30 | n/a | 6/12 | 0 / 0 / 0 | 80 | n/a | n/a | 0.9532 | 98.21 |
| 003 | lab_closure.light/original/0 | 100/100 | 10/10 | n/a | 1/4 | 0 / 0 / 0 | 100 | n/a | n/a | 1.3899 | 98.21 |
| 004 | lab_closure.medium/original/0 | 100/100 | 20/20 | n/a | 2/8 | 0 / 0 / 0 | 100 | n/a | n/a | 1.2008 | 98.21 |
| 005 | lab_closure.heavy/original/0 | 90/100 | 20/30 | n/a | 3/12 | 0 / 0 / 0 | 90 | n/a | n/a | 1.1555 | 98.21 |
| 006 | building_closure.light/original/0 | 100/100 | 10/10 | n/a | 1/4 | 0 / 0 / 0 | 100 | n/a | n/a | 1.2491 | 98.21 |
| 007 | building_closure.medium/original/0 | 100/100 | 30/30 | n/a | 3/8 | 0 / 0 / 0 | 100 | n/a | n/a | 1.1240 | 98.21 |
| 008 | building_closure.heavy/original/0 | 80/100 | 30/50 | n/a | 6/12 | 0 / 0 / 0 | 80 | n/a | n/a | 0.9043 | 98.21 |
| 009 | demand_surge.light/original/0 | 100/102 | n/a | 0/2 | 0/4 | 0 / 0 / 0 | 100 | n/a | n/a | 1.3270 | 98.21 |
| 010 | demand_surge.medium/original/0 | 100/105 | n/a | 0/5 | 0/8 | 0 / 0 / 0 | 100 | n/a | n/a | 1.4060 | 98.21 |
| 011 | demand_surge.heavy/original/0 | 100/110 | n/a | 0/10 | 0/12 | 0 / 0 / 0 | 100 | n/a | n/a | 1.3834 | 98.21 |
| 012 | section_cancelled.light/original/0 | 90/100 | 0/10 | n/a | 1/4 | 0 / 0 / 0 | 90 | n/a | n/a | 1.2144 | 98.21 |
| 013 | section_cancelled.medium/original/0 | 80/100 | 0/20 | n/a | 3/8 | 0 / 0 / 0 | 80 | n/a | n/a | 0.9029 | 98.21 |
| 014 | section_cancelled.heavy/original/0 | 50/100 | 0/50 | n/a | 6/12 | 0 / 0 / 0 | 50 | n/a | n/a | 0.5890 | 98.21 |
| 015 | travel_delay.light/original/0 | 40/100 | 40/100 | n/a | 10/4 | 0 / 0 / 0 | empty | n/a | n/a | 0.5293 | 98.21 |
| 016 | travel_delay.medium/original/0 | 40/100 | 40/100 | n/a | 10/8 | 0 / 0 / 0 | empty | n/a | n/a | 0.5169 | 98.21 |
| 017 | travel_delay.heavy/original/0 | 40/100 | 40/100 | n/a | 10/12 | 0 / 0 / 0 | 40 | n/a | n/a | 0.5680 | 98.21 |
| 018 | compound.light/original/0 | 40/102 | 40/100 | 0/2 | 11/4 | 0 / 0 / 0 | empty | n/a | n/a | 0.7256 | 98.21 |
| 019 | compound.medium/original/0 | 40/105 | 40/100 | 0/5 | 13/8 | 0 / 0 / 0 | empty | n/a | n/a | 0.3827 | 98.21 |
| 020 | compound.heavy/original/0 | 40/110 | 40/100 | 0/10 | 16/12 | 0 / 0 / 0 | empty | n/a | n/a | 0.2462 | 98.21 |
| 021 | all_teaching_sites_closed/original/0 | 0/100 | 0/100 | n/a | 20/20 | 0 / 0 / 0 | 0 | n/a | n/a | 0.1499 | 98.21 |
| 022 | demand_surge.light/lecture/10 | 100/102 | n/a | 0/2 | 0/4 | 0 / 0 / 0 | 100 | n/a | n/a | 1.4067 | 98.21 |
| 023 | demand_surge.light/laboratory/10 | 100/102 | n/a | 0/2 | 0/4 | 0 / 0 / 0 | 100 | n/a | n/a | 1.3825 | 98.21 |
| 024 | demand_surge.light/pair/1 | 101/102 | n/a | 1/2 | 2/4 | 2 / 240 / 4 | 101 | 101 | 101 | 1.3913 | 98.21 |
| 025 | demand_surge.light/pair/2 | 102/102 | n/a | 2/2 | 2/4 | 2 / 240 / 4 | 102 | 102 | 102 | 1.4517 | 98.21 |
| 026 | demand_surge.light/pair/3 | 102/102 | n/a | 2/2 | 2/4 | 2 / 240 / 4 | 102 | 102 | 102 | 1.4728 | 98.21 |
| 027 | demand_surge.light/pair/4 | 102/102 | n/a | 2/2 | 2/4 | 2 / 240 / 4 | 102 | 102 | 102 | 1.5170 | 98.21 |
| 028 | demand_surge.light/pair/5 | 102/102 | n/a | 2/2 | 2/4 | 2 / 240 / 4 | 102 | 102 | 102 | 1.4634 | 98.21 |
| 029 | demand_surge.light/pair/6 | 102/102 | n/a | 2/2 | 2/4 | 2 / 240 / 4 | 102 | 102 | 102 | 1.9151 | 98.21 |
| 030 | demand_surge.light/pair/7 | 102/102 | n/a | 2/2 | 2/4 | 2 / 240 / 4 | 102 | 102 | 102 | 1.6271 | 98.21 |
| 031 | demand_surge.light/pair/8 | 102/102 | n/a | 2/2 | 2/4 | 2 / 240 / 4 | 102 | 102 | 102 | 1.5419 | 98.21 |
| 032 | demand_surge.light/pair/9 | 102/102 | n/a | 2/2 | 2/4 | 2 / 240 / 4 | 102 | 102 | 102 | 1.4587 | 98.21 |
| 033 | demand_surge.light/pair/10 | 102/102 | n/a | 2/2 | 2/4 | 2 / 240 / 4 | 102 | 102 | 102 | 1.5676 | 98.21 |
| 034 | demand_surge.medium/lecture/10 | 100/105 | n/a | 0/5 | 0/8 | 0 / 0 / 0 | 100 | n/a | n/a | 1.4671 | 98.21 |
| 035 | demand_surge.medium/laboratory/10 | 100/105 | n/a | 0/5 | 0/8 | 0 / 0 / 0 | 100 | n/a | n/a | 1.5051 | 98.21 |
| 036 | demand_surge.medium/pair/1 | 101/105 | n/a | 1/5 | 2/8 | 2 / 240 / 4 | 101 | 101 | 101 | 1.5323 | 98.21 |
| 037 | demand_surge.medium/pair/2 | 102/105 | n/a | 2/5 | 2/8 | 2 / 240 / 4 | 102 | 102 | 102 | 1.4874 | 98.21 |
| 038 | demand_surge.medium/pair/3 | 103/105 | n/a | 3/5 | 2/8 | 2 / 240 / 4 | 103 | 103 | 103 | 1.5887 | 98.21 |
| 039 | demand_surge.medium/pair/4 | 104/105 | n/a | 4/5 | 2/8 | 2 / 240 / 4 | 104 | 104 | 104 | 1.4347 | 98.21 |
| 040 | demand_surge.medium/pair/5 | 105/105 | n/a | 5/5 | 2/8 | 2 / 240 / 4 | 105 | 105 | 105 | 1.4685 | 98.21 |
| 041 | demand_surge.medium/pair/6 | 105/105 | n/a | 5/5 | 2/8 | 2 / 240 / 4 | 105 | 105 | 105 | 1.5496 | 98.21 |
| 042 | demand_surge.medium/pair/7 | 105/105 | n/a | 5/5 | 2/8 | 2 / 240 / 4 | 105 | 105 | 105 | 1.3669 | 98.21 |
| 043 | demand_surge.medium/pair/8 | 105/105 | n/a | 5/5 | 2/8 | 2 / 240 / 4 | 105 | 105 | 105 | 1.3922 | 98.21 |
| 044 | demand_surge.medium/pair/9 | 105/105 | n/a | 5/5 | 2/8 | 2 / 240 / 4 | 105 | 105 | 105 | 1.3793 | 98.21 |
| 045 | demand_surge.medium/pair/10 | 105/105 | n/a | 5/5 | 2/8 | 2 / 240 / 4 | 105 | 105 | 105 | 1.3527 | 98.21 |
| 046 | demand_surge.heavy/lecture/10 | 100/110 | n/a | 0/10 | 0/12 | 0 / 0 / 0 | 100 | n/a | n/a | 1.2796 | 98.21 |
| 047 | demand_surge.heavy/laboratory/10 | 100/110 | n/a | 0/10 | 0/12 | 0 / 0 / 0 | 100 | n/a | n/a | 1.3991 | 98.21 |
| 048 | demand_surge.heavy/pair/1 | 101/110 | n/a | 1/10 | 2/12 | 2 / 240 / 4 | 101 | 101 | 101 | 1.4327 | 98.21 |
| 049 | demand_surge.heavy/pair/2 | 102/110 | n/a | 2/10 | 2/12 | 2 / 240 / 4 | 102 | 102 | 102 | 1.3600 | 98.21 |
| 050 | demand_surge.heavy/pair/3 | 103/110 | n/a | 3/10 | 2/12 | 2 / 240 / 4 | 103 | 103 | 103 | 1.3742 | 98.21 |
| 051 | demand_surge.heavy/pair/4 | 104/110 | n/a | 4/10 | 2/12 | 2 / 240 / 4 | 104 | 104 | 104 | 1.3636 | 98.21 |
| 052 | demand_surge.heavy/pair/5 | 105/110 | n/a | 5/10 | 2/12 | 2 / 240 / 4 | 105 | 105 | 105 | 1.3824 | 98.21 |
| 053 | demand_surge.heavy/pair/6 | 106/110 | n/a | 6/10 | 2/12 | 2 / 240 / 4 | 106 | 106 | 106 | 1.3499 | 98.21 |
| 054 | demand_surge.heavy/pair/7 | 107/110 | n/a | 7/10 | 2/12 | 2 / 240 / 4 | 107 | 107 | 107 | 1.4108 | 98.21 |
| 055 | demand_surge.heavy/pair/8 | 108/110 | n/a | 8/10 | 2/12 | 2 / 240 / 4 | 108 | 108 | 108 | 1.4947 | 98.21 |
| 056 | demand_surge.heavy/pair/9 | 109/110 | n/a | 9/10 | 2/12 | 2 / 240 / 4 | 109 | 109 | 109 | 1.4139 | 98.21 |
| 057 | demand_surge.heavy/pair/10 | 110/110 | n/a | 10/10 | 2/12 | 2 / 240 / 4 | 110 | 110 | 110 | 1.4476 | 98.21 |
| 058 | compound.light/lecture/10 | 40/102 | 40/100 | 0/2 | 11/4 | 0 / 0 / 0 | empty | n/a | n/a | 0.4381 | 98.21 |
| 059 | compound.light/laboratory/10 | 40/102 | 40/100 | 0/2 | 11/4 | 0 / 0 / 0 | empty | n/a | n/a | 0.4010 | 98.21 |
| 060 | compound.light/pair/1 | 40/102 | 40/100 | 0/2 | 11/4 | 0 / 0 / 0 | empty | 21 | empty | 0.4252 | 98.21 |
| 061 | compound.light/pair/2 | 40/102 | 40/100 | 0/2 | 11/4 | 0 / 0 / 0 | empty | 22 | empty | 0.4938 | 98.21 |
| 062 | compound.light/pair/3 | 40/102 | 40/100 | 0/2 | 11/4 | 0 / 0 / 0 | empty | 22 | empty | 0.5334 | 98.21 |
| 063 | compound.light/pair/4 | 40/102 | 40/100 | 0/2 | 11/4 | 0 / 0 / 0 | empty | 22 | empty | 0.4774 | 98.21 |
| 064 | compound.light/pair/5 | 40/102 | 40/100 | 0/2 | 11/4 | 0 / 0 / 0 | empty | 22 | empty | 0.4645 | 98.21 |
| 065 | compound.light/pair/6 | 40/102 | 40/100 | 0/2 | 11/4 | 0 / 0 / 0 | empty | 22 | empty | 0.6444 | 98.21 |
| 066 | compound.light/pair/7 | 40/102 | 40/100 | 0/2 | 11/4 | 0 / 0 / 0 | empty | 22 | empty | 0.6302 | 98.21 |
| 067 | compound.light/pair/8 | 40/102 | 40/100 | 0/2 | 11/4 | 0 / 0 / 0 | empty | 22 | empty | 0.4301 | 98.21 |
| 068 | compound.light/pair/9 | 40/102 | 40/100 | 0/2 | 11/4 | 0 / 0 / 0 | empty | 22 | empty | 0.4629 | 98.21 |
| 069 | compound.light/pair/10 | 40/102 | 40/100 | 0/2 | 11/4 | 0 / 0 / 0 | empty | 22 | empty | 0.6663 | 98.21 |
| 070 | compound.medium/lecture/10 | 40/105 | 40/100 | 0/5 | 13/8 | 0 / 0 / 0 | empty | n/a | n/a | 0.3795 | 98.21 |
| 071 | compound.medium/laboratory/10 | 40/105 | 40/100 | 0/5 | 13/8 | 0 / 0 / 0 | empty | n/a | n/a | 0.3677 | 98.21 |
| 072 | compound.medium/pair/1 | 40/105 | 40/100 | 0/5 | 13/8 | 0 / 0 / 0 | empty | 21 | empty | 0.3605 | 98.21 |
| 073 | compound.medium/pair/2 | 40/105 | 40/100 | 0/5 | 13/8 | 0 / 0 / 0 | empty | 22 | empty | 0.3982 | 98.21 |
| 074 | compound.medium/pair/3 | 40/105 | 40/100 | 0/5 | 13/8 | 0 / 0 / 0 | empty | 23 | empty | 0.3970 | 98.21 |
| 075 | compound.medium/pair/4 | 40/105 | 40/100 | 0/5 | 13/8 | 0 / 0 / 0 | empty | 24 | empty | 0.2913 | 98.21 |
| 076 | compound.medium/pair/5 | 40/105 | 40/100 | 0/5 | 13/8 | 0 / 0 / 0 | empty | 25 | empty | 0.3487 | 98.21 |
| 077 | compound.medium/pair/6 | 40/105 | 40/100 | 0/5 | 13/8 | 0 / 0 / 0 | empty | 25 | empty | 0.3733 | 98.21 |
| 078 | compound.medium/pair/7 | 40/105 | 40/100 | 0/5 | 13/8 | 0 / 0 / 0 | empty | 25 | empty | 0.8050 | 98.21 |
| 079 | compound.medium/pair/8 | 40/105 | 40/100 | 0/5 | 13/8 | 0 / 0 / 0 | empty | 25 | empty | 0.7327 | 98.21 |
| 080 | compound.medium/pair/9 | 40/105 | 40/100 | 0/5 | 13/8 | 0 / 0 / 0 | empty | 25 | empty | 0.8150 | 98.21 |
| 081 | compound.medium/pair/10 | 40/105 | 40/100 | 0/5 | 13/8 | 0 / 0 / 0 | empty | 25 | empty | 0.2664 | 98.21 |
| 082 | compound.heavy/lecture/10 | 40/110 | 40/100 | 0/10 | 16/12 | 0 / 0 / 0 | empty | n/a | n/a | 0.2623 | 98.21 |
| 083 | compound.heavy/laboratory/10 | 40/110 | 40/100 | 0/10 | 16/12 | 0 / 0 / 0 | empty | n/a | n/a | 0.2108 | 98.21 |
| 084 | compound.heavy/pair/1 | 40/110 | 40/100 | 0/10 | 16/12 | 0 / 0 / 0 | empty | 21 | empty | 0.1809 | 98.21 |
| 085 | compound.heavy/pair/2 | 40/110 | 40/100 | 0/10 | 16/12 | 0 / 0 / 0 | empty | 22 | empty | 0.2722 | 98.21 |
| 086 | compound.heavy/pair/3 | 40/110 | 40/100 | 0/10 | 16/12 | 0 / 0 / 0 | empty | 23 | empty | 0.4713 | 98.21 |
| 087 | compound.heavy/pair/4 | 40/110 | 40/100 | 0/10 | 16/12 | 0 / 0 / 0 | empty | 24 | empty | 0.4375 | 98.21 |
| 088 | compound.heavy/pair/5 | 40/110 | 40/100 | 0/10 | 16/12 | 0 / 0 / 0 | empty | 25 | empty | 0.4104 | 98.21 |
| 089 | compound.heavy/pair/6 | 40/110 | 40/100 | 0/10 | 16/12 | 0 / 0 / 0 | empty | 26 | empty | 0.4998 | 98.21 |
| 090 | compound.heavy/pair/7 | 40/110 | 40/100 | 0/10 | 16/12 | 0 / 0 / 0 | empty | 27 | empty | 0.5270 | 98.21 |
| 091 | compound.heavy/pair/8 | 40/110 | 40/100 | 0/10 | 16/12 | 0 / 0 / 0 | empty | 28 | empty | 0.1814 | 98.21 |
| 092 | compound.heavy/pair/9 | 40/110 | 40/100 | 0/10 | 16/12 | 0 / 0 / 0 | empty | 29 | empty | 0.3169 | 98.21 |
| 093 | compound.heavy/pair/10 | 40/110 | 40/100 | 0/10 | 16/12 | 0 / 0 / 0 | empty | 30 | empty | 0.3551 | 98.21 |


## Independent reconstruction

The delivery contains every plan and its edit frontier. The analysis binds a second reconstruction to the archived input and each plan digest. Use a fresh folder to inspect each anonymous synthetic assignment, pre-event timetable for rollback, incident, remaining teaching history, paired distribution and group. The recorded times are observations. The commands below never replace a timing.

~~~sh
python -m university.relief.experiment verify --recalculate
python -m university.relief.experiment expand --out output/relief/inputs
python -m university.relief.ledger --details output/relief/effects
python -m pytest -q university/relief
~~~

[Bound calculation](ceiling.py) · [Optimization](planner.py) · [Reconstruction](reconstruction.py) · [Integrity checks](ledger.py)
