# Berkeley Economics · What happens after a lecture moves?

**Two schedules complete the same 42 additional requests. One changes the week for 69 existing students. The other changes it for 447.**

This is a simulation built from fall 2026 section tables. Students and their course combinations are hypothetical. The exercise preserves all 5,431 lecture registrations across 27 lectures and 173 discussions. Campus-wide requests, qualification decisions and instructor permissions are missing. **No real 95% result is available.**

[Protocol](../linked.json) · [Method and assumptions](DESIGN.md) · [Aggregate archive](results.json) · [Independent audit](audit.py) · [Earlier study](../README.md)

## A choice between two equally successful schedules

Consider the 4,825-person scenario with full pairing of the two course categories, a ten-minute inter-building transfer and the smaller published room limits. The protected baseline places 4,780 people. All 42 people requesting both ECON 101A and ECON 140 miss a complete schedule because the lectures overlap. The other three face a 130-seat limit for 133 requests in ECON C3.

The table shows the stricter `edge_guard` policy. Every previously complete person keeps a complete schedule. The burden columns count individuals within the same 4,780 people. Times are local room booking starts. The model assumes instruction begins ten minutes later.

| ECON 101A | ECON 140 | Complete | Both courses | Existing students affected | More long gaps | Fewer adjacent long classes |
|---|---|---:|---:|---:|---:|---:|
| Wed 17:00 | Mon/Wed 18:30 | 4,780 | 0/42 | 0 | 0 | 0 |
| Mon 15:00 | Mon/Wed 18:30 | 4,822 | 42/42 | 69 | 0 | 0 |
| Wed 17:00 | Mon/Wed 20:00 | 4,822 | 42/42 | 447 | 354 | 341 |
| Mon 15:00 | Mon/Wed 20:00 | 4,822 | 42/42 | 516 | 354 | 341 |

The Monday move affects fewer people and reduces time outside 09:00–17:00 for all 69 existing ECON 101A recipients and one teaching label. It also requires a different final exam window under the scheduling guideline. Moving only ECON 140 keeps its common final and reduces the longest continuous class stretch for 341 incumbents. But 354 people acquire more breaks lasting at least 90 minutes. The student groups can overlap. The individual daily peaks stay unchanged. Counting all evening minutes equally also hides the difference between finishing at 20:00 and 21:30. There is no survey evidence that everyone prefers either option.

## Why 15 minutes changes the conclusion

The [ECON 375 class record](https://classes.berkeley.edu/content/2026-fall-econ-375-001-lec-001) and [ECON 100A record](https://classes.berkeley.edu/content/2026-fall-econ-100a-001-lec-001) describe in-person classes with the same fall date range. The [department comparison](../../policies/BERKELEY_STAFF.md) links their printed teaching labels. This is a provisional identity match.

| Wednesday | Place | Modelled attendance |
|---|---|---|
| ECON 375 | Evans 648 | 15:10–17:00 |
| ECON 100A | Wheeler 150 | 17:10–18:30 |

The [reservation rule](../../policies/BERKELEY_BOOKING.md) leaves ten minutes. A 15-minute assumption is five minutes short on each of **13 Wednesdays**. Neither class belongs to the permitted moves. With both commitments on the same person, changing any of the eight allowed sections cannot clear this conflict. The actual transfer requirement remains unknown.

The six rosters at this setting keep their entire denominators. Across all six, each of the two lecture pairs using the occupied Wheeler 150 at 17:00 is screened out for both policies. The remaining 48 optimization records and six controls have no expanded K. Their conditional counts answer a narrower question about the original teaching scope. In the high-pairing, lower-capacity sensitivity using the smaller conflicting limits, a joint change to Monday 15:00 and Monday/Wednesday 20:00 plus one moved discussion raises conditional service from 4,565 to 4,607. ECON 101A + 140 improves from 0/42 to 42/42. Eight other request groups are still below the line. The weakest is ECON 100A + 141 at 19/47. The shared-teaching issue blocks the entire expanded result.

In the no-pairing case, changing ECON 101A to Monday 15:00 made the earlier lecture-only study unable to keep 111 people with the 15-minute transfer. The new solutions move discussion 21874 away from its original 14:00 start and retain all 111 in the conditional comparison. The external Wednesday conflict persists in both room policies.

## Every panel is retained

Two independent screens agree on all 20,412 combinations. After the room, time and exam checks, 4,536 remain. Coverage includes 274 outside room observations, five additional teaching commitments and 33 outside exam events. The 181 room observations without dates reserve the regular term as a precaution. Unresolved items include the locations of 12 outside exam events, 173 missing discussion credits, the ECON 191 final and a location absent from the [ECON 301 listing](https://classes.berkeley.edu/content/2026-fall-econ-301-001-sem-001). A [separate ECON 198 group](https://classes.berkeley.edu/content/2026-fall-econ-198-003-grp-003) prevents assigning discussion 24314 to Wednesday 18:30 even if the latter has no users. The [supplement](supplement.py) checks the four linked registration pages separately. Two direct reads on December 29 confirmed their meeting fields. This comparison did not change any frozen input.

| Disposition | Optimizations or candidate rows | Fixed controls | Expanded K |
|---|---:|---:|---|
| Room veto at 17:00 | 72 | 0 | Unknown |
| Fixed shared teaching conflict after the room check | 48 | 6 | Unknown |
| Replayed with all checked holds | 96 | 12 | Available for the simulation |
| **Total** | **216** | **18** | **108 available** |

Of the 72 room exclusions, 24 also have the fixed teaching conflict. The time grid includes two policies for each lecture pair. In each policy, 12 of 18 rosters can be reviewed for each retained lecture pair. All 12 meet the aggregate simulation line. Under the original lecture times only two meet it in every course-request group. Under each of the three alternative pairs this increases to six. Eight of the 12 gain complete schedules for each alternative pair. Across the 96 scorable optimization records, 48 improve total service. These counts describe overlapping scenarios and must never be added as distinct students or schools.

The stricter rule preserved K in all comparable records. Among 48 comparable rows per policy, eight under the first rule lengthened continuous attendance for 30 people each. None did so under the stricter rule. This required moving one more discussion in each of those eight rows. In 24 rows per policy at least one incumbent had more long breaks. No policy improved the daily peak minutes of a prior recipient in these scorable panels.

## Independent replay

The [frozen code](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/commit/3332346502d7fe9a96658cfa769b4c200b6db1db) precedes the single attempts. All 144 searches produced an optimum for the original teaching scope. The [integer price check](bounds.py) established tight bounds for the number added and the full three-level objective in all 144. It gives no clearance for the fixed staff conflicts. Search took 55.33 seconds in total. Maximum individual search time was 2.30 seconds and observed process peak was 162.98 MiB. Model construction and solution took 77.17 seconds overall. The separate first-pass audit and price search took 42.18 seconds. These are measurements on the recorded host.

The archive stores changes by equivalent request and prior assignment, with no names. Its payload digest is `dea4d6b3ed439ea0e130698ab7f041c4ad9034aaeb5c85bb11e80049d520a539`. The earlier 108-panel lecture run was independently replayed, including its four failures. Full checks can be run without internet access. Use a new output directory when exporting.

~~~sh
python -m pytest -q university/berkeley/linked_followup
python -m university.berkeley.linked_followup verify
python -m university.berkeley.linked_followup export --folder output/berkeley/linked-tables
python -m university.berkeley.linked_followup.supplement
~~~

The exporter reconstructs the 20,412 clock rows, 234 roster comparisons, 5,130 request-group rows and 11,664 paired distribution rows. The paired table includes before, after and individual change distributions for students and instructors. The `status` and `transfers` columns distinguish records without a valid expanded schedule. To compare the four public pages again, append `--fetch` to the last command. [Fresh-run instructions](DESIGN.md#reproduce) preserve every attempted panel.
