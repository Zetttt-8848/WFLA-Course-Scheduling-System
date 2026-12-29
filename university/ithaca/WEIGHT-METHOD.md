# Does a timetable need more slots than its largest clique?

A class pair conflicts if at least one recorded person attends both classes. A group without such a pair could share one abstract slot. The [earlier search](BOUNDS.md) found 24 mutually conflicting nodes across both levels and 15 in the undergraduate-coded subset. Those cliques already certify 24 and 15 as lower bounds. This [registered experiment](fractional.json) asks whether unequal weights can force a higher lower bound. It keeps the earlier results intact.

This is a projection of historical registrations. It cannot determine unmet requests or available teaching resources. The undergraduate code includes pre-baccalaureate continuing education. Each registration remains in its original scope. No graph, list of people, individual choice, class identifier or detailed vector is written.

## Why the integer calculation is sufficient

Give the selected vertices nonnegative integer weights and every other vertex weight zero. Let **W** be the sum of the weights. Suppose every independent set of vertices has total weight at most **B**. Each slot in a clash-free solution is an independent set. A solution with **t** slots therefore has W ≤ tB. The smallest allowable integer t is at least ⌈W/B⌉. A zero denominator yields no statement.

For example, on a five-cycle each neighboring pair conflicts. Put weight 500,000 on each vertex. One slot carries at most two vertices, so W = 2,500,000 and B = 1,000,000. This rules out two slots, while the largest clique has only two vertices. The regression test embeds this cycle in a larger graph. No such improvement is assumed in the university example.

## How each number is obtained

1. Recover the complete original baskets in memory and independently rebuild the incidences. Verify the prior clique and the two established intervals. One selection grows that clique by shared neighbors. The other takes high residual degrees after repeated removal below the clique threshold. Ties use the recorded dense order. Both rules use 48, 72, 96 and 144 vertices per graph.
2. [Generate independent-set constraints](weights.py) for a linear program. Start with every singleton and feasible greedy sets. Maximize the total vertex weight, subject to each known independent set weighing at most one. Use the [GLOP backend](https://developers.google.com/optimization/lp/lp_example) with [one thread](https://github.com/google/or-tools/blob/v9.15/ortools/glop/parameters.proto). Each separation converts its floating-point proposal to a common binary denominator, prices the heaviest independent set, and adds verified violated sets. A separation tolerance of one billionth only affects search. It cannot certify an integer threshold.
3. Round nonnegative proposals to millionths. Price those integers twice. The first algorithm partitions each live prefix into conflict cliques. A stable set takes at most one member from each clique. The second [rebuilds the graph from attendance](weight_check.py) and branches on including or excluding a vertex. A fresh first-fit clique cover bounds any branch that stops early.
4. A checked stable set provides a lower witness for the maximum weight of one slot. It must agree with both upper bounds. Use the larger of the two upper bounds for B. Call that maximum exact only when a checked witness attains B. The resulting slot bound must fit below a previously verified full coloring. A smaller support cannot provide an upper bound on the full number of slots.

## Fixed cutoffs and independent repeat

There are at most 320 LP solves, two million expanded nodes per separation and seven million in all master separations together. The final integer calculations have at most 1.5 million nodes each. The combined limit is ten million. The master and the two final price calculations use cumulative soft stops at 48, 64 and 86 seconds respectively. The complete checked receipt has a 90-second, 1,024 MiB limit. Acquisition, graph construction and the historical clique audit are reported separately. The run records every case in order. A started case without delivery is interrupted and cannot be silently retried.

The tests have no network dependency. They compare every one of the 1,024 five-vertex graphs under two weight vectors with exhaustive subset enumeration, including truncated searches. They challenge nonintegral weights, invalid independent sets, changed supports, false receipts and rounding boundaries.

~~~sh
python -m pytest -q university/ithaca/test_weights.py university/ithaca/test_weight_study.py
python -m university.ithaca.weight_study run --out output/ithaca-weight
python -m university.ithaca.weight_study export --out output/ithaca-weight --archive output/ithaca-weight/results.json
python -m university.ithaca.weight_study check --archive output/ithaca-weight/results.json
python -m university.ithaca.weight_study replay --archive output/ithaca-weight/results.json
~~~

Run and replay require the [public source](../provenance/cornell_enrollment/) and its pinned checksum. Use a new location for a different run. The LP search path can depend on the solver version and machine. Replay checks deterministic stops and aggregate fingerprints. It never replaces the original timing or grants credit for a missing result.
