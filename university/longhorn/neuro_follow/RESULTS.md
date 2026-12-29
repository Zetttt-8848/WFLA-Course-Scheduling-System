# Can shorter breaks coexist with a less crowded day?

**UT Austin · Fall 2026 · Simulated requests on a published six-course path.** Here a long gap means at least 90 free minutes between consecutive meetings on one date. The model tries to reduce the number of those gaps. The value of a particular break to a student remains unknown.

The eight-metric policy cut the average number of long gaps per term from **82.62 to 44.56** compared with the previous peak-protected schedule. Across 4,248 matched student-trial pairs, 3,636 improved and 612 were unchanged. No one got worse on any of the eight measures relative to that schedule. Relative to the first coverage schedule, 1,196 still had more long gaps.

Each policy retained all 12,960 demand positions in 216 cohort cases, including 8,712 unserved positions. Each reached the conditional 95% threshold in 72 cases. All counts repeat simulations of one first-year program. There is no verified university-wide denominator.

[Methods](README.md) · [Original study](../README.md) · [Anonymous results](results.json) · [Frozen analysis](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/commit/445b08f18499dfc69dc19abc498fc998aebde433)

## One illustrative 48-person cohort

The motivating case uses the print edition, calendar-week lab rotation, no extra transfer buffer and eight hypothetical net seats per shared pool. Exactly 24 of 48 requests are fully assigned under every policy. The busiest day of each new assignment stays at 270 reserved minutes with zero adjacent long classes.

| Assignment | Mean gaps | Median | 95th percentile | More gaps than first | More gaps than protected |
| --- | ---: | ---: | ---: | ---: | ---: |
| v1 first | 18.67 | 14 | 28 | 0 | 0 |
| v1 protected | 65.33 | 70 | 70 | 24 | 0 |
| gaps | 32.67 | 28 | 56 | 16 | 0 |
| all | 37.33 | 42 | 56 | 16 | 0 |

## Effects on the same students

The gaps policy also prevents an increase in anyone's busiest day or adjacent long meetings. The all policy additionally protects every other measure shown below. The narrower policy removed 186,704 long gaps across repeated trials, but 88 pairs had longer continuous stretches, 604 had more early or late minutes and 1,406 changed buildings more often. The all policy removed 161,672 long gaps.

Deltas subtract the comparator from the new assignment for the same person. Means and upper percentiles use complete assignments only. The original denominators and empty assignments remain in the coverage comparison. People repeat across trials.

### Compared with v1 protected

| Policy | Measure | Mean before | Mean after | Median change | P90 change | P95 change | Better | Worse |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gaps | Gaps of at least 90 min | 82.62 | 38.67 | -42 | -14 | 0 | 3,942 | 0 |
| gaps | Days without a lunch break | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 0 |
| gaps | Longest stretch (min) | 142.91 | 123.93 | 0 | 0 | 0 | 1,662 | 88 |
| gaps | Early or late minutes | 1937.06 | 1430.06 | 0 | 840 | 1680 | 1,398 | 604 |
| gaps | Building changes | 154.40 | 158.15 | 0 | 14 | 28 | 582 | 1,406 |
| gaps | Days on campus | 70.00 | 70.00 | 0 | 0 | 0 | 0 | 0 |
| gaps | Busiest day (min) | 270.00 | 270.00 | 0 | 0 | 0 | 0 | 0 |
| gaps | Adjacent long classes | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 0 |
| all | Gaps of at least 90 min | 82.62 | 44.56 | -42 | 0 | 0 | 3,636 | 0 |
| all | Days without a lunch break | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 0 |
| all | Longest stretch (min) | 142.91 | 121.55 | 0 | 0 | 0 | 1,750 | 0 |
| all | Early or late minutes | 1937.06 | 1222.82 | 0 | 0 | 0 | 1,398 | 0 |
| all | Building changes | 154.40 | 151.86 | 0 | 0 | 0 | 770 | 0 |
| all | Days on campus | 70.00 | 70.00 | 0 | 0 | 0 | 0 | 0 |
| all | Busiest day (min) | 270.00 | 270.00 | 0 | 0 | 0 | 0 | 0 |
| all | Adjacent long classes | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 0 |

### Compared with v1 first

| Policy | Measure | Mean before | Mean after | Median change | P90 change | P95 change | Better | Worse |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gaps | Gaps of at least 90 min | 64.34 | 38.67 | -28 | 14 | 42 | 3,006 | 832 |
| gaps | Days without a lunch break | 1.34 | 0.00 | 0 | 0 | 0 | 408 | 0 |
| gaps | Longest stretch (min) | 185.24 | 123.93 | -30 | 0 | 0 | 2,464 | 0 |
| gaps | Early or late minutes | 2534.24 | 1430.06 | 0 | 2100 | 2100 | 1,900 | 656 |
| gaps | Building changes | 149.60 | 158.15 | 14 | 28 | 28 | 464 | 2,450 |
| gaps | Days on campus | 70.00 | 70.00 | 0 | 0 | 0 | 0 | 0 |
| gaps | Busiest day (min) | 345.49 | 270.00 | -60 | 0 | 0 | 3,680 | 0 |
| gaps | Adjacent long classes | 13.25 | 0.00 | 0 | 0 | 0 | 1,620 | 0 |
| all | Gaps of at least 90 min | 64.34 | 44.56 | -28 | 28 | 42 | 2,738 | 1,196 |
| all | Days without a lunch break | 1.34 | 0.00 | 0 | 0 | 0 | 408 | 0 |
| all | Longest stretch (min) | 185.24 | 121.55 | -60 | 0 | 0 | 2,472 | 0 |
| all | Early or late minutes | 2534.24 | 1222.82 | -840 | 0 | 2100 | 2,202 | 408 |
| all | Building changes | 149.60 | 151.86 | 0 | 14 | 28 | 1,046 | 1,526 |
| all | Days on campus | 70.00 | 70.00 | 0 | 0 | 0 | 0 | 0 |
| all | Busiest day (min) | 345.49 | 270.00 | -60 | 0 | 0 | 3,680 | 0 |
| all | Adjacent long classes | 13.25 | 0.00 | 0 | 0 | 0 | 1,620 | 0 |

## Why the uniform quota thresholds are exact within this model

Every complete assignment uses one of three shared C S 312 lecture pools. Each provides q net seats, so at most min(N, 3q) people can complete all six requirements. In every panel the same unit-quota allocation supplies three mutually compatible routes, one per pool. They share no registration number or simultaneous room occupancy. Replicate each route up to q times and retain only the first N assignments. Every seat claim is then at most q. The construction attains the upper bound for any positive integer N and nonnegative integer q under the same identical demand and uniform net-quota assumptions.

These tests change q in separate scenarios. A passing quota does not change any original outcome. Actual net quotas, additional physical seats, teaching permissions and ticket access remain unknown.

| N | Need | Lower q | Complete | Threshold q | Complete | Panels checked |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 12 | 12 | 3 | 9 | 4 | 12 | 24 |
| 48 | 46 | 15 | 45 | 16 | 48 | 24 |
| 120 | 114 | 37 | 111 | 38 | 114 | 24 |

## Later evidence and unresolved resources

P95 in the next table is the [later UT event study](../../policies/AUSTIN_EVENTS.md). Percentiles in the workload tables are separate statistics. These counts use matched person-trials. Flags can overlap. A clear event clock confirms neither a ticket nor a feasible transfer.

| Assignment | P95 event required | P95 needs review | P97 alternate calendar | P98 omitted meeting | P98 revised clock | P99 biology home |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| first | 0 | 408 | 0 | 220 | 220 | 864 |
| protected | 0 | 0 | 0 | 714 | 0 | 612 |
| gaps | 660 | 220 | 220 | 0 | 0 | 612 |
| all | 1,056 | 220 | 220 | 102 | 0 | 612 |

No instructor hours or meetings changed. Actual instructors and available capacity remain unverified. The gaps and all assignments respectively intersected 1,988 and 2,240 external component-pair dates across repeated trials. These are possible overlaps with other printed offerings. No third-party occupancy was released. The development model assumes hypothetical seats after existing uses.

## Reproduction

The search reviewed 12,816 combinations of principal-pool assignments and block orders. 9,490 yielded full block proposals. The method gives no unrestricted optimality guarantee for long gaps. Longest preparation took 11.125 seconds, longest paired cohort including checks took 0.446 seconds and process peak memory was 372.05 MiB. Independent replay and the initial reading of input files are separate.

~~~sh
python -m university.longhorn.neuro_follow check
python -m university.longhorn.neuro_follow.report
python -m university.longhorn.neuro_follow.report --csv output/local-texas/filtered
python -m pytest -q university/longhorn/neuro_follow
~~~

CSV exports provide 576 trials, 6,912 metric comparisons against both controls, anonymous blocks and later evidence flags. Use a fresh output folder. Empty cells for unavailable metrics are intentional. Independent checks against the three authorized projections require the [local verification command](README.md).

Archive payload SHA-256 `6123f692d9edc90d18daee740f8f5242b581c2c7d047414213f66f44d936a9d6`.
