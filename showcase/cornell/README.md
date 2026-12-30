# One fewer slot?

**Cornell · Fall 2019 registrations · Simulated equal-length slots**

A 28-slot plan separates every recorded class combination. The least disruptive way to merge two whole slots still double-books **492 people**. An independent search that moves individual classes leaves just **2** with clashes at 27 slots. Whether everyone could fit in 27 remains open.

[Download the interactive HTML](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/codex/top40-undergrad-scheduling/showcase/cornell/index.html) · [Earlier comparison of pairs and people](../ithaca.md) · [Inspect the source replay](../../university/showcase/cornell/)

Open the downloaded file in a browser. Try any of the 2,360 mergers, set a hypothetical seat limit or test the checks with a deliberately damaged copy. Every comparison works offline.

![Combining two slots in the joint 28-slot schedule. The chart shows how many people a second slot shares with the first.](merge.png)

## What if no other class can move?

Pick slots 1 and 23. Together they carry 8,334 registrations. Exactly 492 people appear in both, leaving 7,842 distinct people in the proposed slot. No registration disappears. Minimizing the number of conflicting class pairs instead picks slots 1 and 22. That reduces the pair count from 313 to 234 while raising the number of people affected to 569.

Each anonymous course basket forms a **hyperedge** linking all classes a person took. Each starting plan gives those classes distinct slots. A person with a class in each selected slot therefore contributes exactly one new collision when the slots merge. The source replay checks the count by intersecting registrant sets and independently by counting class pairs inside each basket.

| Population | Starting slots | Every possible pair | Least disruptive pair | Fewest affected | Most affected |
| --- | ---: | ---: | --- | ---: | ---: |
| Both levels | 28 | 378 | 1 + 23 | 492 | 1,601 |
| Both levels | 29 | 406 | 12 + 23 | 454 | 1,926 |
| Both levels | 30 | 435 | 21 + 25 | 422 | 1,268 |
| Both levels | 31 | 465 | 9 + 28 | 362 | 1,243 |
| Undergraduate code | 20 | 190 | 13 + 15 | 712 | 2,507 |
| Undergraduate code | 21 | 210 | 1 + 21 | 342 | 2,044 |
| Undergraduate code | 24 | 276 | 4 + 21 | 227 | 1,034 |

This follow-up calculation covers all seven clear assignments from the [cluster repair study](../../university/ithaca/CLUSTERS.md). None allows a clash-free direct merger. This statement holds when every other assignment stays fixed. In the undergraduate-code group, even the best direct merger at 20 slots affects 712 people. Reassigning individual classes at 19 slots leaves 2 affected.

## How the evidence changed

| Cumulative evidence | Both levels | Undergraduate code |
| --- | ---: | ---: |
| Initial search | 24–33 | 15–21 |
| Refinement | 24–31 | 15–21 |
| Integer weights | 24–31 | 16–21 |
| Cluster repair | 24–28 | 16–20 |

![Earlier bounds remain visible beside newer whole-assignment results and the two-person counterexample at 27 slots.](versions.png)

**Lower bounds** exclude smaller budgets. The joint graph contains a 24-class clique with all 276 pairs linked by at least one shared registrant. For the undergraduate code, integer weights on 144 classes total 15,649,875. The verified maximum weight per slot is 1,000,001. Fifteen slots fall short by 649,860 units. These weights are dimensionless.

**Upper bounds** require one complete clash-free schedule. A failed search cannot erase an earlier clear plan. An early undergraduate-code schedule used 21 slots. The separate refinement attempt at 21 slots left 294 people with clashes. The newer study achieved 20.

At 27 slots the joint repair control affected 45 people. The repair cleared 45 of them and newly affected 2 others. Both remaining clashes are in code 1 among people registered for at least eight classes. The two people affected at 19 slots in the undergraduate subset appear in the six-to-seven class group. Registration counts cannot identify individual workload, academic year or course difficulty.

## What about seats?

At 28 slots, the joint plan’s busiest slot falls from 8,002 to 5,002 registrations after balancing. The rounded average is 4,226. Capping each slot at that average leaves 1,523 excess registrations across 2 slots. Those counts describe this assignment. A different assignment might distribute the load more evenly.

![A hypothetical per-slot limit equal to the rounded average leaves two overloaded slots in the joint plan.](loads.png)

At 31 slots the earlier plan reaches the arithmetic floor of 3,817. The newer 31-slot plan peaks at 4,139. Both are clash-free. There is no evidence here that actual rooms can hold those classes.

**Campus-wide acceptance remains unverified.** Both levels include 22,051 people and 118,314 registrations. The undergraduate code covers 14,811 people and 83,024 registrations, including pre-baccalaureate continuing education. These are historical registrations. Unmet demand, eligibility, teaching permissions, real meeting lengths, travel and reservable seats remain unknown.

[Public-source review](../../university/provenance/cornell_enrollment/) · [Initial study](../../university/ithaca/RESULTS.md) · [Earlier bounds](../../university/ithaca/BOUNDS.md) · [Integer checks](../../university/ithaca/WEIGHTS.md) · [Latest trials](../../university/ithaca/CLUSTERS.md) · [Aggregate replay](../../university/showcase/cornell/replay.json)
