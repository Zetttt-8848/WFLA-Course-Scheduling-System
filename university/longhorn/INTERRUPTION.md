# How much teaching can keep its time when a room closes?

**UT Austin, Moody College, Fall 2026. Public timetable simulation.** No student enrolment, campus recovery rate or formal 95% decision is available. UT Austin does not endorse this study.

The [registration](interruption.json) fixes 38 individual rooms, three whole buildings and three interruption lengths starting Monday, October 12. There are 123 distinct incidents and 369 policy comparisons. The [method and source review](INTERRUPTION_METHOD.md) describe the equipment conflicts, access limits and independent checks.

## Incident results

A **bundle** is one room and date with a connected set of overlapping printed intervals containing an undergraduate course. One location change preserves every member's time. A gap in a timetable is only a potential destination. The simulation cannot establish permission to use it or whether people can reach it.

The three policy columns count incidents covering at least 95% of affected bundles over applicable, independently checked incidents within budget. The zero-damage count uses the no-move reference. Durations overlap, so there is no pooled percentage.

| Closure | Duration | Registered | Zero damage | No moves | Within building | Across three buildings |
| --- | --- | --- | --- | --- | --- | --- |
| One room | Day | 38 | 5 | 0/33 | 4/33 | 6/33 |
| One room | Week | 38 | 0 | 0/38 | 0/38 | 1/38 |
| One room | Remaining classes | 38 | 0 | 0/38 | 0/38 | 1/38 |
| Whole building | Day | 3 | 0 | 0/3 | 0/3 | 0/3 |
| Whole building | Week | 3 | 0 | 0/3 | 0/3 | 0/3 |
| Whole building | Remaining classes | 3 | 0 | 0/3 | 0/3 | 0/2 |

Across the three buildings, 8 single-room incidents met the bundle threshold. The largest of those involved only 14 affected bundles. This makes the denominator especially important when interpreting a high percentage.

## Whole-building closures

Same-building moves are impossible here. Across-building moves require zero assumed transfer time. Each row reports a separate loss of one building. The upper bound comes from a second algorithm. The gap is the number of additional covered bundles needed beyond that bound to reach 95% under this definition. It does not measure extra rooms.

| Building | Duration | Covered / affected | Upper bound | Gap | UG component-dates | Moved across buildings | Unserved UG | Lost UG minutes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CMA | Day | 13/67 | 13 | 51 | 107 | 13 | 94 | 6660 |
| CMA | Week | 54/367 | 54 | 295 | 541 | 58 | 483 | 40350 |
| CMA | Remaining classes | ? | — | — | — | — | — | — |
| CMB | Day | 4/28 | 4 | 23 | 29 | 4 | 25 | 2880 |
| CMB | Week | 13/125 | 13 | 106 | 162 | 13 | 149 | 16530 |
| CMB | Remaining classes | 95/903 | 95 | 763 | 1163 | 95 | 1068 | 118590 |
| DMC | Day | 15/59 | 15 | 42 | 71 | 18 | 53 | 3240 |
| DMC | Week | 57/275 | 57 | 205 | 355 | 66 | 289 | 22650 |
| DMC | Remaining classes | 414/1984 | 414 | 1471 | 2556 | 480 | 2076 | 161790 |

UG means undergraduate-numbered. Lost minutes sum printed component durations, including published transition time and parallel listings. They can exceed unique occupied minutes.

### Post hoc bound for unresolved trials

Any whole-building relocation, restricted to one source room, fits the less restrictive single-room closure. Summing those separately verified upper bounds allows competition between rooms to disappear. The sum can only overstate the achievable joint coverage. This calculation uses existing results and leaves the timed outcome unresolved.

For CMA through 2026-12-07, the baseline contains 2,636 affected bundles. The single-room bounds sum to 967. The threshold needs 2,505. The gap is therefore at least 1,538 bundles. This is a bound under the registered room rules. It supplies no timed assignment.

### Why activities remained uncovered

| Building | Duration | Uncovered | Unresolved source | Scope exhausted | No equivalent | Existing hold | Competition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CMA | Day | 54 | 6 | 0 | 15 | 23 | 10 |
| CMA | Week | 313 | 39 | 0 | 82 | 157 | 35 |
| CMB | Day | 24 | 8 | 0 | 4 | 11 | 1 |
| CMB | Week | 112 | 38 | 0 | 21 | 49 | 4 |
| CMB | Remaining classes | 808 | 274 | 0 | 151 | 354 | 29 |
| DMC | Day | 44 | 4 | 0 | 18 | 21 | 1 |
| DMC | Week | 218 | 20 | 0 | 92 | 92 | 14 |
| DMC | Remaining classes | 1570 | 144 | 0 | 662 | 665 | 99 |

Each loss enters the first applicable category. A source may lack a comparable unit, capacity or accessibility record or be a specialized studio. An equivalent room may already have an occupancy hold. Competition means that at least one individually available replacement was incompatible with the chosen joint allocation.

### Which records changed?

| Building | Duration | UG numbers moved | UG numbers with loss | Labels moved | Labels with loss | UG dates missing labels | Other component-dates moved |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CMA | Day | 13 | 90 | 7 | 30 | 31 | 0 |
| CMA | Week | 42 | 236 | 14 | 83 | 176 | 0 |
| CMB | Day | 4 | 25 | 3 | 17 | 4 | 0 |
| CMB | Week | 10 | 84 | 8 | 36 | 33 | 0 |
| CMB | Remaining classes | 10 | 84 | 8 | 36 | 235 | 0 |
| DMC | Day | 18 | 53 | 5 | 29 | 18 | 0 |
| DMC | Week | 43 | 153 | 15 | 66 | 62 | 0 |
| DMC | Remaining classes | 43 | 154 | 15 | 66 | 452 | 0 |

A printed registration number can have both covered and uncovered dates. Distinct teaching labels include co-occupants at other levels and may also occur on both sides. They are unverified identifiers. Actual instructor movement, preferences, new travel conflicts and affected or newly unserved students remain unknown.

## Each single-room closure

Entries show covered / affected bundles. Bold indicates the room-only 95% comparison. A dash indicates no affected undergraduate bundle. A question mark indicates no verified in-budget result. The day ends October 12, the week October 18 and the remainder December 7. Without relocation all affected bundles are uncovered.

| Closed | Day local | Day across | Week local | Week across | Remainder local | Remainder across |
| --- | --- | --- | --- | --- | --- | --- |
| CMA 2.306 | 0/6 | 0/6 | 0/30 | 0/30 | 0/216 | 0/216 |
| CMA 3.114 | 0/4 | 1/4 | 0/20 | 4/20 | 0/144 | 29/144 |
| CMA 3.116 | 1/2 | 1/2 | 3/12 | 3/12 | 22/86 | 22/86 |
| CMA 3.120 | 5/6 | 5/6 | 12/25 | 12/25 | 89/181 | 89/181 |
| CMA 3.124 | 3/7 | 3/7 | 6/28 | 9/28 | 45/203 | 66/203 |
| CMA 3.134 | — | — | 0/2 | **2/2** | 0/14 | **14/14** |
| CMA 4.144 | **2/2** | **2/2** | 7/17 | 7/17 | 51/121 | 51/121 |
| CMA 4.146 | 0/6 | 0/6 | 0/26 | 0/26 | 0/188 | 0/188 |
| CMA 4.148 | 0/1 | 0/1 | 0/7 | 0/7 | 0/50 | 0/50 |
| CMA 4.150 | **1/1** | **1/1** | 5/17 | 5/17 | 36/120 | 36/120 |
| CMA 4.152 | **1/1** | **1/1** | 6/17 | 6/17 | 43/120 | 43/120 |
| CMA 5.130 | — | — | 0/8 | 0/8 | 0/56 | 0/56 |
| CMA 5.190 | 1/5 | 4/5 | 9/24 | 14/24 | 64/173 | 102/173 |
| CMA 6.146 | — | — | 0/8 | 0/8 | 0/56 | 0/56 |
| CMA 6.152 | 3/7 | 5/7 | 14/30 | 18/30 | 101/217 | 131/217 |
| CMA 6.154 | 0/5 | 2/5 | 6/25 | 11/25 | 42/180 | 79/180 |
| CMA 6.170 | 0/4 | 2/4 | 5/24 | 10/24 | 35/172 | 72/172 |
| CMA 6.172 | **1/1** | **1/1** | 5/9 | 7/9 | 36/64 | 50/64 |
| CMA 6.174 | 5/9 | 8/9 | 18/33 | 25/33 | 131/240 | 183/240 |
| CMA 7.160 | — | — | 0/5 | 0/5 | 0/35 | 0/35 |
| CMB 2.102 | 0/9 | 3/9 | 0/33 | 9/33 | 0/240 | 66/240 |
| CMB 2.104 | 0/7 | 2/7 | 0/33 | 8/33 | 0/238 | 58/238 |
| CMB 4.114 | 0/4 | 0/4 | 0/21 | 0/21 | 0/151 | 0/151 |
| CMB 4.116 | 0/2 | 0/2 | 0/10 | 0/10 | 0/72 | 0/72 |
| CMB 4.118 | 0/3 | 0/3 | 0/14 | 0/14 | 0/101 | 0/101 |
| CMB 4.122 | 0/2 | 0/2 | 0/8 | 0/8 | 0/58 | 0/58 |
| CMB 4.126 | 0/1 | 0/1 | 0/6 | 0/6 | 0/43 | 0/43 |
| DMC 1.202 | 0/8 | 2/8 | 0/35 | 8/35 | 0/253 | 58/253 |
| DMC 2.106 | 0/8 | 0/8 | 0/34 | 0/34 | 0/246 | 0/246 |
| DMC 3.204 | 3/6 | 5/6 | 10/28 | 18/28 | 73/202 | 131/202 |
| DMC 3.206 | 0/3 | 0/3 | 5/24 | 8/24 | 35/171 | 56/171 |
| DMC 3.208 | 0/3 | 0/3 | 0/19 | 0/19 | 0/136 | 0/136 |
| DMC 3.210 | 0/4 | 0/4 | 0/20 | 0/20 | 0/144 | 0/144 |
| DMC 4.204 | 5/6 | **6/6** | 13/20 | 16/20 | 96/146 | 118/146 |
| DMC 4.206 | 0/7 | 0/7 | 0/30 | 0/30 | 0/217 | 0/217 |
| DMC 4.212 | 3/6 | 3/6 | 9/28 | 12/28 | 66/202 | 87/202 |
| DMC 4.378A | — | — | 0/9 | 0/9 | 0/63 | 0/63 |
| DMC 5.214 | 6/8 | **8/8** | 19/28 | 24/28 | 139/204 | 176/204 |

## Verification

Of 369 policy cells, 353 had damage and a checked plan within budget, 15 had no damage within budget and 1 remained unresolved or over budget. Of the 353 applicable checked plans, 353 attained both independent bounds. The verifier checked candidate lists, co-occupants, frozen occupancy and replacement minutes.

The longest measured computation took 30.016 seconds including reference preparation. The longest checked result took 1.941 seconds. Peak process memory was 168.9 MiB. Each policy had one attempt, one worker, 30 seconds and 1,024 MiB.

| Solver or boundary status | Policy cells |
| --- | --- |
| NOT_APPLICABLE | 15 |
| NO_EDGES | 233 |
| OPTIMAL | 120 |
| TIMEOUT | 1 |

| Closure | Through | Policy | Status | Reason |
| --- | --- | --- | --- | --- |
| CMA | 2026-12-07 | campus | TIMEOUT | TimeoutError |

Analysis commit `87ec3b8f44c9f8723847ee83aefc6897efd4faa3`, Python 3.13.5, OR-Tools 9.15.6755, Windows AMD64. Shared preparation took 1.848 seconds.

The [published archive](interruption-results.json) has payload SHA-256 `0061734949ae80ed8a567d8d0f193a5dc8e449930c2e810ccfba0e14d963bc3b`. The public check verifies structure, counts, policy comparisons and exact source and code fingerprints. Rechecking every minute requires the authorized local sources.

~~~sh
python -m university.longhorn.interruption check
python -m university.longhorn.interruption_report --check
~~~
