# Cornell · When is an extra slot enough?

On the **joint graph**, the best checked interval for the minimum slot count moves from 24–33 to **24–31**. On the **undergraduate-coded group** alone it stays at **15–21**. Each lower endpoint is witnessed by a clique of mutually conflicting classes. Each upper endpoint is backed by one complete assignment with a fresh registration-by-registration audit. Failed attempts below that number leave a gap.

本研究把每个登记节点放进一个等长时段。联合图保留两档登记，第二张图仅含本科编码档，也包括学士前继续教育。各次重排保留相应范围内的全部人员及登记关系。没有真实选课请求、课程完整时长、师资、场地或转场信息，因此表内人数与峰值不能用作校级 95% 验收或教室需求。

[First 72 measurements](RESULTS.md) · [Second registration](resolution.json) · [Algorithms](RESOLUTION.md) · [Aggregate evidence](refinement.json) · [Historical coverage](../provenance/cornell_enrollment/)

### Fewer conflicting pairs can hurt more people

At 21 slots on the smaller graph, the search reduces the number of conflicting class pairs from 53 to 47. The number of people with a clash rises from 78 to 294. Of the same people, 32 regain a clear basket and 248 lose one. Different pairs have different numbers of registrants. A separate saturation ordering in the first grid already separated everybody using 21 slots. That verified result stands. The new search fails to recover it even at 24. A schedule with unresolved clashes is a diagnostic, never a proposed timetable.

The first grid uses an older search with a different objective. A dash in its comparison column means there was no people-first run at that exact fixed budget. Free colorings are listed separately in [the original report](RESULTS.md).

## Joint enrollment graph

22,051 people · 6,072 class nodes · 118,314 registrations · 152,811 shared-student class pairs.

The 24-class clique has 276 checked edges. The bounded search expanded 405 branches in 0.739 seconds. Run status is **exhausted**.

The unweighted search tries to separate conflicting class pairs. Gains and losses are paired against the starting proposal at that same budget. A person with several clashes counts once in the affected column. Weighted pairs count every simultaneous pair for each person. The first grid column reports affected people under its people-first rule where available. There is no pairing of individuals across experiments.

| Slots | Initial clashes | Final clashes | People affected | Weighted pairs | Gained | Lost | First grid | Moves | Stop | s | On time |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| 24 | 63 | 27 | 118 | 136 | 141 | 55 | 340 | 50,000 | moves | 31.329 | yes |
| 25 | 64 | 14 | 117 | 132 | 163 | 52 | — | 50,000 | moves | 22.778 | yes |
| 26 | 62 | 9 | 69 | 75 | 111 | 43 | — | 50,000 | moves | 17.478 | yes |
| 27 | 64 | 10 | 17 | 19 | 154 | 3 | — | 50,000 | moves | 16.921 | yes |
| 28 | 37 | 5 | 48 | 49 | 98 | 28 | 119 | 50,000 | moves | 11.620 | yes |
| 29 | 30 | 2 | 8 | 8 | 102 | 8 | — | 50,000 | moves | 8.953 | yes |
| 30 | 17 | 1 | 7 | 7 | 61 | 3 | — | 50,000 | moves | 8.010 | yes |
| 31 | 4 | 0 | 0 | 0 | 8 | 0 | — | 867 | clear | 1.750 | yes |
| 32 | 5 | 0 | 0 | 0 | 22 | 0 | 32 | 686 | clear | 1.903 | yes |
| 33 | 10 | 0 | 0 | 0 | 37 | 0 | — | 1,059 | clear | 1.952 | yes |
| 36 | 0 | 0 | 0 | 0 | 0 | 0 | 15 | 0 | clear | 1.645 | yes |
| 40 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | clear | 1.626 | yes |
| 48 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | clear | 2.197 | yes |

### Peak simultaneous registrations in the clear projections

Slots are interchangeable. The load is the number of registrations in one slot. A proper coloring ensures that each person contributes at most one to a slot. The number of concurrent classes is shown independently. Balancing registrations alone can increase demand for many small rooms. A zero gap against the arithmetic floor establishes the lowest possible peak for this projection. Only a zero squared gap proves even spacing to within one registration per slot.

| Slots | Before balance | Final peak | Peak floor | Peak gap | Squared gap | Concurrent classes, max | Moves | Swaps | Stop |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 31 | 3,861 | 3,817 | 3,817 | 0 | 0 | 233 | 64 | 0 | balanced |
| 32 | 3,740 | 3,698 | 3,698 | 0 | 0 | 225 | 69 | 0 | balanced |
| 33 | 3,612 | 3,586 | 3,586 | 0 | 0 | 231 | 40 | 0 | balanced |
| 36 | 3,337 | 3,287 | 3,287 | 0 | 0 | 207 | 101 | 0 | balanced |
| 40 | 2,980 | 2,958 | 2,958 | 0 | 0 | 182 | 71 | 0 | balanced |
| 48 | 2,494 | 2,465 | 2,465 | 0 | 0 | 159 | 174 | 0 | balanced |

## Undergraduate-coded group

14,811 people · 4,209 class nodes · 83,024 registrations · 120,573 shared-student class pairs.

The 15-class clique has 105 checked edges. The bounded search expanded 694 branches in 0.561 seconds. Run status is **exhausted**.

The unweighted search tries to separate conflicting class pairs. Gains and losses are paired against the starting proposal at that same budget. A person with several clashes counts once in the affected column. Weighted pairs count every simultaneous pair for each person. The first grid column reports affected people under its people-first rule where available. There is no pairing of individuals across experiments.

| Slots | Initial clashes | Final clashes | People affected | Weighted pairs | Gained | Lost | First grid | Moves | Stop | s | On time |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| 15 | 1,233 | 584 | 2,234 | 2,860 | 1,578 | 1,363 | — | 22,912 | wall | 108.487 | yes |
| 16 | 1,035 | 293 | 1,278 | 1,736 | 1,650 | 670 | 1,317 | 31,104 | wall | 108.471 | yes |
| 17 | 926 | 149 | 637 | 645 | 1,814 | 492 | — | 50,000 | moves | 90.091 | yes |
| 18 | 570 | 188 | 878 | 1,330 | 911 | 632 | — | 49,280 | wall | 108.357 | yes |
| 19 | 110 | 72 | 408 | 410 | 119 | 338 | — | 50,000 | moves | 43.291 | yes |
| 20 | 126 | 72 | 411 | 415 | 119 | 340 | 474 | 50,000 | moves | 48.806 | yes |
| 21 | 53 | 47 | 294 | 295 | 32 | 248 | — | 50,000 | moves | 32.083 | yes |
| 24 | 11 | 10 | 26 | 26 | 4 | 2 | 211 | 50,000 | moves | 11.411 | yes |
| 28 | 0 | 0 | 0 | 0 | 0 | 0 | 68 | 0 | clear | 1.140 | yes |
| 32 | 0 | 0 | 0 | 0 | 0 | 0 | 16 | 0 | clear | 1.049 | yes |
| 36 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | clear | 1.027 | yes |
| 40 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | clear | 1.058 | yes |
| 48 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | clear | 1.220 | yes |

### Peak simultaneous registrations in the clear projections

Slots are interchangeable. The load is the number of registrations in one slot. A proper coloring ensures that each person contributes at most one to a slot. The number of concurrent classes is shown independently. Balancing registrations alone can increase demand for many small rooms. A zero gap against the arithmetic floor establishes the lowest possible peak for this projection. Only a zero squared gap proves even spacing to within one registration per slot.

| Slots | Before balance | Final peak | Peak floor | Peak gap | Squared gap | Concurrent classes, max | Moves | Swaps | Stop |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 28 | 2,970 | 2,966 | 2,966 | 0 | 0 | 184 | 7 | 0 | balanced |
| 32 | 2,608 | 2,595 | 2,595 | 0 | 0 | 155 | 30 | 0 | balanced |
| 36 | 2,317 | 2,307 | 2,307 | 0 | 0 | 141 | 38 | 0 | balanced |
| 40 | 2,087 | 2,076 | 2,076 | 0 | 0 | 133 | 32 | 0 | balanced |
| 48 | 1,750 | 1,730 | 1,730 | 0 | 0 | 110 | 58 | 0 | balanced |

## Verification

28 of 28 attempts were delivered within the prescribed 120 seconds and 1,024 MiB. The observed process high-water mark was 144.34 MiB. A stop marked wall records the last completed iteration before reserving time for delivery. A move limit or wall stop does not prove infeasibility. The clock includes final checks, with data acquisition and common graph preparation listed separately in the archive.

Use `python -m university.ithaca.second` to verify both aggregate releases and this report. Use `python -m university.ithaca.resolve replay` for a fresh reconstruction from the public source. It verifies each clique and assignment individually and matches delivery receipts without replacing the original wall times. Different hosts can reach different stopping steps.
