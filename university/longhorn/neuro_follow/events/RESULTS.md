# Can students keep their schedules when attendance and exam rules change?

**UT Austin · Fall 2026 · Development simulation.** The underlying advising example is a first-year 17-credit Neuroscience and Computer Science path. The six requirements and all classroom, laboratory and teaching reservations stay fixed. All numbers below count repeated positions across scenarios. No campus-wide rate can be verified.

A conservative review put **3,416 of 4,248 original placements** on hold. Changing only the signature course recovered **0**. Allowing all six original selection sets recovered **652** in total. Among the 832 unaffected positions, 0 lost service and 0 changed assignments.

The pool of 8,712 previously unserved positions remained in the model. Of those, 1,400 received their first complete assignment in the last stage. **2,764 original placements remained unresolved.** First service never offsets a missing recovery in the comparisons below.

[Protocol and limits](README.md) · [Original placements](../RESULTS.md) · [Frozen code](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/commit/2cb924c84b1bc4ac90de5ccc0cb4eb959e460833) · [Anonymous archive](results.json)

## Which constraints mattered?

P95 refers to the [lecture series evidence](../../../policies/AUSTIN_EVENTS.md). It is a source number. Reasons can overlap. The affected total counts each exposed person once per cohort. A hold may reflect uncertainty about permission, an unresolved exam or a changed date. None establishes an actual rejection.

| Evidence | Placed on hold | Restored by UGS only | Restored after wider search | Still pending |
| --- | ---: | ---: | ---: | ---: |
| P95 attendance | 1,056 | 0 | 204 | 852 |
| P95 review | 220 | 0 | 0 | 220 |
| P97 changed dates | 220 | 0 | 0 | 220 |
| P98 schedule changes | 102 | 0 | 102 | 0 |
| P92 unresolved exam | 2,344 | 0 | 652 | 1,692 |
| P99 final clash | 0 | 0 | 0 | 0 |

The next table counts each affected placement exactly once, using its full combination of holds. An empty support indicates that even one returning applicant cannot find a six-slot clock set satisfying the screen and all personal ceilings. The last column is the remaining loss among people with at least one clock option. It reflects competition among compatible CS lecture pools in these trials.

| Joint reasons | Affected | Recovered | No protected clock option | Unserved with an option |
| --- | ---: | ---: | ---: | ---: |
| P92 unresolved exam | 2,038 | 346 | 1,590 | 102 |
| P92 unresolved exam + P95 attendance | 204 | 204 | 0 | 0 |
| P92 unresolved exam + P98 schedule changes | 102 | 102 | 0 | 0 |
| P95 review + P97 changed dates | 220 | 0 | 220 | 0 |
| P95 attendance | 852 | 0 | 852 | 0 |

## Recovery and first service

Each stage covers the same 12,960 positions across 216 cases. 216 cases included at least one affected placement. The final column counts cases reaching the conditional 95% target with all relevant checks and budgets satisfied. Each case uses its own N. These are hypothetical net quotas.

| Stage | Complete | Recovered | Recovery | First service | Pending | Unrelated moves | Changed registrations | Cases at target |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hold for review | 832 | 0 | 0.0% | 0 | 3,416 | 0 | 0 | 0/216 |
| UGS only | 832 | 0 | 0.0% | 0 | 3,416 | 0 | 0 | 0/216 |
| All six choices | 1,484 | 652 | 19.1% | 0 | 2,764 | 0 | 2,474 | 4/216 |
| Then fill residual places | 2,884 | 652 | 19.1% | 1,400 | 2,764 | 0 | 2,474 | 4/216 |

The counts below combine the same 24 evidence and mobility conditions for each N and q. Each complete placement needs a seat in one of three shared computer science pools. This implies a ceiling of min(N, 3q) in any one cohort, independent of event admissions. The old plan reached that ceiling in all cases. The ceiling can still overstate what the new restrictions permit.

| N | q | Total requests | Old complete | Held | Recovered | First service | Final complete | Cases at target |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 12 | 1 | 288 | 72 | 56 | 12 | 40 | 68 | 0/24 |
| 12 | 8 | 288 | 288 | 272 | 16 | 0 | 32 | 2/24 |
| 12 | 16 | 288 | 288 | 288 | 24 | 0 | 24 | 2/24 |
| 48 | 1 | 1,152 | 72 | 56 | 12 | 40 | 68 | 0/24 |
| 48 | 8 | 1,152 | 576 | 448 | 96 | 320 | 544 | 0/24 |
| 48 | 16 | 1,152 | 1,152 | 896 | 192 | 0 | 448 | 0/24 |
| 120 | 1 | 2,880 | 72 | 56 | 12 | 40 | 68 | 0/24 |
| 120 | 8 | 2,880 | 576 | 448 | 96 | 320 | 544 | 0/24 |
| 120 | 16 | 2,880 | 1,152 | 896 | 192 | 640 | 1,088 | 0/24 |

## What can the bounds prove?

The independent single-person clock enumerations and pool cuts give a restoration ceiling of **652** under the stricter screen. The checked construction restores **652**. The gap is 0. The construction reaches the recovery bound in 216/216 cases. This certificate concerns how many recoveries are possible. A failed heuristic order alone establishes no impossibility.

Of the lost original placements, 2,662 have no protected clock option. Another 102 losses follow from the CS pool cuts. The upper bound covers even routes split into smaller groups. It applies to this fixed conditional screen and original workload ceilings. Real registration availability remains unknown.

With the returning positions locked, at most 1,540 first-time assignments could fit by the smaller of remaining demand and spare CS capacity. The last stage places 1,400 and reaches this ceiling in 192/216 cases. The gap of 140 occurs in the syllabus edition with 10 or 15 extra transfer minutes under both lab rotations. These figures leave the exact residual optimum open.

Every returning person retains all eight guarantees from the earlier v1b all allocation. Among 1,484 returning positions, 722 are also no worse on all eight measures than their own first v1 assignment. Of the restored positions, 0 meet that second set of ceilings. The pool upper bound on both guarantees is 722 under the new screen. Using the original clocks and ignoring all later evidence still gives an upper bound of 1,856 of the original 4,248. Neither bound applies if actual teaching clocks change.

## Separate ticket sensitivity

1,056 placements across 136 cases faced mandatory lecture-series attendance. 1,056 had some time option under the travel and exam rules. Among 4,224 dated person-options, 2,316 failed this time screen. The model holds the first computer science exam even on registrations with no matching document.

The table shows how many cohorts would need each minimum uniform count **per shared event window** to serve every mandatory request on the original schedule by clock alone. The calculation compares all subsets of the four occurrences with separately constructed matching assignments at zero, the threshold and its predecessor. Empty and obstructed cohorts have no reported minimum.

| Minimum hypothetical admissions per occurrence | Cohorts |
| ---: | ---: |
| 1 | 48 |
| 4 | 36 |
| 6 | 12 |
| 8 | 32 |
| 16 | 8 |
| No mandatory demand | 80 |
| At least one missing time option | 0 |

An evening visit adds 60 minutes outside 09:00–17:00 to the otherwise fixed assignment. The explicitly displaced daytime meetings release no early or late minutes. Consequently **0** mandatory person-trials retained all guarantees by adding a ticket alone. No admission was credited in the service model. Actual supply is unknown.

## Workload on returning assignments

All rows below use matched identities. A smaller value is preferable for each measure. A long gap lasts at least 90 minutes. A missing lunch means fewer than 30 consecutive free minutes inside 11:30–14:00. Long meetings last at least 75 minutes and close pairs have less than 20 minutes between them. The measures concern printed classroom periods and cannot establish course difficulty.

All 652 recovered positions retained the long-gap count of their v1b allocation. Every one of those positions still had more long gaps than on the first v1 schedule. The favorable average across all returning positions hides this difference for the affected group.

### All returning positions (1,484)

| Measure | Mean v1 first | Mean v1b all | Mean after | 95th percentile after | Better vs all | Worse vs all | Worse vs first |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gaps of at least 90 min | 61.68 | 51.70 | 51.70 | 70 | 0 | 0 | 652 |
| Days without a lunch break | 3.85 | 0.00 | 0.00 | 0 | 0 | 0 | 0 |
| Longest stretch (min) | 190.03 | 124.45 | 124.45 | 180 | 0 | 0 | 0 |
| Early or late minutes | 4059.62 | 595.47 | 480.00 | 1,680 | 204 | 0 | 0 |
| Building changes | 155.11 | 154.15 | 152.23 | 168 | 204 | 0 | 110 |
| Days on campus | 70.00 | 70.00 | 70.00 | 70 | 0 | 0 | 0 |
| Busiest day (min) | 359.07 | 270.00 | 270.00 | 270 | 0 | 0 | 0 |
| Adjacent long classes | 16.91 | 0.00 | 0.00 | 0 | 0 | 0 | 0 |

### Previously affected positions only (652)

| Measure | Mean v1 first | Mean v1b all | Mean after | 95th percentile after | Better vs all | Worse vs all | Worse vs first |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gaps of at least 90 min | 25.81 | 60.38 | 60.38 | 70 | 0 | 0 | 652 |
| Days without a lunch break | 8.76 | 0.00 | 0.00 | 0 | 0 | 0 | 0 |
| Longest stretch (min) | 228.77 | 120.00 | 120.00 | 120 | 0 | 0 | 0 |
| Early or late minutes | 2365.40 | 788.47 | 525.64 | 1,680 | 204 | 0 | 0 |
| Building changes | 151.81 | 149.62 | 145.24 | 154 | 204 | 0 | 0 |
| Days on campus | 70.00 | 70.00 | 70.00 | 70 | 0 | 0 | 0 |
| Busiest day (min) | 319.60 | 270.00 | 270.00 | 270 | 0 | 0 | 0 |
| Adjacent long classes | 26.67 | 0.00 | 0.00 | 0 | 0 | 0 | 0 |

## Remaining uncertainty and independent checks

The final proposals intersect 2,072 external component-pair dates across trials. Adding 1,058 known biology home final obligations leaves 11,422 course registrations without a confirmed final interval in this evidence. Third-party reservations stay fixed. No teaching period was changed. Actual net seats, workload of verified instructors, unpublished obligations and the institution-wide request population remain unknown.

Across 24 panels, the longest preparation was 11.421 s. The longest joint cohort run was 0.804 s. The longest separate reference enumeration was 7.941 s. Peak process memory reached 367.16 MiB. 864 of 864 policy rows met all timing and memory checks.

~~~sh
python -m university.longhorn.neuro_follow.events check
python -m university.longhorn.neuro_follow.events.report
python -m university.longhorn.neuro_follow.events.report --csv output/local-texas/event-tables
python -m pytest -q university/longhorn/neuro_follow/events
~~~

The local CSV export includes each service row, workload contrasts against both controls, reason-level recovery, support cuts and ticket sensitivity. Blanks identify unavailable measurements. Use the [separate local verification](README.md) with the original projections to re-enumerate clocks and recheck dates. The public check uses anonymous classes and their overlap certificates.

Archive payload SHA-256 `56226d74e1670d31e5afba8b62394e9b2efe6bb4344a623c9a2d9f3cb33b5b97`.
