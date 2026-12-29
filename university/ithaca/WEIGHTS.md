# Cornell · Why fifteen slots cannot work in one historical projection

For the 14,811 people in the undergraduate-coded subset of the Fall 2019 records, any clash-free assignment of the 4,209 observed class nodes to equal slots needs **at least 16 slots**. The best verified interval in this experiment is **16–21**, up from 15–21. With both enrollment levels together (22,051 people and 6,072 nodes), the interval stays at **24–31**.

A node receives exactly one abstract slot. Keeping all recorded class combinations intact is the sole scheduling constraint here. The undergraduate code includes pre-baccalaureate continuing education. Real meeting patterns, unserved requests, room and instructor availability, travel and eligibility are outside this model. No whole-school success rate can be computed from these results.

[Source and coverage](../provenance/cornell_enrollment/) · [Earlier assignments](BOUNDS.md) · [Method](WEIGHT-METHOD.md) · [Preregistration](fractional.json) · [Aggregate records](weight-results.json)

## What changed

With weights on 144 nodes, the first selection gives a total of **15,649,875**. Two separate searches verify that any slot can hold at most **1,000,001**. Fifteen slots would hold at most **15,000,015**, leaving 649,860 units of weight unplaced. The other selection independently clears the same threshold with 15,407,015 total units. Every node outside the selection has weight zero. This argument still applies to the complete graph. The weights are dimensionless and say nothing about class capacity or the number of people left without seats.

## All registered attempts

Each row starts from the original graph. The integer lower bound is the ceiling of total weight W divided by B, the upper bound on the weight of one slot. A weak row leaves the previous lower bound in force. The upper endpoints come from previously audited complete assignments.

| Scope | Selection | Nodes | W | B | Lower bound | Increase | LP rounds | End of LP search | Seconds |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| Both | anchored | 48 | 24,000,000 | 1,000,000 | 24 | 0 | 5 | no found violation | 0.177 |
| Both | anchored | 72 | 24,000,000 | 1,000,000 | 24 | 0 | 6 | no found violation | 0.221 |
| Both | anchored | 96 | 24,000,000 | 1,000,000 | 24 | 0 | 11 | no found violation | 0.347 |
| Both | anchored | 144 | 24,000,000 | 1,000,000 | 24 | 0 | 23 | no found violation | 1.905 |
| Both | core | 48 | 12,000,000 | 1,000,000 | 12 | 0 | 8 | no found violation | 0.103 |
| Both | core | 72 | 14,000,000 | 1,000,000 | 14 | 0 | 9 | no found violation | 0.157 |
| Both | core | 96 | 14,187,500 | 1,000,000 | 15 | 0 | 54 | no found violation | 1.217 |
| Both | core | 144 | 15,311,919 | 1,126,473 | 14 | 0 | 48 | master unresolved | 9.867 |
| Undergraduate code | anchored | 48 | 15,000,000 | 1,000,000 | 15 | 0 | 5 | no found violation | 0.117 |
| Undergraduate code | anchored | 72 | 15,000,000 | 1,000,000 | 15 | 0 | 11 | no found violation | 0.176 |
| Undergraduate code | anchored | 96 | 15,000,000 | 1,000,000 | 15 | 0 | 24 | no found violation | 0.427 |
| Undergraduate code | anchored | 144 | 15,649,875 | 1,000,001 | 16 | 1 | 149 | no found violation | 16.330 |
| Undergraduate code | core | 48 | 13,000,000 | 1,000,000 | 13 | 0 | 8 | no found violation | 0.085 |
| Undergraduate code | core | 72 | 14,000,000 | 1,000,000 | 14 | 0 | 12 | no found violation | 0.128 |
| Undergraduate code | core | 96 | 14,235,298 | 1,000,002 | 15 | 0 | 44 | no found violation | 0.795 |
| Undergraduate code | core | 144 | 15,407,015 | 1,000,001 | 16 | 1 | 85 | no found violation | 11.698 |

## What the two audits certify

The linear program on the 144-node core for both levels stopped unresolved. Its last weights were checked anyway and supplied only 14, below the existing 24. Both exact integer searches agreed on B in all 16 rows, including that case. Agreement concerns the maximum weight of a single slot for the chosen weights. It does not establish the best possible weights or the minimum number of slots.

All 16 runs finished within 90 seconds each. Peak memory reached 139.26 MiB under a 1,024 MiB limit. Timings include the second integer calculation. The archive logs shared source retrieval, graph reconstruction and prior clique verification separately.

Run `python -m university.ithaca.weight_results` to verify the archive and report offline. Run `python -m university.ithaca.weight_study replay` to rebuild from the checksum-pinned public file and check the fingerprints of both integer calculations. Detailed weights and individual registrations remain in process memory.
