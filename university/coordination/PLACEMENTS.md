# Multiple rooms, instructors and linked courses

**All inputs are synthetic or public simulations.** No row is a formal acceptance result. The two methods receive the same input and resources. Each cell showing A / B compares separate academic options (A) with shared academic options (B). A lecture, linked discussion and other required courses must fit simultaneously. Instructor qualifications, room availability, travel and reserved seats remain independent hard constraints.

## Dated synthetic systems

Each block contains 400 students in eight programs. Core and elective cohorts cross different program boundaries. One standby instructor and one relief hall are shared across blocks. An incident removes one or two occupied instructor and hall pairs midway through the four-week term. An intact student keeps the full registration. The paired time values below are solver seconds only.

| N | Withdrawals | Sections | Physical options | Student options A / B | Flow arcs A / B | Complete A / B | Seconds A / B | Search A / B |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 800 | 0 | 64 | 388 | 372 / 96 | 2,512 / 352 | 800 / 800 | 7.06 / 0.88 | OPTIMAL / OPTIMAL |
| 800 | 1 | 64 | 388 | 66 / 64 | 244 / 228 | 800 / 800 | 0.66 / 0.51 | OPTIMAL / OPTIMAL |
| 800 | 2 | 64 | 388 | 68 / 64 | 296 / 264 | 650 / 650 | 1.02 / 0.80 | OPTIMAL / OPTIMAL |
| 4,000 | 0 | 320 | 1,940 | 1,860 / 480 | 12,560 / 1,760 | 3,913 / 4,000 | 119.86 / 13.02 | FEASIBLE / OPTIMAL |
| 4,000 | 1 | 320 | 1,940 | 322 / 320 | 1,012 / 996 | 4,000 / 4,000 | 2.38 / 2.96 | OPTIMAL / OPTIMAL |
| 4,000 | 2 | 320 | 1,940 | 324 / 320 | 1,064 / 1,032 | 3,850 / 3,850 | 2.58 / 3.24 | OPTIMAL / OPTIMAL |
| 10,000 | 0 | 800 | 4,850 | 4,650 / 1,200 | 31,400 / 4,400 | — / 10,000 | 119.83 / 119.78 | UNKNOWN / FEASIBLE |
| 10,000 | 1 | 800 | 4,850 | 802 / 800 | 2,452 / 2,436 | 10,000 / 10,000 | 5.76 / 5.12 | OPTIMAL / OPTIMAL |
| 10,000 | 2 | 800 | 4,850 | 804 / 800 | 2,504 / 2,472 | 9,850 / 9,850 | 7.45 / 6.22 | OPTIMAL / OPTIMAL |
| 50,000 | 0 | 4,000 | 24,250 | 23,250 / 6,000 | — / 22,000 | — / — | 45.93 / 119.93 | UNKNOWN / UNKNOWN |
| 50,000 | 1 | 4,000 | 24,250 | 4,002 / 4,000 | 12,052 / 12,036 | 50,000 / 50,000 | 67.52 / 58.30 | OPTIMAL / OPTIMAL |
| 50,000 | 2 | 4,000 | 24,250 | 4,004 / 4,000 | 12,104 / 12,072 | 49,850 / 49,850 | 59.61 / 69.83 | OPTIMAL / OPTIMAL |

### Emergency delivery

The 20-second service test includes incident reconstruction, search, independent audit and effect accounting. An offline witness can arrive late. The last column also checks losses from the intact cohort, the 95% total and affected thresholds, memory and the 20% section-edit cap.

| N | Withdrawals | Affected | Recovered offline A / B | By deadline A / B | Edits A / B | Total seconds A / B | Joint local test A / B |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 800 | 1 | 150 | 150 / 150 | 150 / 150 | 2 / 2 | 1.87 / 1.87 | yes / yes |
| 800 | 2 | 300 | 150 / 150 | 150 / 150 | 4 / 4 | 2.34 / 1.96 | no / no |
| 4,000 | 1 | 150 | 150 / 150 | 150 / 150 | 2 / 2 | 10.12 / 10.21 | yes / yes |
| 4,000 | 2 | 300 | 150 / 150 | 150 / 150 | 4 / 4 | 9.93 / 10.52 | no / no |
| 10,000 | 1 | 150 | 150 / 150 | 0 / 0 | 2 / 2 | 25.84 / 25.65 | no / no |
| 10,000 | 2 | 300 | 150 / 150 | 0 / 0 | 4 / 4 | 31.05 / 28.32 | no / no |
| 50,000 | 1 | 150 | 150 / 150 | 0 / 0 | 2 / 2 | 382.99 / 359.21 | no / no |
| 50,000 | 2 | 300 | 150 / 150 | 0 / 0 | 4 / 4 | 356.72 / 396.55 | no / no |

## Published reference exercises

Nine UW–Madison FIG cases use the existing shared room roster and conditional reserve rules. Thirty USC ISE panels use the earlier zero-increment room menu, printed timing and assumed linked lecture–discussion authorizations. Each is a selected program exercise with a synthetic student ledger. Separate rows can share students or course sources. Their totals must never be combined. Staff assignments, incumbent packages and teaching times are protected. Existing adjacent walks cannot increase.

| Registered case | N | Prior K | Physical options | Student options A / B | Complete A / B | Room changes A / B | Seconds A / B | Search A / B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| fig-reference | 1,320 | 840 | 787 | 607 / 543 | 880 / 880 | 2 / 2 | 3.33 / 3.11 | OPTIMAL / OPTIMAL |
| fig-smaller | 990 | 630 | 787 | 607 / 543 | 660 / 660 | 2 / 2 | 3.16 / 3.11 | OPTIMAL / OPTIMAL |
| fig-overflow | 1,650 | 840 | 787 | 607 / 543 | 880 / 880 | 2 / 2 | 3.99 / 4.06 | OPTIMAL / OPTIMAL |
| fig-no-walk | 1,320 | 880 | 501 | 441 / 441 | 880 / 880 | 0 / 0 | 1.85 / 1.85 | OPTIMAL / OPTIMAL |
| fig-walk-ten | 1,320 | 860 | 758 | 578 / 530 | 880 / 880 | 1 / 1 | 2.50 / 2.93 | OPTIMAL / OPTIMAL |
| fig-walk-twenty | 1,320 | 560 | 1,901 | 1,601 / 1,050 | 820 / 820 | 20 / 20 | 19.87 / 15.99 | FEASIBLE / OPTIMAL |
| fig-walk-heavy | 1,320 | 540 | 2,022 | 1,722 / 1,107 | 820 / 820 | 22 / 22 | 19.97 / 17.28 | FEASIBLE / OPTIMAL |
| fig-option-requests | 1,320 | 840 | 787 | 607 / 543 | 880 / 880 | 2 / 2 | 2.89 / 2.63 | OPTIMAL / OPTIMAL |
| fig-constant-intensity | 1,320 | 840 | 787 | 607 / 543 | 880 / 880 | 2 / 2 | 3.30 / 2.89 | OPTIMAL / OPTIMAL |
| ise-20-minutes-0-none-room-0 | 20 | 0 | 115 | 31 / 31 | 0 / 0 | 0 / 0 | 0.19 / 0.19 | OPTIMAL / OPTIMAL |
| ise-20-minutes-0-shared-room-0 | 184 | 164 | 115 | 31 / 31 | 164 / 164 | 0 / 0 | 0.28 / 0.28 | OPTIMAL / OPTIMAL |
| ise-20-minutes-10-none-room-0 | 20 | 0 | 115 | 31 / 31 | 0 / 0 | 0 / 0 | 0.18 / 0.18 | OPTIMAL / OPTIMAL |
| ise-20-minutes-10-shared-room-0 | 184 | 164 | 115 | 31 / 31 | 164 / 164 | 0 / 0 | 0.27 / 0.21 | OPTIMAL / OPTIMAL |
| ise-20-minutes-15-none-room-0 | 20 | 0 | 115 | 31 / 31 | 0 / 0 | 0 / 0 | 0.18 / 0.19 | OPTIMAL / OPTIMAL |
| ise-20-minutes-15-shared-room-0 | 184 | 164 | 115 | 31 / 31 | 164 / 164 | 0 / 0 | 0.26 / 0.26 | OPTIMAL / OPTIMAL |
| ise-38-minutes-0-none-room-0 | 38 | 0 | 115 | 31 / 31 | 0 / 0 | 0 / 0 | 0.19 / 0.19 | OPTIMAL / OPTIMAL |
| ise-38-minutes-0-shared-room-0 | 202 | 164 | 115 | 31 / 31 | 164 / 164 | 0 / 0 | 0.28 / 0.26 | OPTIMAL / OPTIMAL |
| ise-38-minutes-10-none-room-0 | 38 | 0 | 115 | 31 / 31 | 0 / 0 | 0 / 0 | 0.19 / 0.18 | OPTIMAL / OPTIMAL |
| ise-38-minutes-10-shared-room-0 | 202 | 164 | 115 | 31 / 31 | 164 / 164 | 0 / 0 | 0.26 / 0.27 | OPTIMAL / OPTIMAL |
| ise-38-minutes-15-none-room-0 | 38 | 0 | 115 | 31 / 31 | 0 / 0 | 0 / 0 | 0.20 / 0.19 | OPTIMAL / OPTIMAL |
| ise-38-minutes-15-shared-room-0 | 202 | 164 | 115 | 31 / 31 | 164 / 164 | 0 / 0 | 0.27 / 0.28 | OPTIMAL / OPTIMAL |
| ise-40-minutes-0-none-room-0 | 40 | 0 | 115 | 31 / 31 | 0 / 0 | 0 / 0 | 0.19 / 0.23 | OPTIMAL / OPTIMAL |
| ise-40-minutes-0-shared-room-0 | 204 | 164 | 115 | 31 / 31 | 164 / 164 | 0 / 0 | 0.26 / 0.28 | OPTIMAL / OPTIMAL |
| ise-40-minutes-10-none-room-0 | 40 | 0 | 115 | 31 / 31 | 0 / 0 | 0 / 0 | 0.20 / 0.19 | OPTIMAL / OPTIMAL |
| ise-40-minutes-10-shared-room-0 | 204 | 164 | 115 | 31 / 31 | 164 / 164 | 0 / 0 | 0.27 / 0.27 | OPTIMAL / OPTIMAL |
| ise-40-minutes-15-none-room-0 | 40 | 0 | 115 | 31 / 31 | 0 / 0 | 0 / 0 | 0.19 / 0.19 | OPTIMAL / OPTIMAL |
| ise-40-minutes-15-shared-room-0 | 204 | 164 | 115 | 31 / 31 | 164 / 164 | 0 / 0 | 0.27 / 0.27 | OPTIMAL / OPTIMAL |
| ise-42-minutes-0-none-room-0 | 42 | 0 | 115 | 31 / 31 | 0 / 0 | 0 / 0 | 0.21 / 0.19 | OPTIMAL / OPTIMAL |
| ise-42-minutes-0-shared-room-0 | 206 | 164 | 115 | 31 / 31 | 164 / 164 | 0 / 0 | 0.28 / 0.30 | OPTIMAL / OPTIMAL |
| ise-42-minutes-10-none-room-0 | 42 | 0 | 115 | 31 / 31 | 0 / 0 | 0 / 0 | 0.19 / 0.25 | OPTIMAL / OPTIMAL |
| ise-42-minutes-10-shared-room-0 | 206 | 164 | 115 | 31 / 31 | 164 / 164 | 0 / 0 | 0.29 / 0.34 | OPTIMAL / OPTIMAL |
| ise-42-minutes-15-none-room-0 | 42 | 0 | 115 | 31 / 31 | 0 / 0 | 0 / 0 | 0.24 / 0.20 | OPTIMAL / OPTIMAL |
| ise-42-minutes-15-shared-room-0 | 206 | 164 | 115 | 31 / 31 | 164 / 164 | 0 / 0 | 0.32 / 0.27 | OPTIMAL / OPTIMAL |
| ise-43-minutes-0-none-room-0 | 43 | 0 | 115 | 31 / 31 | 0 / 0 | 0 / 0 | 0.20 / 0.20 | OPTIMAL / OPTIMAL |
| ise-43-minutes-0-shared-room-0 | 207 | 164 | 115 | 31 / 31 | 164 / 164 | 0 / 0 | 0.29 / 0.28 | OPTIMAL / OPTIMAL |
| ise-43-minutes-10-none-room-0 | 43 | 0 | 115 | 31 / 31 | 0 / 0 | 0 / 0 | 0.20 / 0.19 | OPTIMAL / OPTIMAL |
| ise-43-minutes-10-shared-room-0 | 207 | 164 | 115 | 31 / 31 | 164 / 164 | 0 / 0 | 0.29 / 0.27 | OPTIMAL / OPTIMAL |
| ise-43-minutes-15-none-room-0 | 43 | 0 | 115 | 31 / 31 | 0 / 0 | 0 / 0 | 0.20 / 0.18 | OPTIMAL / OPTIMAL |
| ise-43-minutes-15-shared-room-0 | 207 | 164 | 115 | 31 / 31 | 164 / 164 | 0 / 0 | 0.29 / 0.40 | OPTIMAL / OPTIMAL |

A dash marks an unavailable value. A bounded search that finds no witness does not prove infeasibility. All timing observations come from one host. [Protocol](placements-protocol.json) · [Certificates](placement-results.json) · [Reproduction](README.md)
