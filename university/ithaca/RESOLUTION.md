# Can the slot interval be narrowed?

This [second development experiment](resolution.json) follows [the first grid](RESULTS.md) on the same anonymous enrollment file. Keeping that evidence matters. A 40-slot single-class search left a clash even though a separate 33-slot coloring was clear, and the strongest verified lower bound for the joint graph was 24. In the smaller bracket the corresponding interval was 15–21. Both are problems about abstract equal slots. There is no timetable with actual rooms, times or teachers here.

## Stronger bounds and witnesses

[The clique search](dense.py) first computes the two greedy certificates again. A clique larger than the incumbent d must survive pruning vertices with fewer than d remaining neighbors. Branches add a vertex and intersect with its neighbors. A greedy coloring divides the candidates into independent sets. A clique can use at most one member per set. In reverse order this bounds each remaining prefix. The implementation stops after at most 3,000,000 branch expansions. A cutoff does not prove maximality. The reported lower bound rests only on the directly rechecked pairwise edges.

[The fixed-budget search](fixed.py) attempts each palette separately. Distinct fixed colors on a clique break the symmetry of color names. We temporarily peel nonfixed vertices of degree below the budget. On reinsertion in reverse order they always have a free color. No class or enrollment is removed from a candidate delivery. On the remaining subgraph we give priority to the largest count of distinct neighbor colors, then residual degree, enrollment and first appearance. Pick the color with fewest conflicts and least occupancy there, breaking ties by color number.

When clashes remain, a single deterministic tabu search moves a conflicted, nonfixed class at a time for up to 50,000 steps. The objective is the number of colliding edges. A temporary ban on a return move can be overridden by a new best solution. Admissible ties follow the seeded random stream. The best visited assignment within that individual run is retained. The unweighted criterion can hurt some students and the full personal and weighted checks remain mandatory. No other trial's assignments enter the search.

[Active load balancing](balance.py) starts only after a clean solution. With slot loads A > B, a move of load x reduces squared load by 2x(A−B−x) when 0 < x < A−B. The same identity holds when two classes are exchanged and x is their size difference. An exchange can free its partner's destination. Every other neighbor must remain separated. The routine visits classes in descending size, tries a two-class exchange when no single move improves the objective, and stops at equalized loads, a local stop or 512 sweeps.

The peak lower bound is the larger of the largest class and the ceiling of registrations divided by slots. Distribution of n = qk + r registrations across k slots has a squared-load minimum of (k−r)q² + r(q+1)² when class and conflict restrictions are ignored. Both are relaxations. A valid assignment meeting either proves that objective for this projection. A certified clique and a coloring using the same number of colors prove the minimum slot count, without needing a claim about exhaustive clique search.

## Reproduce locally

The two graphs and both registration revisions are checked before scoring. The same [independent auditor](audit.py) measures initial, repaired and final assignments including everybody, separately reconstructs edge weights and tests the clique. Only complete-assignment fingerprints, per-slot totals, anonymous counts and timings are released. There is no membership table or schedule lookup.

~~~sh
python -m pytest -q university/ithaca/test_resolve.py
python -m university.ithaca.resolve run --out output/ithaca/refinement
python -m university.ithaca.resolve export --out output/ithaca/refinement --archive output/ithaca/replication.json
python -m university.ithaca.resolve replay --archive output/ithaca/replication.json
~~~

Never reuse a checkpoint folder for a new study. To resume an interrupted one, use the original folder. The program writes a start marker first and treats an unfinished marked trial as unscored. Time and process memory are checked for each of 28 declared steps. For each 120-second clock the search reserves the last 12 seconds for reconstruction and delivery. A late result stays visible. The unmodified first study and original program requirements remain independent.
