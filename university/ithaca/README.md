# What is lost by counting class clashes instead of people?

[Read the complete paired results](RESULTS.md) · [Inspect the measurements](evidence.json) · [Check the gains and losses](paired.json)

This experiment tests a deliberately narrow projection of [Cornell's de-identified 2019 enrollment archive](../provenance/cornell_enrollment/). The [registered design](protocol.json) retains all 118,314 enrollment links across levels. One abstract slot is assigned to each of 6,072 nodes. All 22,051 recorded people keep their exact combination of classes. A person's basket is clear in this model if its classes have distinct slots. A basket of three classes placed together hurts one person and creates three colliding pairs.

**This is a simulation using public registration evidence.** The original times are unknown. Slots have neither dates nor room capacities. The data omit unsuccessful requests, drops before extraction, allowed alternatives, faculty, permissions, travel and meeting frequencies. In particular a slot count cannot be read as the number of periods in the [public weekly schedule](../provenance/cornell_clocks/). No record linkage between those two sources is attempted. All formal acceptance fields are null.

## Scope and decision order

1. Build an edge for every two classes with at least one common student. Each edge weight is the number of people in both classes. A singleton stays. The primary graph includes every stored enrollment. A second projection keeps bracket 0 only. It includes pre-baccalaureate continuing education. Dense internal order follows first appearance in the full file, then restricts to surviving nodes.
2. Find two cliques by trying every seed. Within each candidate intersect the remaining neighbor sets, taking the earliest member by descending degree or enrollment. Break remaining ties by internal order. Every pair in a certified clique must share a student. A clique of size d requires at least d distinct slots for full separation.
3. Give conflict-free upper witnesses by first available color in source order, decreasing degree, reverse minimum-degree removal and decreasing saturation. Dynamic saturation counts distinct colors on neighbors. Ties prefer higher original degree and then internal order. No optimum claim is permitted without a matching lower bound.
4. For each of ten slot limits, visit classes in descending degree. Minimize new weighted overlaps, then occupancy of the destination measured in registrations, then slot number. Reconstruct this same start for both improvement methods, including its own audit inside the method clock.
5. Try moving each class to every slot. Compare weighted clashes then affected people, or the opposite. Next prefer lower peak enrollment and then the sum of squared slot occupancies. For a class of a fixed positive size, a smaller destination load cannot raise the peak and strictly reduces the sum of squares after removing that class. Keep the old slot on an exact tie, otherwise choose the smallest winning index. Only strict changes are made. Reverse the visit order on alternating sweeps. Stop after a sweep without an improvement or 16 sweeps.

A trace records every sweep. A single-class local optimum gives no certificate of global optimality. Improvements for some people can mean new clashes for others. The paired replay contrasts each objective against greedy, the two objectives with one another, and the joint versus restricted projections for exactly the same bracket-0 people. No comparison selects a replacement winner.

## Verification and lower bounds

[The auditor](audit.py) rebuilds the entire graph from the input, checks every student, section audience and edge, and counts clashes two ways. It sums collisions inside each basket and separately sums weights of colliding edges. The counts must match. The slot occupancies also sum to the retained registrations. No graph thresholding, filtering of difficult cases or imputation of missing clocks is allowed.

For n objects placed into t slots let n = qt + r, with 0 ≤ r < t. At least **t · q(q−1)/2 + qr** pairs share a slot. Moving an object from a slot with two or more objects above the smaller slot's load reduces the count, so the minimum occurs when sizes differ by at most one.

- Apply that bound to each person's basket and sum the results for a weighted lower bound. Every person with more than t classes must have a clash.
- Apply the same formula to a verified clique. At least this many distinct edges collide. The sum of that many lightest edge weights is a lower bound on weighted clashes.
- A clique of size d needs at least d − t vertex deletions to leave no duplicate colors. Removing all but one of each affected person's m clique classes suffices. Each person can therefore explain at most max(0, m − 1) deletions. Give every forced long basket full credit, then count the fewest additional contributors using the largest remaining capacities first.
- Independently use m(m − 1)/2 as a person's greatest contribution to colliding clique edge weight. Pay the same optimistic credit to all forced people before counting extra contributors. Both relaxations may reuse the same person. Take the maximum of their bounds.

## Reproduction and privacy

Only aggregate counts, cohort comparisons, code and input checksums, hashes of complete witnesses, timings and process peaks are written. The public file is verified in memory against its byte count and SHA-256. Do not cache or reconstruct any anonymous identity, membership or timetable. The source is [Weeden and Cornwell, Fall 2019](https://doi.org/10.17605/OSF.IO/GPJBY). Scope, category definitions and the two-person-pair discrepancy are recorded in [the source audit](../provenance/cornell_enrollment/README.md).

Run the tests without network access. The run and independent replay each download the single pinned file. Use a new folder for a separate replication. If interrupted, use the same run directory. A recorded start without a result remains unscored. Each method uses one worker and at most 120 seconds through audit and serialization, against a 1,024 MiB process peak including earlier activity. Download, parsing and the two graph constructions are reported separately. Archive checks do not replace timings.

~~~sh
python -m pytest -q university/ithaca
python -m university.ithaca.study run --out output/ithaca/reproduction
python -m university.ithaca.study export --out output/ithaca/reproduction --archive output/ithaca/observations.json
python -m university.ithaca.study check --archive output/ithaca/observations.json
python -m university.ithaca.study replay --archive output/ithaca/observations.json --paired output/ithaca/paired.json
~~~
