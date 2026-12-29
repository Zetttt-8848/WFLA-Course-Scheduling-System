# Cornell · Can shared registrations fit into fewer slots?

**24–28 equal slots** for both registration levels. **16–20** for the undergraduate code, which includes pre-baccalaureate continuing education. These intervals combine impossibility certificates at the lower end with whole-graph assignments at the upper end.

Every person and every registration in the relevant Fall 2019 records stays in the comparison. A class node gets just one label. A clear solution keeps every basket free of repeated labels. It does not reserve an instructor, place a course on real teaching dates or measure unserved demand. We leave N, K, hard violations and university-wide acceptance blank in the main ledger.

[Historical data](../provenance/cornell_enrollment/) · [Preregistration](clusters.json) · [Method](CLUSTER-METHOD.md) · [Weights](WEIGHTS.md) · [Prior results](BOUNDS.md) · [All counters](cluster-results.json)

## Both registration levels

22,051 people · 118,314 registrations · 6,072 nodes · 152,811 conflicting pairs of classes

The control is the better of two deterministic proposals at the same number of slots. Gains count people with a clash in the control who finish clear. Losses count people moving the other way. Earlier affected counts are from the separate second study. A dash indicates missing observations, including budgets that study did not test.

| Slots | Earlier affected | Control | Control affected | Gained | Lost | Final affected | Shared pair occurrences | Edges left | Status |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 24 | 118 | saturation | 94 | 83 | 17 | 28 | 33 | 31 | unresolved |
| 25 | 117 | saturation | 93 | 89 | 10 | 14 | 17 | 17 | unresolved |
| 26 | 69 | saturation | 62 | 61 | 5 | 6 | 7 | 7 | unresolved |
| 27 | 17 | saturation | 45 | 45 | 2 | 2 | 2 | 2 | unresolved |
| 28 | 48 | saturation | 34 | 34 | 0 | 0 | 0 | 0 | clear |
| 29 | 8 | saturation | 26 | 26 | 0 | 0 | 0 | 0 | clear |
| 30 | 7 | saturation | 11 | 11 | 0 | 0 | 0 | 0 | clear |
| 31 | 0 | saturation | 6 | 6 | 0 | 0 | 0 | 0 | clear |

At 28 slots, the final assignment has **22,051 people without a clash**. The following table measures simultaneous registrations and class counts separately. The peak floor follows from arithmetic and the largest class. Only equality proves the best possible peak at that specific budget.

| Clear slots | Repaired peak | Final peak | Peak floor | Peak gap | Squared gap | Most concurrent classes | Moves | Swaps |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 28 | 8002 | 5002 | 4226 | 776 | 1251078 | 474 | 1479 | 22 |
| 29 | 8177 | 5586 | 4080 | 1506 | 5645482 | 401 | 1601 | 26 |
| 30 | 5772 | 4301 | 3944 | 357 | 156716 | 353 | 463 | 9 |
| 31 | 8279 | 4139 | 3817 | 322 | 239164 | 401 | 1618 | 19 |

### Who still has a clash at 27 slots?

Counts use enrollment codes and recorded number of classes. They do not identify academic year, major or degree eligibility. A change of one in a small cell can move the percentage sharply. We give the counts directly.

| Enrollment code | Classes per person | People | Gained | Lost | Still or newly affected |
| --- | --- | ---: | ---: | ---: | ---: |
| 0 | 1-3 | 206 | 0 | 0 | 0 |
| 0 | 4-5 | 7082 | 0 | 0 | 0 |
| 0 | 6-7 | 6683 | 0 | 0 | 0 |
| 0 | 8+ | 840 | 0 | 0 | 0 |
| 1 | 1-3 | 2158 | 0 | 0 | 0 |
| 1 | 4-5 | 2702 | 0 | 0 | 0 |
| 1 | 6-7 | 1371 | 0 | 0 | 0 |
| 1 | 8+ | 1009 | 45 | 2 | 2 |

## Undergraduate code

14,811 people · 83,024 registrations · 4,209 nodes · 120,573 conflicting pairs of classes

The control is the better of two deterministic proposals at the same number of slots. Gains count people with a clash in the control who finish clear. Losses count people moving the other way. Earlier affected counts are from the separate second study. A dash indicates missing observations, including budgets that study did not test.

| Slots | Earlier affected | Control | Control affected | Gained | Lost | Final affected | Shared pair occurrences | Edges left | Status |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 15 | 2234 | saturation | 1416 | 1355 | 247 | 308 | 311 | 250 | excluded by bound |
| 16 | 1278 | saturation | 880 | 848 | 128 | 160 | 161 | 133 | unresolved |
| 17 | 637 | saturation | 373 | 355 | 65 | 83 | 85 | 56 | unresolved |
| 18 | 878 | saturation | 140 | 137 | 35 | 38 | 38 | 32 | unresolved |
| 19 | 408 | saturation | 23 | 23 | 2 | 2 | 2 | 2 | unresolved |
| 20 | 411 | saturation | 4 | 4 | 0 | 0 | 0 | 0 | clear |
| 21 | 294 | saturation | 0 | 0 | 0 | 0 | 0 | 0 | clear |
| 24 | 26 | saturation | 0 | 0 | 0 | 0 | 0 | 0 | clear |

At 20 slots, the final assignment has **14,811 people without a clash**. The following table measures simultaneous registrations and class counts separately. The peak floor follows from arithmetic and the largest class. Only equality proves the best possible peak at that specific budget.

| Clear slots | Repaired peak | Final peak | Peak floor | Peak gap | Squared gap | Most concurrent classes | Moves | Swaps |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 20 | 7411 | 6055 | 4152 | 1903 | 13885750 | 762 | 1596 | 67 |
| 21 | 8216 | 5495 | 3954 | 1541 | 5302316 | 383 | 2901 | 20 |
| 24 | 8216 | 3803 | 3460 | 343 | 254064 | 770 | 2003 | 8 |

### Who still has a clash at 19 slots?

Counts use enrollment codes and recorded number of classes. They do not identify academic year, major or degree eligibility. A change of one in a small cell can move the percentage sharply. We give the counts directly.

| Enrollment code | Classes per person | People | Gained | Lost | Still or newly affected |
| --- | --- | ---: | ---: | ---: | ---: |
| 0 | 1-3 | 206 | 0 | 0 | 0 |
| 0 | 4-5 | 7082 | 6 | 0 | 0 |
| 0 | 6-7 | 6683 | 14 | 2 | 2 |
| 0 | 8+ | 840 | 3 | 0 | 0 |

## Compute and replay

One attempt per row. Step counts include two controls, a full placement charge per generation and actual local moves, before separate balancing. The combined high-water mark adds the parent and worker peaks. All time and memory limits apply per row.

| Scope | Slots | Core | Generations | Steps | Stop | Seconds | Peak MiB | In time |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | --- |
| joint | 24 | 2938 | 29 | 1354224 | steps | 11.432 | 326.28 | yes |
| joint | 25 | 2897 | 29 | 1354224 | steps | 9.63 | 322.7 | yes |
| joint | 26 | 2802 | 29 | 1354224 | steps | 7.563 | 326.25 | yes |
| joint | 27 | 2744 | 29 | 1354224 | steps | 6.941 | 314.45 | yes |
| joint | 28 | 2607 | 15 | 639931 | clear | 4.988 | 314.04 | yes |
| joint | 29 | 2551 | 6 | 175449 | clear | 2.86 | 298.41 | yes |
| joint | 30 | 2493 | 4 | 126629 | clear | 1.989 | 297.6 | yes |
| joint | 31 | 2447 | 1 | 24272 | clear | 1.514 | 284.59 | yes |
| bracket | 15 | 2732 | 31 | 1398936 | steps | 33.26 | 275.98 | yes |
| bracket | 16 | 2686 | 31 | 1398936 | steps | 23.885 | 287.95 | yes |
| bracket | 17 | 2637 | 31 | 1398936 | steps | 19.961 | 280.95 | yes |
| bracket | 18 | 2587 | 31 | 1398936 | steps | 13.364 | 281.41 | yes |
| bracket | 19 | 2539 | 31 | 1398936 | steps | 9.86 | 280.86 | yes |
| bracket | 20 | 2497 | 1 | 13584 | clear | 2.485 | 260.81 | yes |
| bracket | 21 | 2455 | 0 | 8418 | clear | 1.214 | 249.8 | yes |
| bracket | 24 | 2324 | 0 | 8418 | clear | 0.871 | 252.04 | yes |

Use `python -m university.ithaca.cluster_results` offline. Use `python -m university.ithaca.cluster_study replay` with the original public source to rebuild both graphs, re-run the recorded cutoffs and check the fingerprints of the proposals, control choices and all outcomes. Every conflict-free row provides a separate complete assignment. No success is assembled from pieces of different runs.
