# Timetabling by connected resources

**Synthetic development only.** The previous no-hint solver ran out of time at 50,000 students. The same four input documents and budgets return here. No earlier timetable or student allocation enters the search. Applications at actual schools need separate review.

Classes belong together when they share a potential teacher, room, course, seat pool or mandatory student pairing. During proposal construction alone, a highly shared appointment can wait if the same section has a local alternative with identical seat supply, contact minutes, dated meetings, building, campus and equipment. Locked positions and instructors with minimum contractual duties are protected. The method never defers a class or deletes a student.

| N | Original options eligible | Shared teachers | Shared rooms | Threshold | Deferred | Components before | Largest before | Components after | Largest after | Solved blocks |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 800 | 372 | 0 | 0 | 32 | 0 | 1 | 64 | 1 | 64 | 1 |
| 4000 | 1860 | 0 | 0 | 32 | 0 | 1 | 320 | 1 | 320 | 1 |
| 10000 | 4650 | 1 | 1 | 32 | 50 | 1 | 800 | 25 | 32 | 25 |
| 50000 | 23250 | 1 | 1 | 32 | 250 | 1 | 4000 | 125 | 32 | 125 |

All blocks share 20 seconds of physical optimization. Proposal construction and full enrollment share 90 seconds of the 120-second solve budget. A failed proposal restores all eligible positions to the joint solver for the remaining time. The archive includes component sizes, timed work on each attempted block, option identities by digest and fallback records.

## Whole-campus review

A constructive certificate requires every first choice, complete service for each person, and the independent minimum number of classes and seats. The final enrollment model and independent audit are global. The original, unmodified document is also checked. An empty entry means no verified timetable or an inapplicable operation. UNKNOWN leaves feasibility open.

| N | Previous status | Previous K | Proposal | Route | Restored options | Status | K | First choices | Classes | Hard violations | Both audits |
| ---: | --- | ---: | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | --- |
| 800 | OPTIMAL | 800 | CERTIFIED | constructed | – | OPTIMAL | 800 | 2400 | 64 | 0 | yes |
| 4000 | OPTIMAL | 4000 | CERTIFIED | constructed | – | OPTIMAL | 4000 | 12000 | 320 | 0 | yes |
| 10000 | OPTIMAL | 10000 | CERTIFIED | constructed | – | OPTIMAL | 10000 | 30000 | 800 | 0 | yes |
| 50000 | UNKNOWN | – | CERTIFIED | constructed | – | OPTIMAL | 50000 | 150000 | 4000 | 0 | yes |

## Runtimes

The table separates preparation, physical search, proposal, full solve, independent audit, delivery and original-document audit. Durations are in seconds and include any contractual limit overrun the host observed. The optimization budget applies to the solve. The other durations are shown separately. Single observations on a shared host do not establish a general speedup.

| N | Preparation | Physical search | Proposal | Full solver | First audit | Delivery | Original audit | Peak MiB | Search within 20 s | Solver within 120 s | Within 1152 MiB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| 800 | 0.217 | 0.040 | 0.234 | 0.241 | 0.161 | 0.418 | 0.137 | 97.512 | yes | yes | yes |
| 4000 | 0.540 | 0.223 | 1.293 | 1.331 | 0.910 | 2.325 | 0.752 | 117.996 | yes | yes | yes |
| 10000 | 1.259 | 0.422 | 3.566 | 3.673 | 2.919 | 6.818 | 2.359 | 150.191 | yes | yes | yes |
| 50000 | 6.199 | 2.230 | 33.730 | 34.288 | 29.861 | 65.198 | 26.781 | 385.004 | yes | yes | yes |

## When splitting fails

The restore exercise has two classes competing for one local room. Releasing the shared room is essential. The global recovery is a safety check against mistaking a blocked proposal for campus infeasibility. Resource-sharing challenges below use 16 required classes and independent full-service bounds. An additional 18 miniature systems cover 1000 completely enumerated timetables and rosters.

| Exercise | Deferred | Blocks | Largest | Proposal | Final route | K |
| --- | ---: | ---: | ---: | --- | --- | ---: |
| room | 16 | 16 | 1 | CERTIFIED | constructed | 16 |
| teacher | 16 | 16 | 1 | CERTIFIED | constructed | 16 |
| restore | 16 | 15 | 2 | COMPONENT_INFEASIBLE | joint | 16 |
| mandatory | 15 | 16 | 1 | CERTIFIED | constructed | 16 |
| minimum | 0 | 1 | 16 | CERTIFIED | constructed | 16 |
| features | 15 | 16 | 1 | PACKAGES_INFEASIBLE | joint | 16 |
| date | 15 | 16 | 1 | CERTIFIED | constructed | 16 |
| pool | 16 | 1 | 16 | CERTIFIED | constructed | 16 |

[Protocol](connected-offerings-protocol.json) · [Certificates](connected-offerings-results.json) · [Original blind attempt](NEW-OFFERINGS.md)

```sh
python -m university.coordination.connected_offerings_study verify
python -m university.coordination.connected_offerings_study run --out tmp/dec27/coordination/new-components
python -m university.coordination.connected_offerings_study export --out tmp/dec27/coordination/new-components --archive tmp/dec27/coordination/components.json --table tmp/dec27/coordination/components.md
python -m university.coordination.connected_offerings_study verify --archive tmp/dec27/coordination/components.json --table tmp/dec27/coordination/components.md
```
