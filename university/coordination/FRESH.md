# Starting from teaching positions alone

Fresh synthetic enrollment in four systems. The solver receives subjects, physical options, the tentative room and faculty map and every student's requests. No prior student assignment enters the new solve. Every row reuses the earlier input, calendar and authorized resources. Earlier controls are preserved observations, so no paired timing inference is made.

An exact full-service certificate requires complete assignment for every person and every first-choice request, plus a match to lower bounds on sections and residual seat supply. The certificate covers these objectives only. It does not establish optimal comfort or institutional acceptance. A template failure triggers joint optimization on the remaining budget.

| Students | K direct | K shared | K new | New status | Chosen route | First choices | Open sections | Offered seats | Teachers | Violations |
| ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 800 | 800 | 800 | 800 | OPTIMAL | template | 2400 | 64 | 3200 | 24 | 0 |
| 4000 | 3913 | 4000 | 4000 | OPTIMAL | template | 12000 | 320 | 16000 | 120 | 0 |
| 10000 | – | 10000 | 10000 | OPTIMAL | template | 30000 | 800 | 40000 | 300 | 0 |
| 50000 | – | – | 50000 | OPTIMAL | template | 150000 | 4000 | 200000 | 1500 | 0 |

## Search and verification cost

Solver time excludes the independent audit. The new end-to-end observation includes manifest construction, solving and review. A dash indicates a missing witness or metric. An earlier UNKNOWN result cannot establish infeasibility.

| N | Direct status | Shared status | Direct s | Shared s | New solver s | New audit s | New total s | Peak MiB | New flow arcs |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 800 | OPTIMAL | OPTIMAL | 7.062 | 0.878 | 0.185 | 0.211 | 0.415 | 93.117 | 128 |
| 4000 | FEASIBLE | OPTIMAL | 119.858 | 13.023 | 0.917 | 1.265 | 2.272 | 111.559 | 640 |
| 10000 | UNKNOWN | FEASIBLE | 119.833 | 119.778 | 3.033 | 3.535 | 6.835 | 144.562 | 1600 |
| 50000 | UNKNOWN | UNKNOWN | 45.928 | 119.928 | 33.758 | 40.382 | 75.482 | 365.750 | 8000 |

## Exhaustive counterexamples

Each exercise has three students. The restricted check holds tentative positions fixed. When that physical arrangement admits no valid timetable, the restricted count is undefined even for an empty roster. The unrestricted check retains every institutional lock.

| Example | Trials | Valid | Valid fixed | K fixed | K unrestricted | K returned | Template result | Rooms changed | Staff changed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| safe | 32 | 8 | 8 | 3 | 3 | 3 | CERTIFIED | 0 | 0 |
| room | 48 | 8 | 0 | – | 3 | 3 | TEMPLATE_INFEASIBLE | 1 | 0 |
| teacher | 48 | 8 | 0 | – | 3 | 3 | TEMPLATE_INFEASIBLE | 0 | 1 |
| both | 48 | 8 | 0 | – | 3 | 3 | TEMPLATE_INFEASIBLE | 1 | 1 |
| short | 32 | 6 | 6 | 2 | 2 | 2 | LOOSE_RESOURCE_BOUND | 0 | 0 |
| linked | 200 | 64 | 8 | 3 | 3 | 3 | CERTIFIED | 0 | 0 |

[Protocol](fresh-protocol.json) · [Timetables](fresh-results.json) · [Earlier observations](PLACEMENTS.md) · [Reproduction](README.md)
