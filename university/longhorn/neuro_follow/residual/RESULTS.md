# How many more first-year requests can be served?

**UT Austin · Fall 2026 · Conditional simulation.** In a six-course advising example, a previous repair left a gap between spare computer science seats and complete placements. This study checks whether any additional person can receive all 17 credits while preserving every existing completion. All counts repeat simulated requests across parameter choices. Actual registrations, permissions and institution-wide feasibility remain unknown.

The original arithmetic ceiling left room for **140** additional placements. With every prior timetable fixed, the model found 0, bounded above by 0. When the earlier first-service group could change courses without worsening any of its eight individual metrics, it found **0** with an upper bound of **0**. In that arm, 0 previous first-time recipients moved and 0 registration choices changed.

[Methods and proof](README.md) · [Earlier event and exam review](../events/RESULTS.md) · [Frozen code](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/commit/c536e272490556967117d56159cfb0beb7151d99) · [Anonymous archive](results.json)

## Whose service was retained?

Both arms keep all 2,884 earlier complete assignments served. The 1,484 incumbents from before the event and exam review stay on their exact timetables. They include the same 652 recoveries as in the earlier stage. The earlier 1,400 first-service recipients also stay served. 2,764 earlier unresolved positions remain in the denominator and can never be credited as new first service.

| Arm | Original N | Complete | Total first service | Still waiting for first service | Prior unresolved | Conditional cases at 95% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Locked | 12,960 | 2,884 | 1,400 | 7,312 | 2,764 | 4/216 |
| Protected | 12,960 | 2,884 | 1,400 | 7,312 | 2,764 | 4/216 |

## Can the remaining gap be closed?

In 192 cases the earlier assignments already used all allowed capacity or all eligible requests for first service. These cases stayed in the study. The others use the syllabus edition with extra transfer time. Each row below combines the same six cohorts with arithmetic headroom. The last column counts cases with a checked placement at the independent bound.

| Arm | Lab rotation | Extra travel (min) | Arithmetic room | Added | New upper bound | Previous people moved | Tight cases |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Locked | calendar week | 10 | 35 | 0 | 0 | 0 | 6/6 |
| Locked | calendar week | 15 | 35 | 0 | 0 | 0 | 6/6 |
| Locked | meeting index | 10 | 35 | 0 | 0 | 0 | 6/6 |
| Locked | meeting index | 15 | 35 | 0 | 0 | 0 | 6/6 |
| Protected | calendar week | 10 | 35 | 0 | 0 | 0 | 6/6 |
| Protected | calendar week | 15 | 35 | 0 | 0 | 0 | 6/6 |
| Protected | meeting index | 10 | 35 | 0 | 0 | 0 | 6/6 |
| Protected | meeting index | 15 | 35 | 0 | 0 | 0 | 6/6 |

The initial upper bound is the smaller of remaining first-service demand and spare shared computer science quota. The clock check keeps actual dated registration variants and removes the claims exhausted by locked placements. Integer weights can then certify a tighter bound across the remaining physical claims. The verifier recomputes every bound, including the minimum cost of a protected timetable and a new one. No numerical solver objective alone proves optimality.

| Arm | Count or witness | No remaining complete clock | Weighted seat bound | Tight | Sum of unresolved gaps |
| --- | ---: | ---: | ---: | ---: | ---: |
| Locked | 192 | 24 | 0 | 216/216 | 0 |
| Protected | 192 | 0 | 24 | 216/216 | 0 |

### A one-pool proof of the 140-place shortfall

Each of the four panels with headroom has **1,142** feasible individual clock patterns before fixing earlier schedules. Keeping every complete timetable exactly leaves zero new patterns. Keeping the returning incumbents fixed while allowing earlier first-service assignments to move leaves **175** individual patterns, of which eight meet all previous personal ceilings.

The frozen certificate prices eight scarce resources. In each of the 24 affected cases a separate post-run check reduces this to **one shared C S 312 lecture pool**. Every one of the 175 patterns must use that pool. It has q modeled places and q earlier first-service recipients must keep theirs. If x further people were placed, the shared room would have to fit q + x people into q places. Thus x must be zero. The verifier checks every concrete registration variant and recomputes the reduced inequality from the published classes. No integer solver or numerical relaxation was needed in any measured cell.

This argument depends on holding the returning incumbents' exact timetables and on the earlier eligibility, date and primary workload requirements. It cannot establish a shortage of real seats.

## Workload and movement

Comparisons keep each person's original ordinal. The eight quantities describe repeated classroom time and trips between buildings. They do not establish homework, course difficulty or actual welfare. The first two comparisons refer to returning pre-review students. The other two use all v1c recipients and the subset who first received service in v1c, respectively. Smaller values are preferred for each measure. People with no previous timetable have no change score.

| Protected arm vs | Matched | Fewer long gaps | More long gaps | Longer continuous stretch | Higher peak |
| --- | ---: | ---: | ---: | ---: | ---: |
| v1 first | 1,484 | 722 | 652 | 0 | 0 |
| v1b all | 1,484 | 0 | 0 | 0 | 0 |
| v1c residual | 2,884 | 0 | 0 | 0 | 0 |
| Earlier first service only | 1,400 | 0 | 0 | 0 | 0 |

### The previous first-service group

Every member of this group keeps a complete assignment. The last column covers only newly served people in the protected arm. A dash indicates no observations.

| Measure | Mean before | Protected mean | Earlier recipients better | Worse | Mean for new recipients |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gaps of at least 90 min | 53.90 | 53.90 | 0 | 0 | — |
| Days without a lunch break | 0.00 | 0.00 | 0 | 0 | — |
| Longest stretch (min) | 120.00 | 120.00 | 0 | 0 | — |
| Early or late minutes | 1596.00 | 1596.00 | 0 | 0 | — |
| Building changes | 168.00 | 168.00 | 0 | 0 | — |
| Days on campus | 70.00 | 70.00 | 0 | 0 | — |
| Busiest day (min) | 270.00 | 270.00 | 0 | 0 | — |
| Adjacent long classes | 0.00 | 0.00 | 0 | 0 | — |

## Limits and reproduction

No teaching hours were added. The protected placements intersect 2,072 external component-pair dates across repeated trials. No third-party occupancy was released. All seat counts remain hypothetical net quotas. Exam coverage, instructor identities, actual available places and the campus-wide population remain unverified.

All 24 panels were retained. 432/432 policy rows met the time and memory checks. Longest preparation took 3.304 s, longest two-arm cohort took 0.023 s and peak process memory reached 323.59 MiB. The separate source replay is outside these timings.

~~~sh
python -m university.longhorn.neuro_follow.residual check
python -m university.longhorn.neuro_follow.residual.report
python -m university.longhorn.neuro_follow.residual.report --csv output/local-texas/residual-tables
python -m pytest -q university/longhorn/neuro_follow/residual
~~~

The local export contains every service comparison, upper-bound certificate summary, matched workload contrast and new-recipient distribution. Unobserved values stay blank. The [source replay](README.md) requires the three original projections.

Archive payload SHA-256 `e07b49a7ad6b6d51893a520e0192245e330e6f60eea82404409bcdbf6194520a`.
