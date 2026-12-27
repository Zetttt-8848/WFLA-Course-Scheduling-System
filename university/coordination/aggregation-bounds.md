# Prospective bound and fallback rule for aggregation 2

The initial award and incident priorities still come from the pooled model. First pin the earlier proved optima, including K. Every axis that assigns each person exactly one membership gives a disjoint partition. For any such partition with group sizes n, individual ceilings h and lower limits l, sum(K_g) = K, 0 ≤ K_g ≤ h and K_g ≥ l.

1. Let S be the existing exact coverage grid. An upper bound F on the worst floor is the greatest integer with ceil(F n / S) ≤ h in every group and sum(ceil(F n / S)) ≤ K on each partition.
2. With t = min(h, ceil(.95 n)), a lower bound D on the scaled largest gap at F is the least integer with sum(max(ceil(F n / S), t − floor(D n / S))) ≤ K on each partition.
3. A lower bound G on the sum of positive gaps is the sum across partitions of max(0, sum(t) − K). Extra overlapping or non-covering axes add a lower bound of zero. Equality on a partition requires all K_g ≤ t if sum(t) ≥ K or all K_g ≥ t if sum(t) ≤ K. Equality requires each non-partition gap to be zero.

Try to attain F, D and G simultaneously before optimizing the number below the original target. Use one third of remaining search time for the first conditional search, unless an earlier stage has already expired. A feasible witness proves the three bounds tight. Preserve that witness if the next goal remains unproved. If these targets are incompatible or no conditional witness is found, revert to the original pooled objectives in the residual budget. A disabled aggregation path uses those objectives directly. No target is redefined by failure.

Every type retains the original educational graph, size and global membership labels for every cell. Only the single primary-major name is factored out. Sum the multiplicities of the enumerated local profiles to the type count. Match their totals to all original instructional flows. Expand the selected patterns to the original major IDs, replay the integral flows and use the independent raw timetable auditor.
