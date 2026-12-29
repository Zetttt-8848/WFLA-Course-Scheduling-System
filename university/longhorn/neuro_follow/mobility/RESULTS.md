# Would changing existing schedules open another complete place?

**UT Austin · Fall 2026 · Conditional simulation.** Allowing every previously assigned person to move while preserving eight individual workload guarantees added **zero** complete placements. A short integer argument explains why. This study concerns one 17-credit, six-course recommendation and hypothetical quotas. Actual campus-wide feasibility remains unknown.

The [previous check](../residual/RESULTS.md) found arithmetic room for 140 more placements across 24 of 216 conditions when looking only at C S 312 and remaining first requests. The [registered comparison](protocol.json) keeps every timetable option, clock restriction and net quota unchanged. It permits changes to all prior assignments, including returning students. Each existing position keeps all six courses and each workload ceiling. Counts below repeat simulated positions across scenarios.

## Why the apparent slack disappears

In 192 conditions either the three C S pools already limit service or the first-service queue is empty. The other conditions all use the syllabus edition, both lab rotations and 10 or 15 extra transfer minutes. Each has two protected groups of size q, where q is the same hypothetical quota for each registration and overlapping room interval.

Consider three capacity constraints, one shared BIO 311C room interval and two distinct C S 312 pools. Each carries at most q people. For a direct [set-membership check](analysis.py), their anonymous registration ordinals are {6, 7, 8}, {266, 268} and {269, 275, 276}. Count a claim only when every alternative for at least one course in the clock pattern must use that capacity. Checking all patterns in the [archived menu](../residual/results.json) gives these lower limits.

| Group | Positions | Admissible clock patterns | Minimum claims per person |
|---|---:|---:|---:|
| Returning | q | 17 | 2 |
| Earlier first service | q | 58 | 1 |
| Additional first service | x | 1,142 | 1 |

**2q + q + x ≤ 3q.** The existing groups alone exhaust the three constraints, so x is zero. Keeping the previous placements attains this bound with zero movement. The first set of weights failed to close the gap. The continuous relaxation suggested new weights. Only integer counts and the independently checked complete placement are needed to verify the result.

| Quota q | Conditions | Arithmetic room | New placements | Verified upper bound |
|---:|---:|---:|---:|---:|
| 1 | 12 | 12 | 0 | 0 |
| 8 | 8 | 64 | 0 | 0 |
| 16 | 4 | 64 | 0 | 0 |

## Who is still waiting?

Of 12,960 positions, 2,884 stay complete. These include 832 unaffected, 652 recovered from an earlier disruption and 1,400 assigned for the first time in the earlier study. The 2,764 earlier unresolved positions and 7,312 other requests waiting for first service remain in the denominator. The [recovery bound](../events/RESULTS.md) applies separately. No one was removed to improve coverage.

Only 4/216 simulated conditions meet 95%. Even the arithmetic ceiling was below 95% in every condition with apparent room. All formal 95% fields stay unknown.

## Individual workload checks

The following changes compare the same 1,484 returning positions with two earlier schedules. 722 keep all eight guarantees against both. A lower group mean can hide individual regressions relative to v1 first. Every earlier completion keeps its v1c workload unchanged, including the earlier first services.

| Measure | Better vs v1 first | Worse vs v1 first | Better vs v1b all | Worse vs v1b all |
|---|---:|---:|---:|---:|
| Gaps of at least 90 min | 722 | 652 | 0 | 0 |
| Days without a lunch break | 408 | 0 | 0 | 0 |
| Longest stretch (min) | 668 | 0 | 0 | 0 |
| Early or late minutes | 1,224 | 0 | 204 | 0 |
| Building changes | 416 | 110 | 204 | 0 |
| Days on campus | 0 | 0 | 0 | 0 |
| Busiest day (min) | 1,484 | 0 | 0 | 0 |
| Adjacent long classes | 668 | 0 | 0 | 0 |

## Verification and limitations

All 24 panels passed a separate replay from the three local course projections. 216/216 upper bounds closed and 216 met the timing and memory limits. The longest preparation took 2.521 s and the longest cohort solve with audit took 1.148 s. Peak process memory reached 332.66 MiB. The separate source replay falls outside those timings.

The checked placements retain 2,072 external component-pair dates across scenarios. No teaching period changed. No external occupancy was released. The model grants zero extra event admissions. Actual permissions, registration stock, complete final-exam intervals and professor workload remain unverified. Zero additional service is conditional on those holds and the stated timetable choices.

[Frozen implementation](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/commit/9e4cdd371f7070d099c5eeba0d1ead3aa57ab612) · [Source replay instructions](README.md)

~~~sh
python -m university.longhorn.neuro_follow.mobility check
python -m university.longhorn.neuro_follow.mobility.report
python -m university.longhorn.neuro_follow.mobility.report --csv output/local-texas/mobility-tables
python -m pytest -q university/longhorn/neuro_follow/mobility
~~~

The optional local export contains all conditions, the two stages of the upper-bound argument and all eight paired workload contrasts for five reference groups. Missing values stay blank.

Archive payload SHA-256 `6e3a720127509b98663a557ffec6f2c4656d5530c1a58fd92978a0dd77fe7d21`.
