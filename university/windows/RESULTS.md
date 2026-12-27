# When a different start prevents a disruption

**Synthetic development study.** In the previous timetable, all 100 students had to move from lecture to lab on Monday. A 15-minute gap left little room for delay. Moving the labs to Tuesday before publication preserved all 100 schedules in each of the three travel shocks. It also doubled the number of teaching days for every active student and instructor over the two modeled weeks.

在 21 个必测事故中，旧权限和原表有 7 个满足合成服务条件。事前分开讲座和实验，再允许使用原有备用教室的三个周一时段，增加到 12 个。同时要求各分组和新增学生也达标时，由 5 个增加到 10 个。新增时段需要明确许可。所有记录均为合成，真实全校验收字段留空。

[Prespecified study](../relief/windows.json) · [Model and assumptions](README.md) · [Original results](../relief/FINDINGS.md) · [Timing and assignments](dispatch.json) · [Paired comparisons](effects.json) · [Edit certificates](hall.py)

## The same 21 required incidents

Each row keeps 100 existing students, any stated entrants, 20 original sections, 11 teachers, 22 rooms, all contact minutes, the same seat caps and first-week histories appropriate to its own calendar. Home allows two extra patterns per original room. West also permits three Monday patterns in the existing spare rooms. Neither permission is an observed right at a university. The two spare rooms serve different purposes.

Service requires an audited schedule by the deadline with at least 95% complete overall, at least 95% recovery where applicable, no lost intact student and no excess changes. The final column adds all audited subgroups plus the new arrivals as a group. Each row counts incidents independently. No combination of policies counts as one result.

| Rights | Opening | Under edit limit | No legal plan | Service | Also every group |
| --- | --- | ---: | ---: | ---: | ---: |
| Original | Monday | 16 | 5 | 7 | 5 |
| Home | Published | 16 | 5 | 8 | 6 |
| Home | Separated | 18 | 3 | 10 | 8 |
| West | Published | 16 | 5 | 10 | 8 |
| West | Separated | 18 | 3 | 12 | 10 |

The split opening moves all 10 labs and leaves the 10 lectures unchanged before publication and touches all 100 students. Its incident edit count is relative to that different opening. It cannot be substituted for a repair after students have already attended. An empty result means there is no admissible schedule under the edit cap. A valid plan serving nobody has a numeric zero.

### Complete student counts under the edit ceiling

H and W denote Home and West permissions, respectively. M keeps the Monday opening. T opens laboratories on Tuesday. The last columns describe W/T, with gains and losses relative to the original capped control, restricted to paired valid schedules. Recovery uses that calendar’s own directly affected group. The final line is extreme.

| Incident | N | Original | H/M | H/T | W/M | W/T | Recovered | New served | Changes / cap | Gained / lost | Missed groups |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| instructor_absence.light | 100 | 100 | 100 | 100 | 100 | 100 | 10/10 | n/a | 2/4 | +0 / −0 | 0 |
| instructor_absence.medium | 100 | 90 | 90 | 90 | 90 | 90 | 10/20 | n/a | 4/8 | +0 / −0 | 12 |
| instructor_absence.heavy | 100 | 80 | 80 | 80 | 80 | 80 | 10/30 | n/a | 6/12 | +10 / −10 | 17 |
| lab_closure.light | 100 | 100 | 100 | 100 | 100 | 100 | 10/10 | n/a | 1/4 | +0 / −0 | 0 |
| lab_closure.medium | 100 | 100 | 100 | 100 | 100 | 100 | 20/20 | n/a | 2/8 | +0 / −0 | 0 |
| lab_closure.heavy | 100 | 90 | 90 | 90 | 100 | 100 | 30/30 | n/a | 3/12 | +10 / −0 | 0 |
| building_closure.light | 100 | 100 | 100 | 100 | 100 | 100 | 10/10 | n/a | 1/4 | +0 / −0 | 0 |
| building_closure.medium | 100 | 100 | 100 | 100 | 100 | 100 | 30/30 | n/a | 3/8 | +0 / −0 | 0 |
| building_closure.heavy | 100 | 80 | 80 | 80 | 100 | 100 | 50/50 | n/a | 6/12 | +20 / −0 | 0 |
| demand_surge.light | 102 | 100 | 100 | 100 | 100 | 100 | n/a | 0/2 | 0/4 | +0 / −0 | 3 |
| demand_surge.medium | 105 | 100 | 100 | 100 | 100 | 100 | n/a | 0/5 | 0/8 | +0 / −0 | 6 |
| demand_surge.heavy | 110 | 100 | 100 | 100 | 100 | 100 | n/a | 0/10 | 0/12 | +0 / −0 | 11 |
| section_cancelled.light | 100 | 90 | 90 | 90 | 90 | 90 | 0/10 | n/a | 1/4 | +0 / −0 | 12 |
| section_cancelled.medium | 100 | 80 | 80 | 80 | 80 | 80 | 0/20 | n/a | 3/8 | +0 / −0 | 17 |
| section_cancelled.heavy | 100 | 50 | 50 | 50 | 50 | 50 | 0/50 | n/a | 6/12 | +0 / −0 | 32 |
| travel_delay.light | 100 | — | — | 100 | — | 100 | n/a | n/a | 0/4 | — | 0 |
| travel_delay.medium | 100 | — | — | 100 | — | 100 | n/a | n/a | 0/8 | — | 0 |
| travel_delay.heavy | 100 | 40 | 100 | 100 | 100 | 100 | n/a | n/a | 0/12 | +60 / −0 | 0 |
| compound.light | 102 | — | — | — | — | — | — | — | — | — | — |
| compound.medium | 105 | — | — | — | — | — | — | — | — | — | — |
| compound.heavy | 110 | — | — | — | — | — | — | — | — | — | — |
| all_teaching_sites_closed | 100 | 0 | 0 | 0 | 0 | 0 | 0/100 | n/a | 20/20 | +0 / −0 | 57 |

Unchanged total coverage can hide different people. At medium instructor absence, 10 students regain a complete package and another 10 lose one in the W/T comparison. In the medium arrival case, 100 of 105 finish and all five new students remain without the required course. In the severe building incident, 50 of 50 recover under W/T, compared with 30 of 50 previously. A delay alone leaves nobody directly affected under W/T. Where no one was injured the recovery fraction is undefined.

## What happened to the work day?

Opening comparisons cover both teaching weeks. One hour at the assumed intensity of four contributes 240 load units. Schoolwork outside class, grading, preparation and personal preferences were unavailable. No credit is taken for removing anyone. The additional instructor has no initial teaching in either opening.

| Role | Metric | P95 Monday | P95 split | Higher | Lower | Median change |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| student | peak | 480 | 240 | 0 | 100 | -240.0 |
| student | adjacent_high | 2 | 0 | 0 | 100 | -2.0 |
| student | longest_run | 120 | 60 | 0 | 100 | -60.0 |
| student | days | 2 | 4 | 100 | 0 | 2.0 |
| student | travel_minutes | 20 | 0 | 0 | 100 | -20.0 |
| student | class_minutes | 240 | 240 | 0 | 0 | 0.0 |
| instructor | peak | 480 | 240 | 0 | 10 | -240 |
| instructor | adjacent_high | 2 | 0 | 0 | 10 | -2 |
| instructor | longest_run | 120 | 60 | 0 | 10 | -60 |
| instructor | days | 2 | 4 | 10 | 0 | 2 |
| instructor | travel_minutes | 20 | 0 | 0 | 10 | -20 |
| instructor | class_minutes | 240 | 240 | 0 | 0 | 0 |

The campus-day tradeoff is material for anyone who prefers fewer trips. Travel minutes here measure the required walk between classes on the same date. Travel from home is unobserved. After a shock, the comparison uses the remaining week on both sides and separately records continuing students, continuing teachers and the full teacher roster, including the reserve.

## After removing only the edit ceiling

These are diagnostics. Each W/T entry is compared with its corresponding original unrestricted schedule. The no-repair, local and global columns show earlier attempts from the initial study, with their individual timing and edit flags available in the export. Gains and losses below count all identities, including new entrants.

| Event | None | Local | Global | Original | W/T | Gained / lost | Old affected now served | W/T recovered | Minimum edits | Cap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| instructor_absence.light | 90 | 100 | 100 | 100 | 100 | +0 / −0 | 10/10 | 10/10 | 2 | 4 |
| instructor_absence.medium | 80 | 90 | 90 | 90 | 90 | +10 / −10 | 10/20 | 10/20 | 4 | 8 |
| instructor_absence.heavy | 70 | 80 | 80 | 80 | 80 | +10 / −10 | 10/30 | 10/30 | 6 | 12 |
| lab_closure.light | 90 | 100 | 100 | 100 | 100 | +0 / −0 | 10/10 | 10/10 | 1 | 4 |
| lab_closure.medium | 80 | 100 | 100 | 100 | 100 | +0 / −0 | 20/20 | 20/20 | 2 | 8 |
| lab_closure.heavy | 70 | 90 | 90 | 90 | 100 | +10 / −0 | 30/30 | 30/30 | 3 | 12 |
| building_closure.light | 90 | 100 | 100 | 100 | 100 | +0 / −0 | 10/10 | 10/10 | 1 | 4 |
| building_closure.medium | 70 | 100 | 100 | 100 | 100 | +0 / −0 | 30/30 | 30/30 | 3 | 8 |
| building_closure.heavy | 50 | 80 | 80 | 80 | 100 | +20 / −0 | 50/50 | 50/50 | 6 | 12 |
| demand_surge.light | 100 | 100 | 100 | 100 | 100 | +0 / −0 | n/a | n/a | 0 | 4 |
| demand_surge.medium | 100 | 100 | 100 | 100 | 100 | +0 / −0 | n/a | n/a | 0 | 8 |
| demand_surge.heavy | 100 | 100 | 100 | 100 | 100 | +0 / −0 | n/a | n/a | 0 | 12 |
| section_cancelled.light | 90 | 90 | 90 | 90 | 90 | +0 / −0 | 0/10 | 0/10 | 1 | 4 |
| section_cancelled.medium | 80 | 80 | 80 | 80 | 80 | +0 / −0 | 0/20 | 0/20 | 3 | 8 |
| section_cancelled.heavy | 50 | 50 | 50 | 50 | 50 | +0 / −0 | 0/50 | 0/50 | 6 | 12 |
| travel_delay.light | 0 | 40 | 40 | 40 | 100 | +60 / −0 | 100/100 | n/a | 0 | 4 |
| travel_delay.medium | 0 | 40 | 40 | 40 | 100 | +60 / −0 | 100/100 | n/a | 0 | 8 |
| travel_delay.heavy | 0 | 40 | 40 | 40 | 100 | +60 / −0 | 100/100 | n/a | 0 | 12 |
| compound.light | 0 | 40 | 40 | 40 | 90 | +50 / −0 | 90/100 | 30/40 | 5 | 4 |
| compound.medium | 0 | 40 | 40 | 40 | 80 | +40 / −0 | 80/100 | 60/80 | 12 | 8 |
| compound.heavy | 0 | 40 | 40 | 40 | 50 | +10 / −0 | 50/100 | 50/100 | 16 | 12 |

### Why the medium compound incident needs an extra change

In the two West policies the initial relaxation permits 80 students to finish. Both the published and split calendars realize this number. The direct count of forced edits gives 13 and 11, respectively. Neither count can suffice.

1. Cancellations exclude two cohorts of ten. To retain 80 incumbents every one of the eight remaining cohorts must keep its full package. Those cohorts include the obligatory laboratories L4, L5, L6 and L7. Their usual rooms are closed.
2. The provisional floor already charges one change to each of those laboratories. At this floor its lecture must stay at 09:00–10:00 Monday. In the single spare lab, 09:00 overlaps and 10:00 leaves no time for the required 30-minute walk.
3. The four laboratories have only Monday at 11:00 and Tuesday or Wednesday at 09:00. Three room-times for four groups force at least one more lecture change. The verified schedules use exactly 14 and 12 changes. The same proof applies to the two variants with late-offering rights. All four exceed the original cap of eight.

The table retains the original four loose bounds. The additional argument was developed after observing the gaps. It changes the certificate only. It does not improve a measured deadline or meeting assignment.

## A separate late-start offer

The same new students are registered before each comparison. A separate linked pair can require 240 additional teaching minutes, four room meetings and two extra openings within existing limits. Even an authorized offer can fail to open.

| Rights | Opening | Incident | New N | Capped K | Unrestricted K | New served | Extra minutes | Minimum edits | Cap |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| home | published | demand_surge.light | 2 | 102 | 102 | 2 | 240 | 2 | 4 |
| home | published | demand_surge.medium | 5 | 105 | 105 | 5 | 240 | 2 | 8 |
| home | published | demand_surge.heavy | 10 | 110 | 110 | 10 | 240 | 2 | 12 |
| home | published | compound.light | 2 | — | 90 | 0 | 0 | 11 | 4 |
| home | published | compound.medium | 5 | — | 60 | 0 | 0 | 13 | 8 |
| home | published | compound.heavy | 10 | — | 40 | 0 | 0 | 16 | 12 |
| home | separated | demand_surge.light | 2 | 102 | 102 | 2 | 240 | 2 | 4 |
| home | separated | demand_surge.medium | 5 | 105 | 105 | 5 | 240 | 2 | 8 |
| home | separated | demand_surge.heavy | 10 | 110 | 110 | 10 | 240 | 2 | 12 |
| home | separated | compound.light | 2 | — | 90 | 0 | 0 | 5 | 4 |
| home | separated | compound.medium | 5 | — | 60 | 0 | 0 | 11 | 8 |
| home | separated | compound.heavy | 10 | — | 40 | 0 | 0 | 16 | 12 |
| west | published | demand_surge.light | 2 | 102 | 102 | 2 | 240 | 2 | 4 |
| west | published | demand_surge.medium | 5 | 105 | 105 | 5 | 240 | 2 | 8 |
| west | published | demand_surge.heavy | 10 | 110 | 110 | 10 | 240 | 2 | 12 |
| west | published | compound.light | 2 | — | 90 | 0 | 0 | 11 | 4 |
| west | published | compound.medium | 5 | — | 80 | 0 | 0 | 14 | 8 |
| west | published | compound.heavy | 10 | — | 50 | 0 | 0 | 16 | 12 |
| west | separated | demand_surge.light | 2 | 102 | 102 | 2 | 240 | 2 | 4 |
| west | separated | demand_surge.medium | 5 | 105 | 105 | 5 | 240 | 2 | 8 |
| west | separated | demand_surge.heavy | 10 | 110 | 110 | 10 | 240 | 2 | 12 |
| west | separated | compound.light | 2 | — | 90 | 0 | 0 | 5 | 4 |
| west | separated | compound.medium | 5 | — | 80 | 0 | 0 | 12 | 8 |
| west | separated | compound.heavy | 10 | — | 50 | 0 | 0 | 16 | 12 |

All three demand-only cases take the new students when the extra pair is authorized. Every compound case fails the edit ceiling. Even outside that ceiling the incumbent-first objective leaves the arrivals unserved. The reserve teacher can take at most three distinct duties. Replacing both classes for an absent colleague and teaching both new components would require at least four.

## Timing and audit

The four openings were prepared and checked in 0.383 seconds. All 112 of 112 trials returned their two views within 20 seconds. Median 0.732 seconds, maximum 14.513. The process high-water mark was 120.21 MiB against a 768 MiB ceiling. A single worker ran on a shared Windows host. Receipt creation includes both solves, independent checks and serialization. Subsequent replay time is separate.

CP-SAT returned 186 optimal, 10 feasible and 28 infeasible statuses. The independent upper bounds certify total coverage and the first three priorities for all 196 valid plans. Combining the direct and room-time bounds also certifies their minimum edit counts at these priorities. This does not certify every lower-priority preference. The 28 empty capped cases require more changes than allowed even before optimizing service.

A separate replay checked each recorded candidate and reran both optimizations with matching decisions, scores, bounds and statuses. Runs near the time limit may vary across machines. Use the assignment replay to check the evidence independently of search repeatability.

~~~sh
python -m university.windows.publication
python -m university.windows.publication --replay --out output/window-reconstruction
python -m university.windows.experiment replay --solve-again
python -m pytest -q university/windows
~~~

The expanded comparison contains all 112 cases in registration order. Each includes the synthetic exposure lists, old controls, paired wins and losses when both plans exist, every subgroup and reason, daily profiles and whole-roster and paired means, medians, P90, P95 and extremes. No actual individual record is used.
