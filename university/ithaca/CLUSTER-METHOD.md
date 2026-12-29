# From conflicting pairs to people with a conflict

Imagine a single large lecture colliding with another class attended by the same 150 people. It contributes one conflicting pair of classes. If 149 people have no other conflict, clearing that pair can help 149 people. Clearing two other pairs with one person each may help only two. We therefore preserve three distinct counts throughout the [registered study](clusters.json).

- A person with two clashes counts once toward the primary outcome.
- A person in three classes in one slot contributes three shared pair occurrences.
- The same conflicting pair of classes contributes one edge across all people.

The graph comes from [Fall 2019 historical registrations](../provenance/cornell_enrollment/). The second scope retains the undergraduate code, including pre-baccalaureate continuing education. One abstract slot is assigned to each observed node. The data do not contain all original requests, teaching permissions, weekly meetings or reservable rooms. Neither scope can establish university-wide feasibility. Raw records, graph edges, individual changes and class-specific slot labels stay in process memory.

## The comparison

[Earlier schedules](BOUNDS.md) and [integer weights](WEIGHTS.md) establish context. The new trial keeps every case, even the 15-slot undergraduate projection that the integer calculation already excludes. Each case is a separate assignment of all registered nodes in that scope. No prior timetable, pinned clique or candidate from another budget enters the search.

1. Build two complete assignments. The first repeatedly selects the most constrained remaining node, with degree and index breaking ties. Use its lowest free label. If none is free, minimize shared-person conflicts, then occupancy and label. The second follows decreasing degree and the same weighted conflict, occupancy and label order.
2. [Recount outcomes](audit.py) directly from every basket. Compare the two controls first by people affected, then shared pair occurrences, conflicting edges, peak simultaneous registrations and the sum of squared simultaneous registrations. Keep the better, favoring the saturation proposal on ties. Count every subsequent gain and loss relative to that same complete control.
3. Recursively remove vertices with fewer remaining neighbors than slots. They can always be placed again in reverse order. A local [JavaScript worker](cluster.js) builds its own graph and keeps the full set of common basket positions for each edge. During a move, changing the number of clashes in one basket from zero to positive or back is the only way to change the affected-person count.
4. Explore the core with seeded degree and saturation orders and a partition crossover inspired by [Galinier and Hao (1999)](https://leria-info.univ-angers.fr/~jinkao.hao/papers/JOCO99.pdf). Alternate between two parents, taking an unused large color group and leaving any conflicting members for the completion step. A tabu walk can leave a local minimum. Its local cost cycles between unweighted, capped and full pair multiplicities. Each generation retains the best three conflict counts encountered in lexicographic order. Return removed nodes to the least occupied eligible slot. Check all five metrics on the complete proposal before allowing it to replace the incumbent.
5. [Independently audit](cluster_study.py) the returned labels against every registration, the earlier clique and the full control. Only a clear result can enter the balancing routine. Recheck every affected person and all load totals after balancing. Early interruption, a residual collision or missing delivery cannot be used as a coloring certificate.

## Budgets and reproducibility

One seeded worker per case. The two full controls cost two steps per vertex. Each generation costs an additional step per vertex for its seed plus extension, even when a seed is already available. Each tabu recoloring costs another step. The cap is 1,500,000 steps and 160 generations. Balancing reserves up to 180,000 steps before the walk and can then use unspent steps. Each sweep is charged up to the number of vertices plus two, even if it makes fewer moves.

The worker uses an in-memory pipe with dense positions. It returns just one complete proposal plus aggregate counters. Its [peak resident memory](https://nodejs.org/docs/latest-v24.x/api/process.html#processresourceusage) in KiB is divided by 1,024 and added to the parent high-water mark. The total limit is 1,024 MiB. The clock allows 180 seconds including transfers, validation and receipt serialization. The parent reserves time for final checking, with soft stops around 156 seconds for search and 174 for balancing. Download and common graph preparation are reported separately. The worker checks the clock every 256 moves and at generation boundaries. A replay uses the recorded stops and compares every deterministic decision. It cannot replace a measured time or an interrupted row.

Use the project Python environment and Node.js on the same host. The initial implementation was tested with Node.js 24.19.0. The offline tests compare all five-vertex graphs, including repeated conflict counts, with direct enumeration and exercise the signed bit mask through 31 slots. Running and replaying require the checksum-pinned source. Interrupted runs keep their original checkpoint folder.

~~~sh
python -m pytest -q university/ithaca/test_clusters.py
python -m university.ithaca.cluster_study run --out output/cluster-trial
python -m university.ithaca.cluster_study export --out output/cluster-trial --archive output/cluster-trial/results.json
python -m university.ithaca.cluster_study check --archive output/cluster-trial/results.json
python -m university.ithaca.cluster_study replay --archive output/cluster-trial/results.json
~~~
