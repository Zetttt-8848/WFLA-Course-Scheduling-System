# Building a timetable without published positions

**Synthetic development evidence.** Each case keeps every student, request, registration rule, actual lock, qualification, room, dated appointment and physical option from its earlier version. No prior student assignments or published room, time or teacher suggestions reach the solver. The input generator removes only the optional map and scrambles offer and class order by a fixed digest. The archived canonical hashes link these reordered offers to the original records.

The first model proposes teaching positions using available staff, teaching loads, room limits, travel and mandatory co-attendance. The second model assigns complete packages including lectures, discussions and reserved seats. The constructive route needs full first-choice service at the component and seat lower bounds. If that proposal fails, the unrestricted joint solver receives the remaining budget and can replace the proposed appointments.

| N | Earlier direct | Earlier shared | Earlier with map | No map | Route | Status | Issued classes | Different options | Faculty | First choices | Violations | Dual review |
| ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 800 | 800 | 800 | 800 | 800 | constructed | OPTIMAL | 64 | 53 | 25 | 2400 | 0 | yes |
| 4000 | 3913 | 4000 | 4000 | 4000 | constructed | OPTIMAL | 320 | 250 | 121 | 12000 | 0 | yes |
| 10000 | – | 10000 | 10000 | 10000 | constructed | OPTIMAL | 800 | 583 | 301 | 30000 | 0 | yes |
| 50000 | – | – | 50000 | – | joint | UNKNOWN | – | – | – | – | – | – |

Different options counts open sections whose selected IDs differ from the earlier map. A changed ID can denote a physically equivalent choice. The original input audit uses the same timetable and roster, replacing only the document digest. All fields must agree with the transformed input audit, including each student's status. A dash indicates missing evidence. UNKNOWN leaves feasibility unresolved.

## Time and memory

All quantities except memory are in seconds. Preparation includes reconstruction and input correspondence. The delivery endpoint adds manifest creation, optimization and the first independent audit. The original-input replay is an additional check after delivery. Both audits are required for the published certificate. Earlier controls used different input order and execution windows. Single observations on a shared machine do not yield a controlled speed comparison.

| N | Preparation | Physical search | Proposal incl. enrollment | Solver | Audit | Delivery | Original audit | Peak MiB | Solver within 120 s | Within 1152 MiB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 800 | 0.167 | 0.091 | 0.348 | 0.358 | 0.208 | 0.585 | 0.176 | 96.410 | yes | yes |
| 4000 | 0.586 | 0.300 | 1.783 | 1.837 | 1.271 | 3.218 | 1.111 | 118.016 | yes | yes |
| 10000 | 1.349 | 0.945 | 4.664 | 4.794 | 3.219 | 8.249 | 2.667 | 152.105 | yes | yes |
| 50000 | 7.471 | 20.009 | 51.214 | 119.947 | 1.310 | 122.518 | 0.000 | 586.363 | yes | yes |

## Exhaustive miniature checks

The two accessibility exercises offer the same pair of rooms but differ in which room has the feature one student needs. A teaching proposal alone cannot settle that request. Both variants remain in the archive, including the proposal that requires replacement.

| Example | Complete trials | Valid | Maximum K | Proposal | Final route | Final status |
| --- | ---: | ---: | ---: | --- | --- | --- |
| safe | 32 | 8 | 3 | CERTIFIED | constructed | OPTIMAL |
| room | 48 | 8 | 3 | CERTIFIED | constructed | OPTIMAL |
| teacher | 48 | 8 | 3 | CERTIFIED | constructed | OPTIMAL |
| both | 48 | 8 | 3 | CERTIFIED | constructed | OPTIMAL |
| short | 32 | 6 | 2 | NO_FULL_GRID_CERTIFICATE | joint | OPTIMAL |
| linked | 200 | 64 | 3 | CERTIFIED | constructed | OPTIMAL |
| lock | 48 | 8 | 3 | CERTIFIED | constructed | OPTIMAL |
| reservation | 32 | 4 | 2 | PACKAGES_INFEASIBLE | joint | OPTIMAL |
| team | 32 | 8 | 3 | CERTIFIED | constructed | OPTIMAL |
| availability | 48 | 8 | 3 | CERTIFIED | constructed | OPTIMAL |
| pool | 32 | 7 | 2 | PACKAGES_INFEASIBLE | joint | OPTIMAL |
| alias | 32 | 8 | 3 | CERTIFIED | constructed | OPTIMAL |
| alternative | 48 | 18 | 3 | VARIABLE_DEMAND | joint | OPTIMAL |
| empty | 32 | 4 | 2 | INCOMPLETE_MENU | joint | OPTIMAL |
| blocked | 32 | 0 | – | INCOMPLETE_MENU | joint | INFEASIBLE |
| directed | 160 | 25 | 2 | CERTIFIED | constructed | OPTIMAL |
| access0 | 48 | 12 | 3 | CERTIFIED | constructed | OPTIMAL |
| access1 | 48 | 12 | 3 | PACKAGES_INFEASIBLE | joint | OPTIMAL |

[Protocol](new-offerings-protocol.json) · [Records](new-offerings-results.json) · [Earlier cases](FRESH.md)

```sh
python -m university.coordination.new_offerings_study verify
python -m university.coordination.new_offerings_study run --out tmp/dec27/coordination/new-offers
python -m university.coordination.new_offerings_study export --out tmp/dec27/coordination/new-offers --archive tmp/dec27/coordination/offers.json --table tmp/dec27/coordination/offers.md
python -m university.coordination.new_offerings_study verify --archive tmp/dec27/coordination/offers.json --table tmp/dec27/coordination/offers.md
```
